"""Transactional job state, immutable engine inputs and scoped publication."""
from pathlib import Path
from hashlib import sha256
import sqlite3
from tempfile import TemporaryDirectory
from copy import deepcopy

from animation.sample_extensions import install
from animation.workflow import generate as animate, plan as animation_plan, scene_source
from animation.codec import decode_playback
from engine.contracts import ROLES
from engine.planner import RulePlanner
from engine.render import PillowSceneRenderer
from engine.scene import Scene
from engine.workflow import pack, qc, payload_hashes
from poc.pipeline import read_json, write_json

from .assets import mime_for
from .service import Projects
from .quality import Quality
from .export import Export
from .backup import Backup
from .store import DomainError, dump, load, now, relative, uid

class Application(Projects,Quality,Export,Backup):
    def event(self,c,job,stage,details=None):
        c.execute("INSERT INTO events(job,at,stage,details) VALUES(?,?,?,?)",
                  (job,now(),stage,dump(details or {})))

    def input_assets(self,c,project,concept):
        result={}
        clean=deepcopy(concept)
        for key,entry in clean.get("assets",{}).items():
            asset=c.execute("SELECT * FROM assets WHERE project=? AND id=?",
                            (project,entry.pop("asset_id",None))).fetchone()
            if not asset:
                raise DomainError("missing_asset","Unknown project asset",{"slot":key})
            name=relative(asset["name"])
            entry.update(file=name,kind=asset["kind"],source=asset["provenance"])
            result[name]=asset["hash"]
        return clean,result

    def materialize(self,root,files):
        for name,digest in files.items():
            path=root/relative(name)
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(self.store.read(digest))

    def plan(self,project,roles=None):
        with self.store.connection() as c:
            row=self.project(c,project,True)
            concept,files=self.input_assets(c,project,load(row["concept"]))
        with TemporaryDirectory(dir=self.store.root) as path:
            path=Path(path)
            self.materialize(path,files)
            spec,plans=RulePlanner().compile(concept,path,tuple(roles or ROLES))
        return {"design_spec":spec,"role_plans":plans}

    def enqueue(self,project,kind,roles=(),payload=None,candidate=False,draft=None,idem=None,expected_draft=None):
        if kind not in ("generate","animate","qc","export"):
            raise DomainError("unknown_job","Unsupported job type")
        with self.store.connection(write=True) as c:
            row=self.project(c,project,True)
            fingerprint=sha256(dump([kind,roles,payload,candidate,draft,expected_draft]).encode()).hexdigest()
            if idem:
                entry=c.execute("SELECT * FROM job_keys WHERE project=? AND key=?",(project,idem)).fetchone()
                if entry:
                    if entry["fingerprint"]!=fingerprint:
                        raise DomainError("idempotency_conflict","Key was used for a different request")
                    return entry["job"]
            roles=tuple(roles or ROLES)
            if len(roles)!=len(set(roles)) or set(roles)-ROLES.keys():
                raise DomainError("unknown_role","Invalid role selection")
            if draft:
                draft_row=c.execute("SELECT * FROM drafts WHERE project=? AND id=?",(project,draft)).fetchone()
                if not draft_row:
                    raise DomainError("unknown_draft","Draft not found")
                if expected_draft is not None and draft_row["version"]!=expected_draft:
                    raise DomainError("revision_conflict","Draft version changed",{"current_version":draft_row["version"]},True)
                roles=(draft_row["role"],)
                required="animate" if draft_row["kind"]=="animation" else "generate"
                if kind!=required or self.role(c,project,roles[0])["current"]!=draft_row["base"]:
                    raise DomainError("revision_conflict","Draft base or kind does not match")
                payload=load(draft_row["data"])
                draft_info={"id":draft,"version":draft_row["version"]}
            else:
                draft_info=None
            slots={role:dict(self.role(c,project,role)) for role in roles}
            skipped=[]
            if kind in ("generate","animate") and not candidate:
                skipped=[role for role in roles if slots[role]["locked"]]
                if (len(roles)==1 and skipped) or kind=="animate" and skipped:
                    raise DomainError("role_locked","Create a candidate or unlock role")
                roles=tuple(role for role in roles if role not in skipped)
            if kind=="animate" and (len(roles)!=1 or not slots[roles[0]]["current"]):
                raise DomainError("missing_role","Animation needs a committed role")
            concept,assets=self.input_assets(c,project,load(row["concept"])) if kind=="generate" else (None,{})
            snap={"version":row["version"],"roles":roles,"slots":slots,"concept":concept,"assets":assets,
                  "payload":payload or {},"candidate":candidate,"draft":draft_info,"skipped":skipped}
            if kind=="qc":
                snap["fingerprint"]=self.fingerprint(c,project,roles,slots)
            if kind=="export":
                snap["export"]=self.prepare_export(c,project,snap["payload"],roles)
            job=uid()
            c.execute("""INSERT INTO jobs(id,project,kind,state,input,stage,done,total,created)
                         VALUES(?,?,?,'queued',?,'queued',0,?,?)""",
                      (job,project,kind,dump(snap),len(roles) if kind=="generate" else 1,now()))
            self.event(c,job,"queued")
            if idem:
                c.execute("INSERT INTO job_keys VALUES(?,?,?,?)",(project,idem,fingerprint,job))
        return job

    def job(self,job):
        with self.store.connection() as c:
            row=c.execute("SELECT * FROM jobs WHERE id=?",(job,)).fetchone()
            if not row:
                raise DomainError("unknown_job","Job not found")
            record=dict(row)
            for field in ("input","result","error"):
                if record[field] is not None:
                    record[field]=load(record[field])
            record["events"]=[{**dict(e),"details":load(e["details"])} for e in c.execute(
                "SELECT * FROM events WHERE job=? ORDER BY id",(job,))]
            return record

    def retry(self,job):
        record=self.job(job)
        if record["state"] not in ("failed","canceled"):
            raise DomainError("job_not_retryable","Only failed or canceled jobs can be retried")
        snap=record["input"]
        return self.enqueue(record["project"],record["kind"],tuple(snap["slots"]),snap["payload"],
                            snap["candidate"],snap["draft"]["id"] if snap["draft"] else None)

    def cancel(self,job):
        with self.store.connection(write=True) as c:
            row=c.execute("SELECT state FROM jobs WHERE id=?",(job,)).fetchone()
            if not row or row["state"] not in ("queued","running"):
                raise DomainError("job_not_active","Job no longer active")
            if row["state"]=="queued":
                c.execute("UPDATE jobs SET cancel=1,state='canceled',stage='canceled',finished=? WHERE id=?",(now(),job))
                self.event(c,job,"canceled")
            else:
                c.execute("UPDATE jobs SET cancel=1 WHERE id=?",(job,))
                self.event(c,job,"cancellation_requested")

    def stage(self,job,name,done=None):
        with self.store.connection(write=True) as c:
            row=c.execute("SELECT state,cancel FROM jobs WHERE id=?",(job,)).fetchone()
            if not row or row["cancel"] or row["state"]!="running":
                raise DomainError("job_canceled","Canceled at a safe checkpoint")
            c.execute("UPDATE jobs SET stage=?,done=COALESCE(?,done) WHERE id=?",(name,done,job))
            self.event(c,job,name,{"done":done})

    def claim(self,job):
        with self.store.connection(write=True) as c:
            if c.execute("SELECT 1 FROM jobs WHERE state='running'").fetchone():
                raise DomainError("worker_busy","A local job is already running",retryable=True)
            row=c.execute("SELECT * FROM jobs WHERE id=? AND state='queued' AND cancel=0",(job,)).fetchone()
            if not row:
                raise DomainError("job_not_queued","Job cannot be claimed")
            c.execute("UPDATE jobs SET state='running',stage='starting',started=? WHERE id=?",(now(),job))
            self.event(c,job,"starting")
            return dict(row)

    def run(self,job,checkpoint=None,before_publish=None):
        record=self.claim(job)
        try:
            if checkpoint:
                checkpoint(job)
            snap=load(record["input"])
            with TemporaryDirectory(dir=self.store.root) as raw:
                root=Path(raw)
                if record["kind"] in ("generate","animate"):
                    output=self.render_job(job,record,snap,root)
                    self.stage(job,"validating")
                    with self.store.connection(write=True) as c:
                        self.ensure_running(c,job)
                        result=self.publish_revisions(c,record,snap,output)
                        self.finish(c,job,"succeeded",result)
                elif record["kind"]=="qc":
                    self.stage(job,"scanning")
                    result=self.run_qc(record["project"],snap["roles"],snap["slots"],snap["fingerprint"])
                    with self.store.connection(write=True) as c:
                        self.ensure_running(c,job)
                        self.finish(c,job,"succeeded",result)
                else:
                    self.stage(job,"staging_zip")
                    output=self.export_bytes(snap["export"],root)
                    self.stage(job,"verified_zip")
                    if before_publish:
                        before_publish(job)
                    with self.store.connection(write=True) as c:
                        self.ensure_running(c,job)
                        result=self.publish_export(c,record["project"],snap["export"],output)
                        self.finish(c,job,"succeeded",result)
        except (DomainError,ValueError,KeyError,TypeError,OSError,sqlite3.Error) as error:
            details=error.to_dict() if isinstance(error,DomainError) else DomainError(
                "storage_write_failed" if isinstance(error,(OSError,sqlite3.Error)) else "invalid_engine_input",str(error),
                retryable=isinstance(error,(OSError,sqlite3.OperationalError))).to_dict()
            with self.store.connection(write=True) as c:
                self.finish(c,job,"canceled" if details["code"]=="job_canceled" else "failed",error=details)
        return self.job(job)

    def ensure_running(self,c,job):
        row=c.execute("SELECT cancel,state FROM jobs WHERE id=?",(job,)).fetchone()
        if row["cancel"] or row["state"]!="running":
            raise DomainError("job_canceled","Publication canceled")

    def finish(self,c,job,state,result=None,error=None):
        c.execute("""UPDATE jobs SET state=?,stage=?,result=?,error=?,finished=?,
                     done=CASE WHEN ?='succeeded' THEN total ELSE done END WHERE id=?""",
                  (state,state,dump(result) if result is not None else None,
                   dump(error) if error else None,now(),state,job))
        self.event(c,job,state,{"error":error} if error else None)

    def recover(self,confirm_stopped=False):
        if not confirm_stopped:
            raise DomainError("recovery_confirmation","Confirm the previous worker is stopped")
        with self.store.connection(write=True) as c:
            ids=[r[0] for r in c.execute("SELECT id FROM jobs WHERE state='running'")]
            for job in ids:
                self.finish(c,job,"failed",error=DomainError("interrupted_job",
                            "Previous worker stopped before publication",retryable=True).to_dict())
        return {"interrupted":ids,"integrity":self.store.integrity()}

    def preview_draft(self,project,draft):
        row=next((r for r in self.drafts(project) if r["id"]==draft),None)
        if not row:
            raise DomainError("unknown_draft","Draft not found")
        kind="animate" if row["kind"]=="animation" else "generate"
        return self.enqueue(project,kind,(row["role"],),candidate=True,draft=draft)

    def render_job(self,job,record,snapshot,root):
        project=record["project"]
        kind=record["kind"]
        payload=snapshot["payload"]
        outputs=[]
        if kind=="generate":
            concept=snapshot["concept"]
            self.materialize(root,snapshot["assets"])
            edit=payload.get("override")
            if ("scene" in payload or edit is not None) and len(snapshot["roles"])!=1:
                raise DomainError("invalid_draft","Role edits require one role")
            for i,role in enumerate(snapshot["roles"]):
                self.stage(job,f"render:{role}",i)
                if edit is not None:
                    concept.setdefault("roles",{}).setdefault(role,{}).update(edit)
                write_json(root/"concept.json",concept)
                artifact=pack(root/"concept.json",root/"rendered",requested=(role,),revision=f"in{i}")
                if "scene" in payload:
                    self.replace_scene(artifact,role,payload["scene"])
                manifest=read_json(artifact/"manifest.json")
                entry=manifest["roles"][role]
                outputs.append((role,artifact,{"artifact":entry["png"],"mask":entry["mask"],
                               "hotspot":entry["hotspot"],"engine_revision":manifest["revision"],
                               "scene":f"{role}-scene.json","plan":"role-plans.json",
                               "design":"design-spec.json","qc":"qc.json"}))
        else:
            install()
            role=snapshot["roles"][0]
            base=snapshot["slots"][role]["current"]
            with self.store.connection() as c:
                revision=self.revision(c,project,base)
            base_root=root/"base"
            base_root.mkdir()
            self.materialize(base_root,revision["files"])
            explicit=payload.get("spec")
            if explicit is None:
                rp=read_json(base_root/"role-plans.json")[role]
                explicit=animation_plan(scene_source(base_root,role,[]),rp,revision["data"]["engine_revision"],{})
            if explicit.get("role")!=role:
                raise DomainError("invalid_animation","Spec role disagrees with target")
            spec={**explicit,"base_revision":revision["data"]["engine_revision"]}
            write_json(root/"animation.json",spec)
            self.stage(job,f"animate:{role}")
            artifact=animate(base_root,root/"animation.json",root/"rendered")
            entry=read_json(artifact/"manifest.json")["roles"][role]
            outputs.append((role,artifact,{"artifact":entry["ani"],"preview":entry["preview"],
                         "hotspot":entry["hotspot"],"qc":"qc.json","spec":"animation-spec.json"}))
        return outputs

    def replace_scene(self,artifact,role,data):
        if data.get("role")!=role:
            raise DomainError("invalid_draft","Edited scene belongs to another role")
        scene=Scene.from_dict(data,artifact/"inputs")
        style=read_json(artifact/"role-plans.json")[role]["style"]
        png,mask,hotspot=PillowSceneRenderer().render(scene,style)
        metrics=qc(png,mask,hotspot,role)
        manifest=read_json(artifact/"manifest.json")
        entry=manifest["roles"][role]
        png.save(artifact/entry["png"])
        mask.save(artifact/entry["mask"])
        entry["hotspot"]=hotspot
        write_json(artifact/f"{role}-scene.json",data)
        write_json(artifact/"qc.json",{"technical":"passed","roles":{role:metrics}})
        manifest["sha256"]=payload_hashes(artifact)
        manifest["sha256"].pop("manifest.json",None)
        write_json(artifact/"manifest.json",manifest)

    def publish_revisions(self,c,record,snapshot,outputs):
        project=record["project"]
        live=self.project(c,project)
        stale=live["version"]!=snapshot["version"] or live["state"]!="active"
        draft=snapshot["draft"]
        if draft:
            match=c.execute("SELECT version FROM drafts WHERE id=?",(draft["id"],)).fetchone()
            stale=stale or not match or match["version"]!=draft["version"]
        candidate=bool(snapshot["candidate"] or stale)
        refs={}
        for role,folder,data in outputs:
            files={file.relative_to(folder).as_posix():self.store.put(c,file.read_bytes(),mime_for(file))
                   for file in folder.rglob("*") if file.is_file() and file.suffix!=".zip"}
            slot=snapshot["slots"][role]
            animation=record["kind"]=="animate"
            revision=self.insert_revision(c,project,role,"animation" if animation else "role",
                         slot["animation"] if animation else slot["current"],
                         slot["current"] if animation else None,record["id"],
                         {**data,"candidate":candidate,"stale":bool(stale)},files)
            refs[role]=revision
            if not candidate:
                if animation:
                    c.execute("UPDATE roles SET animation=? WHERE project=? AND role=?",(revision,project,role))
                else:
                    c.execute("UPDATE roles SET current=?,animation=NULL WHERE project=? AND role=?",
                              (revision,project,role))
                    if role=="pointer":
                        c.execute("UPDATE projects SET thumbnail=? WHERE id=?",(files[data["artifact"]],project))
        if not candidate and refs:
            if draft:
                c.execute("DELETE FROM drafts WHERE id=?",(draft["id"],))
            self.touch(c,project)
        return {"revisions":refs,"stale":bool(stale),"candidate":candidate,"skipped_locked":snapshot["skipped"],
                "conflict":"project or draft changed after enqueue" if stale else None}

    def decoded(self,project,revision):
        with self.store.connection() as c:
            rev=self.revision(c,project,revision)
        if rev["kind"]!="animation":
            raise DomainError("invalid_animation","Revision is not an animation")
        return decode_playback(self.store.read(rev["files"][rev["data"]["artifact"]]))[2]

