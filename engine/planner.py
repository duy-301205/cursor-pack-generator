"""Rule planner and replaceable boundary for future planner implementations."""
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import re
from typing import Protocol

from poc.concept import analyze_png
from poc.geometry import effect, dot, line, poly
from poc.model import Layer
from poc.motion import sample_track
from poc.refinement import anchored_plumes

from .assets import load_asset
from .contracts import FAMILIES, ROLES
from .geometry import geometry, transform
from .render import DEFAULTS, merge
from .scene import Node, Scene

class Planner(Protocol):
    def compile(self,concept:dict,root:Path,roles:tuple[str,...])->tuple[dict,dict]: ...

class RulePlanner:
    def compile(self,concept,root,roles):
        slug = concept.get("slug")
        if concept.get("schema_version")!=2 or not isinstance(slug,str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}",slug):
            raise ValueError("expected v2 concept with a safe slug")
        family = FAMILIES.get(concept.get("family"))
        if not family:
            raise ValueError("choose a registered shape family")
        preferences = concept.get("preferences",{})
        if preferences.get("animation","subtle") not in ("none","subtle","expressive"):
            raise ValueError("invalid motion preference")
        detail = preferences.get("detail","medium")
        if detail not in ("low","medium","high"):
            raise ValueError("invalid detail preference")
        if preferences.get("style","natural") not in ("natural","crisp","soft"):
            raise ValueError("invalid style preference")
        preset = {"natural":{"outline":1.1,"highlight":.9},"crisp":{"outline":1.25,"highlight":.96},
                  "soft":{"outline":.92,"highlight":.72}}[preferences.get("style","natural")]
        asset_records = {}
        assets = {}
        for id_, entry in concept.get("assets",{}).items():
            asset = load_asset(root,entry)
            assets[id_] = asset
            record = {"file":asset.path.relative_to(root.resolve()).as_posix(),"kind":asset.kind,
                      "sha256":asset.sha256,"size":asset.size,"source":asset.source}
            if asset.path.suffix.lower()==".png":
                record["analysis"] = analyze_png(asset.path)
            asset_records[id_] = record
        overrides = concept.get("roles",{})
        if set(overrides)-ROLES.keys():
            raise ValueError("unknown role override")
        style = merge(DEFAULTS,preset,family.style)
        primary = next((record for record in asset_records.values()
                        if record["kind"]=="decorative" and "analysis" in record),None)
        if primary and preferences.get("derive_palette") and "body" not in concept.get("style",{}).get("palette",{}):
            style = merge(style,{"palette":{"body":primary["analysis"]["dominant_colors"][0]}})
        style = merge(style,concept.get("style",{}))
        if not .25 <= style["visual_weight"] <= 4 or not 0 <= style["detail_density"] <= 1:
            raise ValueError("invalid visual style range")
        spec = {"schema_version":2,"slug":slug,"name":concept["name"],
                "description":concept.get("description",""),"family":family.id,
                "style":style,"preferences":preferences,"assets":asset_records,
                "seed":concept.get("seed",int(sha256(slug.encode()).hexdigest()[:8],16)),
                "provenance":{"description":"user_provided_metadata_only","family":"user_provided",
                              "style":"family_preset_and_user_override","assets":"user_provided",
                              "image_attributes":"extracted_from_image","role_defaults":"rule_inferred"}}
        plans = {}
        for role_id in roles:
            contract = ROLES[role_id]
            override = overrides.get(role_id,{})
            selected = FAMILIES.get(override.get("family",family.id))
            if not selected or role_id not in selected.roles or contract.anchor not in selected.anchors:
                raise ValueError(f"{role_id}: unsupported by family; choose another family or custom art")
            variant = override.get("variant","slender" if detail=="low" and role_id in ("pointer","text") else "default")
            strategy = override.get("strategy","hybrid" if override.get("motif") else
                                    "custom" if override.get("functional_asset") else "procedural")
            if variant not in selected.variants or strategy not in selected.strategies or strategy not in contract.strategies:
                raise ValueError(f"{role_id}: unsupported strategy or variant")
            motif = override.get("motif")
            if not motif and role_id=="link" and strategy=="procedural" and "strategy" not in override:
                choice = next((name for name,asset in assets.items() if asset.kind=="decorative"),None)
                if choice:
                    motif = {"asset":choice,"position":[28,31],"size":7,"inlay":True}
                    strategy = "hybrid"
            if strategy not in selected.strategies:
                raise ValueError(f"{role_id}: unsupported automatic motif strategy")
            if motif and strategy != "hybrid":
                raise ValueError("motif requires hybrid strategy")
            if override.get("functional_asset") and strategy!="custom":
                raise ValueError("functional asset requires custom strategy")
            if strategy=="custom":
                asset = assets.get(override.get("functional_asset"))
                if not asset or asset.kind!="functional" or "anchor" not in override:
                    raise ValueError("custom functional artwork requires a functional asset and explicit hotspot")
            if strategy=="hybrid" and not motif:
                raise ValueError("hybrid strategy requires a motif")
            if motif:
                asset = assets.get(motif["asset"])
                if not asset or asset.kind not in ("decorative","texture","character-part"):
                    raise ValueError("invalid decorative motif")
                if asset.path.suffix[1:].lower() not in selected.motif_types:
                    raise ValueError("asset format unsupported by shape family")
            motion = override.get("motion",{})
            requested = preferences.get("animation","subtle")!="none"
            animated = contract.animated and role_id in selected.animation_capabilities
            if motion and not animated:
                raise ValueError("motion unsupported by role or family")
            if animated and (requested or motion) and (role_id in ("working","busy") or motion):
                motion = {"preset":"flow","amplitude":1.7 if preferences.get("animation")!="expressive" else 2.4,**motion}
            style_for_role = (style if selected.id==family.id else
                              merge(DEFAULTS,preset,selected.style,concept.get("style",{})))
            plans[role_id] = {"schema_version":2,"id":role_id,"family":selected.id,"strategy":strategy,
                              "variant":variant,"style":merge(style_for_role,override.get("style",{})),
                              "components":contract.components,"anchor_semantics":contract.anchor,
                              "anchor_override":override.get("anchor"),"hotspot_rule":contract.hotspot_rule,
                              "motion":motion,"motif":motif,"functional_asset":override.get("functional_asset"),
                              "layers":override.get("layers",{}),"groups":override.get("groups",{}),"constraints":asdict(contract),
                              "decorative_components":tuple(x for x in ("badge" if role_id in ("help","location","person") else None,
                                                                       "motion" if motion else None,
                                                                       "motif" if motif else None) if x),
                              "source":"custom_override" if override else "rule_inferred"}
        return spec,plans

def asset_record(spec,root,asset_id):
    record = spec["assets"][asset_id]
    asset = load_asset(root,record)
    if asset.sha256!=record["sha256"]:
        raise ValueError(f"asset changed after planning: {asset_id}")
    return asset

def asset_layer(asset,id_,functional,position,size,rotation=0,opacity=1,protect=True):
    from math import cos,radians,sin
    scale = size/max(asset.size)
    position = tuple(position)
    if asset.shapes:
        rad = radians(rotation)
        c,s = cos(rad),sin(rad)
        w,h = (d/2 for d in asset.size)
        placed = transform(asset.shapes,lambda x,y:(position[0]+scale*((x-w)*c+(y-h)*s),
                                                    position[1]+scale*((x-w)*s+(y-h)*c)),scale)
        return Layer(id_,functional,placed,opacity=opacity,protect_functional=protect)
    return Layer(id_,functional,raster=asset.path,center=position,scale=scale,rotation=rotation,
                 opacity=opacity,protect_functional=protect)

def botanical_fx(role,t):
    from math import cos,pi,sin
    if role=="busy":
        # Orbiting leaves around a stable seed, legible as a load marker in frame zero.
        leaves = []
        for i in range(4):
            a = 2*pi*(t+i/4)
            dx,dy = cos(a),sin(a)
            x,y = 24+12.5*dx,24+12.5*dy
            leaves.extend([poly([(x+5*dx,y+5*dy),(x-3*dy,y+3*dx),(x-5*dx,y-5*dy),
                                 (x+3*dy,y-3*dx)],"shade"),
                           line([(x-3*dx,y-3*dy),(x+4*dx,y+4*dy)],1.15)])
        return tuple(leaves)
    return (line([(32,27),(37,24),(41,18)],2,"ink"),
            poly([(38,22),(38,15+1.5*sin(t*2*pi)),(42,12),(42,19)],"shade"),
            line([(38,22),(42,15)],1),
            poly([(39,22),(42,20),(42,25),(41,27)],"glint"))

def soften(shapes):
    from dataclasses import replace
    softened = []
    for shape in shapes:
        if shape.kind != "polygon":
            softened.append(shape)
            continue
        points = shape.points
        corners = tuple((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
                        for a,b in zip(points,points[1:]+points[:1])
                        for t in (.12,.88))
        softened.append(replace(shape,points=corners))
    return tuple(softened)

def build_scene(spec,plan,root,time=0):
    role = ROLES[plan["id"]]
    family = FAMILIES[plan["family"]]
    shapes,badge,anchor = geometry(role,family,plan["variant"])
    if plan["style"]["corner_style"] not in ("family","angular","soft"):
        raise ValueError("unsupported corner style")
    if plan["style"]["corner_style"]=="soft" and role.anchor=="center":
        shapes = soften(shapes)
    if plan["style"]["detail_density"]<.4:
        shapes = tuple(s for s in shapes if s.color!="glint")
    if plan["anchor_override"] is not None:
        anchor = tuple(plan["anchor_override"])
    if plan["strategy"]=="custom":
        functional = asset_layer(asset_record(spec,root,plan["functional_asset"]),"functional",True,(24,24),38)
    else:
        functional = Layer("functional",True,shapes)
    nodes = [Node(functional,attachments={"select":anchor})]
    if badge:
        nodes.append(Node(Layer("semantic-badge",False,badge),attachments={"fixed":True}))
    motion = plan["motion"]
    if role.id in ("busy","working") or motion:
        phase,amp,offset,opacity = sample_track(motion,time,role.id!="busy")
        if family.geometry=="leaf" and role.id in ("busy","working"):
            decoration = botanical_fx(role.id,phase)
        elif family.geometry=="flowing" and role.id=="working":
            decoration = anchored_plumes(phase,amp)
        elif family.geometry=="pixel" and role.id in ("busy","working"):
            i = int((phase%1)*4)
            points = [(14,14),(34,14),(34,34),(14,34)] if role.id=="busy" else [(34,11),(41,11),(41,18),(34,18)]
            decoration = tuple(poly([(x-2,y-2),(x+2,y-2),(x+2,y+2),(x-2,y+2)],
                                    "glint" if j==i else "shade") for j,(x,y) in enumerate(points))
        else:
            center,radius,count = ((24,24),14,4) if role.id=="busy" else ((34,16),4.1,2) if role.id=="working" else ((10,12),5,2)
            decoration = effect("crystal" if family.geometry=="pixel" else family.geometry,
                                phase,spec["seed"],center,radius,amp,count)
        nodes.insert(0,Node(Layer("motion",False,decoration,offset=offset,opacity=opacity)))
    if plan["motif"]:
        motif = plan["motif"]
        layer = asset_layer(asset_record(spec,root,motif["asset"]),"motif",False,
                            motif.get("position",(28,31)),motif.get("size",7),motif.get("rotation",0),
                            motif.get("opacity",1),not motif.get("inlay",False))
        nodes.append(Node(layer,mask="inside:functional" if motif.get("inlay") else None))
    if plan["style"]["texture"]:
        texture = asset_record(spec,root,plan["style"]["texture"])
        if texture.kind!="texture":
            raise ValueError("texture slot requires a texture asset")
        layer = asset_layer(texture,"texture",False,(24,24),32,opacity=.25,protect=False)
        nodes.append(Node(layer,mask="inside:functional"))
    groups = plan["groups"]
    if set(groups) & {node.layer.id for node in nodes}:
        raise ValueError("group shadows a stable layer ID")
    group_nodes = [Node(Layer(id_,False,offset=tuple(values.get("offset",(0,0))),
                              opacity=values.get("opacity",1)),parent=values.get("parent"),
                        visible=values.get("visible",True),style=values.get("style",{}))
                   for id_,values in groups.items()]
    edits = plan["layers"]
    if set(edits)-{node.layer.id for node in nodes}:
        raise ValueError("unknown layer override")
    from dataclasses import replace
    updated = []
    for node in nodes:
        change = edits.get(node.layer.id,{})
        if set(change)-{"visible","opacity","style","mask","parent","offset","order"}:
            raise ValueError("unsupported layer override property")
        offset = tuple(change.get("offset",node.layer.offset))
        if node.layer.functional and (not change.get("visible",True) or
           change.get("opacity",1)!=1 or change.get("mask") or change.get("parent") or
           offset!=node.layer.offset):
            raise ValueError("functional visibility, opacity and geometry are controlled by role plan")
        updated.append(replace(node,visible=change.get("visible",True),style=change.get("style",{}),
                               mask=change.get("mask",node.mask),parent=change.get("parent",node.parent),
                               layer=replace(node.layer,opacity=change.get("opacity",node.layer.opacity),
                                             offset=offset)))
    updated.sort(key=lambda item:edits.get(item.layer.id,{}).get("order",0))
    return Scene(role.id,tuple(group_nodes+updated),anchor,role.anchor)

