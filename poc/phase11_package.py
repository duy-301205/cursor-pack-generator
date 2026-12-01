"""Package the Phase 1.1 review, source, and reproducible Phase 1 baseline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from .phase11_verify import BASE, ROOT
from .pipeline import read_json, write_json

def package(output):
    output = output.resolve()
    rel = output.relative_to(ROOT)
    report = ROOT/"docs/poc/phase11.md"
    sources = [*ROOT.glob("poc/*.py"),ROOT/"poc/requirements.txt",report,
               ROOT/"docs/poc/phase1.md", ROOT/"TASKS.md", ROOT/"PROGRESS.md",
               *(p for p in (ROOT/"poc/samples").rglob("*") if p.is_file() and "__pycache__" not in p.parts),
               *(p for p in (ROOT/"spikes/ani").glob("*.py"))]
    references = [ROOT/"spikes/out"/p for p in ("crystal-pointer-48.png",
                  "revision-2/maple-leaf-pointer-48.png","revision-2/midnight-smoke-busy-48.png")]
    baseline = [p for p in BASE.rglob("*") if p.is_file()]
    fixture_hashes = read_json(output/"phase1-locks.json")
    assert {p.relative_to(BASE).as_posix():sha256(p.read_bytes()).hexdigest() for p in baseline} == fixture_hashes
    archive_path = output/"phase11-review.zip"
    manifest_path = output/"review-manifest.json"
    if archive_path.exists():
        raise FileExistsError(archive_path)
    output_files = [p for p in output.rglob("*")
                    if p.is_file() and p not in (archive_path,manifest_path)]
    files = sorted({*sources,*references,*baseline,*output_files})
    sha = {file.relative_to(ROOT).as_posix():sha256(file.read_bytes()).hexdigest() for file in files}
    manifest_name = (rel/manifest_path.name).as_posix()
    manifest = {"schema_version":1,"scope":"phase1.1_poc_review","visual_approval":"pending",
                "compatibility_open":["windows_automatic_playback","windows_cursor_dpi",
                                      "cursor_studio_full_import","desktop_packaging"],
                "sha256":sha}
    write_json(manifest_path,manifest)
    with ZipFile(archive_path,"x",ZIP_DEFLATED) as archive:
        for file in [*files,manifest_path]:
            archive.write(file,file.relative_to(ROOT).as_posix())
    with ZipFile(archive_path) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == set(sha)|{manifest_name}
        assert json.loads(archive.read(manifest_name)) == manifest
        assert all(sha256(archive.read(name)).hexdigest()==digest for name,digest in sha.items())
    print(f"Verified {len(sha)} files in {archive_path}")

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",required=True,type=Path)
    package(cli.parse_args().out)

