"""Author the review configurations. Core animation does not import this module."""
from pathlib import Path
from math import cos,sin,pi
from poc.pipeline import write_json

def shape(kind,points,color,width=1):
    return {"kind":kind,"points":points,"color":color,"width":width}

def diamond(x,y,r,color):
    return shape("polygon",[(x,y-r),(x+r,y),(x,y+r),(x-r,y)],color)

def layer(name,x,y,*shapes):
    return {"id":name,"center":[x,y],"shapes":shapes}

def create(family,role):
    busy=role=="busy"
    x,y=(24,12) if busy else (36,13)
    spec={"schema_version":1,"id":f"{family}-{role}","role":role,"base_revision":"r1",
          "duration_jiffies":72,"loop":"repeat","profile":"dword48","sampling":{"frames":12},
          "functional_layers":["functional"],"constraints":{"protected_radius":2,"allow_hold":True}}
    tracks={}
    nodes=[]
    if family=="midnight-smoke" and role=="working":
        return {**spec,"tracks":{"motion":[{"behavior":"authored-plumes","phase":.12,
                                            "parameters":{"amplitude":2.4}}]}}
    if family=="crystal":
        nodes=[layer("facet",x,y,diamond(x,y,4,"shade"),diamond(x-1,y-1,2,"glint"))]
        tracks["facet"]=[{"preset":"faceted-swing"}] if role=="link" else [
            {"behavior":"orbit","parameters":{"radius_x":8 if busy else 2,"radius_y":3}},
            {"behavior":"oscillate","parameters":{"degrees":25,"y":0}}]
    elif family=="maple-leaf":
        centers=[(24+12*cos(i*pi/2),24+12*sin(i*pi/2)) for i in range(4)] if busy else [(x,y)]
        for i,(u,v) in enumerate(centers):
            name=f"leaf{i}"
            nodes.append(layer(name,u,v,shape("polygon",[(u-4,v+2),(u-1,v-4),(u+5,v-5),(u+4,v+1),(u,v+4)],"shade"),
                               shape("line",[(u-3,v+3),(u+3,v-3)],"glint",1.2)))
            tracks[name]=[{"preset":"faceted-swing","phase":i/4}] if busy else [
                {"preset":"leaf-drift","overrides":{"path-follow":{"points":[[0,0],[-2,1],[2,2]]}}}]
        if role=="link":
            nodes.append(layer("spark",x,y,shape("dot",[(x,y)],"glint",1)))
            spec["attachments"]={"spark":{"parent":"leaf0","point":[40,8],"local":[36,13]}}
    elif family=="midnight-smoke":
        x,y=(14,12) if busy else (32,14)
        nodes=[layer("ribbon",x+4,y,shape("line",[(x,y+3),(x+4,y-2),(x+7,y),(x+9,y-4)],"shade",3),
                     shape("line",[(x,y+2),(x+3,y-1),(x+7,y-1)],"glint",1.2))]
        tracks["ribbon"]=[{"preset":"ribbon-breathe"},{"behavior":"path-follow",
                               "parameters":{"points":[[0,0],[-2,2],[1,4]]}}]
        if busy:
            nodes.append(layer("second",24,36,shape("line",[(17,34),(20,38),(26,39),(31,34)],"shade",3),
                               shape("line",[(20,37),(25,38),(29,36)],"glint")))
            tracks["second"]=[{"preset":"ribbon-breathe","phase":.4}]
    else:
        for i in range(3):
            u,v=(20 if busy else 32)+i*5,12 if busy else 15
            name=f"pixel{i}"
            tile=shape("polygon",[(u-2,v-2),(u+2,v-2),(u+2,v+2),(u-2,v+2)],"glint" if i==1 else "shade")
            nodes.append(layer(name,u,v,tile))
            tracks[name]=[{"property":"y","easing":"step","phase":i/3,
                           "keyframes":[[0,0],[.25,-3],[.5,-5],[.75,-3],[1,0]]},
                          {"property":"opacity","easing":"step","phase":i/3,
                           "keyframes":[[0,.45],[.25,1],[.75,.7],[1,.45]]}]
    return {**spec,"decorations":nodes,"tracks":tracks,"hidden_layers":["motion"] if role!="link" else []}

def make():
    directory=Path(__file__).resolve().parent/"samples"
    directory.mkdir(exist_ok=True)
    for family in ("crystal","maple-leaf","midnight-smoke","arcade-signal"):
        for role in ("busy","working","link"):
            write_json(directory/f"{family}-{role}.json",create(family,role))
    write_json(directory/"crystal-precision-extension.json",{"schema_version":1,"id":"precision-extension",
               "role":"precision","base_revision":"r1","duration_jiffies":42,"sampling":{"frames":7},
               "decorations":[layer("accent",34,11,diamond(34,11,3,"glint"))],
               "tracks":{"accent":[{"preset":"faceted-swing"}]}})

if __name__=="__main__":
    make()

