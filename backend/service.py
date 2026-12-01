"""Application facade shared by the CLI and future HTTP adapters."""
from pathlib import Path
import sqlite3

from engine.contracts import ROLES
from .assets import inspect_input
from .store import DomainError, Store, dump, load, now, relative, uid

class Projects:
    def __init__(self,root):
        self.store=Store(root)

    def create(self,name,concept):
        project=uid()
        if not name.strip() or concept.get("schema_version")!=2:
            raise DomainError("invalid_project","Name and v2 concept are required")
        concept={**concept,"assets":{}}
        with self.store.connection(write=True) as c:
            c.execute("INSERT INTO projects VALUES(?,?,?,?,?,?,?,NULL)",
                      (project,name,"active",1,dump(concept),now(),now()))
            c.executemany("INSERT INTO roles(project,role) VALUES(?,?)",((project,role) for role in ROLES))
        return self.open(project)

    def project(self,c,project,active=False):
        row=c.execute("SELECT * FROM projects WHERE id=?",(project,)).fetchone()
        if not row or row["state"]=="deleted" or (active and row["state"]!="active"):
            raise DomainError("project_unavailable","Project not found or inactive")
        return row

    def role(self,c,project,role):
        row=c.execute("SELECT * FROM roles WHERE project=? AND role=?",(project,role)).fetchone()
        if not row:
            raise DomainError("unknown_role","Unknown role")
        return row

    def revision(self,c,project,revision):
        row=c.execute("SELECT * FROM revisions WHERE project=? AND id=?",(project,revision)).fetchone()
        if not row:
            raise DomainError("unknown_revision","Revision not found")
        return {**dict(row),"data":load(row["data"]),"files":{r["name"]:r["hash"] for r in
                c.execute("SELECT name,hash FROM refs WHERE revision=?",(revision,))}}

    def open(self,project):
        with self.store.connection() as c:
            c.execute("BEGIN")
            row=dict(self.project(c,project))
            row["concept"]=load(row["concept"])
            row["roles"]={r["role"]:dict(r) for r in c.execute("SELECT * FROM roles WHERE project=?",(project,))}
            row["schema_version"]=1
            return row

    def list(self):
        with self.store.connection() as c:
            return [dict(row) for row in c.execute(
                "SELECT id,name,state,version,created,updated,thumbnail FROM projects WHERE state!='deleted' ORDER BY updated DESC")]

    def touch(self,c,project):
        c.execute("UPDATE projects SET version=version+1,updated=? WHERE id=?",(now(),project))

    def update(self,project,version,*,name=None,concept=None,state=None,confirm=False):
        with self.store.connection(write=True) as c:
            row=self.project(c,project)
            if row["version"]!=version:
                raise DomainError("revision_conflict","Project version changed",retryable=True)
            if name is not None and not name.strip():
                raise DomainError("invalid_project","Project name cannot be empty")
            if concept is not None and concept.get("schema_version")!=2:
                raise DomainError("invalid_project","Expected v2 concept")
            if state not in (None,"active","archived","deleted") or state=="deleted" and not confirm:
                raise DomainError("delete_confirmation","Explicit confirmation is required for deletion")
            c.execute("UPDATE projects SET name=?,concept=?,state=? WHERE id=?",
                      (name if name is not None else row["name"],dump(concept) if concept is not None else row["concept"],
                       state or row["state"],project))
            self.touch(c,project)
        return {"id":project,"state":"deleted"} if state=="deleted" else self.open(project)

    def duplicate(self,project,name):
        # Duplicate input and current content as independent revisions; approval/locks are not copied.
        if not name.strip():
            raise DomainError("invalid_project","Project name cannot be empty")
        new=uid()
        with self.store.connection(write=True) as c:
            row=self.project(c,project)
            concept=load(row["concept"])
            c.execute("INSERT INTO projects VALUES(?,?,?,?,?,?,?,?)",
                      (new,name,"active",1,row["concept"],now(),now(),row["thumbnail"]))
            for old in c.execute("SELECT * FROM assets WHERE project=?",(project,)).fetchall():
                asset=uid()
                c.execute("INSERT INTO assets VALUES(?,?,?,?,?,?,?)",(asset,new,old["name"],old["kind"],
                          old["hash"],old["provenance"],now()))
                for declaration in concept.get("assets",{}).values():
                    if declaration["asset_id"]==old["id"]:
                        declaration["asset_id"]=asset
            c.execute("UPDATE projects SET concept=? WHERE id=?",(dump(concept),new))
            for slot in c.execute("SELECT * FROM roles WHERE project=?",(project,)).fetchall():
                ids=[]
                for kind,column in (("role","current"),("animation","animation")):
                    old=slot[column]
                    if old:
                        rev=self.revision(c,project,old)
                        ids.append(self.insert_revision(c,new,slot["role"],kind,None,ids[0] if kind=="animation" else None,
                                                       None,rev["data"],rev["files"]))
                    else:
                        ids.append(None)
                c.execute("INSERT INTO roles VALUES(?,?,?,?,0)",(new,slot["role"],*ids))
        return self.open(new)

    def import_asset(self,project,path,kind,key=None,provenance="local-user"):
        raw,mime,ext=inspect_input(Path(path),kind)
        asset=uid()
        name=f"assets/{asset}{ext}"
        with self.store.connection(write=True) as c:
            row=self.project(c,project,True)
            digest=self.store.put(c,raw,mime)
            c.execute("INSERT INTO assets VALUES(?,?,?,?,?,?,?)",
                      (asset,project,name,kind,digest,provenance,now()))
            if key:
                relative(key)
                concept=load(row["concept"])
                concept.setdefault("assets",{})[key]={"asset_id":asset,"file":name,"kind":kind,"source":provenance}
                c.execute("UPDATE projects SET concept=? WHERE id=?",(dump(concept),project))
            self.touch(c,project)
        return {"id":asset,"hash":digest,"name":name,"kind":kind}

    def assets(self,project):
        with self.store.connection() as c:
            self.project(c,project)
            return [dict(r) for r in c.execute(
                "SELECT a.*,b.mime,b.bytes,b.info FROM assets a JOIN blobs b ON b.hash=a.hash WHERE a.project=?",
                (project,))]

    def delete_asset(self,project,asset):
        with self.store.connection(write=True) as c:
            concept=load(self.project(c,project,True)["concept"])
            if any(item["asset_id"]==asset for item in concept.get("assets",{}).values()):
                raise DomainError("asset_in_use","Detach the current asset declaration first")
            active=c.execute("SELECT 1 FROM jobs WHERE project=? AND state IN ('queued','running')",(project,)).fetchone()
            if active:
                raise DomainError("asset_in_use","Project has active jobs")
            c.execute("DELETE FROM assets WHERE project=? AND id=?",(project,asset))
            self.touch(c,project)

    def orphan_blobs(self):
        with self.store.connection() as c:
            return [row[0] for row in c.execute("""SELECT hash FROM blobs
                WHERE hash NOT IN (SELECT hash FROM assets UNION SELECT hash FROM refs
                UNION SELECT hash FROM approvals UNION SELECT hash FROM exports WHERE hash IS NOT NULL
                UNION SELECT thumbnail FROM projects WHERE thumbnail IS NOT NULL)""")]

    def cleanup_orphans(self,digests,confirm=False):
        if not confirm:
            raise DomainError("cleanup_confirmation","Confirm explicit orphan hash cleanup")
        digests=tuple(digests)
        for digest in digests:
            self.store.object_path(digest)
        with self.store.connection(write=True) as c:
            if c.execute("SELECT 1 FROM jobs WHERE state IN ('queued','running')").fetchone():
                raise DomainError("cleanup_busy","Finish active jobs before cleanup")
            for digest in digests:
                try:
                    c.execute("DELETE FROM blobs WHERE hash=?",(digest,))
                except sqlite3.IntegrityError as error:
                    raise DomainError("asset_in_use","Hash still referenced",{"hash":digest}) from error
        removed=[]
        with self.store.connection(write=True) as c:
            for digest in digests:
                if c.execute("SELECT 1 FROM blobs WHERE hash=?",(digest,)).fetchone():
                    continue
                self.store.object_path(digest).unlink(missing_ok=True)
                removed.append(digest)
        return removed

    def insert_revision(self,c,project,role,kind,parent,base,job,data,files):
        revision=uid()
        c.execute("INSERT INTO revisions VALUES(?,?,?,?,?,?,?,?,?)",
                  (revision,project,role,kind,parent,base,job,dump(data),now()))
        c.executemany("INSERT INTO refs VALUES(?,?,?)",
                      ((revision,relative(name),digest) for name,digest in files.items()))
        return revision

    def revisions(self,project,role):
        with self.store.connection() as c:
            self.project(c,project)
            return [self.revision(c,project,r[0]) for r in c.execute(
                "SELECT id FROM revisions WHERE project=? AND role=? ORDER BY rowid DESC",(project,role))]

    def compare(self,project,first,second):
        with self.store.connection() as c:
            a=self.revision(c,project,first)
            b=self.revision(c,project,second)
        return {"first":a,"second":b,"changed_files":sorted(name for name in a["files"].keys()|b["files"].keys()
                                                           if a["files"].get(name)!=b["files"].get(name))}

    def select(self,project,revision,version):
        with self.store.connection(write=True) as c:
            if self.project(c,project,True)["version"]!=version:
                raise DomainError("revision_conflict","Project version changed",retryable=True)
            rev=self.revision(c,project,revision)
            slot=self.role(c,project,rev["role"])
            if slot["locked"]:
                raise DomainError("role_locked","Unlock before selecting another revision")
            if rev["kind"]=="animation":
                if slot["current"]!=rev["base"]:
                    raise DomainError("revision_conflict","Animation uses a different role revision")
                c.execute("UPDATE roles SET animation=? WHERE project=? AND role=?",(revision,project,rev["role"]))
            else:
                c.execute("UPDATE roles SET current=?,animation=NULL WHERE project=? AND role=?",
                          (revision,project,rev["role"]))
            self.touch(c,project)

    def lock(self,project,role,locked,version):
        with self.store.connection(write=True) as c:
            if self.project(c,project,True)["version"]!=version:
                raise DomainError("revision_conflict","Project version changed",retryable=True)
            self.role(c,project,role)
            c.execute("UPDATE roles SET locked=? WHERE project=? AND role=?",(bool(locked),project,role))
            self.touch(c,project)

    def approve(self,project,revision,actor,approved=True):
        if not actor.strip():
            raise DomainError("missing_actor","Approval requires an identified reviewer")
        with self.store.connection(write=True) as c:
            self.project(c,project,True)
            rev=self.revision(c,project,revision)
            artifact=rev["data"]["artifact"]
            self.store.read(rev["files"][artifact])
            c.execute("INSERT OR REPLACE INTO approvals VALUES(?,?,?,?,?,?)",
                      (revision,rev["files"][artifact],"visual","approved" if approved else "rejected",actor,now()))
            self.touch(c,project)

    def drafts(self,project):
        with self.store.connection() as c:
            self.project(c,project)
            return [{**dict(r),"data":load(r["data"])} for r in c.execute("SELECT * FROM drafts WHERE project=?",(project,))]

    def create_draft(self,project,role,kind,data):
        if kind not in ("role","animation"):
            raise DomainError("invalid_draft","Unknown draft kind")
        draft=uid()
        with self.store.connection(write=True) as c:
            self.project(c,project,True)
            slot=self.role(c,project,role)
            c.execute("INSERT INTO drafts VALUES(?,?,?,?,?,?,?,?)",(draft,project,role,kind,
                      slot["current"],1,dump(data),now()))
        return draft

    def save_draft(self,project,draft,version,data=None,discard=False):
        with self.store.connection(write=True) as c:
            self.project(c,project,True)
            row=c.execute("SELECT * FROM drafts WHERE project=? AND id=?",(project,draft)).fetchone()
            if not row or row["version"]!=version:
                raise DomainError("revision_conflict","Draft was changed or removed",retryable=True)
            if discard:
                c.execute("DELETE FROM drafts WHERE id=?",(draft,))
            else:
                c.execute("UPDATE drafts SET data=?,version=version+1,updated=? WHERE id=?",(dump(data),now(),draft))
        return version+1

