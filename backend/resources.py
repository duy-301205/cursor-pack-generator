"""Project-scoped read models and application operations for interactive clients."""
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw
from animation.codec import decode_playback
from engine.assets import vector
from engine.contracts import ROLES,FAMILIES
from engine.scene import Scene
from .backup import verify_backup,restore
from .export import cover,png_bytes,sheet,verify_zip
from .jobs import Application
from .quality import png
from .store import DomainError,dump,load,now,uid

DYNAMIC=("busy","working","link")

def missing():
    return DomainError("not_found","Resource not found")

def require_version(row,expected):
    if row["version"]!=expected:
        raise DomainError("revision_conflict","Resource version changed",{"current_version":row["version"]},True)

class Workspace(Application):
    def page(self,items,offset,limit):
        return {"items":items[offset:offset+limit],"total":len(items),"offset":offset,"limit":limit}

    def summaries(self):
        return [self.summary(row["id"]) for row in self.list()]

    def summary(self,project):
        opened=self.open(project)
        slots=opened["roles"]
        with self.store.connection() as c:
            approvals={r[0] for r in c.execute("""SELECT a.revision FROM approvals a JOIN revisions r
                ON a.revision=r.id WHERE r.project=? AND a.status='approved'""",(project,))}
            exported=c.execute("SELECT id FROM exports WHERE project=? ORDER BY rowid DESC LIMIT 1",(project,)).fetchone()
        return {key:opened[key] for key in ("id","name","state","created","updated","version","schema_version")} | {
            "slug":opened["concept"]["slug"],"thumbnail":bool(opened["thumbnail"]),
            "complete_roles":sum(bool(r["current"]) for r in slots.values()),
            "approved_roles":sum(r["current"] in approvals for r in slots.values()),
            "locked_roles":sum(bool(r["locked"]) for r in slots.values()),
            "complete_animations":sum(bool(slots[r]["animation"]) for r in DYNAMIC),
            "qc":self.qc_summary(project),"latest_export":exported[0] if exported else None}

    def qc_summary(self,project):
        with self.store.connection() as c:
            self.project(c,project)
            records=[(r["id"],load(r["data"])) for r in c.execute(
                "SELECT * FROM reports WHERE project=? ORDER BY rowid DESC",(project,))]
        latest=next((id_ for id_,data in records if len(data["roles"])==17),None)
        if latest is None:
            return {"state":"not_run","report":None}
        data=self.report_view(project,latest)
        issues=data["issues"]
        state=("stale" if data["stale"] else "blocking_error" if any(i["severity"]=="blocking" for i in issues)
               else "warning" if issues else "passed")
        return {"state":state,"report":latest,"issues":len(issues)}

    def role_view(self,project,role):
        with self.store.connection() as c:
            self.project(c,project)
            slot=dict(self.role(c,project,role))
            current=self.revision(c,project,slot["current"]) if slot["current"] else None
            pending=c.execute("SELECT 1 FROM drafts WHERE project=? AND role=?",(project,role)).fetchone()
            jobs=c.execute("SELECT id,state,input,kind FROM jobs WHERE project=? ORDER BY rowid DESC",(project,)).fetchall()
            relevant=next((row for row in jobs if row["kind"] in ("generate","animate") and
                           role in load(row["input"])["roles"]),None)
            reports=c.execute("SELECT id,data FROM reports WHERE project=? ORDER BY rowid DESC",(project,)).fetchall()
            report=next((r for r in reports if role in load(r["data"])["roles"]),None)
            matching_export=next((r["id"] for r in c.execute(
                "SELECT id,snapshot FROM exports WHERE project=? ORDER BY rowid DESC",(project,))
                if current and load(r["snapshot"]).get("roles",{}).get(role,{}).get("role",{}).get("id")==current["id"]),None)
        qc_state="not_run"
        if report:
            record=self.report(project,report["id"])
            issues=[item for item in record["issues"] if item["role"]==role]
            qc_state="stale" if record["stale"] else "blocking_error" if any(i["severity"]=="blocking" for i in issues) else "warning" if issues else "passed"
        approval=self.approval_for(project,current["id"]) if current else None
        return {"role":role,"contract":asdict(ROLES[role]),"current_revision":slot["current"],
                "animation_revision":slot["animation"],"approval":approval,"locked":bool(slot["locked"]),
                "draft_dirty":bool(pending),"job":{"id":relevant["id"],"state":relevant["state"]} if relevant else None,
                "qc":qc_state,"export_id":matching_export,"hotspot":current["data"]["hotspot"] if current else None,
                "family":current["data"].get("family") if current else None,"files":current["files"] if current else {}}

    def approval_for(self,project,revision):
        with self.store.connection() as c:
            self.project(c,project)
            self.revision(c,project,revision)
            row=c.execute("SELECT * FROM approvals WHERE revision=? AND scope='visual'",(revision,)).fetchone()
            return dict(row) if row else None

    def get_revision(self,project,revision):
        with self.store.connection() as c:
            self.project(c,project)
            return self.revision(c,project,revision)

    def asset_view(self,project,asset):
        rows=self.assets(project)
        row=next((r for r in rows if r["id"]==asset),None)
        if row is None:
            raise missing()
        with self.store.connection() as c:
            used=[r[0] for r in c.execute("""SELECT DISTINCT revisions.id FROM refs
                JOIN revisions ON revisions.id=refs.revision WHERE revisions.project=? AND refs.hash=?""",
                (project,row["hash"]))]
        info=load(row["info"])
        data=self.store.read(row["hash"])
        if row["mime"]=="image/png":
            alpha=png(data).convert("RGBA").getchannel("A")
            info["alpha_bounds"]=alpha.getbbox()
        else:
            info["dimensions"]=vector(data)[0]
        return {key:row[key] for key in ("id","project","hash","kind","provenance","created","mime","bytes")} | {
            "info":info,"usage":used}

    def replace_reference(self,project,key,asset,expected):
        row=self.open(project)
        require_version(row,expected)
        record=self.asset_view(project,asset)
        concept=row["concept"]
        if asset:
            concept.setdefault("assets",{})[key]={"asset_id":asset,"kind":record["kind"]}
        return self.update(project,expected,concept=concept)

    def asset_preview(self,project,asset):
        view=self.asset_view(project,asset)
        raw=self.store.read(view["hash"])
        if view["mime"]=="image/png":
            return raw
        (w,h),shapes=vector(raw)
        ratio=112/max(w,h)
        image=Image.new("RGBA",(128,128))
        draw=ImageDraw.Draw(image)
        for shape in shapes:
            points=[(8+x*ratio,8+y*ratio) for x,y in shape.points]
            if shape.kind=="polygon":
                draw.polygon(points,fill=shape.color)
            elif shape.kind=="line":
                draw.line(points,fill=shape.color,width=max(1,round(shape.width*ratio)))
            else:
                x,y=points[0]
                r=shape.width*ratio
                draw.ellipse((x-r,y-r,x+r,y+r),fill=shape.color)
        return png_bytes(image)

    def attached_blob(self,project,digest):
        with self.store.connection() as c:
            self.project(c,project)
            linked=c.execute("""SELECT 1 FROM assets WHERE project=? AND hash=? UNION ALL
                SELECT 1 FROM refs JOIN revisions ON revisions.id=refs.revision WHERE revisions.project=? AND refs.hash=?
                UNION ALL SELECT 1 FROM exports WHERE project=? AND hash=?
                UNION ALL SELECT 1 FROM projects WHERE id=? AND thumbnail=? LIMIT 1""",(project,digest)*4).fetchone()
            if not linked:
                raise missing()
            meta=c.execute("SELECT mime FROM blobs WHERE hash=?",(digest,)).fetchone()
        return self.store.read(digest),meta["mime"]

    def get_draft(self,project,draft):
        item=next((r for r in self.drafts(project) if r["id"]==draft),None)
        if not item:
            raise missing()
        return item

    def preview_job(self,project,draft,expected,commit,idem):
        if idem:
            with self.store.connection() as c:
                self.project(c,project,True)
                existing=c.execute("SELECT jobs.* FROM job_keys JOIN jobs ON jobs.id=job_keys.job WHERE job_keys.project=? AND job_keys.key=?",(project,idem)).fetchone()
                if existing:
                    snapshot=load(existing["input"])
                    if snapshot.get("draft")!={"id":draft,"version":expected} or snapshot["candidate"]==commit:
                        raise DomainError("idempotency_conflict","Key was used for a different request")
                    return existing["id"]
        row=self.get_draft(project,draft)
        return self.enqueue(project,"animate" if row["kind"]=="animation" else "generate",
                            (row["role"],),candidate=not commit,draft=draft,idem=idem,expected_draft=expected)

    def list_job_ids(self,project):
        with self.store.connection() as c:
            self.project(c,project)
            return [r[0] for r in c.execute("SELECT id FROM jobs WHERE project=? ORDER BY rowid DESC",(project,))]

    def report_view(self,project,id_):
        report=self.report(project,id_)
        with self.store.connection() as c:
            ack={a["issue"]:dict(a) for a in c.execute("SELECT * FROM acknowledgements WHERE report=?",(id_,))}
            for issue in report["issues"]:
                revision=issue["revision"]
                rev=self.revision(c,project,revision) if revision else None
                issue.update(project=project,animation_revision=revision if rev and rev["kind"]=="animation" else None,
                             layer=issue["values"].get("layer"),frame=issue["values"].get("frame"),
                             acknowledgement=ack.get(issue["id"]),eligible=issue["severity"]=="warning" and not report["stale"])
        return report

    def report_ids(self,project):
        with self.store.connection() as c:
            self.project(c,project)
            return [row[0] for row in c.execute("SELECT id FROM reports WHERE project=? ORDER BY rowid DESC",(project,))]

    def animation_data(self,project,revision):
        rev=self.get_revision(project,revision)
        if rev["kind"]!="animation":
            raise missing()
        return decode_playback(self.store.read(rev["files"][rev["data"]["artifact"]]))

    def preflight(self,project,scope,roles,report,options):
        with self.store.connection() as c:
            c.execute("BEGIN")
            data=self.prepare_export(c,project,{"scope":scope,"report":report,"cover":options},roles or tuple(ROLES))
        # Check frozen inputs now as well as when export materializes them.
        for role in data["roles"].values():
            for rev in role.values():
                for digest in rev["files"].values():
                    self.store.read(digest)
        if data["cover_hash"]:
            self.store.read(data["cover_hash"])
        return {"ready":True,"scope":scope,"roles":list(data["roles"]),"profile":data["profile"]}

    def export_view(self,project,export):
        row=next((row for row in self.exports(project) if row["id"]==export),None)
        if row is None:
            raise missing()
        return row

    def thumbnail(self,project,options,expected):
        opened=self.open(project)
        require_version(opened,expected)
        role=options.get("role","pointer")
        if role not in opened["roles"] or not opened["roles"][role]["current"]:
            raise DomainError("missing_role","Generate the selected role before its thumbnail")
        rev=self.get_revision(project,opened["roles"][role]["current"])
        layout=rev["data"]
        source=None
        if options.get("asset_id"):
            asset=self.asset_view(project,options["asset_id"])
            if asset["kind"]!="cover":
                raise DomainError("invalid_cover","Expected a cover asset")
            source=self.store.read(asset["hash"])
        scene=Scene.from_dict(load(self.store.read(rev["files"][layout["scene"]])),self.store.root)
        style=load(self.store.read(rev["files"][layout["plan"]]))[role]["style"]
        raw=png_bytes(cover(scene,style,options,source))
        with self.store.connection(write=True) as c:
            require_version(self.project(c,project,True),expected)
            digest=self.store.put(c,raw,"image/png")
            c.execute("UPDATE projects SET thumbnail=? WHERE id=?",(digest,project))
            c.execute("INSERT OR REPLACE INTO project_options VALUES(?,'thumbnail',?)",(project,dump(options)))
            self.touch(c,project)
        return digest

    def comparison(self,project):
        opened=self.open(project)
        images=[]
        for role in ROLES:
            slot=opened["roles"][role]
            id_=slot["animation"] or slot["current"]
            if id_:
                rev=self.get_revision(project,id_)
                d=rev["data"]
                images.append((role,png(self.store.read(rev["files"][d.get("preview",d["artifact"])]))))
        if not images:
            raise missing()
        return png_bytes(sheet(images))

    def backup_path(self,id_):
        import re
        if not re.fullmatch(r"[a-f0-9]{32}",id_):
            raise missing()
        folder=self.store.root/"api-backups"
        folder.mkdir(exist_ok=True)
        return folder/f"{id_}.zip"

    def api_backup(self,raw=None):
        id_=uid()
        path=self.backup_path(id_)
        if raw is None:
            self.backup(path)
        else:
            with TemporaryDirectory(dir=path.parent) as temporary:
                file=Path(temporary)/"upload.zip"
                file.write_bytes(raw)
                verify_backup(file)
                file.replace(path)
        return id_

    def backup_contents(self,id_):
        path=self.backup_path(id_)
        if not path.is_file():
            raise missing()
        return path

    def restore_slot(self,id_,confirm):
        if not confirm:
            raise DomainError("restore_confirmation","Restore creates a new workspace slot; confirmation required")
        folder=self.store.root/"restored"
        folder.mkdir(exist_ok=True)
        slot=uid()
        restore(self.backup_contents(id_),folder/slot)
        return slot

def capabilities():
    return {"api_version":"v1","description_semantics":"metadata-only",
            "families":{name:{**asdict(family),"roles":sorted(family.roles)} for name,family in FAMILIES.items()},
            "roles":{role:asdict(contract) for role,contract in ROLES.items()},
            "style_capabilities":["palette","outline","highlight","gradient","texture","visual_weight","pixel_art"],
            "fallback":["choose_supported_family","import_custom_art_with_anchor"],"reference_analysis":"color-and-alpha"}

