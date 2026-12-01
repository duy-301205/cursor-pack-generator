"""Local Concept Analyzer and rule-based Design Planner, version 1."""
from dataclasses import asdict
from hashlib import sha256
import re
from shutil import copyfile

from PIL import Image, ImageColor

from .geometry import ROLES, plan, scene
from .pipeline import build, read_json, write_json
from .render import PillowRenderer, normalize

FAMILIES = {
    "crystal": ("faceted mineral", ("#70d9f2","#337da4","#e7fbff","#192d48"), "orbit"),
    "leaf": ("curved botanical", ("#73bf91","#347555","#e3f7ac","#193733"), "sway"),
    "flowing": ("tapered ribbons", ("#ac92d5","#665184","#e6d6ff","#30223e"), "flow"),
}
STYLES = {"crisp": (1.2,.92), "natural": (1.05,.83), "soft": (.95,.70)}
COLORS = ("body","shade","glint","ink")
GEOMETRY = {"pointer":"tip", "working":"tip", "link":"index-tip", "text":"stem-center",
            "precision":"crosshair-center", "resize_horizontal":"axis-center", "busy":"ring-center"}

def png_path(folder, value):
    path = (folder / value).resolve()
    if not path.is_relative_to(folder.resolve()) or path.suffix.lower() != ".png":
        raise ValueError("expected a local PNG below the concept input directory")
    return path

def analyze_png(path):
    with Image.open(path,formats=["PNG"]) as source:
        if max(source.size)>1024:
            raise ValueError("motif exceeds 1024 px")
        rgba = source.convert("RGBA")
    alpha = rgba.getchannel("A")
    bbox = alpha.getbbox()
    if not bbox:
        raise ValueError("motif has no visible pixels")
    colors = {}
    for r,g,b,a in rgba.getdata():
        if a >= 96:
            rgb = (r//16*16,g//16*16,b//16*16)
            colors[rgb] = colors.get(rgb,0)+a
    if not colors:
        raise ValueError("motif has insufficient opaque color")
    top = sorted(colors,key=colors.get,reverse=True)[:4]
    return {"dimensions":rgba.size,"alpha_bounds":bbox,"has_transparency":alpha.getextrema()[0]<255,
            "alpha_coverage":round(sum(alpha.getdata())/(255*rgba.width*rgba.height),4),
            "dominant_colors":["#%02x%02x%02x"%c for c in top],
            "sha256":sha256(path.read_bytes()).hexdigest()}

def check_input(payload):
    required = {"name","description","shape_family","style","detail","animation"}
    allowed = required | {"schema_version","palette","motifs","seed"}
    if (not isinstance(payload,dict) or type(payload.get("schema_version")) is not int
        or payload["schema_version"] != 1 or not required <= payload.keys() <= allowed):
        raise ValueError("invalid concept fields or schema version")
    for key in ("name","description"):
        value = payload[key]
        if not isinstance(value,str) or not value.strip() or len(value) > (80 if key=="name" else 800):
            raise ValueError(f"invalid concept {key}")
    if any(not isinstance(payload[key],str) for key in ("shape_family","style","detail","animation")):
        raise ValueError("concept options must be strings")
    if (payload["shape_family"] not in FAMILIES or payload["style"] not in STYLES
        or payload["detail"] not in ("low","medium","high")
        or payload["animation"] not in ("none","subtle","expressive")):
        raise ValueError("unsupported family, style, detail or animation preference")
    if type(payload.get("seed",0)) is not int or not 0 <= payload.get("seed",0) <= 2**32-1:
        raise ValueError("seed outside supported interval")
    palette = payload.get("palette",{})
    if not isinstance(palette,dict):
        raise ValueError("palette must be an object")
    for color_key, color in palette.items():
        if color_key not in COLORS or not isinstance(color,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",color):
            raise ValueError("palette requires supported #RRGGBB style tokens")
    motifs = payload.get("motifs",[])
    if (not isinstance(motifs,list) or len(motifs)>4
        or any(not isinstance(path,str) or not path.lower().endswith(".png") for path in motifs)
        or len(set(motifs)) != len(motifs)):
        raise ValueError("provide up to four distinct PNG motifs")
    return motifs

def propose(payload, folder, roles):
    motif_files = check_input(payload)
    family = payload["shape_family"]
    material, colors, preset = FAMILIES[family]
    outline, highlight = STYLES[payload["style"]]
    slug = re.sub(r"[^a-z0-9]+","-",payload["name"].lower()).strip("-")
    if not slug or not slug[0].isalpha():
        slug = "concept-" + sha256(payload["name"].encode()).hexdigest()[:10]
    motifs = [{"file":name,**analyze_png(png_path(folder,name))} for name in motif_files]
    detail = payload["detail"]
    style = dict(zip(COLORS,colors,strict=True))
    palette_source = {key:"family_preset" for key in COLORS}
    if motifs and "body" not in payload.get("palette",{}):
        extracted = ImageColor.getrgb(motifs[0]["dominant_colors"][0])
        base = ImageColor.getrgb(style["body"])
        style["body"] = "#%02x%02x%02x" % tuple(round(.70*a+.30*b) for a,b in zip(base,extracted))
        palette_source["body"] = "family_preset_blended_with_png"
    style.update(payload.get("palette",{}))
    palette_source.update({key:"user" for key in payload.get("palette",{})})
    spec = {"schema_version":1,"slug":slug,"name":payload["name"],
            "concept_description":payload["description"],"shape_family":family,"material":material,
            "seed":payload.get("seed",int(sha256(slug.encode()).hexdigest()[:8],16)),
            "style":{"palette":style,"outline":outline,"highlight":highlight,
                     "motif_scale":{"low":.85,"medium":1,"high":1.05}[detail]},
            "animation_preferences":{"intensity":payload["animation"],"profile":"DWORD48"},
            "motif_references":motif_files}
    proposals = {}
    for role in roles:
        settings = {"variant":"default","layers":{}}
        if detail == "low" and role in ("pointer","working","text"):
            settings["variant"] = "slender"
        if detail == "high" and role == "pointer":
            settings["variant"] = "broad"
        if role in ("busy","working") and payload["animation"] != "none":
            settings["animation"] = {"preset":preset,"amplitude":1.25 if payload["animation"]=="subtle" else 2.4}
        if role == "link" and motifs:
            first = motifs[0]
            bbox = first["alpha_bounds"]
            extent = max(bbox[2]-bbox[0],bbox[3]-bbox[1],max(first["dimensions"])*.4)
            settings["motif"] = {"file":first["file"],"position":[28,32],"scale":min(1.,8/extent),
                                 "rotation":0,"inlay":True}
        proposals[role] = settings
    report = {"image_attributes":motifs,"palette_sources":palette_source,
              "brief_interpretation":"description retained as metadata; family chosen by user",
              "rules":{"geometry_anchor":GEOMETRY,"detail":detail,"motion":preset},
              "unused_motif_references":motif_files[1:] if "link" in roles else motif_files}
    return spec,proposals,report

def merge(base, edits):
    combined = dict(base)
    for key,value in edits.items():
        combined[key] = (merge(combined[key],value) if isinstance(combined.get(key),dict)
                         and isinstance(value,dict) else value)
    return combined

def generate_concept(input_path, output, roles=None, overrides_path=None):
    roles = tuple(roles or ROLES)
    if not set(roles) <= set(ROLES):
        raise ValueError("automatic planner supports the seven main POC roles")
    payload = read_json(input_path)
    spec,proposals,analysis = propose(payload,input_path.parent,roles)
    edits = read_json(overrides_path) if overrides_path else {}
    spec = merge(spec,edits.get("design",{}))
    resolved = merge(proposals,edits.get("roles",{}))
    output.mkdir(parents=True,exist_ok=False)
    config = output/"inputs"
    config.mkdir()
    write_json(config/"concept-input.json",payload)
    write_json(config/"analysis.json",analysis)
    write_json(config/"proposed-role-overrides.json",proposals)
    write_json(config/"applied-overrides.json",edits)
    write_json(config/"design-spec.json",spec)
    write_json(config/"resolved-role-overrides.json",resolved)
    for role in roles:
        motif = resolved[role].get("motif")
        if motif:
            source = png_path(input_path.parent,motif["file"])
            target = png_path(config,motif["file"])
            target.parent.mkdir(parents=True,exist_ok=True)
            copyfile(source,target)
    _,target = build(config/"design-spec.json",config/"resolved-role-overrides.json",output,roles)
    scenes = {}
    renderer = PillowRenderer(spec["style"])
    for role in roles:
        instruction = plan(spec,role,resolved)
        initial = scene(spec,instruction,config)
        scale = normalize(renderer,initial,role)
        resolved_scene = asdict(scene(spec,instruction,config,scale))
        for layer in resolved_scene["layers"]:
            if layer["raster"]:
                layer["raster"] = layer["raster"].relative_to(config.resolve()).as_posix()
        scenes[role] = resolved_scene
    write_json(config/"scenes-frame-zero.json",scenes)
    return target

