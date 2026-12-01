"""Package the v1 implementation and checked frontend contract."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile

from poc.pipeline import read_json,write_json
from .backup import verify_backup
from .export import verify_zip

ROOT=Path(__file__).resolve().parents[1]

def package(out):
    e2e=read_json(out/"http-verification.json")
    assert e2e["roles"]==17 and e2e["restart_and_restore_then_edit"]
    assert read_json(out/"http-recovery.json")["export_history_unchanged"]
    assert read_json(out/"contract-verification.json")["live_openapi_match"]
    verify_zip((out/e2e["full_pack"]).read_bytes())
    verify_backup(out/"http-sample-backup.zip")
    files={*ROOT.glob("backend/*.py"),*ROOT.glob("engine/*.py"),*ROOT.glob("animation/*.py"),
           *ROOT.glob("poc/*.py"),*ROOT.glob("spikes/ani/*.py"),
           ROOT/"poc/requirements.txt",ROOT/"engine/requirements-test.txt",
           ROOT/"backend/requirements-http.txt",ROOT/"TASKS.md",ROOT/"PROGRESS.md"}
    for name in ("engine/samples","engine/schemas","animation/samples","animation/schemas","poc/samples","docs/frontend-handoff"):
        files.update(p for p in (ROOT/name).rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    bundle=out/"backend-api-source.zip"
    with ZipFile(bundle,"x",ZIP_DEFLATED) as archive:
        for path in sorted(files):
            archive.write(path,path.relative_to(ROOT).as_posix())
    with ZipFile(bundle) as archive:
        assert archive.testzip() is None
        assert all(archive.read(path.relative_to(ROOT).as_posix())==path.read_bytes() for path in files)
    artifacts=[file for file in out.iterdir() if file.is_file() and file.name!="checksums.json"]
    write_json(out/"checksums.json",{file.name:sha256(file.read_bytes()).hexdigest() for file in sorted(artifacts)})
    print(f"{len(files)} source files and {len(artifacts)} artifact checksums verified")

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--out",type=Path,required=True)
    package(cli.parse_args().out)

