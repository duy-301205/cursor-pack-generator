"""Versioned QC registry and immutable evidence."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from typing import Callable

from PIL import Image
from animation.codec import decode_playback
from engine.contracts import ROLES
from engine.hotspot import validate_hotspot
from engine.workflow import qc
from .store import DomainError,dump,load,now,uid

@dataclass(frozen=True)
class Rule:
    id: str
    version: int
    severity: str
    name: str
    expected: str
    remediation: str
    evaluate: Callable
    kinds: tuple[str,...] = ("role","animation")
    roles: tuple[str,...] = ()

RULES={}

def register(rule):
    if rule.id in RULES:
        raise ValueError("duplicate QC rule")
    RULES[rule.id]=rule

def png(raw):
    with Image.open(BytesIO(raw),formats=["PNG"]) as image:
        image.load()
        return image.copy()

def integrity(service,revision):
    for digest in revision["files"].values():
        service.store.read(digest)
    return None

def cursor(service,revision):
    data=revision["data"]
    image=png(service.store.read(revision["files"][data["artifact"]]))
    mask=png(service.store.read(revision["files"][data["mask"]]))
    hotspot=tuple(data["hotspot"])
    if mask.size!=(48,48) or not all(type(x) is int and 0<=x<48 for x in hotspot):
        return {"reason":"mask size or hotspot bounds","hotspot":hotspot}
    validate_hotspot(hotspot,mask,ROLES[revision["role"]].anchor)
    qc(image,mask,hotspot,revision["role"])
    return None

def animated(service,rev):
    data=rev["data"]
    files=rev["files"]
    frames,steps,report=decode_playback(service.store.read(files[data["artifact"]]))
    preview=png(service.store.read(files[data["preview"]]))
    if (preview.mode!="RGBA" or preview.size!=(48,48)
        or preview.tobytes()!=frames[steps[0][0]][0].tobytes()
        or any(list(hotspot)!=data["hotspot"] for _,hotspot in frames)):
        return {"reason":"preview or hotspot mismatch","first_step":steps[0]}
    mask=png(service.store.read(files["functional-mask.png"]))
    solid=mask.point(lambda a:255 if a==255 else 0)
    metrics=load(service.store.read(files[data["qc"]]))
    if metrics["technical"]!="passed":
        return {"reason":"animation engine did not report technical success"}
    protected=tuple(metrics["protected_area"])
    for i,(image,xy) in enumerate(frames):
        try:
            qc(image,mask,xy,rev["role"])
        except ValueError as error:
            return {"reason":str(error),"frame":i}
        if (Image.composite(image,preview,solid).tobytes()!=preview.tobytes()
            or image.crop(protected).tobytes()!=preview.crop(protected).tobytes()):
            return {"reason":"functional region moved","frame":i,"layer":"functional"}
    return None

def seam(service,rev):
    evidence=load(service.store.read(rev["files"][rev["data"]["qc"]]))
    events=[event for event in evidence["events"] if event["rule_id"]=="loop_seam_delta"]
    return {**events[0]["values"],"layer":"composite","frame":events[0]["frame"]} if events else None

def footprint(service,rev):
    mask=png(service.store.read(rev["files"][rev["data"]["mask"]]))
    bounds=mask.point(lambda a:255 if a>=96 else 0).getbbox()
    span=max(bounds[2]-bounds[0],bounds[3]-bounds[1]) if bounds else 0
    return {"span":span,"reference_minimum":24} if span<24 else None

register(Rule("artifact-integrity",1,"blocking","Artifact integrity","Every referenced hash resolves",
              "Restore the artifact from backup or regenerate",integrity))
register(Rule("cursor-pixels",1,"blocking","Cursor pixels and anchor","RGBA48, alpha and a valid hotspot",
              "Fix canvas, clipping or anchor",cursor,("role",)))
register(Rule("ani-playback",1,"blocking","ANI playback and functional lock","Valid DWORD payload and matching first-step preview",
              "Regenerate and inspect functional masks",animated,("animation",)))
register(Rule("loop-seam",1,"warning","Loop seam","Review a seam that exceeds the measured internal range",
              "Review decoded playback and tune motion",seam,("animation",)))
register(Rule("small-functional-footprint",1,"warning","Functional footprint","Review span below 24 px",
              "Review actual-size visual balance",footprint,("role",),("pointer","working","link")))

class Quality:
    def fingerprint(self,c,project,roles,slots):
        concept=self.project(c,project)["concept"]
        data={"concept":sha256(concept.encode()).hexdigest(),"roles":{
            name:[slots[name]["current"],slots[name]["animation"]] for name in roles},
            "rules":{key:rule.version for key,rule in RULES.items()}}
        return sha256(dump(data).encode()).hexdigest()

    def run_qc(self,project,roles=None,slots=None,expected=None):
        roles=tuple(roles or ROLES)
        with self.store.connection() as c:
            c.execute("BEGIN")
            self.project(c,project)
            slots=slots or {role:dict(self.role(c,project,role)) for role in roles}
            fingerprint=expected or self.fingerprint(c,project,roles,slots)
            revisions=[self.revision(c,project,slots[role][field]) for role in roles for field in ("current","animation") if slots[role][field]]
        issues=[]
        for role in roles:
            if not slots[role]["current"]:
                issues.append({"id":uid(),"rule":"missing-role","version":1,"severity":"blocking",
                               "role":role,"revision":None,"hash":None,"values":{},"remediation":"Generate role"})
        for rev in revisions:
            for rule in RULES.values():
                if rev["kind"] not in rule.kinds or rule.roles and rev["role"] not in rule.roles:
                    continue
                try:
                    found=rule.evaluate(self,rev)
                except (ValueError,KeyError,OSError) as error:
                    found={"reason":str(error)}
                if found is not None:
                    issues.append({"id":uid(),"rule":rule.id,"version":rule.version,"name":rule.name,
                                   "severity":rule.severity,"role":rev["role"],"revision":rev["id"],
                                   "hash":rev["files"][rev["data"]["artifact"]],"values":found,
                                   "expected":rule.expected,"remediation":rule.remediation})
        report={"id":uid(),"project":project,"roles":roles,"issues":issues,"visual_review":"required",
                "fingerprint":fingerprint,"created":now()}
        with self.store.connection(write=True) as c:
            live={role:dict(self.role(c,project,role)) for role in roles}
            report["stale"]=fingerprint!=self.fingerprint(c,project,roles,live)
            c.execute("INSERT INTO reports VALUES(?,?,?,?,?)",(report["id"],project,fingerprint,dump(report),report["created"]))
        return report

    def report(self,project,report):
        with self.store.connection() as c:
            row=c.execute("SELECT * FROM reports WHERE project=? AND id=?",(project,report)).fetchone()
            if not row:
                raise DomainError("unknown_report","No QC report")
            data=load(row["data"])
            slots={role:dict(self.role(c,project,role)) for role in data["roles"]}
            data["stale"]=row["fingerprint"]!=self.fingerprint(c,project,data["roles"],slots)
            return data

    def acknowledge(self,project,report,issue,reason):
        data=self.report(project,report)
        item=next((x for x in data["issues"] if x["id"]==issue),None)
        if data["stale"] or not item or item["severity"]!="warning" or not reason.strip():
            raise DomainError("warning_ineligible","Only fresh eligible warnings with reasons can be acknowledged")
        with self.store.connection(write=True) as c:
            slots={role:dict(self.role(c,project,role)) for role in data["roles"]}
            if data["fingerprint"]!=self.fingerprint(c,project,data["roles"],slots):
                raise DomainError("stale_qc","QC changed during acknowledgement")
            c.execute("INSERT OR REPLACE INTO acknowledgements VALUES(?,?,?,?,?,?,?,?)",
                      (report,issue,item["revision"],item["hash"],item["rule"],item["version"],reason,now()))

