"""Serializable continuous timeline and DWORD playback profile."""
from copy import deepcopy
from dataclasses import dataclass
from math import cos, isfinite, pi

from engine.contracts import ROLES
from .motion import BEHAVIORS, PRESETS, parameters

CHANNELS = {"x","y","rotation","scale","opacity","visible","variant"}
EASINGS = {"linear","ease-in","ease-out","ease-in-out","sine","step"}

@dataclass(frozen=True)
class AnimationSpec:
    data: dict

    @classmethod
    def from_dict(cls, data):
        if data["schema_version"]!=1 or data["role"] not in ROLES or not data["id"] or not data["base_revision"]:
            raise ValueError("invalid animation identity")
        if data.get("loop","repeat") not in ("repeat","pingpong"):
            raise ValueError("invalid loop mode")
        if data.get("profile","dword48")!="dword48":
            raise ValueError("unsupported playback profile")
        ticks = data.get("duration_jiffies",72)
        count = data.get("sampling",{}).get("frames",12)
        if type(ticks) is not int or not 1<=ticks<=1800 or type(count) is not int or not 1<=count<=60:
            raise ValueError("invalid duration or physical frame count")
        result = cls(deepcopy(data))
        result.schedule()
        for layer,tracks in result.tracks().items():
            for track in tracks:
                if track.get("speed",1)<=0 or not all(isfinite(track.get(k,v)) for k,v in (("speed",1),("phase",0))):
                    raise ValueError(f"{layer}: invalid track phase or speed")
                if "behavior" in track:
                    behavior = BEHAVIORS.get(track["behavior"])
                    if not behavior:
                        raise ValueError(f"unknown motion behavior {track['behavior']}")
                    parameters(behavior,track.get("parameters",{}))
                else:
                    keys = track["keyframes"]
                    if (track["property"] not in CHANNELS or len(keys)<2
                        or any(not 0<=key[0]<=1 or not isfinite(key[1]) for key in keys)
                        or any(a[0]>=b[0] for a,b in zip(keys,keys[1:]))
                        or track.get("easing","linear") not in EASINGS):
                        raise ValueError("invalid keyframes")
                    if track["property"] in ("visible","variant") and track.get("easing")!="step":
                        raise ValueError("discrete tracks require step easing")
        return result

    def to_dict(self):
        return deepcopy(self.data)

    def tracks(self):
        return {layer:[item for track in tracks for item in expand(track)]
                for layer,tracks in self.data.get("tracks",{}).items()}

    def schedule(self):
        n = self.data.get("sampling",{}).get("frames",12)
        total = self.data.get("duration_jiffies",72)
        sampling = self.data.get("sampling",{})
        seq = tuple(sampling.get("sequence",range(n)))
        if not 1<=len(seq)<=120 or any(type(i) is not int or not 0<=i<n for i in seq):
            raise ValueError("invalid playback sequence")
        rates = sampling.get("rates")
        if rates is None:
            rates = [round(total*(i+1)/len(seq))-round(total*i/len(seq)) for i in range(len(seq))]
        if len(rates)!=len(seq) or any(type(r) is not int or r<=0 for r in rates) or sum(rates)!=total:
            raise ValueError("invalid step delays")
        # Sample at each physical frame's phase; matching natural playback tracks actual timing.
        if seq==tuple(range(n)):
            starts=[sum(rates[:i])/total for i in range(n)]
        else:
            starts=[i/n for i in range(n)]
        return starts,tuple(zip(seq,rates,strict=True))

def expand(track):
    if "preset" not in track:
        return [track]
    try:
        template = PRESETS[track["preset"]]
    except KeyError:
        raise ValueError(f"unknown motion preset {track['preset']}") from None
    overrides = track.get("overrides",{})
    if set(overrides)-{part["behavior"] for part in template}:
        raise ValueError("parameter override does not target a preset behavior")
    return [{**item,"parameters":{**item.get("parameters",{}),**overrides.get(item["behavior"],{})},
             **{key:track[key] for key in ("phase","speed") if key in track}}
            for item in template]

def eased(t,style):
    if style=="step":
        return 0
    if style=="ease-in":
        return t*t
    if style=="ease-out":
        return 1-(1-t)**2
    if style=="ease-in-out":
        return t*t*(3-2*t)
    if style=="sine":
        return (1-cos(pi*t))/2
    return t

def channels(track,phase,seed):
    t = (phase*track.get("speed",1)+track.get("phase",0))%1
    if "behavior" in track:
        b=BEHAVIORS[track["behavior"]]
        return b.evaluate(t,parameters(b,track.get("parameters",{})),seed)
    if phase==1 and t==0:
        t=1
    keys=track["keyframes"]
    value=keys[-1][1]
    if t<=keys[0][0]:
        value=keys[0][1]
    else:
        for (a,x),(b,y) in zip(keys,keys[1:]):
            if t<b:
                value=x+(y-x)*eased((t-a)/(b-a),track.get("easing","linear"))
                break
    return {track["property"]:value}

