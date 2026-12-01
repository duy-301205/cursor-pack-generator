"""SQLite online backup plus hashed objects. Restore only to a new workspace."""
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import sleep
from zipfile import ZIP_DEFLATED,ZipFile

from engine.workflow import staging_directory
from .store import DomainError,Store,dump,load,relative,uid

LIMIT=256*1024*1024

class Backup:
    def backup(self,target):
        target=Path(target).resolve()
        with TemporaryDirectory(dir=self.store.root) as folder:
            snapshot=Path(folder)/"workspace.sqlite"
            with self.store.connection() as src:
                dest=sqlite3.connect(snapshot)
                try:
                    src.backup(dest)
                    digests=[row[0] for row in dest.execute("SELECT hash FROM blobs")]
                finally:
                    dest.close()
            inventory={"workspace.sqlite":snapshot.read_bytes()}
            for digest in digests:
                inventory[f"objects/{digest[:2]}/{digest}"]=self.store.read(digest)
            if sum(map(len,inventory.values()))>LIMIT:
                raise DomainError("backup_budget","Workspace exceeds configured backup budget")
            manifest={"format":"workspace-v1","sha256":{name:sha256(raw).hexdigest() for name,raw in inventory.items()}}
            temp=target.parent/f".{uid()}.part"
            try:
                with ZipFile(temp,"x",ZIP_DEFLATED) as package:
                    for name,raw in inventory.items():
                        package.writestr(name,raw)
                    package.writestr("backup-manifest.json",dump(manifest))
                verify_backup(temp)
                with temp.open("rb+") as stream:
                    os.fsync(stream.fileno())
                os.link(temp,target)
            finally:
                temp.unlink(missing_ok=True)
        return target

def verify_backup(path):
    with ZipFile(path) as package:
        entries=package.infolist()
        names=[relative(entry.filename) for entry in entries]
        if len(names)!=len({name.casefold() for name in names}) or sum(entry.file_size for entry in entries)>LIMIT:
            raise DomainError("invalid_backup","Unsafe backup membership or size")
        manifest=load(package.read("backup-manifest.json"))
        contents=manifest["sha256"]
        if (manifest["format"]!="workspace-v1" or "workspace.sqlite" not in contents
            or set(contents)|{"backup-manifest.json"}!=set(names)):
            raise DomainError("invalid_backup","Backup payload missing")
        for name,digest in contents.items():
            if name!="workspace.sqlite" and name!=f"objects/{digest[:2]}/{digest}":
                raise DomainError("invalid_backup","Unexpected backup object")
            if sha256(package.read(name)).hexdigest()!=digest:
                raise DomainError("invalid_backup","Backup checksum mismatch",{"file":name})
        return manifest

def restore(path,destination):
    destination=Path(destination).resolve()
    if destination.exists():
        raise DomainError("restore_exists","Restore requires an empty new destination")
    manifest=verify_backup(path)
    with staging_directory(destination.parent) as stage:
        with ZipFile(path) as package:
            for name,digest in manifest["sha256"].items():
                file=stage/relative(name)
                file.parent.mkdir(parents=True,exist_ok=True)
                raw=package.read(name)
                if sha256(raw).hexdigest()!=digest:
                    raise DomainError("invalid_backup","Backup changed while restoring")
                file.write_bytes(raw)
        store=Store(stage)
        if store.integrity()["issues"]:
            raise DomainError("invalid_backup","Backup missing referenced assets")
        for attempt in range(6):
            if destination.exists():
                raise DomainError("restore_exists","Restore destination already exists")
            try:
                stage.rename(destination)
                break
            except PermissionError:
                if attempt==5:
                    raise
                sleep(.05*(attempt+1))
    return destination

