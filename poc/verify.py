"""Run the POC matrix and exercise data-driven changes A–E."""
import argparse
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from shutil import copytree
import subprocess
import sys
from time import perf_counter
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from .geometry import ROLES
from .pipeline import audit, comparison, decode, read_json, write_json

SAMPLES = Path(__file__).resolve().parent / "samples"
CONCEPTS = ("crystal", "maple-leaf", "midnight-smoke")
EXTRAS = ("link","alternate","location","person")

def launch(spec, plans, out, roles=(), static=False):
    command = [sys.executable,"-B","-m","poc","generate","--spec",str(spec),"--plans",
               str(plans),"--out",str(out)]
    if roles:
        command += ["--roles",*roles]
    if static:
        command.append("--static")
    subprocess.run(command,check=True)
    slug = read_json(spec)["slug"]
    manifest = audit(out/f"{slug}-poc.zip")
    assert set(manifest["roles"]) == set(roles or ROLES)
    return out/slug,manifest["roles"]

def pixels(path):
    with Image.open(path) as image:
        return image.convert("RGBA").tobytes()

def load_images(path, entries, roles):
    images = []
    for role in roles:
        with Image.open(path/entries[role]["png"]) as asset:
            images.append(asset.convert("RGBA"))
    return images

def run(out):
    start = perf_counter()
    out.mkdir(parents=True,exist_ok=False)
    generated = {}
    animation_total = 0
    rows = []
    for name in CONCEPTS:
        path, entries = launch(SAMPLES/f"{name}.json",SAMPLES/f"{name}-plans.json",out)
        generated[name] = (path,entries)
        rows.append(load_images(path,entries,ROLES))
        animation_total += sum("ani" in entry for entry in entries.values())
        for role in ROLES:
            png = path/entries[role]["png"]
            with Image.open(png) as image:
                assert (image.mode,image.size) == ("RGBA",(48,48))
            if "ani" in entries[role]:
                entry = entries[role]
                assert pixels(png) == pixels(path/entry["preview"])
    assert animation_total == 4
    for role_index,role in enumerate(ROLES):
        masks = [row[role_index].getchannel("A").tobytes() for row in rows]
        assert len(set(masks)) == 3, role
    for zoom in (1,4):
        comparison(rows,out/f"cross-concept-{48*zoom}px.png",zoom)
    comparison(rows,out/"cross-concept-silhouette-48px.png",silhouette=True)
    fixtures = SAMPLES.parents[1]/"spikes"/"out"
    references = []
    for role, name, asset in (("pointer","crystal",fixtures/"crystal-pointer-48.png"),
                              ("pointer","maple-leaf",fixtures/"revision-2"/"maple-leaf-pointer-48.png"),
                              ("busy","midnight-smoke",fixtures/"revision-2"/"midnight-smoke-busy-48.png")):
        if asset.exists():
            with Image.open(asset) as original:
                path, entries = generated[name]
                references.append([original.convert("RGBA"), *load_images(path,entries,(role,))])
    if references:
        comparison(references,out/"spike-vs-engine-48px.png")
    chibi,chibi_entries = launch(SAMPLES/"soot-spirit.json",SAMPLES/"chibi-plans.json",out,EXTRAS)
    assert chibi_entries["link"]["source"] == "configured-generation-with-authored-raster"

    variants = out/"automation"
    inputs = variants/"inputs"
    copytree(SAMPLES/"assets", inputs/"assets")
    crystal_path, crystal = generated["crystal"]
    smoke_path, smoke = generated["midnight-smoke"]
    source_before = {file:sha256(file.read_bytes()).hexdigest() for file in
                     sorted(Path(__file__).resolve().parent.glob("*.py"))}
    def variant(label, spec, plans, roles, static=False):
        spec_file = inputs/f"{label}.json"
        plan_file = inputs/f"{label}-plans.json"
        write_json(spec_file,spec)
        write_json(plan_file,plans)
        return launch(spec_file,plan_file,variants/label,roles,static)
    base = read_json(SAMPLES/"crystal.json")
    a0,ae0 = variant("A-before",base,read_json(SAMPLES/"chibi-plans.json"),("link",),True)
    edited = deepcopy(base)
    edited["style"].update(outline=1.65,highlight=.54,motif_scale=.72)
    edited["style"]["palette"]["body"] = "#efb8f5"
    a,ae = variant("A-after",edited,read_json(SAMPLES/"chibi-plans.json"),("link",),True)
    assert pixels(a0/ae0["link"]["png"]) != pixels(a/ae["link"]["png"])
    assert pixels(a0/"link-functional-mask.png") != pixels(a/"link-functional-mask.png")
    a_size0 = Image.open(a0/ae0["link"]["png"]).getchannel("A").getbbox()
    a_size1 = Image.open(a/ae["link"]["png"]).getchannel("A").getbbox()

    bplan = read_json(SAMPLES/"chibi-plans.json")
    bplan["link"]["motif"].update(file="assets/star.png",position=[28,29],scale=1.2,rotation=31)
    b,be = variant("B",read_json(SAMPLES/"soot-spirit.json"),bplan,("link",),True)
    assert pixels(b/be["link"]["png"]) != pixels(chibi/chibi_entries["link"]["png"])
    assert pixels(b/"link-functional-mask.png") == pixels(chibi/"link-functional-mask.png")

    c,ce = variant("C",base,{"working":{"variant":"slender","anchor":[6,7],
                                          "layers":{"effect":False}}},("working",),True)
    assert ce["working"]["hotspot"] != crystal["working"]["hotspot"]
    assert pixels(c/"working-functional-mask.png") != pixels(crystal_path/"working-functional-mask.png")

    dplan = {"working":{"animation":{"preset":"orbit","speed":1.5,"phase":.25,
                                   "amplitude":2.7,"frames":10}}}
    d,de = variant("D",read_json(SAMPLES/"midnight-smoke.json"),dplan,("working",))
    frames,steps = decode((d/de["working"]["ani"]).read_bytes())
    assert len(frames) == 10 and steps == tuple((i,4) for i in range(10))
    assert pixels(d/"working-functional-mask.png") == pixels(smoke_path/"working-functional-mask.png")
    assert de["working"]["hotspot"] == smoke["working"]["hotspot"]
    assert pixels(d/de["working"]["png"]) != pixels(smoke_path/smoke["working"]["png"])

    extra = deepcopy(base)
    extra.update(slug="moonstone",name="Moonstone",material="brushed moonstone",seed=91)
    extra["style"]["palette"]["body"] = "#a4beed"
    e,ee = variant("E",extra,{"pointer":{"variant":"broad"},"text":{"variant":"slender"}},
                   ("pointer","text"),True)
    for role in ("pointer","text"):
        assert pixels(e/f"{role}-functional-mask.png") != pixels(crystal_path/f"{role}-functional-mask.png")
    assert source_before == {file:sha256(file.read_bytes()).hexdigest() for file in source_before}

    repeat, repeated = variant("repeat",base,read_json(SAMPLES/"crystal-plans.json"),("busy",))
    for key in ("png","ani","preview"):
        assert (repeat/repeated["busy"][key]).read_bytes() == (crystal_path/crystal["busy"][key]).read_bytes()

    invalid = BytesIO()
    with ZipFile(out/"crystal-poc.zip") as original, ZipFile(invalid,"w") as changed:
        for name in original.namelist():
            raw = original.read(name)
            changed.writestr(name,raw+b"x" if name == crystal["pointer"]["png"] else raw)
    invalid.seek(0)
    try:
        audit(invalid)
    except ValueError as error:
        assert "checksum mismatch" in str(error)
    else:
        raise AssertionError("tampered export passed QC")
    results = {"primary_png_count":21,"extra_png_count":4,"primary_ani_count":4,
               "elapsed_seconds":round(perf_counter()-start,2),
               "A":{"style_knobs":["palette","outline","highlight","motif_scale"],"bounds":[a_size0,a_size1]},
               "B":{"replacement":"star.png","position":[28,29],"scale":1.2,"rotation":31},
               "C":{"variant":"slender","effect":False,"hotspot":ce["working"]["hotspot"]},
               "D":{"preset":"orbit","amplitude":2.7,"phase":.25,"steps":steps},
               "E":{"concept":"moonstone","geometry_changed":["pointer","text"]},
               "reproducibility":"PNG/ANI/preview byte equality for Crystal Busy",
               "visual_review":"pending"}
    write_json(out/"verification.json",results)
    bundle = out/"phase1-poc-review.zip"
    with ZipFile(bundle,"x",ZIP_DEFLATED) as export:
        for path in sorted(out.rglob("*")):
            if path.is_file() and path != bundle:
                export.write(path,path.relative_to(out).as_posix())
    with ZipFile(bundle) as export:
        assert export.testzip() is None
    print(json.dumps(results,ensure_ascii=False))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    run(parser.parse_args().out)
