"""Tile preview PNGs into one sheet.   python tools/tile.py out/sheet.png a.png b.png ..."""
import sys
from PIL import Image, ImageDraw
out, *paths = sys.argv[1:]
cols = 3 if len(paths) > 4 else 2
size = 640
ims = [Image.open(p).convert("RGB").resize((size, size)) for p in paths]
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * size, rows * size))
for i, (im, p) in enumerate(zip(ims, paths)):
    ImageDraw.Draw(im).text((8, 8), p.split("/")[-1][:-4], fill=(255, 0, 0))
    sheet.paste(im, ((i % cols) * size, (i // cols) * size))
sheet.save(out)
