"""Role geometry, material shaping, and reusable scene construction."""
from math import atan2, cos, pi, sin
from random import Random

from .model import Layer, Scene, Shape
from .motion import sample_track
from .refinement import anchored_plumes

ROLES = ("pointer", "precision", "text", "link", "resize_horizontal", "busy", "working")
ANCHORS = {"pointer": (7, 5), "working": (5, 6), "link": (19, 5),
           "alternate": (24, 6), "location": (24, 42), "person": (24, 42)}

def poly(points, color="body"):
    return Shape("polygon", tuple(points), color)

def line(points, width, color="glint"):
    return Shape("line", tuple(points), color, width)

def dot(x, y, r, color="body"):
    return Shape("dot", ((x, y),), color, r)

def tip_arrow(x, y):
    return [(x,y),(x+26,y+16),(x+17,y+20),(x+26,y+32),(x+20,y+36),
            (x+11,y+24),(x+6,y+31)]

def role_parts(role, family):
    if role in ("pointer", "working"):
        x,y = ANCHORS[role]
        if family == "leaf":
            return [poly([(x,y),(x+10,y+6),(x+12,y+3),(x+18,y+10),(x+24,y+8),
                          (x+23,y+15),(x+29,y+18),(x+22,y+22),(x+24,y+29),
                          (x+17,y+26),(x+22,y+34),(x+18,y+36),(x+13,y+26),
                          (x+9,y+30),(x+8,y+23),(x+3,y+22),(x+6,y+15)]),
                    line([(x+3,y+4),(x+12,y+15),(x+19,y+28)],1.15),
                    line([(x+8,y+18),(x+13,y+17),(x+24,y+18)],.8)]
        if family == "flowing":
            return [poly([(x,y),(x+18,y+9),(x+28,y+16),(x+21,y+20),(x+14,y+20),
                          (x+17,y+25),(x+25,y+32),(x+25,y+35),(x+19,y+36),
                          (x+13,y+30),(x+9,y+23),(x+5,y+28),(x+4,y+19)]),
                    line([(x+3,y+4),(x+9,y+12),(x+17,y+15),(x+24,y+16)],1.4)]
        return [poly(tip_arrow(x,y)), poly([(x+2,y+3),(x+22,y+15),(x+12,y+19)],"shade"),
                line([(x+2,y+3),(x+12,y+19),(x+7,y+27)],1.2)]
    if role == "precision":
        return [poly(points) for points in (
            [(23,7),(26,7),(25,19),(23,19)], [(23,29),(25,29),(26,41),(23,41)],
            [(7,23),(19,23),(19,25),(7,26)], [(29,23),(41,23),(41,26),(29,25)])]
    if role == "text":
        return [poly([(12,6),(36,6),(36,11),(29,11),(26,14),(26,34),(29,37),
                      (36,37),(36,42),(12,42),(12,37),(19,37),(22,34),
                      (22,14),(19,11),(12,11)]),
                line([(15,8),(23,9),(24,15),(24,33),(22,38),(15,39)],1)]
    if role == "link":
        return [poly([(19,5),(22,6),(24,10),(24,23),(27,20),(31,21),(33,24),
                      (37,23),(40,26),(40,34),(36,41),(19,40),(16,35),
                      (9,27),(8,23),(11,21),(17,25),(17,9)]),
                line([(20,9),(20,23),(22,29)],1.45),
                line([(27,25),(28,30),(35,31),(37,28)],1.15,"shade")]
    if role == "resize_horizontal":
        return [poly([(5,24),(17,14),(17,20),(31,20),(31,14),(43,24),
                      (31,34),(31,28),(17,28),(17,34)]),
                line([(11,24),(15,20),(15,23),(33,23),(33,20),(38,24)],1)]
    if role == "busy":
        if family == "crystal":
            return [poly([(24,19),(29,24),(24,29),(19,24)]),
                    line([(22,24),(24,21),(26,24)],1.1)]
        return [dot(24,24,4), dot(23,23,1.6,"glint")]
    if role == "alternate":
        return [poly([(24,6),(37,23),(29,23),(29,40),(19,40),(19,23),(11,23)]),
                line([(24,10),(24,34)],1.3)]
    if role == "location":
        return [poly([(24,42),(12,26),(10,19),(13,10),(19,6),(29,6),
                      (35,10),(38,19),(36,26)]), dot(24,18,5,"shade"),
                dot(24,17,2.1,"glint")]
    if role == "person":
        return [dot(24,13,7), poly([(24,42),(15,31),(12,25),(16,22),(32,22),
                                   (36,25),(33,31)]), line([(17,26),(24,24),(31,26)],1.3)]
    raise ValueError(f"unsupported role {role}")

def materialize(shapes, family, role, variant):
    if variant not in ("default", "slender", "broad"):
        raise ValueError(f"unsupported variant {variant}")
    center = ANCHORS.get(role, (24,24))
    output = []
    for shape in shapes:
        points = list(shape.points)
        if role not in ("pointer", "working") and shape.kind == "polygon":
            if family in ("leaf", "flowing") and role not in ("alternate","location","person"):
                # Two corner cuts preserve each role's axis and negative spaces.
                for amount in ([.18, .14] if family == "leaf" else [.22, .20, .15]):
                    points = [(a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
                              for a,b in zip(points, points[1:]+points[:1])
                              for t in (amount,1-amount)]
            if family == "flowing" and role in ("link", "text"):
                points = [(x+1.7*sin((y-5)*pi/25),y) for x,y in points]
        factor = {"default": 1, "slender": .84, "broad": 1.08}[variant]
        points = [(center[0]+(x-center[0])*factor,y) for x,y in points]
        output.append(Shape(shape.kind, tuple(points), shape.color, shape.width))
    return tuple(output)

def effect(family, time, seed, center, radius, amplitude, count):
    rng = Random(seed)
    phase = 2*pi*time
    cx,cy = center
    if family == "crystal":
        shapes = []
        for i in range(count):
            a = .36*sin(phase)+i*2*pi/count
            r = radius+amplitude*sin(phase+i*2*pi/count)
            x,y = cx+r*cos(a),cy+r*sin(a)
            length = 3.7+rng.random()
            points = [(x+length*cos(a+t), y+length*sin(a+t)) for t in (0, pi*.65, pi, -pi*.65)]
            shapes.extend([poly(points,"shade"), poly([points[0],points[1],(x,y)],"glint")])
        return tuple(shapes)
    if family == "leaf":
        leaves = []
        for i in range(count):
            angle = phase+i*2*pi/count
            x,y = cx+radius*cos(angle),cy+radius*sin(angle)
            width = 2.3 if count == 3 else 1.6
            dx,dy = cos(angle)*width,sin(angle)*width
            leaves.extend([
                poly([(x+dx,y+dy),(x-dy*.65,y+dx*.65),(x-dx,y-dy),
                      (x+dy*.65,y-dx*.65)],"shade"),
                line([(x-dx*.56,y-dy*.56),(x+dx*.67,y+dy*.67)],.85,"glint"),
            ])
        return tuple(leaves)
    shapes = []
    for i in range(count):
        base = .48+i*2*pi/count+rng.uniform(-.28,.28)
        pairs = []
        for j in range(25):
            u = j/24
            a = base + (.95+.22*i)*u + .09*amplitude*sin(phase-5*u+i)
            r = radius*(.27+.73*u) + .32*amplitude*u*sin(phase+i-4*u)
            width = .26 + (radius*.22-i*.17)*sin(pi*u)**1.1
            x,y = cx+r*cos(a),cy+r*sin(a)
            pairs.append(((x-width*sin(a), y+width*cos(a)),
                          (x+width*sin(a), y-width*cos(a)),(x,y)))
        shapes.append(poly([p[0] for p in pairs]+[p[1] for p in reversed(pairs)], "shade"))
        shapes.append(line([p[2] for p in pairs[3:20]], max(.65,radius*.081),"glint"))
    return tuple(shapes)

def plan(spec, role, overrides):
    family = spec["shape_family"]
    if family not in ("crystal","leaf","flowing"):
        raise ValueError(f"unsupported family {family}")
    settings = overrides.get(role, {})
    anchor = settings.get("anchor", ANCHORS.get(role,(24,24)))
    layers = settings.get("layers", {})
    return {"role": role, "family": family, "functional_geometry": role,
            "strategy": "procedural-layered", "silhouette_intent": f"{family} {role}",
            "variant": settings.get("variant","default"), "anchor": anchor, "layers": layers,
            "motif": settings.get("motif"), "animation": settings.get("animation"),
            "constraints": {"static_functional": True, "fixed_hotspot": True, "size": 48}}

def scene(spec, role_plan, input_dir, scale=1., time=0.):
    role = role_plan["role"]
    family = role_plan["family"]
    parts = materialize(role_parts(role,family),family,role,role_plan["variant"])
    layers = [Layer("functional",True,parts)]
    options = role_plan["layers"]
    if role in ("busy","working") or role_plan["animation"]:
        motion = role_plan["animation"] or {}
        t, amplitude, offset, opacity = sample_track(motion,time,role != "busy")
        if role == "busy":
            center,radius,count = (24,24),15,3 if family != "crystal" else 5
        elif role == "working":
            center,radius,count = (35,19),(7.5 if family == "flowing" else 5.4),2
        else:
            center,radius,count = (10.5,13),7.6,2
        if motion.get("effect") == "anchored-plumes":
            if role != "working" or family != "flowing":
                raise ValueError("anchored plumes require a flowing Working role")
            shapes = anchored_plumes(t,amplitude)
        else:
            shapes = effect(family,t,spec["seed"],center,radius,amplitude,count)
        layers.insert(0,Layer("effect",False,shapes,offset=offset,opacity=opacity))
    motif = role_plan["motif"]
    if motif:
        source = (input_dir / motif["file"]).resolve()
        if not source.is_relative_to(input_dir.resolve()) or source.suffix.lower() != ".png":
            raise ValueError("motif must be a PNG inside the configuration directory")
        layers.append(Layer("motif",False,raster=source,center=tuple(motif["position"]),
                            scale=motif["scale"]*spec["style"].get("motif_scale",1),
                            rotation=motif.get("rotation",0),opacity=motif.get("opacity",1),
                            protect_functional=not motif.get("inlay",False)))
    if options.get("effect") is False:
        layers = [layer for layer in layers if layer.id != "effect"]
    if options.get("motif_first"):
        layers.sort(key=lambda layer: layer.id != "motif")
    if "functional_opacity" in options:
        raise ValueError("functional opacity is controlled by the renderer")
    return Scene(tuple(layers), tuple(role_plan["anchor"]), scale)

