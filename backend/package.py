"""Create source ZIP and SHA-256 delivery inventory."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile

from poc.pipeline import read_json,write_json
from .backup import verify_backup
from .export import verify_zip

ROOT=Path(__file__).resolve().parents[1]

def package(out):
    evidence=read_json(out/"verification.json")
    assert evidence["main_roles"]==17 and evidence["edit_after_restore"]
    verify_zip((out/evidence["full_export"]).read_bytes())
    verify_backup(out/"sample-workspace-backup.zip")
    paths={*ROOT.glob("backend/*.py"),*ROOT.glob("engine/*.py"),*ROOT.glob("animation/*.py"),
           *ROOT.glob("poc/*.py"),*ROOT.glob("spikes/ani/*.py"),*ROOT.glob("docs/backend/*.md"),
           ROOT/"TASKS.md",ROOT/"PROGRESS.md",ROOT/"poc/requirements.txt"}
    for folder in ("engine/samples","poc/samples","animation/samples","engine/schemas","animation/schemas"):
        paths.update(p for p in (ROOT/folder).rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    source=out/"phase4-source.zip"
    with ZipFile(source,"x",ZIP_DEFLATED) as archive:
        for path in sorted(paths):
            archive.write(path,path.relative_to(ROOT).as_posix())
    with ZipFile(source) as archive:
        assert archive.testzip() is None
        assert all(archive.read(path.relative_to(ROOT).as_posix())==path.read_bytes() for path in paths)
    files=[p for p in out.iterdir() if p.is_file() and p.name!="checksums.json"]
    write_json(out/"checksums.json",{p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(files)})
    print(f"{len(paths)} source files, {len(files)} artifact checksums")

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--out",type=Path,required=True)
    package(cli.parse_args().out)

