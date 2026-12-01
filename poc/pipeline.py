"""Offline POC workflow and evidence generation."""
from hashlib import sha256
import json
import re
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageDraw

from .geometry import ROLES, plan, scene
from .render import PillowRenderer, normalize
from .motion import playback

from spikes.ani.decode import decode
from spikes.ani.encode import encode

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def write_json(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def bounds(mask, threshold=96):
    return mask.point(lambda a: 255 if a >= threshold else 0).getbbox()

def inspect(image, mask, hotspot, role):
    if image.mode != "RGBA" or image.size != (48,48):
        raise ValueError(f"{role}: expected RGBA 48x48")
    alpha = image.getchannel("A")
    box = alpha.getbbox()
    if not box or not (0 < box[0] and 0 < box[1] and box[2] < 48 and box[3] < 48):
        raise ValueError(f"{role}: empty or unsafe alpha bounds {box}")
    if not all(0 <= x < 48 for x in hotspot):
        raise ValueError(f"{role}: hotspot out of bounds")
    if role not in ("precision","text","busy","resize_horizontal"):
        if max(mask.crop((max(0,hotspot[0]-1),max(0,hotspot[1]-1),
                         min(48,hotspot[0]+2),min(48,hotspot[1]+2))).getdata()) < 96:
            raise ValueError(f"{role}: hotspot misses functional mask")
    return {"alpha_bounds":box,"functional_bounds":bounds(mask),
            "visual_mass":round(sum(alpha.getdata())/255,2),
            "functional_mass":round(sum(mask.getdata())/255,2),"hotspot":hotspot}

def comparison(rows, path, zoom=1, silhouette=False):
    cols = max(map(len,rows))
    size = 48*zoom
    page = Image.new("RGB",(size*cols,size*len(rows)*3))
    for i,row in enumerate(rows):
        for j,asset in enumerate(row):
            picture = asset.resize((size,size),Image.Resampling.NEAREST)
            if silhouette:
                ink = Image.new("RGBA",picture.size,"#9d809c")
                ink.putalpha(picture.getchannel("A"))
                picture = ink
            for k,tone in enumerate(("#f6f4ef","#221f28",None)):
                left,top = j*size,(i*3+k)*size
                ImageDraw.Draw(page).rectangle((left,top,left+size-1,top+size-1),fill=tone or "#b6b6b6")
                if tone is None:
                    tile = 6*zoom
                    draw = ImageDraw.Draw(page)
                    for y in range(8):
                        for x in range(8):
                            if (x+y)%2:
                                x0,y0 = left+x*tile,top+y*tile
                                draw.rectangle((x0,y0,x0+tile-1,y0+tile-1),fill="#e8e8e8")
                page.paste(picture,(left,top),picture)
    page.save(path)

def build(config, overrides_file, output, roles=None, animations=True):
    concept = read_json(config)
    if concept["schema_version"] != 1 or not re.fullmatch(r"[a-z][a-z0-9-]*",concept["slug"]):
        raise ValueError("unsupported schema or invalid slug")
    spec = {**concept, "role_planner": "prototype-v1"}
    overrides = read_json(overrides_file)
    roles = tuple(roles or ROLES)
    if len(set(roles)) != len(roles):
        raise ValueError("duplicate role")
    plans = [plan(spec,role,overrides) for role in roles]
    renderer = PillowRenderer(spec["style"])
    output.mkdir(parents=True,exist_ok=True)
    target = output / spec["slug"]
    target.mkdir()
    manifest = {"schema_version":1,"scope":"phase1_poc","slug":spec["slug"],"roles":{}}
    report = {"technical":"passed","art_review":"pending","roles":{}}
    images = []
    annotated = []
    write_json(target/"design-spec.json",spec)
    write_json(target/"role-plans.json",plans)
    write_json(target/"role-overrides.json",overrides)
    for role_plan in plans:
        role = role_plan["role"]
        starter = scene(spec,role_plan,config.parent)
        scale = normalize(renderer,starter,role)
        initial, mask, hotspot = renderer.render(scene(spec,role_plan,config.parent,scale))
        report["roles"][role] = inspect(initial,mask,hotspot,role)
        png = target/f"{spec['slug']}-{role}-48.png"
        mask.save(target/f"{role}-functional-mask.png")
        entry = {"hotspot":hotspot,"png":png.name,"normalization_scale":scale,
                 "source":"configured-generation" if not role_plan["motif"] else "configured-generation-with-authored-raster"}
        animation = role_plan["animation"]
        if animations and animation:
            count, delay = playback(animation)
            frames = []
            for i in range(count):
                image, frame_mask, xy = renderer.render(scene(spec,role_plan,config.parent,scale,i/count))
                inspect(image,frame_mask,xy,role)
                if xy != hotspot or frame_mask.tobytes() != mask.tobytes():
                    raise ValueError(f"{role}: functional mask/hotspot drift")
                solid = mask.point(lambda a: 255 if a == 255 else 0)
                if Image.composite(image,initial,solid).tobytes() != initial.tobytes():
                    raise ValueError(f"{role}: opaque functional pixels changed")
                frames.append(image)
            if len({frame.tobytes() for frame in frames}) != count:
                raise ValueError(f"{role}: frame duplicates")
            ani = target/f"{spec['slug']}-{role}-compatible.ani"
            ani.write_bytes(encode(frames,hotspot,rates=(delay,)*count if delay != 6 else None))
            physical,steps = decode(ani.read_bytes())
            if steps != tuple((i,delay) for i in range(count)):
                raise ValueError("playback timing mismatch")
            for source,(decoded,xy) in zip(frames,physical,strict=True):
                if xy != hotspot or decoded.tobytes() != source.tobytes():
                    raise ValueError("ANI round-trip mismatch")
            initial = physical[steps[0][0]][0]
            preview = f"{role}-preview.png"
            initial.save(target/preview)
            comparison([frames],target/f"{role}-frames.png")
            differences = [sum(abs(a-b) for a,b in zip(x.tobytes(),y.tobytes(),strict=True))
                           for x,y in zip(frames,frames[1:]+frames[:1],strict=True)]
            report["roles"][role]["cycle_pixel_deltas"] = differences
            report["roles"][role]["seam_review"] = ("within_internal_range" if min(differences[:-1]) <=
                                                  differences[-1] <= max(differences[:-1]) else "review")
            entry.update(ani=ani.name,preview=preview,frames=count,jiffies=delay)
        initial.save(png)
        images.append(initial)
        overlay = initial.copy()
        x,y = hotspot
        marker = ImageDraw.Draw(overlay)
        marker.ellipse((x-2,y-2,x+2,y+2),outline="#121725")
        marker.point((x,y),fill="#ffee1a")
        annotated.append(overlay)
        manifest["roles"][role] = entry
    comparison([images],target/"comparison-48.png")
    comparison([images],target/"comparison-4x.png",4)
    comparison([annotated],target/"hotspots-4x.png",4)
    comparison([images],target/"silhouettes-48.png",silhouette=True)
    write_json(target/"qc.json",report)
    manifest["sha256"] = {p.name:digest(p) for p in sorted(target.iterdir())}
    write_json(target/"manifest.json",manifest)
    package = output/f"{spec['slug']}-poc.zip"
    with ZipFile(package,"x",ZIP_DEFLATED) as archive:
        for file in sorted(target.iterdir()):
            archive.write(file,file.name)
    audit(package)
    return images, target

def audit(package):
    with ZipFile(package) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        names = archive.namelist()
        expected = set(manifest["sha256"])|{"manifest.json"}
        if archive.testzip() or set(names) != expected or len(names) != len(expected):
            raise ValueError("ZIP membership or CRC mismatch")
        for name,checksum in manifest["sha256"].items():
            if sha256(archive.read(name)).hexdigest() != checksum:
                raise ValueError(f"artifact checksum mismatch: {name}")
        return manifest

