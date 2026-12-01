"""Create a review archive with sources, test inputs, packs, and hash evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from poc.pipeline import read_json, write_json

ROOT = Path(__file__).resolve().parents[1]

def package(out):
    out = out.resolve()
    base = out.relative_to(ROOT)
    target = out/"phase2-review.zip"
    manifest = out/"review-manifest.json"
    if target.exists():
        raise FileExistsError(target)
    tests = read_json(out/"verification.json")
    if tests["primary_png"]!=68:
        raise ValueError("expected all four acceptance packs")
    roots = [out,ROOT/"engine/samples",ROOT/"engine/schemas",ROOT/"poc/samples",
             ROOT/"poc/delivery",ROOT/"poc/phase11-final"]
    inventory = {file for root in roots for file in root.rglob("*")
                 if file.is_file() and "__pycache__" not in file.parts}
    inventory |= {*ROOT.glob("engine/*.py"),*ROOT.glob("poc/*.py"),
                  *ROOT.glob("spikes/ani/*.py"),ROOT/"poc/requirements.txt",
                  ROOT/"engine/requirements-test.txt",ROOT/"docs/engine/phase2.md",
                  ROOT/"TASKS.md",ROOT/"PROGRESS.md",
                  ROOT/"spikes/out/crystal-pointer-48.png",
                  ROOT/"spikes/out/revision-2/maple-leaf-pointer-48.png",
                  ROOT/"spikes/out/revision-2/midnight-smoke-busy-48.png"}
    inventory -= {target,manifest}
    contents = {file.relative_to(ROOT).as_posix():file for file in sorted(inventory)}
    expected = {key:sha256(file.read_bytes()).hexdigest() for key,file in contents.items()}
    data = {"schema_version":2,"scope":"phase2_review","visual_approval":"pending",
            "compatibility_open":["windows_automatic_playback","windows_cursor_dpi",
                                  "cursor_studio_full_import","desktop_packaging"],
            "sha256":expected}
    write_json(manifest,data)
    manifest_name = (base/manifest.name).as_posix()
    with ZipFile(target,"x",ZIP_DEFLATED) as archive:
        for name,file in contents.items():
            archive.write(file,name)
        archive.write(manifest,manifest_name)
    with ZipFile(target) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(expected)|{manifest_name}
        assert json.loads(archive.read(manifest_name))==data
        assert all(sha256(archive.read(name)).hexdigest()==digest for name,digest in expected.items())
    print(f"{len(expected)} verified assets and files; {target}")

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--out",type=Path,required=True)
    package(cli.parse_args().out)

