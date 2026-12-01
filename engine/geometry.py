"""Role templates and geometry-derived anchors for the universal engine."""
from math import cos, pi, sin

from poc.geometry import dot, line, materialize, poly, role_parts
from poc.model import Shape

CENTER = (24,24)
ANGLES = {"horizontal":0, "vertical":pi/2, "nwse":pi/4, "nesw":-pi/4}

def transform(shapes, fn, width=1):
    return tuple(Shape(s.kind,tuple(fn(x,y) for x,y in s.points),s.color,s.width*width)
                 for s in shapes)

def rotate(shapes, angle):
    c,s = cos(angle),sin(angle)
    return transform(shapes,lambda x,y:(24+c*(x-24)-s*(y-24),24+s*(x-24)+c*(y-24)))

def question():
    return (line([(33,12),(35,9),(40,9),(43,12),(43,16),(40,19),(38,20),(38,23)],4,"ink"),
            line([(33,12),(35,9),(40,9),(43,12),(43,16),(40,19),(38,20),(38,23)],2,"glint"),
            dot(38,27,2,"ink"), dot(38,27,.9,"glint"))

def hand_badge(role):
    if role == "location":
        return (poly([(36,41),(31,33),(30,28),(33,24),(38,23),(42,26),(43,30),(42,34)],"ink"),
                dot(37,30,4.4,"body"),dot(37,29,1.6,"glint"))
    return (dot(37,26,4.2,"ink"),dot(37,25.5,2.5,"glint"),
            poly([(30,38),(31,33),(35,30),(40,30),(43,33),(44,38)],"ink"),
            poly([(32,36),(34,33),(40,33),(42,36)],"body"))

def special(role):
    if role == "handwriting":
        return [poly([(9,41),(14,27),(31,8),(37,7),(41,11),(40,17),(22,34)]),
                poly([(9,41),(16,28),(22,34)],"glint"),
                line([(19,27),(35,11),(38,13)],2,"shade"),dot(15,35,1.1,"ink")]
    if role == "unavailable":
        ring = [(24+15*cos(i*pi/16),24+15*sin(i*pi/16)) for i in range(33)]
        return [line(ring,4.5,"body"),line([(14,14),(34,34)],5,"body"),
                line(ring[:12],1.2,"glint")]
    if role == "move":
        arm = [poly([(21,24),(21,12),(16,12),(24,5),(32,12),(27,12),(27,24)])]
        return [s for i in range(4) for s in rotate(arm,i*pi/2)]
    raise ValueError(role)

def pixelize(role, shapes):
    if role in ("pointer","help","working"):
        return (poly([(7,5),(11,5),(11,9),(15,9),(15,13),(19,13),(19,17),(23,17),
                      (23,21),(31,21),(31,25),(23,25),(23,29),(27,29),(27,35),
                      (31,35),(31,41),(23,41),(23,37),(19,37),(19,31),(15,31),
                      (15,35),(11,35),(11,39),(7,39)]),
                poly([(10,9),(12,9),(12,13),(16,13),(16,17),(20,17),(20,21),
                      (23,21),(23,23),(10,23)],"glint"))
    if role == "precision":
        return tuple(poly(points) for points in (
            [(23,7),(26,7),(26,19),(23,19)],[(23,29),(26,29),(26,41),(23,41)],
            [(7,23),(19,23),(19,26),(7,26)],[(29,23),(41,23),(41,26),(29,26)]))
    if role == "text":
        return (poly([(12,6),(36,6),(36,10),(27,10),(27,38),(36,38),(36,42),
                      (12,42),(12,38),(21,38),(21,10),(12,10)]),
                line([(14,8),(24,8),(24,38)],1,"glint"))
    return transform(shapes,lambda x,y:(round(x/2)*2,round(y/2)*2))

def builtin_geometry(role, family, variant):
    geometry = family.geometry
    supported = ("crystal","leaf","flowing","pixel")
    if geometry not in supported:
        raise ValueError(f"geometry adapter unavailable: {geometry}")
    base = "crystal" if geometry=="pixel" else geometry
    variant_role = {"help":"pointer","location":"link","person":"link"}.get(role.id,role.id)
    if role.axis:
        pieces = rotate(materialize(role_parts("resize_horizontal",base),base,"resize_horizontal",variant),
                        ANGLES[role.axis])
    elif role.id in ("handwriting","unavailable","move"):
        pieces = materialize(special(role.id),base,role.id,variant)
    else:
        pieces = materialize(role_parts(variant_role,base),base,variant_role,variant)
    if geometry == "pixel":
        pieces = pixelize(role.id,pieces)
    if role.id=="help" or (role.id=="working" and base!="flowing"):
        factor = .86 if role.id=="help" else .93
        pieces = transform(pieces,lambda x,y:(6+(x-6)*factor,6+(y-6)*factor),factor)
    if role.id in ("location","person"):
        pieces = transform(pieces,lambda x,y:(7+(x-8)*.68,6+(y-5)*.80),.8)
    if role.anchor=="center":
        anchor = CENTER
    elif role.id=="handwriting":
        anchor = max(pieces[0].points,key=lambda p:p[1]-p[0])
    else:
        anchor = min(pieces[0].points,key=lambda p:(p[1],p[0]))
    badge = transform(question(),lambda x,y:(x-2,y)) if role.id=="help" else hand_badge(role.id) if role.id in ("location","person") else ()
    return tuple(pieces),tuple(badge),anchor


GEOMETRY_ADAPTERS = {name:builtin_geometry for name in ("crystal","leaf","flowing","pixel")}

def register_geometry(name, factory):
    if name in GEOMETRY_ADAPTERS or not callable(factory):
        raise ValueError("duplicate or invalid geometry adapter")
    GEOMETRY_ADAPTERS[name] = factory

def geometry(role, family, variant):
    try:
        factory = GEOMETRY_ADAPTERS[family.geometry]
    except KeyError:
        raise ValueError(f"no geometry adapter for {family.geometry}") from None
    return factory(role,family,variant)