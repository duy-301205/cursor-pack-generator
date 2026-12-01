"""Art revisions and a shared-geometry rasterizer comparison."""
from math import cos, pi, sin
from pathlib import Path
from PIL import Image
import json
from time import perf_counter
from render import OUT, canvas, polygon, line, circle, finish, sheet, encode, decode

DEST = OUT / "revision-2"
HOTSPOT = (7, 5)
LEAF = [
    ("polygon", "#31192d", [(7,5),(18,12),(19,8),(26,16),(34,12),(32,21),
                           (42,24),(35,28),(39,31),(29,31),(33,39),(29,41),
                           (25,34),(18,39),(18,33),(10,34),(13,25),(8,23),(12,19)]),
    ("polygon", "#d75936", [(9,8),(19,15),(20,11),(26,19),(32,15),(29,23),
                           (38,24),(31,28),(35,29),(26,29),(25,32),(20,36),
                           (20,30),(13,32),(16,24),(11,22),(15,19)]),
    ("polygon", "#ffac52", [(9,8),(19,15),(20,11),(24,24),(16,24),(11,22),(15,19)]),
    ("line", "#ffd08a", [(10,9),(18,18),(25,29)]),
    ("line", "#f28a4d", [(13,22),(19,22),(24,27),(33,24)]),
]

def maple():
    image, draw = canvas()
    for kind, color, points in LEAF:
        if kind == "polygon":
            polygon(draw, points, color)
        else:
            line(draw, points, color, 1)
    return finish(image)

def maple_svg():
    elements = []
    for kind, color, points in LEAF:
        coords = " ".join(f"{x},{y}" for x, y in points)
        if kind == "polygon":
            elements.append(f'<polygon points="{coords}" fill="{color}"/>')
        else:
            elements.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="1" stroke-linejoin="round"/>')
    return '<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192" viewBox="0 0 48 48">' + "".join(elements) + "</svg>"

def smoke(time):
    image, draw = canvas()
    phase = 2*pi*time
    for plume, (base, span, turn) in enumerate(((1.0, 15, 1.18), (3.63, 13, .88), (5.35, 9, 1.54))):
        ridge = []
        widths = []
        for i in range(41):
            u = i / 40
            angle = base + turn*u + .23*sin(phase - 5*u + plume) + .14*sin(phase*2 + u*8)
            radius = 4 + span*u + 1.45*sin(phase - 6*u + plume)*u
            ridge.append((24+radius*cos(angle), 24+radius*sin(angle), angle))
            widths.append((1-u)*.9 + (3.7-plume*.7)*sin(pi*u)**1.1 + .15)
        def contour(fraction, shift=0):
            pairs = []
            for x, y, angle, width in ((x,y,a,w) for (x,y,a),w in zip(ridge,widths)):
                dx, dy = -sin(angle)*width, cos(angle)*width
                pairs.append(((x + dx*(fraction+shift), y + dy*(fraction+shift)),
                              (x - dx*(fraction-shift), y - dy*(fraction-shift))))
            return [p[0] for p in pairs] + [p[1] for p in reversed(pairs)]
        polygon(draw, contour(1), (41,30,59,250))
        polygon(draw, contour(.68,.1), (119,93,155,243))
        polygon(draw, contour(.27,.32), (201,177,231,222))
    core, draw = canvas()
    circle(draw, 24, 24, 4.25, "#30243e")
    circle(draw, 24, 24, 2.5, "#d6b9ee")
    return Image.alpha_composite(finish(image), finish(core))

def main():
    DEST.mkdir(exist_ok=True)
    maple_image = maple()
    assert maple_image.getpixel(HOTSPOT)[3] > 0
    maple_image.save(DEST / "maple-leaf-pointer-48.png")
    (DEST / "maple-leaf-pointer.svg").write_text(maple_svg(), encoding="utf-8")

    frames = [smoke(i/12) for i in range(12)]
    assert frames[0].tobytes() == smoke(1).tobytes()
    assert len({frame.tobytes() for frame in frames}) == 12
    center = frames[0].crop((22, 22, 27, 27)).tobytes()
    assert all(frame.crop((22, 22, 27, 27)).tobytes() == center for frame in frames)
    raw = encode(frames, (24,24))
    records, steps = decode(raw)
    assert steps == tuple((i,6) for i in range(12))
    for (raster, hotspot), source in zip(records, frames, strict=True):
        assert hotspot == (24,24) and raster.tobytes() == source.tobytes()
    (DEST / "midnight-smoke-busy.ani").write_bytes(raw)
    first = records[steps[0][0]][0]
    for name in ("midnight-smoke-busy-48.png", "midnight-smoke-busy-preview.png"):
        first.save(DEST / name)

    def load(name):
        with Image.open(OUT / (name + "-48.png")) as asset:
            return asset.convert("RGBA")
    for zoom in (1,4):
        sheet([load("maple-leaf-pointer"), maple_image, load("midnight-smoke-busy"), first],
              DEST / f"before-after-{zoom}x.png", zoom)
    sheet([load("crystal-pointer"), maple_image, first, load("chibi-link"), load("precision")],
          DEST / "comparison-actual.png")
    sheet(frames, DEST / "smoke-frames.png")
    for asset in [maple_image, *frames]:
        x0,y0,x1,y1 = asset.getchannel("A").getbbox()
        assert min(x0,y0,48-x1,48-y1) >= 1, (x0,y0,x1,y1)
    def delta(a, b):
        return sum(abs(x-y) for x,y in zip(a.tobytes(), b.tobytes(), strict=True))
    seam = [delta(a,b) for a,b in zip(frames, frames[1:]+frames[:1], strict=True)]
    assert min(seam[:-1]) <= seam[-1] <= max(seam[:-1]), seam
    start = perf_counter()
    for _ in range(100):
        maple()
    metrics = {"maple_hotspot": HOTSPOT, "maple_bbox": maple_image.getchannel("A").getbbox(),
               "smoke_cycle_deltas": seam, "pillow_ms_per_render_100": (perf_counter()-start)*10}
    (DEST / "render-metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(metrics)

if __name__ == "__main__":
    main()
