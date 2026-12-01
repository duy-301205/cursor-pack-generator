"""Render a Scene through a Pillow rasterizer and explicit compositing."""
from dataclasses import replace
from math import sqrt
from typing import Protocol

from PIL import Image, ImageChops, ImageFilter, ImageOps
from poc.render import PillowRenderer, canonicalize

from .contracts import ROLES
from .hotspot import map_hotspot, validate_hotspot

DEFAULTS = {"outline":1.1,"stroke_width":1,"highlight":.9,"detail_density":.6,
            "visual_weight":1,"pixel_art":False,"corner_style":"family","fill":None,
            "gradient":None,"shadow":None,"texture":None}

def merge(*styles):
    result = {}
    for style in styles:
        result.update({k:v for k,v in style.items() if k!="palette"})
        if "palette" in style:
            result["palette"] = {**result.get("palette",{}),**style["palette"]}
    return result

def resample(image, pixel):
    if pixel:
        return image.resize((48,48),Image.Resampling.NEAREST)
    return image.resize((48,48),Image.Resampling.LANCZOS)

class Renderer(Protocol):
    def render(self,scene,style)->tuple[Image.Image,Image.Image,tuple[int,int]]: ...

class PillowSceneRenderer:
    def rasterize(self,node,scene,style):
        settings = merge(style,node.style)
        colors = dict(settings["palette"])
        if settings["fill"]:
            colors["body"] = settings["fill"]
        layer = node.layer
        colors.update({s.color:s.color for s in layer.shapes if s.color.startswith("#")})
        width = settings["stroke_width"]
        if not .3<=width<=3:
            raise ValueError("stroke width multiplier outside [0.3, 3]")
        layer = replace(layer,shapes=tuple(replace(s,width=s.width*width) if s.kind=="line" else s
                                          for s in layer.shapes))
        image = PillowRenderer({**settings,"palette":colors}).render_layer(layer,scene)
        small = resample(image,settings["pixel_art"])
        if layer.functional and not layer.raster:
            # Optional finishes alter color while retaining authored alpha and ink.
            lut = settings["gradient"]
            shadow = settings["shadow"]
            if lut or shadow:
                body = Image.new("RGBA",(1,1),colors["body"]).getpixel((0,0))[:3]
                low,high = (Image.new("RGBA",(1,1),c).getpixel((0,0))[:3] for c in (lut or [colors["body"]]*2))
                pixels = list(small.getdata())
                for i,(r,g,b,a) in enumerate(pixels):
                    if a and (r,g,b)==body:
                        t = (i//48)/47
                        gain = 1-(shadow or 0)*t
                        pixels[i] = tuple(round((lo+(hi-lo)*t)*gain) for lo,hi in zip(low,high))+(a,)
                small.putdata(pixels)
        return small

    def render(self,scene,style):
        nodes = scene.flattened()
        rasters = {node.layer.id:self.rasterize(node,scene,style) for node in nodes}
        prepared = []
        functional = Image.new("L",(48,48))
        for node in nodes:
            image = rasters[node.layer.id]
            if node.mask:
                kind,target = node.mask.split(":",1)
                if kind not in ("inside","outside") or target==node.layer.id or target not in rasters:
                    raise ValueError("invalid layer mask")
                alpha = rasters[target].getchannel("A")
                if kind=="outside":
                    alpha = ImageOps.invert(alpha)
                image = image.copy()
                image.putalpha(ImageChops.multiply(image.getchannel("A"),alpha))
            prepared.append((node,image))
            if node.layer.functional:
                functional = ImageChops.lighter(functional,image.getchannel("A"))
        reserve = ImageOps.invert(functional.filter(ImageFilter.MaxFilter(3)))
        result = Image.new("RGBA",(48,48))
        for node,image in prepared:
            if not node.layer.functional and node.layer.protect_functional:
                image = image.copy()
                image.putalpha(ImageChops.multiply(image.getchannel("A"),reserve))
            result.alpha_composite(image)
        hotspot = map_hotspot(scene.anchor,scene.scale)
        validate_hotspot(hotspot,functional,scene.semantics)
        return canonicalize(result),functional,hotspot

def visual_metrics(image, mask):
    alpha = image.getchannel("A")
    main = mask.point(lambda value: 255 if value>=96 else 0).getbbox()
    if not main:
        raise ValueError("empty functional mask")
    mass = sum(mask.getdata())/255
    total = sum(alpha.getdata())/255
    return {"main_bounds":main,"alpha_bounds":alpha.getbbox(),"functional_mass":round(mass,2),
            "visual_mass":round(total,2),"decorative_mass":round(max(0,total-mass),2),
            "stroke_proxy":round(mass/max(main[2]-main[0],main[3]-main[1]),2)}

def normalize(renderer,scene,style):
    if scene.role=="working" or scene.role=="busy" or style["pixel_art"]:
        return scene
    only_main = replace(scene,nodes=tuple(node for node in scene.nodes if node.layer.functional
                                         or not (node.layer.shapes or node.layer.raster)))
    image,mask,_ = renderer.render(only_main,style)
    data = visual_metrics(image,mask)
    x0,y0,x1,y1 = data["main_bounds"]
    max_span = max(x1-x0,y1-y0)
    target = ROLES[scene.role].visual_span
    mass_factor = min(1.07,max(.93,sqrt(style["visual_weight"])* (1.025 if data["stroke_proxy"]<8 else .99)))
    factor = max(.82,min(1.04,target/max_span*mass_factor))
    # Badge-bearing roles reserve their composition footprint.
    if scene.role in ("help","location","person"):
        factor = min(factor,1)
    return replace(scene,scale=factor)

