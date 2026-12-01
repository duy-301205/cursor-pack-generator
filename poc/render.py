"""Pillow renderer, compositing and scene normalization."""
from dataclasses import replace

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from .model import Layer, Scene

SIZE = 48
SS = 4
EDGE = SIZE * SS

class PillowRenderer:
    def __init__(self, style):
        self.colors = style["palette"]
        self.outline = float(style["outline"])
        self.highlight = style.get("highlight", 1)
        if not 0 <= self.outline <= 2.5 or not 0 <= self.highlight <= 1:
            raise ValueError("style outline or highlight outside supported interval")

    @staticmethod
    def position(point, scene, layer=None):
        dx, dy = layer.offset if layer else (0,0)
        return tuple((24+(v+d-24)*scene.scale)*SS for v,d in zip(point,(dx,dy)))

    def render_layer(self, layer: Layer, scene: Scene):
        result = Image.new("RGBA", (EDGE, EDGE))
        if layer.raster:
            with Image.open(layer.raster, formats=["PNG"]) as source:
                if max(source.size) > 1024:
                    raise ValueError("motif exceeds 1024 px")
                motif = source.convert("RGBA")
            factor = layer.scale*scene.scale*SS
            if not 0 < factor <= 32 or max(motif.size)*factor > EDGE:
                raise ValueError("motif scale outside renderer limits")
            motif = motif.resize(tuple(max(1,round(n*factor)) for n in motif.size),Image.Resampling.LANCZOS)
            motif = motif.rotate(layer.rotation, expand=True, resample=Image.Resampling.BICUBIC)
            x,y = self.position(layer.center,scene,layer)
            left,top = round(x-motif.width/2),round(y-motif.height/2)
            bbox = motif.getchannel("A").getbbox()
            if bbox and not (0 < left+bbox[0] and 0 < top+bbox[1]
                             and left+bbox[2] < EDGE and top+bbox[3] < EDGE):
                raise ValueError("motif extends outside safe canvas")
            result.alpha_composite(motif,(left,top))
        else:
            brush = ImageDraw.Draw(result)
            for shape in layer.shapes:
                points = [self.position(point,scene,layer) for point in shape.points]
                color = self.colors[shape.color]
                if shape.color == "glint":
                    color = Image.blend(Image.new("RGB",(1,1),self.colors["body"]),
                                        Image.new("RGB",(1,1),color),self.highlight).getpixel((0,0))
                width = shape.width*scene.scale*SS
                radius = width if shape.kind == "dot" else width/2 if shape.kind == "line" else 0
                if any(not (0 <= v-radius and v+radius < EDGE) for pt in points for v in pt):
                    raise ValueError(f"{layer.id} geometry outside canvas")
                if shape.kind == "polygon":
                    brush.polygon(points,fill=color)
                elif shape.kind == "line":
                    brush.line(points,fill=color,width=max(1,round(width)),joint="curve")
                else:
                    x,y = points[0]
                    brush.ellipse((x-width,y-width,x+width,y+width),fill=color)
            if layer.functional and self.outline:
                radius = max(1,round(self.outline*SS))
                alpha = result.getchannel("A").filter(ImageFilter.MaxFilter(radius*2+1))
                outline = Image.new("RGBA",result.size,self.colors["ink"])
                outline.putalpha(alpha)
                outline.alpha_composite(result)
                result = outline
        if not 0 <= layer.opacity <= 1:
            raise ValueError("opacity outside [0, 1]")
        if layer.opacity != 1:
            result.putalpha(result.getchannel("A").point(lambda a: round(a*layer.opacity)))
        return result

    def render(self, scene: Scene):
        rendered = [(layer,self.render_layer(layer,scene)) for layer in scene.layers]
        mask = Image.new("L",(EDGE,EDGE))
        for layer,image in rendered:
            if layer.functional:
                mask = ImageChops.lighter(mask,image.getchannel("A"))
        small_mask = mask.resize((SIZE,SIZE),Image.Resampling.LANCZOS)
        reserve = ImageOps.invert(small_mask.filter(ImageFilter.MaxFilter(3)))
        image = Image.new("RGBA",(SIZE,SIZE))
        for layer,layer_image in rendered:
            small = downsample(layer_image)
            if not layer.functional and layer.protect_functional:
                small.putalpha(ImageChops.multiply(small.getchannel("A"),reserve))
            image.alpha_composite(small)
        hotspot = tuple(int(v/SS+.5) for v in self.position(scene.anchor,scene))
        return canonicalize(image),small_mask,hotspot

def downsample(image):
    return canonicalize(image.resize((SIZE,SIZE),Image.Resampling.LANCZOS))

def canonicalize(small):
    return Image.frombytes("RGBA",small.size,bytes(
        component for r,g,b,a in small.getdata()
        for component in ((r,g,b,a) if a else (0,0,0,0))))

def normalize(renderer, scene, role):
    if role in ("busy","working"):
        return scene.scale
    _,mask,_ = renderer.render(replace(scene,layers=tuple(x for x in scene.layers if x.functional)))
    bbox = mask.point(lambda a: 255 if a >= 112 else 0).getbbox()
    if bbox is None:
        raise ValueError("empty functional mask")
    width,height = bbox[2]-bbox[0],bbox[3]-bbox[1]
    coverage = sum(mask.getdata())/(255*SIZE*SIZE)
    target = 37 if coverage < .19 else 35.5
    return min(1.06,max(.82,target/max(width,height)))

