"""Generation, asset provenance, technical QC and immutable delivery."""
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from contextlib import contextmanager
from shutil import rmtree
from uuid import uuid4
import json
import re
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageDraw
from poc.pipeline import comparison, read_json, write_json
from spikes.ani.decode import decode
from spikes.ani.encode import encode

from .contracts import ROLES
from .planner import RulePlanner, build_scene
from .render import PillowSceneRenderer, normalize, visual_metrics
from .scene import Scene

def qc(image,mask,hotspot,role):
    if image.mode!="RGBA" or image.size!=(48,48) or mask.mode!="L":
        raise ValueError(f"{role}: RGBA48 or mask format invalid")
    metrics = visual_metrics(image,mask)
    x0,y0,x1,y1 = metrics["alpha_bounds"]
    if min(x0,y0,48-x1,48-y1)<1 or image.getchannel("A").getextrema()[0]!=0:
        raise ValueError(f"{role}: clipped or opaque canvas {metrics['alpha_bounds']}")
    if any(not a and (r or g or b) for r,g,b,a in image.getdata()):
        raise ValueError(f"{role}: noncanonical transparent pixel")
    return {**metrics,"hotspot":hotspot,"minimum_padding":min(x0,y0,48-x1,48-y1)}

def animate(spec,plan,root,renderer,scene):
    images = []
    for frame_index in range(12):
        candidate = build_scene(spec,plan,root,frame_index/12)
        candidate = Scene(candidate.role,candidate.nodes,candidate.anchor,candidate.semantics,scene.scale)
        image,mask,hotspot = renderer.render(candidate,plan["style"])
        qc(image,mask,hotspot,scene.role)
        if not images:
            first,mask_bytes,anchor = image,mask.tobytes(),hotspot
        if hotspot!=anchor or mask.tobytes()!=mask_bytes:
            raise ValueError("functional mask or hotspot drift")
        opaque = mask.point(lambda v:255 if v==255 else 0)
        if Image.composite(image,first,opaque).tobytes()!=first.tobytes():
            raise ValueError("opaque functional pixels drift")
        images.append(image)
    if len({image.tobytes() for image in images})<3:
        raise ValueError("motion prototype has insufficient pose variation")
    raw = encode(images,anchor)
    frames,steps = decode(raw)
    if steps!=tuple((i,6) for i in range(12)) or any(
        xy!=anchor or frame.tobytes()!=source.tobytes()
        for (frame,xy),source in zip(frames,images,strict=True)):
        raise ValueError("ANI byte/pixel round trip did not match")
    return raw,frames[steps[0][0]][0],images

def payload_hashes(directory):
    return {file.relative_to(directory).as_posix():sha256(file.read_bytes()).hexdigest()
            for file in sorted(directory.rglob("*")) if file.is_file()}

def audit(path):
    with ZipFile(path) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        expected = manifest["sha256"]
        names = archive.namelist()
        if archive.testzip() or len(names)!=len(expected)+1 or set(names)!=set(expected)|{"manifest.json"}:
            raise ValueError("ZIP integrity or membership mismatch")
        for name,expected_hash in expected.items():
            if sha256(archive.read(name)).hexdigest()!=expected_hash:
                raise ValueError(f"ZIP hash mismatch: {name}")
        return manifest

@contextmanager
def staging_directory(output):
    parent = output.resolve()
    directory = parent/f".stage-{uuid4().hex}"
    directory.mkdir()
    try:
        yield directory
    finally:
        if directory.exists():
            if directory.resolve()!=directory or directory.parent!=parent:
                raise RuntimeError("unexpected staging location")
            rmtree(directory)

def pack(concept_path, output, requested=None, locked=(), animations=(), revision="r1",
         planner=None,renderer=None):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,31}",revision):
        raise ValueError("unsafe revision")
    requested = tuple(requested or ROLES)
    if (len(requested)!=len(set(requested)) or not set(requested)|set(locked)|set(animations)<=ROLES.keys()
        or not set(animations)<=set(requested)):
        raise ValueError("invalid role scope")
    skipped = [role for role in requested if role in locked]
    roles = tuple(role for role in requested if role not in locked)
    concept = read_json(concept_path)
    spec,plans = (planner or RulePlanner()).compile(concept,concept_path.parent,roles)
    renderer = renderer or PillowSceneRenderer()
    output.mkdir(parents=True,exist_ok=True)
    stem = f"{spec['slug']}-{revision}"
    target = output/stem
    if target.exists():
        raise FileExistsError(target)
    with staging_directory(output) as staging:
        assets_root = staging/"inputs"
        assets_root.mkdir()
        write_json(assets_root/"concept.json",concept)
        for entry in spec["assets"].values():
            dest = assets_root/entry["file"]
            if dest==assets_root/"concept.json":
                raise ValueError("reserved asset file")
            dest.parent.mkdir(parents=True,exist_ok=True)
            copyfile(concept_path.parent/entry["file"],dest)
        write_json(staging/"design-spec.json",spec)
        write_json(staging/"role-plans.json",plans)
        results = {}
        sheets, marks = [],[]
        for role,plan in plans.items():
            scene = normalize(renderer,build_scene(spec,plan,assets_root),plan["style"])
            snapshot = scene.to_dict(assets_root)
            write_json(staging/f"{role}-scene.json",snapshot)
            image,mask,hotspot = renderer.render(scene,plan["style"])
            results[role] = qc(image,mask,hotspot,role)
            paths = {"png":f"{spec['slug']}-{role}-48.png","mask":f"{role}-functional-mask.png",
                     "hotspot":hotspot,"strategy":plan["strategy"],"family":plan["family"]}
            if role in animations:
                if not ROLES[role].animated or not plan["motion"]:
                    raise ValueError(f"{role}: no configured motion prototype")
                raw,preview,frames = animate(spec,plan,assets_root,renderer,scene)
                if image.tobytes()!=preview.tobytes():
                    raise ValueError("first frame differs from static preview")
                ani = f"{spec['slug']}-{role}-prototype.ani"
                (staging/ani).write_bytes(raw)
                preview.save(staging/f"{role}-preview.png")
                comparison([frames],staging/f"{role}-frames.png")
                paths.update(ani=ani,preview=f"{role}-preview.png",animation_status="prototype")
            image.save(staging/paths["png"])
            mask.save(staging/paths["mask"])
            results[role]["files"] = paths
            sheets.append(image)
            overlay = image.copy()
            x,y = hotspot
            draw = ImageDraw.Draw(overlay)
            draw.ellipse((x-2,y-2,x+2,y+2),outline="#161b29")
            draw.point((x,y),fill="#ffde58")
            marks.append(overlay)
        if sheets:
            comparison([sheets],staging/"comparison-48.png")
            comparison([sheets],staging/"comparison-4x.png",4)
            comparison([sheets],staging/"silhouette-48.png",silhouette=True)
            comparison([marks],staging/"hotspots-4x.png",4)
        write_json(staging/"qc.json",{"technical":"passed","visual_approval":"pending", "roles":results})
        manifest = {"schema_version":2,"scope":"phase2","revision":revision,"slug":spec["slug"],
                    "roles":{name:data["files"] for name,data in results.items()},
                    "requested":requested,"skipped_locked":skipped,
                    "visual_approval":"pending","sha256":payload_hashes(staging)}
        write_json(staging/"manifest.json",manifest)
        zip_path = staging/f"{stem}.zip"
        with ZipFile(zip_path,"x",ZIP_DEFLATED) as archive:
            for file in sorted(staging.rglob("*")):
                if file.is_file() and file!=zip_path:
                    archive.write(file,file.relative_to(staging).as_posix())
        audit(zip_path)
        staging.rename(target)
    return target

def rerender(scene_path,style_path,asset_root,output):
    scene = Scene.from_dict(read_json(scene_path),asset_root)
    image,mask,hotspot = PillowSceneRenderer().render(scene,read_json(style_path))
    qc(image,mask,hotspot,scene.role)
    with output.open("xb") as stream:
        image.save(stream,format="PNG")

