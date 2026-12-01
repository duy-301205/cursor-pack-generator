"""Registered scalar channels and procedural geometry evaluators."""
from dataclasses import dataclass
from math import cos, floor, hypot, isfinite, pi, sin
from typing import Callable

@dataclass(frozen=True)
class Behavior:
    channels: tuple[str,...]
    parameters: dict
    evaluate: Callable
    layer_types: tuple[str,...] = ("vector","raster","group")
    loop: str = "periodic"
    constraints: str = "subject to layer locks, overlap and canvas bounds"
    seed: str = "unused"

BEHAVIORS: dict[str,Behavior] = {}

def register(name, behavior):
    if name in BEHAVIORS or not callable(behavior.evaluate):
        raise ValueError("duplicate or invalid motion behavior")
    BEHAVIORS[name] = behavior

def fields(**entries):
    return {key:{"default":v,"minimum":lo,"maximum":hi} for key,(v,lo,hi) in entries.items()}

def orbit(t,p,_):
    a = 2*pi*t*p["direction"]
    return {"x":p["radius_x"]*cos(a),"y":p["radius_y"]*sin(a)}

def oscillation(t,p,_):
    wave = sin(2*pi*t*p["direction"])
    return {"x":p["x"]*wave,"y":p["y"]*wave,"rotation":p["degrees"]*wave}

def rotation(t,p,_):
    return {"rotation":360*(t%1)*p["turns"]}

def pulse(t,p,_):
    v = (1-cos(2*pi*t))/2
    return {"scale":1+p["scale"]*v,"opacity":1-p["fade"]*v}

def bounce(t,p,_):
    return {"y":-p["height"]*abs(sin(pi*t)),"scale":1+p["squash"]*abs(sin(pi*t))}

def path_follow(t,p,_):
    v = (1-cos(2*pi*t))/2 if p["pingpong"] else t%1
    points = p["points"]
    distances = [hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(points,points[1:])]
    cursor = v*sum(distances)
    for a,b,length in zip(points,points[1:],distances):
        if length and cursor<=length:
            u=cursor/length
            return dict(zip(("x","y"),(x+(y-x)*u for x,y in zip(a,b))))
        cursor -= length
    return dict(zip(("x","y"),points[-1]))

register("orbit",Behavior(("x","y"),fields(radius_x=(3,-16,16),radius_y=(3,-16,16),direction=(1,-1,1)),orbit))
register("oscillate",Behavior(("x","y","rotation"),fields(x=(0,-16,16),y=(2,-16,16),degrees=(0,-60,60),direction=(1,-1,1)),oscillation))
register("rotate",Behavior(("rotation",),fields(turns=(1,-3,3)),rotation,loop="closed for integer turns"))
register("pulse",Behavior(("scale","opacity"),fields(scale=(.2,-.6,1),fade=(.25,0,1)),pulse))
register("bounce",Behavior(("y","scale"),fields(height=(3,0,12),squash=(0,-.5,.5)),bounce))
register("path-follow",Behavior(("x","y"),{
    "points":{"default":[[0,0],[2,-3],[4,0]],"type":"points"},
    "pingpong":{"default":True,"type":"boolean"}},path_follow,loop="pingpong or closed path"))

PRESETS = {
    "faceted-swing": [{"behavior":"oscillate","parameters":{"degrees":16,"y":1}},
                      {"behavior":"pulse","parameters":{"scale":.1,"fade":.15}}],
    "leaf-drift": [{"behavior":"path-follow","parameters":{"points":[[0,0],[-1,-3],[1,-5]]}},
                   {"behavior":"oscillate","parameters":{"degrees":14,"y":0}}],
    "ribbon-breathe": [{"behavior":"oscillate","parameters":{"x":.8,"y":1.4,"degrees":7}},
                       {"behavior":"pulse","parameters":{"scale":.14,"fade":.12}}],
    "pixel-hop": [{"behavior":"bounce","parameters":{"height":3}},
                  {"behavior":"pulse","parameters":{"scale":0,"fade":.35}}],
    "satellite": [{"behavior":"orbit","parameters":{"radius_x":2,"radius_y":2}}],
}

def parameters(behavior, supplied):
    if set(supplied)-behavior.parameters.keys():
        raise ValueError("unknown behavior parameter")
    result = {}
    for key, field in behavior.parameters.items():
        value = supplied.get(key,field["default"])
        kind = field.get("type","number")
        if kind=="number":
            ok = type(value) in (int,float) and isfinite(value) and field["minimum"]<=value<=field["maximum"]
        elif kind=="boolean":
            ok = type(value) is bool
        else:
            ok = (isinstance(value,(tuple,list)) and 2<=len(value)<=24
                  and all(len(p)==2 and all(type(v) in (int,float) and isfinite(v) and abs(v)<=24 for v in p)
                          for p in value))
        if not ok:
            raise ValueError(f"invalid motion parameter {key}")
        result[key] = value
    return result

def metadata():
    return {"behaviors":{name:{k:v for k,v in vars(value).items() if k!="evaluate"}
                         for name,value in BEHAVIORS.items()},"presets":PRESETS}

