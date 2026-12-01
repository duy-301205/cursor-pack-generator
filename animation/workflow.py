"""Scene sampling, functional QC, review export, and decoded playback."""
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path

from PIL import Image
from engine.render import PillowSceneRenderer
from engine.scene import Scene
from engine.workflow import qc, staging_directory
from poc.model import Shape
from poc.pipeline import comparison, read_json, write_json

from .codec import decode_playback, encode_frames
from .evaluate import ConstraintError,pose,states_for
from .motion import PRESETS
from .spec import AnimationSpec

@dataclass(frozen=True)
class FrameSet:
    images: tuple
    masks: tuple
    hotspot: tuple[int,int]
    steps: tuple
    phases: tuple
    revision: str
    profile: str = "dword48"

def scene_source(folder,role,decorations,hidden=()):
    root=folder/"inputs"
    source=read_json(folder/f"{role}-scene.json")
    for node in source["nodes"]:
        if node["layer"]["id"] in hidden:
            if node["layer"]["functional"]:
                raise ValueError("cannot hide functional geometry")
            node["visible"]=False
    for record in decorations:
        layer={"id":record["id"],"functional":False,"shapes":record.get("shapes",[]),
               "raster":record.get("raster"),"center":record.get("center",[24,24]),
               "scale":record.get("scale",1),"rotation":0,"offset":[0,0],"opacity":1,
               "protect_functional":record.get("protect_functional",True)}
        source["nodes"].append({"layer":layer,"parent":None,"visible":record.get("visible",True),
                                "style":{},"attachments":record.get("anchors",{}),"mask":record.get("mask")})
    return Scene.from_dict(source,root)

def plan(scene,role_plan,base_revision,preferences):
    profile=role_plan["family"]
    preset=preferences.get("preset",{"crystal":"faceted-swing","leaf":"leaf-drift",
                      "flowing":"ribbon-breathe","pixel":"pixel-hop"}.get(profile))
    available=[n.layer.id for n in scene.nodes if n.visible and not n.layer.functional and
               (n.layer.shapes or n.layer.raster) and n.layer.id!="semantic-badge"]
    if not available or preset not in PRESETS:
        raise ValueError("add an independently animateable decorative layer or choose a supported preset")
    if "layer" in preferences and preferences["layer"] not in available:
        raise ValueError("chosen layer is not an eligible decorative layer")
    layer=preferences.get("layer",available[0])
    return {"schema_version":1,"id":scene.role,"role":scene.role,
            "base_revision":base_revision,"duration_jiffies":72,"loop":"repeat",
            "profile":"dword48","sampling":{"frames":12},"tracks":{layer:[{"preset":preset}]},
            "functional_layers":[n.layer.id for n in scene.nodes if n.layer.functional],
            "constraints":{"protected_radius":2,"allow_hold":True},
            "planner":{"source":"family-preset-and-layer-tags","free_text":"metadata-only",
                       "selected_layer":layer,"preset":preset}}

def sample(spec,scene,style,renderer=None):
    if scene.role!=spec.data["role"]:
        raise ValueError("animation and scene role mismatch")
    renderer=renderer or PillowSceneRenderer()
    tracks=states_for(spec,scene)
    phases,steps=spec.schedule()
    base=pose(spec,scene,0,{})
    base_image,base_mask,hotspot=renderer.render(base,style)
    if "hotspot" in spec.data and tuple(spec.data["hotspot"])!=hotspot:
        raise ConstraintError("fixed_hotspot","functional","declared hotspot differs from scene")
    opaque=base_mask.point(lambda val:255 if val==255 else 0)
    radius=spec.data.get("constraints",{}).get("protected_radius",2)
    if type(radius) is not int or not 0<=radius<=8:
        raise ValueError("protected radius outside [0, 8]")
    x,y=hotspot
    protected=(max(0,x-radius),max(0,y-radius),min(48,x+radius+1),min(48,y+radius+1))
    pictures=[]
    masks=[]
    measured=[]
    for i,phase in enumerate(phases):
        try:
            frame,mask,xy=renderer.render(pose(spec,scene,phase,tracks),style)
            metrics=qc(frame,mask,xy,scene.role)
            if xy!=hotspot or mask.tobytes()!=base_mask.tobytes():
                raise ConstraintError("functional_mask_or_hotspot","functional","frame drift")
            if (Image.composite(frame,base_image,opaque).tobytes()!=base_image.tobytes()
                or frame.crop(protected).tobytes()!=base_image.crop(protected).tobytes()):
                raise ConstraintError("protected_overlap","functional","functional pixels or selection region changed")
        except ValueError as error:
            if isinstance(error,ConstraintError):
                raise ConstraintError(error.rule,error.layer,f"frame {i}: {error.detail}") from error
            raise ConstraintError("frame_bounds_or_geometry","scene",f"frame {i}: {error}") from error
        pictures.append(frame)
        masks.append(mask)
        measured.append(metrics)
    unique=len({image.tobytes() for image in pictures})
    if (len(pictures)>1 and unique==1) or (not spec.data.get("constraints",{}).get("allow_hold",True) and unique!=len(pictures)):
        raise ConstraintError("frame_uniqueness","scene",f"{unique} distinct frames")
    frame_set=FrameSet(tuple(pictures),tuple(masks),hotspot,steps,tuple(phases),spec.data["base_revision"])
    order=[pictures[i] for i,_ in steps]
    delta=[sum(abs(x-y) for x,y in zip(a.tobytes(),b.tobytes()))
           for a,b in zip(order,order[1:]+order[:1])]
    event=[]
    if len(delta)>1 and delta[-1]>max(delta[:-1])*1.15:
        event.append({"rule_id":"loop_seam_delta","severity":"warning","role":scene.role,
                      "layer":"composite","frame":steps[-1][0],"revision":frame_set.revision,
                      "values":{"seam":delta[-1],"max_internal":max(delta[:-1])}})
    masses=[item["visual_mass"] for item in measured]
    return frame_set,{"visual_mass_range":[min(masses),max(masses)],"technical":"passed","approval":"pending","role":scene.role,
            "revision":frame_set.revision,"events":event,"frames":measured,"unique_frames":unique,
            "loop_pixel_deltas":delta,"protected_area":protected,"visual_review":"pending"}

def generate(folder,spec_path,out,revision="r1",candidate=False,locked=False):
    import re
    raw=read_json(spec_path)
    spec=AnimationSpec.from_dict(raw)
    role=spec.data["role"]
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,31}",revision):
        raise ValueError("invalid revision name")
    if locked and not candidate:
        raise ValueError("locked animation requires a candidate revision")
    manifest=read_json(folder/"manifest.json")
    node_path=folder/f"{role}-scene.json"
    scene_sha=sha256(node_path.read_bytes()).hexdigest()
    if raw["base_revision"]!=manifest["revision"] or scene_sha!=manifest["sha256"][node_path.name]:
        raise ValueError("wrong or changed base scene revision")
    base_plan=folder/"role-plans.json"
    for key,value in manifest["sha256"].items():
        if key=="role-plans.json" or key.startswith("inputs/"):
            if sha256((folder/key).read_bytes()).hexdigest()!=value:
                raise ValueError(f"changed base input: {key}")
    role_plan=read_json(base_plan)[role]
    scene=scene_source(folder,role,raw.get("decorations",[]),raw.get("hidden_layers",[]))
    frames,qc_report=sample(spec,scene,role_plan["style"])
    encoded=encode_frames(frames.images,frames.hotspot,frames.steps)
    decoded,steps,playback=decode_playback(encoded)
    if steps!=frames.steps or any(xy!=frames.hotspot or image.tobytes()!=original.tobytes()
                                for (image,xy),original in zip(decoded,frames.images,strict=True)):
        raise ValueError("ANI round trip mismatch")
    out.mkdir(parents=True,exist_ok=True)
    final=out/f"{manifest['slug']}-{role}-{revision}"
    if final.exists():
        raise FileExistsError(final)
    with staging_directory(out) as stage:
        name=f"{manifest['slug']}-{role}-compatible.ani"
        (stage/name).write_bytes(encoded)
        preview=f"{role}-preview.png"
        decoded[steps[0][0]][0].save(stage/preview)
        comparison([[decoded[i][0] for i,_ in steps]],stage/"frame-sheet.png")
        frames.masks[0].save(stage/"functional-mask.png")
        write_json(stage/"animation-spec.json",spec.to_dict())
        write_json(stage/"playback.json",playback)
        write_json(stage/"frame-set.json",{"profile":frames.profile,"hotspot":frames.hotspot,
                   "base_revision":frames.revision,"preview_kind":"rendered_frame_set",
                   "physical_frames":[{"id":i,"phase":phase,"mask":"functional-mask.png"}
                                     for i,phase in enumerate(frames.phases)],"steps":frames.steps})
        write_json(stage/"qc.json",{**qc_report,"animation_revision":revision})
        hashes={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(stage.iterdir())}
        write_json(stage/"manifest.json",{"role":role,"revision":revision,"candidate":candidate,
                   "base_scene_sha256":scene_sha,"roles":{role:{"hotspot":frames.hotspot,
                   "ani":name,"preview":preview}},"sha256":hashes})
        stage.rename(final)
    return final

def extract(path,out):
    frames,_,report=decode_playback(path.read_bytes())
    out.mkdir(parents=True,exist_ok=False)
    for record,(image,_) in zip(report["physical_frames"],frames,strict=True):
        filename=f"frame-{record['index']:02}.png"
        image.save(out/filename)
        record["png"]=filename
    write_json(out/"playback.json",report)


def draft(folder,spec_path,phase,png):
    if not 0<=phase<=1:
        raise ValueError("draft phase must be within [0, 1]")
    spec=AnimationSpec.from_dict(read_json(spec_path))
    role=spec.data["role"]
    scene=scene_source(folder,role,spec.data.get("decorations",[]),spec.data.get("hidden_layers",[]))
    style=read_json(folder/"role-plans.json")[role]["style"]
    image,_,hotspot=PillowSceneRenderer().render(pose(spec,scene,phase,states_for(spec,scene)),style)
    with png.open("xb") as stream:
        image.save(stream,format="PNG")
    return {"preview_kind":"draft","phase":phase,"hotspot":hotspot,"png":png.name}