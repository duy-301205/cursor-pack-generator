"""Phase 3 acceptance tests and artifact generation."""
import argparse
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from jsonschema import Draft202012Validator

from PIL import Image
from poc.pipeline import read_json,write_json
from engine.verify import run as phase2_regression

from .codec import decode_playback
from .motion import metadata
from .sample_extensions import install
from .spec import AnimationSpec
from .workflow import generate,plan,sample,scene_source

ROOT=Path(__file__).resolve().parents[1]
PACKS=ROOT/"engine/delivery"
SAMPLES=ROOT/"animation/samples"
FAMILIES=("crystal","maple-leaf","midnight-smoke","arcade-signal")
ROLES=("busy","working","link")

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def hashes(path):
    return {p.relative_to(path).as_posix():digest(p) for p in sorted(path.rglob("*")) if p.is_file()}

def rejected(action,expected):
    try:
        action()
    except ValueError as error:
        assert expected in str(error),str(error)
    else:
        raise AssertionError(f"expected: {expected}")

def animation_file(folder):
    return next(folder.glob("*.ani"))

def run(out,scratch,regression):
    if out.exists() or scratch.exists():
        raise FileExistsError("use new output and scratch directories")
    install()
    out.mkdir(parents=True)
    scratch.mkdir(parents=True)
    baseline=hashes(PACKS)
    assert all(digest(ROOT/name)==h for name,h in read_json(PACKS/"review-manifest.json")["sha256"].items()
               if name.startswith("engine/delivery/"))
    schema=Draft202012Validator(read_json(ROOT/"animation/schemas/animation-spec.json"))
    for file in SAMPLES.glob("*.json"):
        schema.validate(read_json(file))
    folders={}
    for family in FAMILIES:
        for role in ROLES:
            folder=generate(PACKS/f"{family}-r1",SAMPLES/f"{family}-{role}.json",out)
            folders[family,role]=folder
            decoded,steps,report=decode_playback(animation_file(folder).read_bytes())
            assert len(decoded)==12 and steps==tuple((i,6) for i in range(12))
            with Image.open(folder/f"{role}-preview.png") as image:
                assert image.tobytes()==decoded[steps[0][0]][0].tobytes()
            print(folder,flush=True)
    assert animation_file(folders["midnight-smoke","working"]).read_bytes()==(
        PACKS/"midnight-smoke-r1/midnight-smoke-working-prototype.ani").read_bytes()
    extension=generate(PACKS/"crystal-r1",SAMPLES/"crystal-precision-extension.json",out/"fixtures")
    assert len(decode_playback(animation_file(extension).read_bytes())[0])==7
    original=read_json(SAMPLES/"crystal-working.json")
    original["decorations"].append({"id":"other","center":[34,10],"shapes":[{"kind":"dot",
                                 "points":[[34,10]],"width":2,"color":"glint"}]})
    base=PACKS/"crystal-r1"
    original_ani=animation_file(folders["crystal","working"])
    def temporary(label,spec,source=base):
        path=scratch/f"{label}.json"
        write_json(path,spec)
        return generate(source,path,scratch/"changes",revision=label)
    def different(folder):
        assert digest(animation_file(folder))!=digest(original_ani)
    a=deepcopy(original)
    a["tracks"]={"facet":[{"preset":"pixel-hop"}]}
    different(temporary("A",a))
    b=deepcopy(original)
    b["tracks"]={"facet":[{"behavior":"orbit","parameters":{"radius_x":3,"radius_y":2,"direction":-1},
                           "phase":.25,"speed":2}]}
    different(temporary("B",b))
    c=deepcopy(b)
    c["tracks"]["other"]=c["tracks"].pop("facet")
    assert digest(animation_file(temporary("C",c)))!=digest(animation_file(scratch/"changes/crystal-working-B"))
    d=deepcopy(b)
    d["tracks"]["facet"].append({"behavior":"pulse","parameters":{"scale":.2,"fade":.25}})
    df=temporary("D",d)
    assert digest(animation_file(df))!=digest(animation_file(scratch/"changes/crystal-working-B"))
    e=deepcopy(d)
    e["duration_jiffies"]=39
    e["sampling"]={"frames":8,"sequence":[2,0,1,3,4,5,6,7,2],"rates":[3,4,5,4,5,3,4,5,6]}
    ef=temporary("E",e)
    raw=animation_file(ef).read_bytes()
    frames,steps,header=decode_playback(raw)
    assert len(frames)==8 and len(steps)==9 and steps[0]==(2,3)
    assert header["steps"][-1]["timestamp_jiffies"]==33
    with Image.open(ef/"working-preview.png") as image:
        assert image.tobytes()==frames[2][0].tobytes()!=frames[0][0].tobytes()
    retained=out/"fixtures/sequenced"
    retained.mkdir()
    for name in ("working-preview.png","playback.json","animation-spec.json"):
        (retained/name).write_bytes((ef/name).read_bytes())
    (retained/animation_file(ef).name).write_bytes(raw)
    fixture_manifest=read_json(ef/"manifest.json")
    fixture_manifest["sha256"]=hashes(retained)
    write_json(retained/"manifest.json",fixture_manifest)
    for malformed in (raw[:-1],raw[:4]+b"\0\0\0\0"+raw[8:]):
        rejected(lambda:decode_playback(malformed),"RIFF")
    f=read_json(SAMPLES/"crystal-link.json")
    ff=temporary("F",f,PACKS/"custom-link-r1")
    assert read_json(ff/"manifest.json")["roles"]["link"]["hotspot"]==read_json(PACKS/"custom-link-r1/manifest.json")["roles"]["link"]["hotspot"]
    g=read_json(SAMPLES/"maple-leaf-link.json")
    g["attachments"]["spark"]["point"]=[41,11]
    g["tracks"]["leaf0"][0]["overrides"]["path-follow"]["points"]=[[0,0],[-1,-2],[1,0]]
    gf=temporary("G",g,PACKS/"maple-leaf-r1")
    assert digest(animation_file(gf))!=digest(animation_file(folders["maple-leaf","link"]))
    target=folders["crystal","working"]
    before=hashes(out)
    bad=scratch/"candidate.json"
    write_json(bad,b)
    rejected(lambda:generate(base,bad,out,revision="candidate",locked=True),"locked animation")
    candidate=generate(base,bad,out/"fixtures",revision="candidate",locked=True,candidate=True)
    assert read_json(candidate/"manifest.json")["candidate"]
    assert all(digest(out/name)==h for name,h in before.items())
    j=AnimationSpec.from_dict(e).to_dict()
    assert digest(animation_file(temporary("J",j)))==digest(animation_file(ef))
    blocked=deepcopy(b)
    blocked["tracks"]["functional"]=[{"behavior":"bounce"}]
    rejected(lambda:temporary("locked-functional",blocked),"transform_lock")
    blocked=deepcopy(b)
    blocked["tracks"]["facet"]=[{"behavior":"orbit","parameters":{"radius_x":16}}]
    rejected(lambda:temporary("clipping",blocked),"frame_bounds_or_geometry")
    scene=scene_source(base,"working",[])
    role=read_json(base/"role-plans.json")["working"]
    proposal=plan(scene,role,"r1",{})
    assert proposal["planner"]["selected_layer"]=="motion"
    rejected(lambda:plan(scene_source(base,"link",[]),
                         read_json(base/"role-plans.json")["link"],"r1",{}),"independently animateable")
    write_json(out/"planner-example.json",proposal)
    write_json(out/"motion-metadata.json",metadata())
    assert hashes(PACKS)==baseline
    record={"main_ani":12,"main_decoded_previews":12,"phase2_locked_files":len(baseline),
            "A":"preset substitution","B":"amplitude/phase/speed/direction","C":"different target layer",
            "D":"two composed behaviors","E":"8 physical frames / 9 steps / 39 jiffies / first physical 2",
            "F":"Phase 2 custom raster functional Link","G":"relative attachment + path override",
            "H":"unrelated file hashes unchanged","I":"locked rejected, separate candidate accepted",
            "J":"serialized spec produced identical ANI","smoke_ani_byte_identical":True,
            "negative_tests":["functional lock","out of bounds","malformed RIFF","planner missing layer"],
            "visual_approval":"pending"}
    if regression:
        phase2_regression(scratch/"phase2-replay",scratch/"older")
        record["phase2_and_earlier"]=read_json(scratch/"phase2-replay/verification.json")
    assert hashes(PACKS)==baseline
    write_json(out/"verification.json",record)

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--scratch",type=Path,required=True)
    cli.add_argument("--regression",action="store_true")
    args=cli.parse_args()
    run(args.out,args.scratch,args.regression)

