"""Produce the acceptance ZIP and a smaller runnable source ZIP."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile

from PIL import Image,ImageDraw
from poc.pipeline import comparison,read_json,write_json

from .codec import decode_playback

ROOT=Path(__file__).resolve().parents[1]
FAMILIES=("crystal","maple-leaf","midnight-smoke","arcade-signal")
ROLES=("busy","working","link")

def visuals(out):
    rows=[]
    for family in FAMILIES:
        images=[]
        for role in ROLES:
            with Image.open(out/f"{family}-{role}-r1"/f"{role}-preview.png") as asset:
                images.append(asset.copy())
        rows.append(images)
    comparison(rows,out/"preview-grid-48.png")
    for role in ("busy","working"):
        raw=(out/f"maple-leaf-{role}-r1"/f"maple-leaf-{role}-compatible.ani").read_bytes()
        frames,steps,_=decode_playback(raw)
        cards=[]
        rates=[]
        at=0
        for index,rate in steps:
            frame=frames[index][0]
            card=Image.new("RGB",(96,48),"#f6f4ef")
            ImageDraw.Draw(card).rectangle((48,0,95,47),fill="#221f28")
            card.paste(frame,(0,0),frame)
            card.paste(frame,(48,0),frame)
            cards.append(card.resize((384,192),Image.Resampling.NEAREST))
            rates.append((round((at+rate)*100/60)-round(at*100/60))*10)
            at+=rate
        target=out/f"maple-leaf-{role}-review.gif"
        cards[0].save(target,save_all=True,append_images=cards[1:],duration=rates,loop=0,disposal=2)
        with Image.open(target) as check:
            durations=[]
            for i in range(check.n_frames):
                check.seek(i)
                durations.append(check.info["duration"])
            assert sum(durations)==sum(rates)

def archive(target,paths,manifest=None):
    with ZipFile(target,"x",ZIP_DEFLATED) as zip:
        for path in sorted(paths):
            zip.write(path,path.relative_to(ROOT).as_posix())
    with ZipFile(target) as zip:
        assert zip.testzip() is None
        assert set(zip.namelist())=={path.relative_to(ROOT).as_posix() for path in paths}
        if manifest:
            data=json.loads(zip.read(manifest.relative_to(ROOT).as_posix()))
            for name,expected in data["sha256"].items():
                assert sha256(zip.read(name)).hexdigest()==expected,name

def package(out):
    out=out.resolve()
    if read_json(out/"verification.json")["main_ani"]!=12:
        raise ValueError("acceptance coverage incomplete")
    for file in out.rglob("manifest.json"):
        for name,expected in read_json(file)["sha256"].items():
            assert sha256((file.parent/name).read_bytes()).hexdigest()==expected
    visuals(out)
    sources={*ROOT.glob("animation/*.py"),*ROOT.glob("engine/*.py"),*ROOT.glob("poc/*.py"),
             *ROOT.glob("spikes/ani/*.py"),*ROOT.glob("animation/schemas/*.json"),
             *ROOT.glob("animation/samples/*.json"),ROOT/"poc/requirements.txt",
             ROOT/"engine/requirements-test.txt",ROOT/"docs/animation/phase3.md",
             ROOT/"docs/animation/handoff.md"}
    for slug in (*FAMILIES,"custom-link"):
        pack=ROOT/"engine/delivery"/f"{slug}-r1"
        sources.update([pack/"manifest.json",pack/"role-plans.json",*pack.glob("*-scene.json")])
        sources.update(path for path in (pack/"inputs").rglob("*") if path.is_file())
    # Working baseline for the byte-for-byte example.
    sources.add(ROOT/"engine/delivery/midnight-smoke-r1/midnight-smoke-working-prototype.ani")
    archive(out/"phase3-source.zip",sources)
    assets={p for p in out.rglob("*") if p.is_file() and p.name not in
            {"phase3-review.zip","review-manifest.json"}}
    manifest=out/"review-manifest.json"
    paths=assets|sources
    write_json(manifest,{"schema_version":1,"scope":"phase3-review","visual_approval":"pending",
               "sha256":{path.relative_to(ROOT).as_posix():sha256(path.read_bytes()).hexdigest()
                         for path in sorted(paths)}})
    archive(out/"phase3-review.zip",paths|{manifest},manifest)
    print(f"{len(paths)} files and hashes verified")

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--out",type=Path,required=True)
    package(cli.parse_args().out)

