"""Offline SVG rasterization via local Edge headless and Canvas."""
import base64
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from PIL import Image, ImageChops
import json
from render import finish, sheet, OUT

def main():
    directory = OUT / "revision-2"
    svg = (directory / "maple-leaf-pointer.svg").read_bytes()
    edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as temporary:
        root = Path(temporary)
        html = root / "index.html"
        data = base64.b64encode(svg).decode("ascii")
        html.write_text(f"""<canvas width="192" height="192"></canvas><pre></pre>
<script>
const canvas = document.querySelector('canvas');
const ctx = canvas.getContext('2d');
const img = new Image();
img.onload = () => {{
  const started = performance.now();
  for (let i = 0; i < 100; i++) {{
    ctx.clearRect(0,0,192,192);
    ctx.drawImage(img,0,0);
    ctx.getImageData(0,0,192,192);
  }}
  document.querySelector('pre').textContent =
     ((performance.now() - started) / 100) + ' ' + canvas.toDataURL();
}};
img.src = 'data:image/svg+xml;base64,{data}';
</script>""", encoding="utf-8")
        result = subprocess.run([str(edge), "--headless", "--disable-gpu", "--no-first-run",
                                 "--disable-background-networking", f"--user-data-dir={root / 'profile'}",
                                 "--virtual-time-budget=5000", "--dump-dom", html.as_uri()],
                                capture_output=True, timeout=18, text=True)
        match = re.search(r"<pre>([\d.]+) data:image/png;base64,([\w+/=]+)</pre>", result.stdout)
        if not match:
            raise RuntimeError(f"Edge SVG capture unavailable ({result.returncode}): {result.stderr[-600:]}")
        path = directory / "maple-edge-192.png"
        path.write_bytes(base64.b64decode(match[2]))
        with Image.open(path) as source:
            edge_maple = finish(source.convert("RGBA"))
        edge_maple.save(directory / "maple-edge-48.png")
        with Image.open(directory / "maple-leaf-pointer-48.png") as source:
            pillow_maple = source.convert("RGBA")
        sheet([pillow_maple, edge_maple], directory / "renderer-compare-1x.png")
        sheet([pillow_maple, edge_maple], directory / "renderer-compare-4x.png", 4)
        delta = ImageChops.difference(pillow_maple, edge_maple)
        metrics = {"edge_cached_canvas_draw_and_read_ms": float(match[1]),
                   "svg_alpha_bounds": edge_maple.getchannel("A").getbbox(),
                   "alpha_delta_max": delta.getchannel("A").getextrema()[1]}
        (directory / "edge-metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        print(metrics)

if __name__ == "__main__":
    main()
