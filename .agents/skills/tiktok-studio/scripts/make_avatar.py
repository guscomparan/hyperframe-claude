#!/usr/bin/env python3
"""Circular avatar with a white sticker ring from a photo — the house style for ANY real person
mentioned (same ring/outline as the creator's own avatar), not just the follow/CTA scene.

The square crop is CENTERED ON THE FACE (dependency-free skin-tone centroid, no OpenCV), so an
off-center or side-glancing portrait still lands the face in the middle of the circle. Falls back
to a plain center-crop if no skin region is found.

Usage: make_avatar.py <photo.jpg> <out.png> [diameter]
"""
import sys
from PIL import Image, ImageDraw


def _is_skin(r, g, b):
    return (r > 95 and g > 40 and b > 20 and (max(r, g, b) - min(r, g, b)) > 15
            and abs(r - g) > 15 and r > g and r > b)


def face_square(im):
    """Return a square (left, top, right, bottom) crop centered on the face. Skin-tone centroid on
    a downscaled copy; framed ~1.9x the face size with a slight upward bias (eyes ~40% down)."""
    W, H = im.size
    side_full = min(W, H)
    SS = 280
    sc = min(SS / W, SS / H, 1.0)
    sw, sh = max(1, int(W * sc)), max(1, int(H * sc))
    small = im.resize((sw, sh), Image.BILINEAR)
    px = small.load()
    xs, ys = [], []
    for y in range(sh):
        for x in range(sw):
            r, g, b = px[x, y][:3]
            if _is_skin(r, g, b):
                xs.append(x); ys.append(y)
    if len(xs) < 40:                                   # not enough skin → plain center crop
        l = (W - side_full) // 2; t = (H - side_full) // 2
        return l, t, l + side_full, t + side_full
    xs.sort(); ys.sort()
    n = len(xs)
    def pct(a, p): return a[min(n - 1, max(0, int(p * n)))]
    fx0, fx1 = pct(xs, 0.05) / sc, pct(xs, 0.95) / sc  # robust face bbox in full-res space
    fy0, fy1 = pct(ys, 0.05) / sc, pct(ys, 0.95) / sc
    fcx, fcy = (fx0 + fx1) / 2, (fy0 + fy1) / 2
    side = max(fx1 - fx0, fy1 - fy0) * 1.9             # frame with margin around the face
    side = int(max(min(side, side_full), side_full * 0.45))
    cy = fcy - side * 0.06                             # tiny upward bias so eyes sit centered
    l = int(round(fcx - side / 2)); t = int(round(cy - side / 2))
    l = max(0, min(l, W - side)); t = max(0, min(t, H - side))
    return l, t, l + side, t + side


def make(src, dst, D=600, ring=26):
    im = Image.open(src).convert("RGB")
    im = im.crop(face_square(im)).resize((D, D), Image.LANCZOS)
    canvas = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    photo = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    m = Image.new("L", (D, D), 0)
    ImageDraw.Draw(m).ellipse((ring, ring, D - ring, D - ring), fill=255)
    photo.paste(im, (0, 0)); photo.putalpha(m)
    rd = ImageDraw.Draw(canvas)
    rd.ellipse((2, 2, D - 2, D - 2), fill=(20, 24, 32, 255))      # dark outline
    rd.ellipse((6, 6, D - 6, D - 6), fill=(255, 255, 255, 255))   # white ring
    canvas.alpha_composite(photo)
    canvas.save(dst)
    return canvas.size


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    D = int(sys.argv[3]) if len(sys.argv) > 3 else 600
    print(make(src, dst, D))
