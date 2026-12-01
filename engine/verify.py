"""Phase 2 acceptance harness. Requires jsonschema for schema tests."""
import argparse
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from jsonschema import Draft202012Validator
from PIL import Image
from poc.pipeline import comparison, read_json, write_json
from poc.phase11_verify import hash_files, run as replay_phase11

from .assets import vector
from .contracts import FAMILIES, ROLES, ShapeFamily, register_family
from .hotspot import map_hotspot
from .planner import RulePlanner
from .scene import Scene
from .workflow import audit, pack, rerender

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT/"engine/samples"
ORIGINAL = ROOT/"poc/phase11-final"
CONCEPTS = {"crystal":(),"maple-leaf":("busy","working"),"midnight-smoke":("working",),"arcade-signal":()}

def sha(path):
    return sha256(path.read_bytes()).hexdigest()

def expect_error(function, message):
    try:
        function()
    except (ValueError,FileExistsError) as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected failure: {message}")

def check_contracts():
    assert len(ROLES)==17 and len(set(ROLES))==17
    assert {c.axis for c in ROLES.values() if c.axis} == {"horizontal","vertical","nwse","nesw"}
    assert ROLES["location"].anchor==ROLES["person"].anchor=="tip"
    assert map_hotspot((12.5,24),1)==(13,24)
    assert map_hotspot((12.5,24),.8)==(15,24)
    expect_error(lambda:map_hotspot((-1,24),1),"outside canvas")
    expect_error(lambda:vector(b'<svg viewBox="0 0 12 12"><script/></svg>'),"unsupported SVG element")
    expect_error(lambda:vector(b'<svg viewBox="0 0 12 12"><rect x="0" y="0" width="5" height="5" fill="url(x)"/></svg>'),"solid RGB")
    for bad in (b'<svg viewBox="0 0 10 10"><image href="https://example.com/a"/></svg>',
                b'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///x">]><svg viewBox="0 0 10 10"/>'):
        expect_error(lambda:vector(bad),"unsupported SVG")

def regression(output):
    before = hash_files(ORIGINAL)
    locks = read_json(ORIGINAL/"review-manifest.json")["sha256"]
    for path,value in locks.items():
        if path.startswith("poc/phase11-final/"):
            assert sha(ROOT/path)==value,path
    checkout = output/"phase11-regression"
    replay_phase11(checkout,output/"phase1-regression")
    for name in ("revision/midnight-smoke","generalization/emerald-vine","override-test/emerald-vine"):
        baseline = read_json(ORIGINAL/name/"manifest.json")
        replay = read_json(checkout/name/"manifest.json")
        assert baseline==replay,name
    assert hash_files(ORIGINAL)==before
    old = read_json(checkout/"regression.json")
    return {"phase1_payloads":old["phase1_replay_payloads"],"phase1_locked":old["locked_phase1_files"],
            "phase11_locked":len(before),"phase11_manifests_reproduced":3,
            "A_to_E":old["automation_A_to_E"],"override_schema_verified":old["sample_override_verified"]}

def direction_checks(folder,manifest):
    for role,axis in (("resize_horizontal",(1,0)),("resize_vertical",(0,1)),
                      ("resize_diagonal_nwse",(1,1)),("resize_diagonal_nesw",(1,-1))):
        entry = manifest["roles"][role]
        with Image.open(folder/entry["mask"]) as mask:
            coords = [(i%48-24,i//48-24) for i,a in enumerate(mask.getdata()) if a>=128]
            dx,dy = axis
            on_axis = [(x*dx+y*dy) for x,y in coords]
            off_axis = [(x*dy-y*dx) for x,y in coords]
            assert max(on_axis)>0>min(on_axis)
            assert max(on_axis)-min(on_axis)>max(off_axis)-min(off_axis),role
    for role in ("precision","move"):
        with Image.open(folder/manifest["roles"][role]["mask"]) as mask:
            assert (mask.getpixel((24,24))==0)==(role=="precision")

def run(output,scratch):
    check_contracts()
    output.mkdir(parents=True,exist_ok=False)
    scratch.mkdir(parents=True,exist_ok=False)
    schema = {name:Draft202012Validator(read_json(ROOT/f"engine/schemas/{name}.json"))
              for name in ("concept","design-spec","role-plan","scene")}
    rows = []
    packs = {}
    old_smoke = ORIGINAL/"revision/midnight-smoke/midnight-smoke-working-compatible.ani"
    for slug,animations in CONCEPTS.items():
        source = SAMPLES/f"{slug}.json"
        schema["concept"].validate(read_json(source))
        folder = pack(source,output,animations=animations)
        archive = folder/f"{folder.name}.zip"
        manifest = audit(archive)
        assert tuple(manifest["roles"])==tuple(ROLES)
        schema["design-spec"].validate(read_json(folder/"design-spec.json"))
        plans = read_json(folder/"role-plans.json")
        for role in ROLES:
            scene_data=read_json(folder/f"{role}-scene.json")
            schema["scene"].validate(scene_data)
            schema["role-plan"].validate(plans[role])
            scene = Scene.from_dict(scene_data,folder/"inputs")
            assert scene.to_dict(folder/"inputs")==Scene.from_dict(scene.to_dict(folder/"inputs"),folder/"inputs").to_dict(folder/"inputs")
        direction_checks(folder,manifest)
        repeat = pack(source,scratch,animations=animations)
        assert manifest["sha256"]==audit(repeat/f"{repeat.name}.zip")["sha256"]
        images = []
        for name in manifest["roles"].values():
            with Image.open(folder/name["png"]) as image:
                images.append(image.copy())
        rows.append(images)
        packs[slug] = manifest
    assert (output/"midnight-smoke-r1/midnight-smoke-working-prototype.ani").read_bytes()==old_smoke.read_bytes()
    assert len({row[0].getchannel("A").tobytes() for row in rows})==4
    comparison(rows,output/"comparison-four-families-48.png")
    comparison(rows,output/"silhouettes-four-families-48.png",silhouette=True)

    locked_path = output/"maple-leaf-r1"
    before = hash_files(locked_path)
    variant_source = read_json(SAMPLES/"maple-leaf.json")
    variant_source["style"] = {"fill":"#ec925b","gradient":["#fdb875","#ae4d34"],
                               "shadow":.15,"outline":1.1}
    variant_source["roles"] = {"pointer":{"variant":"slender","anchor":[8,6],
                                          "style":{"outline":1.3},
                                          "layers":{"functional":{"style":{"highlight":.65}}}}}
    path = scratch/"maple-variation.json"
    write_json(path,variant_source)
    new = pack(path,output,requested=("pointer","link"),locked=("link",),revision="r2")
    manifest = audit(new/f"{new.name}.zip")
    assert manifest["skipped_locked"]==["link"] and set(manifest["roles"])=={"pointer"}
    assert packs["maple-leaf"]["roles"]["pointer"]["hotspot"]!=manifest["roles"]["pointer"]["hotspot"]
    assert hash_files(locked_path)==before
    expect_error(lambda:pack(path,output,requested=("pointer",),revision="r2"),"maple-leaf-r2")
    style = read_json(new/"role-plans.json")["pointer"]["style"]
    assert style["outline"]==1.3 and style["fill"]=="#ec925b"
    write_json(scratch/"style.json",style)
    rerender(new/"pointer-scene.json",scratch/"style.json",new/"inputs",scratch/"rerender.png")
    assert (scratch/"rerender.png").read_bytes()==(new/manifest["roles"]["pointer"]["png"]).read_bytes()

    custom = pack(SAMPLES/"custom-link.json",output,requested=("link",))
    assert audit(custom/f"{custom.name}.zip")["roles"]["link"]["strategy"]=="custom"
    arcade = read_json(SAMPLES/"arcade-signal.json")
    arcade["roles"] = {"link":{"motif":{"asset":"chip","position":[28,31],"size":8,"inlay":True},
                               "groups":{"ornament":{"offset":[1,0],"opacity":.9}},
                               "layers":{"motif":{"parent":"ornament","order":5}}}}
    spec,plans = RulePlanner().compile(arcade,SAMPLES,("link",))
    from .planner import build_scene
    scene = build_scene(spec,plans["link"],SAMPLES)
    motif = next(node for node in scene.flattened() if node.layer.id=="motif")
    assert motif.layer.offset==(1,0) and motif.layer.opacity==.9 and motif.mask=="inside:functional"
    from .render import PillowSceneRenderer
    renderer = PillowSceneRenderer()
    image,mask,_ = renderer.render(scene,plans["link"]["style"])
    hidden = replace(scene,nodes=tuple(replace(node,visible=False) if node.layer.id=="ornament" else node
                                    for node in scene.nodes))
    comparison_image,comparison_mask,_ = renderer.render(hidden,plans["link"]["style"])
    assert image.tobytes()!=comparison_image.tobytes() and mask.tobytes()==comparison_mask.tobytes()
    register_family(ShapeFamily("restricted-test","crystal",FAMILIES["crystal"].style,
                                frozenset(("pointer",)),strategies=("procedural",)))
    expect_error(lambda:RulePlanner().compile({**arcade,"family":"restricted-test"},SAMPLES,("working",)),"unsupported")
    expect_error(lambda:RulePlanner().compile({**arcade,"family":"restricted-test",
          "roles":{"pointer":{"strategy":"custom"}}},SAMPLES,("pointer",)),"unsupported")
    old = regression(scratch)
    write_json(output/"verification.json",{"full_packs":list(CONCEPTS),"primary_png":68,
               "schema_checks":4,"determinism":"all four payload maps identical across fresh runs",
               "static_geometry_and_axis_checks":True,"group_mask_and_style_checks":True,
               "locked_role_and_revision_path":True,"unsupported_family_and_asset_checks":True,
               "smoke_working_ani_matches_phase11":True,"old_phase_regression":old,
               "visual_approval":"pending"})

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--scratch",type=Path,required=True)
    args=cli.parse_args()
    run(args.out,args.scratch)

