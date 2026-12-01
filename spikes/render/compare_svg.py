"""Normalize both rasterizers to 48px and compare the same geometry."""
import json
from PIL import Image, ImageChops
from render import OUT, finish, sheet

folder = OUT / "revision-2"
with Image.open(folder / "maple-wpf-192.png") as source:
    assert source.size == (192, 192)
    wpf = finish(source.convert("RGBA"))
with Image.open(folder / "maple-leaf-pointer-48.png") as source:
    pillow = source.convert("RGBA")
assert wpf.getpixel((7,5))[3] > 0
wpf.save(folder / "maple-wpf-48.png")
for zoom in (1,4):
    sheet([pillow, wpf], folder / f"renderer-compare-{zoom}x.png", zoom)
delta = ImageChops.difference(pillow, wpf)
alpha = delta.getchannel("A")
metrics = {"wpf_bbox": wpf.getchannel("A").getbbox(),
           "alpha_differing_pixels": sum(1 for pixel in alpha.tobytes() if pixel),
           "mean_alpha_delta": sum(alpha.tobytes()) / 2304,
           "max_alpha_delta": alpha.getextrema()[1]}
(folder / "svg-comparison.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
print(metrics)
