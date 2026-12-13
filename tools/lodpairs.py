"""LOD n vs n+1 side by side, cropped to the van (x up to 4, nearest), from render_preview outputs:
  for L in HIGH MEDIUM LOW VERYLOW; do PREVIEW_LOD=$L PREVIEW_CULL=1 PREVIEW_LENS=105 \
    PREVIEW_CAM="d15:9.64,11.49,0.95:0,0,0.2;d40:25.71,30.64,0.95:0,0,0.2;d70:45.00,53.62,0.95:0,0,0.2" \
    blender -b build/bfkaddi_rigged.blend --python blender/render_preview.py -- <dir>/$L views; done   (BF Kaddi's renderer)
  python lodpairs.py <dir> d15:HIGH:MEDIUM d40:MEDIUM:LOW d70:LOW:VERYLOW
Lens 105 at 1280x720 = a crop of a 4K screen at 54 deg FOV; d15/d40/d70 = vanilla lodDistances (speedo)."""
import sys, numpy as np
from PIL import Image
d = sys.argv[1]
for spec in sys.argv[2:]:
    cam, a, b = spec.split(":")
    ia, ib = (Image.open(f"{d}/{x}/{cam}.png").convert("RGB") for x in (a, b))
    A = np.asarray(ia).astype(int)
    m = (A[..., 0] - A[..., 1] > 40) | (A.sum(2) < 120)  # pink paint or near-black (glass frames, tyres)
    ys, xs = np.where(m)
    cx, cy = int(np.median(xs)), int(np.median(ys))
    w = int((np.percentile(xs, 99) - np.percentile(xs, 1)) * 0.65) + 12
    h = int((np.percentile(ys, 99) - np.percentile(ys, 1)) * 0.65) + 12
    box = (max(cx - w, 0), max(cy - h, 0), min(cx + w, 1280), min(cy + h, 720))
    ca, cb = ia.crop(box), ib.crop(box)
    s = max(1, min(4, 600 // ca.size[0]))
    ca, cb = (c.resize((c.size[0] * s, c.size[1] * s), Image.NEAREST) for c in (ca, cb))
    row = Image.new("RGB", (ca.size[0] * 2 + 8, ca.size[1]), (255, 255, 255))
    row.paste(ca, (0, 0)); row.paste(cb, (ca.size[0] + 8, 0))
    row.save(f"{d}/pair_{cam}_{a}_{b}.png")
    print(cam, a, b, "van px", box[2] - box[0], "x", box[3] - box[1], "scale", s)
