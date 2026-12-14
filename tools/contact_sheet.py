"""Labelled grid of preview renders, to look at many views in one image.
  python contact_sheet.py <dir> <out.png> <regex> [cols=4] [tile width=480] [--strip <prefix>]
Takes the .png files in <dir> whose names match <regex> (sorted; files named sheet* are skipped), scales each to the
tile width and writes them under their names (underscores as spaces, an optional --strip prefix dropped).
Needs Pillow; labels in Arial Bold where it exists, Pillow's default font elsewhere."""
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

args = sys.argv[1:]
strip = ""
if "--strip" in args:
    i = args.index("--strip"); strip = args[i + 1]; del args[i:i + 2]
src, out, pat = args[0], args[1], re.compile(args[2])
cols = int(args[3]) if len(args) > 3 else 4
W = int(args[4]) if len(args) > 4 else 480
files = sorted(f for f in os.listdir(src) if f.endswith(".png") and not f.startswith("sheet") and pat.search(f))
assert files, "no renders matched"
first = Image.open(os.path.join(src, files[0])); H = round(W * first.height / first.width); LH = 26
try:
    font = ImageFont.truetype("arialbd.ttf", 17)
except OSError:
    font = ImageFont.load_default()
rows = (len(files) + cols - 1) // cols
im = Image.new("RGB", (cols * (W + 6) + 6, rows * (H + LH + 6) + 6), (24, 24, 24)); d = ImageDraw.Draw(im)
for i, f in enumerate(files):
    x = 6 + (i % cols) * (W + 6); y = 6 + (i // cols) * (H + LH + 6)
    im.paste(Image.open(os.path.join(src, f)).convert("RGB").resize((W, H)), (x, y + LH))
    name = f[:-4]
    if strip and name.startswith(strip): name = name[len(strip):]
    d.text((x + 4, y + 3), name.replace("_", " "), fill=(240, 200, 90), font=font)
im.save(out); print(out, len(files))
