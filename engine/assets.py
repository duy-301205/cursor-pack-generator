"""Local PNG and restricted SVG importer with provenance."""
from dataclasses import dataclass
from hashlib import sha256
from math import isfinite
from pathlib import Path
import re
from xml.etree import ElementTree

from PIL import Image, ImageColor
from poc.model import Shape

KINDS = {"reference","decorative","functional","texture","character-part","animated"}

@dataclass(frozen=True)
class Asset:
    path: Path
    kind: str
    sha256: str
    size: tuple[float,float]
    shapes: tuple[Shape,...] = ()
    source: str = "user-supplied"

def color(value):
    try:
        parsed = ImageColor.getrgb(value)
        if len(parsed)!=3:
            raise ValueError
    except (ValueError,TypeError):
        raise ValueError("SVG only supports solid RGB fills and strokes") from None
    return "#%02x%02x%02x"%parsed

def vector(data):
    if len(data)>131072 or b"<!" in data or b"<?" in data:
        raise ValueError("unsupported SVG declaration or size")
    root = ElementTree.fromstring(data)
    clean = lambda el: el.tag.removeprefix("{http://www.w3.org/2000/svg}")
    if clean(root)!="svg" or set(root.attrib)-{"viewBox","width","height"}:
        raise ValueError("SVG root must have a bounded viewBox")
    x,y,w,h = tuple(map(float,root.attrib["viewBox"].replace(","," ").split()))
    if not all(isfinite(n) for n in (x,y,w,h)) or not 1 <= w <= 1024 or not 1 <= h <=1024:
        raise ValueError("SVG viewBox outside limits")
    shapes = []
    for el in root:
        tag = clean(el)
        if len(shapes)>=64 or len(el) or tag not in {"polygon","polyline","circle","rect"}:
            raise ValueError("unsupported SVG element")
        fields = {"polygon":{"points","fill"},"polyline":{"points","stroke","stroke-width","fill"},
                  "circle":{"cx","cy","r","fill"},"rect":{"x","y","width","height","fill"}}[tag]
        if set(el.attrib)-fields:
            raise ValueError("unsupported SVG attribute")
        a = el.attrib
        if tag in ("polygon","polyline"):
            tokens = re.split(r"[\s,]+",a["points"].strip())
            coords = tuple(map(float,tokens))
            if len(coords)%2 or not (6 if tag=="polygon" else 4) <= len(coords)<=256:
                raise ValueError("invalid vector points")
            points = tuple(zip(coords[::2],coords[1::2]))
        elif tag=="circle":
            points = ((float(a["cx"]),float(a["cy"])),)
        else:
            l,t,rw,rh = (float(a[k]) for k in ("x","y","width","height"))
            if rw<=0 or rh<=0:
                raise ValueError("invalid SVG rectangle")
            points = ((l,t),(l+rw,t),(l+rw,t+rh),(l,t+rh))
        radius = float(a["r"]) if tag=="circle" else float(a.get("stroke-width",1))
        relief = radius if tag=="circle" else radius/2 if tag=="polyline" else 0
        if not isfinite(radius) or radius<=0 or any(
            not (x <= u-relief and u+relief <= x+w and y <= v-relief and v+relief <= y+h) for u,v in points):
            raise ValueError("SVG element escapes declared viewBox")
        if tag=="polyline" and a.get("fill","none")!="none":
            raise ValueError("polyline fill unsupported")
        paint = color(a["stroke"] if tag=="polyline" else a["fill"])
        kind = {"circle":"dot","polyline":"line"}.get(tag,"polygon")
        shapes.append(Shape(kind,tuple((u-x,v-y) for u,v in points),paint,radius))
    if not shapes:
        raise ValueError("empty SVG")
    return (w,h),tuple(shapes)

def load_asset(root, declaration):
    kind = declaration.get("kind","decorative")
    source = declaration.get("source","user-supplied")
    path = (root / declaration["file"]).resolve()
    if not path.is_relative_to(root.resolve()) or kind not in KINDS:
        raise ValueError("asset is outside concept directory or has unknown kind")
    if path.stat().st_size>4*1024*1024:
        raise ValueError("asset exceeds local budget")
    data = path.read_bytes()
    if path.suffix.lower()==".svg":
        size,shapes = vector(data)
    elif path.suffix.lower()==".png":
        with Image.open(path,formats=["PNG"]) as image:
            if max(image.size)>1024 or getattr(image,"n_frames",1)!=1:
                raise ValueError("asset dimensions or frame count unsupported")
            image.verify()
            size = image.size
        shapes = ()
    else:
        raise ValueError("asset must be PNG or restricted SVG")
    return Asset(path,kind,sha256(data).hexdigest(),size,shapes,source)

