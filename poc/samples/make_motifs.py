"""Create two authored raster motifs for import tests."""
from pathlib import Path
from PIL import Image, ImageDraw

folder = Path(__file__).resolve().parent / "assets"
folder.mkdir(exist_ok=True)
face = Image.new("RGBA",(11,10))
draw = ImageDraw.Draw(face)
draw.ellipse((0,0,10,9),fill="#513451")
draw.ellipse((2,2,8,8), fill="#7e577e")
for x in (4,7):
    draw.line((x,3,x,4),fill="#fff2ce",width=1)
face.save(folder/"soot-face.png")
star = Image.new("RGBA",(9,9))
draw = ImageDraw.Draw(star)
draw.polygon([(4,0),(5,3),(8,4),(5,5),(4,8),(3,5),(0,4),(3,3)],
             fill="#ffde96")
star.save(folder/"star.png")
