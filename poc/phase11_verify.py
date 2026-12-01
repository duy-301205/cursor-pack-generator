"""Audit Phase 1 compatibility and package Phase 1.1 visual evidence."""
from hashlib import sha256
from pathlib import Path
from random import Random
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageChops, ImageDraw

from .geometry import ROLES
from .pipeline import audit, comparison, read_json, write_json
from .verify import launch
from .verify import run as run_phase1
from .concept import generate_concept, propose
from .pipeline import decode

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/"poc/delivery"
SAMPLES = ROOT/"poc/samples"
CONCEPTS = ("crystal","maple-leaf","midnight-smoke","soot-spirit")

def hash_files(path):
    return {p.relative_to(path).as_posix():sha256(p.read_bytes()).hexdigest()
            for p in sorted(path.rglob("*")) if p.is_file()}

def load_image(path):
    with Image.open(path) as original:
        return original.convert("RGBA")

def playback(path):
    physical,steps = decode(path.read_bytes())
    return [physical[index][0] for index,_ in steps],[delay for _,delay in steps], {
        hotspot for _,hotspot in physical
    }

def animation_review(before,after,folder):
    role = "working"
    prefix = "midnight-smoke-working"
    original,old_timing,old_xy = playback(before/f"{prefix}-compatible.ani")
    revised,timing,xy = playback(after/f"{prefix}-compatible.ani")
    assert old_timing == timing == [6]*12 and old_xy == xy == {(5,6)}
    assert load_image(after/"working-preview.png").tobytes() == revised[0].tobytes()
    before_mask = before/"working-functional-mask.png"
    after_mask = after/"working-functional-mask.png"
    assert before_mask.read_bytes() == after_mask.read_bytes()
    mask = load_image(after_mask).getchannel("R")
    solid = mask.point(lambda a: 255 if a==255 else 0)
    assert all(Image.composite(image,original[0],solid).tobytes()==original[0].tobytes()
               for image in [*original,*revised])
    tip = (2,3,12,12)
    assert all(image.crop(tip).tobytes()==original[0].crop(tip).tobytes()
               for image in [*original,*revised])
    for zoom in (1,4):
        comparison([[original[0],revised[0]]],folder/f"before-after-{zoom}x.png",zoom)
        comparison([original,revised],folder/f"working-frames-before-after-{zoom}x.png",zoom)
    diff = ImageChops.difference(mask,load_image(before_mask).getchannel("R"))
    masks = Image.new("L",(144,48))
    for i, image in enumerate((mask,load_image(before_mask).getchannel("R"),diff)):
        masks.paste(image,(i*48,0))
    masks.resize((576,192),Image.Resampling.NEAREST).save(folder/"functional-masks-before-after-diff.png")
    frames = []
    for first,second in zip(original,revised,strict=True):
        card = Image.new("RGB",(96,96))
        for r,bg in enumerate(("#f6f4ef","#221f28")):
            for j,asset in enumerate((first,second)):
                box = (j*48,r*48)
                ImageDraw.Draw(card).rectangle((*box,box[0]+47,box[1]+47),fill=bg)
                card.paste(asset,box,asset)
        frames.append(card.resize((384,384),Image.Resampling.NEAREST))
    frames[0].save(folder/"working-before-after.gif",save_all=True,append_images=frames[1:],
                   duration=[round(1000*x/60) for x in timing],loop=0,disposal=2)
    with Image.open(folder/"working-before-after.gif") as gif:
        assert gif.n_frames == len(frames) and gif.info["duration"] == 100 and gif.info["loop"] == 0
    def effect_mass(images):
        coverage = [sum(max(0,a-b) for a,b in zip(x.getchannel("A").getdata(),mask.getdata()))/255
                    for x in images]
        return round(sum(coverage)/len(coverage),2)
    old_mass,new_mass = effect_mass(original),effect_mass(revised)
    assert new_mass > old_mass*1.4
    return {"hotspot":[5,6],"functional_mask_sha256":sha256(after_mask.read_bytes()).hexdigest(),
            "opaque_functional_pixels_equal":True,"tip_region_pixel_equal":True,
            "mean_effect_alpha_area":{"before":old_mass,"after":new_mass},
            "timing_jiffies":timing,"gif_frames":len(frames)}

def visual_samples(revised,folder):
    items = []
    for concept in CONCEPTS:
        data = read_json(BASE/concept/"manifest.json")["roles"]
        for role,entry in data.items():
            path = revised/entry["png"] if (concept,role)==("midnight-smoke","working") else BASE/concept/entry["png"]
            image = load_image(path)
            bounds = image.getchannel("A").getbbox()
            assert image.size==(48,48) and bounds and min(bounds[0],bounds[1],48-bounds[2],48-bounds[3])>0
            assert all(a or (r,g,b)==(0,0,0) for r,g,b,a in image.getdata())
            items.append((concept,role,image))
    assert len(items)==25
    ordered = list(items)
    Random(11).shuffle(items)
    for label, data in (("blind",items),("by-concept",ordered)):
        # Five cards per row, one light/dark/checkerboard row group per set.
        rows = [[entry[2] for entry in data[start:start+5]] for start in range(0,25,5)]
        if label == "by-concept":
            rows = [[entry[2] for entry in data[start:end]]
                    for start,end in ((0,7),(7,14),(14,21),(21,25))]
        for zoom in (1,4):
            comparison(rows,folder/f"{label}-{zoom}x.png",zoom)
        if label == "blind":
            comparison(rows,folder/"blind-silhouette-1x.png",silhouette=True)
    key = [{"card":i,"concept":concept,"role":role} for i,(concept,role,_) in enumerate(items,1)]
    write_json(folder/"blind-key.json",key)

def run(output,replay):
    locked = hash_files(BASE)
    if not replay.exists():
        run_phase1(replay)
    tests = read_json(replay/"verification.json")
    assert tests["primary_png_count"] == 21 and tests["primary_ani_count"] == 4
    baseline_files = 0
    for slug in CONCEPTS:
        original = audit(BASE/f"{slug}-poc.zip")
        regenerated = audit(replay/f"{slug}-poc.zip")
        assert original == regenerated, slug
        for filename,expected in original["sha256"].items():
            assert sha256((replay/slug/filename).read_bytes()).hexdigest()==expected, (slug,filename)
            baseline_files += 1
    revised = output/"revision"/"midnight-smoke"
    if not revised.exists():
        launch(SAMPLES/"midnight-smoke.json",SAMPLES/"midnight-smoke-working-r2.json",
               output/"revision",("working",))
    audit(output/"revision/midnight-smoke-poc.zip")
    animation = animation_review(BASE/"midnight-smoke",revised,output/"revision")
    visuals = output/"visual-audit"
    visuals.mkdir(exist_ok=True)
    visual_samples(revised,visuals)
    if not (output/"generalization").exists():
        generate_concept(SAMPLES/"emerald-vine.concept.json",output/"generalization",
                         ("pointer","precision","link","working"))
    alternate = output/"override-test"
    if not alternate.exists():
        generate_concept(SAMPLES/"emerald-vine.concept.json",alternate,
                         ("pointer","precision","link","working"),SAMPLES/"emerald-vine.override.json")
    primary = audit(output/"generalization/emerald-vine-poc.zip")
    variant = audit(alternate/"emerald-vine-poc.zip")
    assert set(primary["roles"]) == {"pointer","precision","link","working"}
    assert read_json(alternate/"inputs/resolved-role-overrides.json")["pointer"]["variant"]=="slender"
    assert primary["sha256"][primary["roles"]["pointer"]["png"]] != variant["sha256"][variant["roles"]["pointer"]["png"]]
    assert not read_json(output/"generalization/inputs/applied-overrides.json")
    brief = read_json(SAMPLES/"emerald-vine.concept.json")
    no_optional = {k:v for k,v in brief.items() if k != "motifs"}
    spec, proposals, analysis = propose(no_optional,SAMPLES,("link","working"))
    assert analysis["image_attributes"] == []
    assert "motif" not in proposals["link"] and spec["style"]["palette"]["body"] == "#73bf91"
    supplied = {**no_optional, "palette":{"body":"#88ccaa"}}
    assert propose(supplied,SAMPLES,("link",))[0]["style"]["palette"]["body"] == "#88ccaa"
    for invalid in ({**brief,"shape_family":"unknown"}, {**brief,"motifs":["../escape.png"]}):
        try:
            propose(invalid,SAMPLES,("link",))
        except ValueError:
            continue
        raise AssertionError("unsupported ConceptInput accepted")
    assert locked == hash_files(BASE)
    write_json(output/"phase1-locks.json",locked)
    write_json(output/"regression.json",{"locked_phase1_files":len(locked),
               "phase1_replay_payloads":baseline_files,"automation_A_to_E":tests,
               "old_configs_compatible":True,"sample_override_verified":True,
               "optional_palette_and_motifs_verified":True,"invalid_family_and_motif_path_rejected":True,"working_revision":animation,
               "visual_approval":"pending"})

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--replay",required=True,type=Path)
    args = parser.parse_args()
    run(args.out,args.replay)

