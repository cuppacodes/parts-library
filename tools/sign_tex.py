"""Sign artwork from text, for a sign board (props/shopfit.py `sign`) or any flat panel whose UVs span the whole image:
a title and smaller lines centred on a coloured board inside a border, in Pillow's bundled font (Aileron, CC0), saved
as a DXT1 .dds with its mipmaps (what a GTA texture dictionary holds). Drawn at the board's own aspect, then scaled to
power-of-two sides: the board's UVs stretch it back.

  python sign_tex.py <out.png|out.dds> <width/height> <bg> <fg> <accent> "TITLE" ["smaller line" ...]   (colours hex)
"""
import io
import math
import struct
import sys

from PIL import Image, ImageDraw, ImageFont


def pow2(n):
    return 1 << max(2, round(math.log2(n)))


def render(lines, aspect, bg, fg, accent=None, px=1024):
    """RGB image: lines[0] in fg, the rest at 0.42 of its size in accent (default fg), as large as fits 86% of the width
    and 70% of the height, inside a border in fg."""
    W, H = px, max(16, round(px / aspect))
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    b = max(2, H // 28)
    d.rectangle((2 * b, 2 * b, W - 1 - 2 * b, H - 1 - 2 * b), outline=fg, width=b)
    rel = [1.0] + [0.42] * (len(lines) - 1)
    size = H
    while True:                                    # shrink until every line fits
        fonts = [ImageFont.load_default(size=max(6, int(size * k))) for k in rel]
        sw = [max(1, f.size // 22) for f in fonts]  # a stroke in the text colour: bold
        ink = [d.textbbox((0, 0), t, font=f, anchor="ls", stroke_width=s) for t, f, s in zip(lines, fonts, sw)]
        gap = 0.35 * fonts[-1].size
        tall = sum(q - p for _, p, _, q in ink) + gap * (len(lines) - 1)
        if max(c - a for a, _, c, _ in ink) <= 0.86 * W and tall <= 0.70 * H:
            break
        size = int(size * 0.95)
    y = (H - tall) / 2
    for i, (t, f, s, (_, top, _, bot)) in enumerate(zip(lines, fonts, sw, ink)):
        col = fg if i == 0 else (accent or fg)
        d.text((W / 2, y - top), t, font=f, fill=col, anchor="ms", stroke_width=s, stroke_fill=col)
        y += bot - top + gap
    return im.resize((pow2(W), pow2(H)), Image.LANCZOS)


def save_dds(img, path, fmt="DXT1"):
    """DXT1 (or DXT5, with alpha) .dds with mipmaps down to 4 px; returns (width, height, levels)."""
    im, levels = img.convert("RGBA" if fmt == "DXT5" else "RGB"), []
    while True:
        buf = io.BytesIO()
        im.save(buf, "DDS", pixel_format=fmt)
        levels.append(buf.getvalue())
        if min(im.size) <= 4:
            break
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    head = bytearray(levels[0][:128])
    assert head[84:88] == fmt.encode(), "expected a plain 128-byte %s header" % fmt
    flags, caps = struct.unpack_from("<I", head, 8)[0], struct.unpack_from("<I", head, 108)[0]
    struct.pack_into("<I", head, 8, flags | 0x20000)                          # DDSD_MIPMAPCOUNT
    struct.pack_into("<I", head, 28, len(levels))
    struct.pack_into("<I", head, 108, caps | 0x400008)                        # DDSCAPS_COMPLEX | DDSCAPS_MIPMAP
    with open(path, "wb") as f:
        f.write(bytes(head) + b"".join(lv[128:] for lv in levels))
    return img.width, img.height, len(levels)


if __name__ == "__main__":
    out, aspect, *cols = sys.argv[1:6]
    rgb = [tuple(int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) for c in cols]
    im = render(sys.argv[6:] or ["SIGN"], float(aspect), *rgb)
    if out.endswith(".dds"):
        w, h, n = save_dds(im, out)
        back = Image.open(out)
        assert back.size == (w, h), (back.size, w, h)
        print("%s: %dx%d, %d mips" % (out, w, h, n))
    else:
        im.save(out)
