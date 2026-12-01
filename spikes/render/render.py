"""Original geometric sketches, rendered to real 48px assets."""
from math import cos, pi, sin
from pathlib import Path
import sys
from PIL import Image, ImageDraw
from PIL.Image import Resampling

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ani"))
from encode import encode
from decode import decode

SCALE = 4
OUT = ROOT / "out"

def canvas():
    image = Image.new("RGBA", (48 * SCALE,) * 2)
    return image, ImageDraw.Draw(image)

def polygon(draw, points, color):
    draw.polygon([(round(x * SCALE), round(y * SCALE)) for x, y in points], fill=color)

def line(draw, points, color, width):
    draw.line([(round(x * SCALE), round(y * SCALE)) for x, y in points],
              fill=color, width=round(width * SCALE), joint="curve")

def circle(draw, x, y, radius, color):
    draw.ellipse(tuple(round(p * SCALE) for p in (x-radius, y-radius, x+radius, y+radius)),
                 fill=color)

def finish(image):
    resized = image.resize((48, 48), Resampling.LANCZOS)
    pixels = bytearray(resized.tobytes())
    for i in range(0, len(pixels), 4):
        if pixels[i + 3] == 0:
            pixels[i:i + 3] = bytes(3)
    return Image.frombytes('RGBA', resized.size, bytes(pixels))

def crystal():
    image, draw = canvas()
    polygon(draw, [(6,5),(34,20),(26,23),(37,36),(31,42),(19,28),(14,37)], "#192943")
    polygon(draw, [(8,7),(30,20),(20,22),(14,33)], "#bff7ff")
    polygon(draw, [(8,7),(20,22),(26,20)], "#ffffff")
    polygon(draw, [(20,23),(24,24),(34,36),(31,39),(20,26)], "#529bbf")
    return finish(image)

def maple():
    image, draw = canvas()
    outline = [(5,6),(15,11),(16,7),(23,15),(31,11),(29,20),(39,21),(34,26),
               (38,30),(28,31),(31,38),(25,37),(36,42),(33,44),(23,35),(15,38),
               (15,31),(9,32),(11,25),(5,20),(8,18)]
    polygon(draw, outline, "#3b2219")
    polygon(draw, [(7,8),(17,15),(17,11),(23,18),(29,14),(27,22),(36,22),
                   (31,26),(35,29),(25,29),(28,35),(21,32),(16,35),(17,28),
                   (11,29),(13,24),(7,20),(10,19)], "#ed7739")
    line(draw, [(8,9),(20,25),(25,32),(34,42)], "#ffd179", 1.5)
    line(draw, [(13,22),(20,25),(28,24)], "#ffad52", 1)
    line(draw, [(18,16),(20,25),(18,31)], "#ffc764", 1)
    return finish(image)

def smoke(index):
    image, draw = canvas()
    phase = 2 * pi * index / 12
    for band in range(3):
        points = []
        for tick in range(31):
            angle = phase + band * 2*pi/3 + tick / 22
            radius = 13 + 2.5*cos(2*angle + phase)
            points.append((24+radius*cos(angle), 24+radius*sin(angle)))
        line(draw, points, (35, 27, 49, 255), 5.5)
        line(draw, points, (118+35*band, 97+32*band, 164+24*band, 220), 2.6)
        circle(draw, *points[-1], 2.5, (232,209,254,245))
    circle(draw, 24, 24, 4.5, "#2a2237")
    circle(draw, 24, 24, 2.5, "#f4dffa")
    return finish(image)

def chibi_base():
    image, draw = canvas()
    polygon(draw, [(20,42),(14,31),(7,23),(9,19),(17,22),(15,8),(18,5),
                   (22,7),(24,21),(31,17),(38,22),(41,31),(37,42)], "#241923")
    polygon(draw, [(21,39),(16,29),(10,22),(19,26),(17,9),(19,7),(21,9),
                   (24,24),(31,19),(36,23),(38,31),(35,39)], "#e5c6eb")
    return finish(image)

def chibi():
    base_path = ROOT / "fixtures" / "chibi-hand.png"
    if not base_path.exists():
        chibi_base().save(base_path)
    with Image.open(base_path) as source:
        base = source.convert("RGBA")
    base.save(OUT / "chibi-link-raster-only.png")
    detail, draw = canvas()
    circle(draw, 26, 29, 2.8, "#37283b")
    circle(draw, 33, 29, 2.8, "#37283b")
    circle(draw, 25.5, 28, .8, "#fff8de")
    circle(draw, 32.5, 28, .8, "#fff8de")
    return Image.alpha_composite(base, finish(detail))

def precision():
    image, draw = canvas()
    for segment in [[(9,24),(20,24)],[(28,24),(39,24)],[(24,9),(24,20)],[(24,28),(24,39)]]:
        line(draw, segment, "#172337", 3)
        line(draw, segment, "#faf4df", 1)
    return finish(image)

def sheet(items, path, zoom=1):
    block = 48 * zoom
    page = Image.new("RGB", (block * len(items), block * 2))
    for row, color in enumerate(("#f4f3ef", "#24222a")):
        for col, asset in enumerate(items):
            shown = asset.resize((block, block), Resampling.NEAREST)
            box = (col * block, row * block)
            page.paste(color, (*box, (col+1)*block, (row+1)*block))
            page.paste(shown, box, shown)
    page.save(path)

if __name__ == '__main__':
    frames = [smoke(index) for index in range(12)]
    raw = encode(frames, (24, 24))
    decoded, steps = decode(raw)
    assert steps == tuple((i, 6) for i in range(12))
    for (returned, xy), original in zip(decoded, frames, strict=True):
        assert xy == (24, 24) and returned.tobytes() == original.tobytes()
    (OUT / "midnight-smoke-busy.ani").write_bytes(raw)
    assets = {"crystal-pointer": crystal(), "maple-leaf-pointer": maple(),
              "midnight-smoke-busy": decoded[steps[0][0]][0],
              "chibi-link": chibi(), "precision": precision()}
    for name, asset in assets.items():
        bounds = asset.getchannel("A").getbbox()
        assert bounds and 0 < bounds[0] < bounds[2] < 48 and 0 < bounds[1] < bounds[3] < 48, (name, bounds)
        asset.save(OUT / f"{name}-48.png")
        print(name, bounds)
    assert assets["precision"].getpixel((24, 24))[3] == 0
    sheet(list(assets.values()), OUT / "comparison-actual.png")
    sheet(list(assets.values()), OUT / "comparison-4x.png", 4)
    sheet([frame for frame, _ in decoded], OUT / "smoke-frames.png")
    assets["midnight-smoke-busy"].save(OUT / "midnight-smoke-busy-preview.png")