"""Layer transforms, relative attachments, and constraints."""
from dataclasses import replace
from math import cos, isfinite, radians, sin

from engine.geometry import transform
from engine.render import merge
from .motion import BEHAVIORS
from .spec import channels

class ConstraintError(ValueError):
    def __init__(self, rule, layer, detail):
        self.rule,self.layer,self.detail=rule,layer,detail
        super().__init__(f"{rule} [{layer}]: {detail}")

def point(value):
    if len(value)!=2 or any(type(v) not in (int,float) or not isfinite(v) for v in value):
        raise ValueError("expected a local coordinate pair")
    return tuple(value)

def states_for(spec,scene):
    nodes = {node.layer.id:node for node in scene.nodes}
    tracks = spec.tracks()
    attachments = spec.data.get("attachments",{})
    locked = {node.layer.id for node in scene.nodes if node.layer.functional}
    locked.update(spec.data.get("locked_layers",()))
    locked.update(spec.data.get("functional_layers",()))
    for name in set(tracks)|set(locked)|set(attachments):
        if name not in nodes:
            raise ConstraintError("unknown_layer",name,"track, lock or attachment target missing")
    for name in locked:
        if name in tracks or name in attachments:
            raise ConstraintError("transform_lock",name,"functional or explicitly locked")
    for name, instructions in tracks.items():
        layer=nodes[name].layer
        kind="raster" if layer.raster else "vector" if layer.shapes else "group"
        for track in instructions:
            if "behavior" in track and kind not in BEHAVIORS[track["behavior"]].layer_types:
                raise ConstraintError("unsupported_layer_type",name,kind)
    for name in locked:
        parent = nodes[name].parent
        seen = {name}
        while parent:
            if parent in seen or parent not in nodes:
                raise ConstraintError("attachment_graph",name,"invalid parent")
            if parent in tracks or parent in attachments:
                raise ConstraintError("transform_lock",name,"animated ancestor")
            seen.add(parent)
            parent = nodes[parent].parent
    variants=spec.data.get("variants",{})
    for name,values in variants.items():
        if name not in nodes or not values or any(v not in nodes or nodes[v].visible or nodes[v].layer.functional for v in values):
            raise ConstraintError("variant_bounds",name,"variants must refer to hidden decorative layers")
    for name,attachment in attachments.items():
        parent=attachment["parent"]
        if parent not in nodes:
            raise ConstraintError("attachment_graph",name,"missing attachment parent")
        declared=attachment.get("anchor")
        if declared and declared not in nodes[parent].attachments:
            raise ConstraintError("attachment_graph",name,"missing named anchor")
    return tracks

def pose(spec,scene,phase,tracks):
    if spec.data.get("loop")=="pingpong":
        phase=1-abs(1-2*phase)
    seed=spec.data.get("seed",0)
    attached=spec.data.get("attachments",{})
    nodes={node.layer.id:node for node in scene.nodes}
    cache={}
    active=set()

    def resolve(name):
        if name in cache:
            return cache[name]
        if name in active or name not in nodes:
            raise ConstraintError("attachment_graph",name,"cyclic or unknown parent")
        active.add(name)
        node=nodes[name]
        layer=node.layer
        settings={"x":0.,"y":0.,"rotation":0.,"scale":1.,"opacity":1.,"visible":True}
        for track in tracks.get(name,()):
            value=channels(track,phase,seed)
            for key,val in value.items():
                if key in ("x","y","rotation"):
                    settings[key]+=val
                elif key in ("scale","opacity"):
                    settings[key]*=val
                else:
                    settings[key]=val
        if not .1<=settings["scale"]<=4 or not 0<=settings["opacity"]<=1:
            raise ConstraintError("parameter_bounds",name,"scale or opacity out of bounds")
        variants=spec.data.get("variants",{}).get(name)
        if "variant" in settings:
            index=int(settings["variant"])
            if not variants or index!=settings["variant"] or not 0<=index<len(variants):
                raise ConstraintError("variant_bounds",name,"unknown sprite variant")
            layer=replace(layer,shapes=nodes[variants[index]].layer.shapes,raster=nodes[variants[index]].layer.raster)
        attachment=attached.get(name)
        parent=attachment["parent"] if attachment else node.parent
        pivot=point(layer.center)
        scale=settings["scale"]
        angle=settings["rotation"]
        offset=tuple(a+b for a,b in zip(layer.offset,(settings["x"],settings["y"])))
        source=tuple(settings.get("shapes",layer.shapes))
        c,s=cos(radians(angle)),sin(radians(angle))
        local = (lambda x,y:(x+offset[0],y+offset[1])) if angle==0 and scale==1 else (
             lambda x,y:(pivot[0]+scale*(c*(x-pivot[0])-s*(y-pivot[1]))+offset[0],
                         pivot[1]+scale*(s*(x-pivot[0])+c*(y-pivot[1]))+offset[1]))
        opacity=layer.opacity*settings["opacity"]
        visible=node.visible and bool(settings["visible"])
        style=node.style
        world=local
        if parent:
            host, host_map, host_angle, host_scale=resolve(parent)
            if attachment:
                anchor=attachment.get("anchor")
                to=nodes[parent].attachments[anchor] if anchor else attachment.get("point",(24,24))
                origin=attachment.get("local",pivot)
                shift=tuple(a-b for a,b in zip(point(to),point(origin)))
            else:
                shift=(0,0)
            def world(x,y):
                u,v=local(x,y)
                return host_map(u+shift[0],v+shift[1])
            scale*=host_scale
            angle+=host_angle
            opacity*=host.layer.opacity
            visible=visible and host.visible
            style=merge(host.style,style)
        changed=parent or offset!=(0,0) or settings["scale"]!=1 or settings["rotation"]!=0
        layer=replace(layer,shapes=transform(source,world,scale) if changed else source,
                      center=world(*pivot) if changed else pivot,scale=layer.scale*scale,
                      rotation=layer.rotation-angle,offset=(0,0),opacity=opacity)
        out=replace(node,layer=layer,parent=None,visible=visible,style=style)
        cache[name]=out,world,angle,scale
        active.remove(name)
        return cache[name]
    # Resolve now, so per-layer closures retain their own resolve() call scope.
    return replace(scene,nodes=tuple(resolve(node.layer.id)[0] for node in scene.nodes))

