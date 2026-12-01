"""Pixel-center mapping shared by custom and procedural roles."""
from math import floor, isfinite

def map_hotspot(anchor, scale):
    if len(anchor)!=2 or not all(isfinite(value) for value in anchor) or not .5 <= scale <= 2:
        raise ValueError("invalid anchor")
    # Source integer coordinates denote pixel centers; ties round toward +infinity.
    pixel = tuple(floor(24+(coordinate-24)*scale+.5) for coordinate in anchor)
    if not all(0 <= coordinate < 48 for coordinate in pixel):
        raise ValueError(f"hotspot outside canvas: {pixel}")
    return pixel

def validate_hotspot(hotspot, mask, semantics):
    if semantics != "tip":
        return
    x,y = hotspot
    neighborhood = mask.crop((max(0,x-1),max(0,y-1),min(48,x+2),min(48,y+2)))
    if neighborhood.getextrema()[1] < 96:
        raise ValueError("tip hotspot misses functional geometry")

