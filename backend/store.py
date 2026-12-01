"""Local persistence and immutable SHA-256 filesystem objects."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sqlite3
from uuid import uuid4

from PIL import Image

class DomainError(ValueError):
    def __init__(self,code,message,details=None,retryable=False):
        self.code,self.details,self.retryable=code,details or {},retryable
        super().__init__(message)

    def to_dict(self):
        return {"code":self.code,"message":str(self),"details":self.details,"retryable":self.retryable}

def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

def uid():
    return uuid4().hex

def dump(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))

def load(value):
    return json.loads(value)

def relative(name):
    parts=name.split("/")
    if (not all(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*",p) and not p.endswith(".")
                and not re.fullmatch(r"(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?",p)
                for p in parts)):
        raise DomainError("unsafe_path","Invalid relative artifact path",{"path":name})
    return name

SCHEMA=(
"""CREATE TABLE projects(id TEXT PRIMARY KEY, name TEXT NOT NULL, state TEXT NOT NULL,
version INTEGER NOT NULL, concept TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL,
thumbnail TEXT REFERENCES blobs(hash))""",
"""CREATE TABLE blobs(hash TEXT PRIMARY KEY, bytes INTEGER NOT NULL, mime TEXT NOT NULL, info TEXT NOT NULL, created TEXT NOT NULL)""",
"""CREATE TABLE assets(id TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(id), name TEXT NOT NULL,
kind TEXT NOT NULL, hash TEXT NOT NULL REFERENCES blobs(hash), provenance TEXT NOT NULL, created TEXT NOT NULL)""",
"""CREATE TABLE jobs(id TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(id), kind TEXT NOT NULL,
state TEXT NOT NULL, input TEXT NOT NULL, stage TEXT NOT NULL, done INTEGER NOT NULL, total INTEGER NOT NULL,
cancel INTEGER NOT NULL DEFAULT 0, result TEXT, error TEXT, created TEXT NOT NULL, started TEXT, finished TEXT)""",
"""CREATE TABLE events(id INTEGER PRIMARY KEY, job TEXT NOT NULL REFERENCES jobs(id), at TEXT NOT NULL, stage TEXT NOT NULL, details TEXT NOT NULL)""",
"""CREATE TABLE revisions(id TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(id),
role TEXT NOT NULL, kind TEXT NOT NULL, parent TEXT REFERENCES revisions(id),
base TEXT REFERENCES revisions(id), job TEXT REFERENCES jobs(id), data TEXT NOT NULL, created TEXT NOT NULL)""",
"""CREATE TABLE refs(revision TEXT REFERENCES revisions(id), name TEXT NOT NULL, hash TEXT NOT NULL REFERENCES blobs(hash),
PRIMARY KEY(revision,name))""",
"""CREATE TABLE roles(project TEXT REFERENCES projects(id), role TEXT NOT NULL,
current TEXT REFERENCES revisions(id), animation TEXT REFERENCES revisions(id), locked INTEGER NOT NULL DEFAULT 0,
PRIMARY KEY(project,role))""",
"""CREATE TABLE drafts(id TEXT PRIMARY KEY, project TEXT REFERENCES projects(id), role TEXT NOT NULL,
kind TEXT NOT NULL, base TEXT REFERENCES revisions(id), version INTEGER NOT NULL, data TEXT NOT NULL, updated TEXT NOT NULL)""",
"""CREATE TABLE approvals(revision TEXT REFERENCES revisions(id), hash TEXT REFERENCES blobs(hash),
scope TEXT NOT NULL, status TEXT NOT NULL, actor TEXT NOT NULL, at TEXT NOT NULL,
PRIMARY KEY(revision,scope))""",
"""CREATE TABLE reports(id TEXT PRIMARY KEY, project TEXT REFERENCES projects(id), fingerprint TEXT NOT NULL,
data TEXT NOT NULL, created TEXT NOT NULL)""",
"""CREATE TABLE acknowledgements(report TEXT REFERENCES reports(id), issue TEXT NOT NULL,
revision TEXT REFERENCES revisions(id), hash TEXT REFERENCES blobs(hash), rule TEXT NOT NULL,
version INTEGER NOT NULL, reason TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY(report,issue))""",
"""CREATE TABLE exports(id TEXT PRIMARY KEY, project TEXT REFERENCES projects(id), snapshot TEXT NOT NULL,
hash TEXT REFERENCES blobs(hash), name TEXT NOT NULL, created TEXT NOT NULL)""",
"CREATE INDEX revisions_project_role ON revisions(project,role,kind,created)",
"CREATE INDEX jobs_state ON jobs(state,created)",
)

class Store:
    def __init__(self,root):
        self.root=Path(root).resolve()
        self.root.mkdir(parents=True,exist_ok=True)
        self.objects=self.root/"objects"
        self.objects.mkdir(exist_ok=True)
        self.db=self.root/"workspace.sqlite"
        with self.connection() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("BEGIN IMMEDIATE")
            version=conn.execute("PRAGMA user_version").fetchone()[0]
            if version==0:
                for statement in SCHEMA:
                    conn.execute(statement)
                conn.execute("PRAGMA user_version=1")
                version=1
            if version==1:
                conn.execute("CREATE TABLE job_keys(project TEXT REFERENCES projects(id), key TEXT, fingerprint TEXT NOT NULL, job TEXT NOT NULL REFERENCES jobs(id), PRIMARY KEY(project,key))")
                conn.execute("CREATE TABLE project_options(project TEXT REFERENCES projects(id), key TEXT, data TEXT NOT NULL, PRIMARY KEY(project,key))")
                conn.execute("PRAGMA user_version=2")
            elif version!=2:
                raise DomainError("unsupported_schema","Workspace database version unsupported",{"version":version})

    @contextmanager
    def connection(self,write=False):
        conn=sqlite3.connect(self.db,timeout=10)
        conn.row_factory=sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            if write:
                conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def object_path(self,digest):
        if not re.fullmatch(r"[0-9a-f]{64}",digest):
            raise DomainError("invalid_hash","Invalid blob identity")
        path=self.objects/digest[:2]/digest
        if path.resolve()!=path:
            raise DomainError("unsafe_path","Object store must not traverse links")
        return path

    def read(self,digest):
        try:
            raw=self.object_path(digest).read_bytes()
        except FileNotFoundError as error:
            raise DomainError("missing_blob","Artifact file is missing",{"hash":digest}) from error
        if sha256(raw).hexdigest()!=digest:
            raise DomainError("corrupt_blob","Artifact hash mismatch",{"hash":digest})
        return raw

    def put(self,conn,raw,mime):
        digest=sha256(raw).hexdigest()
        path=self.object_path(digest)
        if path.exists():
            self.read(digest)
        else:
            path.parent.mkdir(exist_ok=True)
            temporary=path.with_name(f".{uid()}.part")
            try:
                with temporary.open("xb") as out:
                    out.write(raw)
                    out.flush()
                    os.fsync(out.fileno())
                os.replace(temporary,path)
            finally:
                temporary.unlink(missing_ok=True)
        info={}
        if mime=="image/png":
            with Image.open(BytesIO(raw)) as image:
                info={"dimensions":image.size,"alpha":"A" in image.getbands() or "transparency" in image.info}
        conn.execute("INSERT OR IGNORE INTO blobs VALUES(?,?,?,?,?)",(digest,len(raw),mime,dump(info),now()))
        return digest

    def integrity(self):
        with self.connection() as conn:
            if conn.execute("PRAGMA foreign_key_check").fetchone():
                raise DomainError("database_integrity","Foreign key validation failed")
            digests=[row["hash"] for row in conn.execute("SELECT hash FROM blobs")]
        issues=[]
        for digest in digests:
            try:
                self.read(digest)
            except DomainError as error:
                issues.append(error.to_dict())
        return {"checked":len(digests),"issues":issues}

