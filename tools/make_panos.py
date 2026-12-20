#!/usr/bin/env python3
"""Pad NASA cylindrical Mars panoramas into 4096x2048 equirectangular
skyboxes for the in-globe Street View (v1.3.0, Dec 20 2026).

Sources (NASA public domain, downloaded Dec 20 2026 from
assets.science.nasa.gov / images-assets.nasa.gov):
  perseverance PIA24264  Mastcam-Z first 360, Jezero sol 3
  curiosity    PIA24626  Mastcam 360 atop Mont Mercou, Gale sol 3090
  insight      PIA23136  IDC 290-degree sol 14, Homestead Hollow
  opportunity  PIA22909  Pancam Legacy Pan true color, sols 5084-5111
  spirit       PIA16440  Pancam Winter Haven / McMurdo panorama
  viking1      PIA03163  Viking Lander 1 Camera 1 morning mosaic, 342.5 deg

NASA panoramas are cylindrical (360 azimuth, partial elevation), so each
is placed with its horizon at the equirectangular equator, Mars-salmon sky
gradient above, regolith below, and near-black mosaic gaps column-filled
from the nearest real pixels above/below so no black rectangles hang in
the sky. Viking 1's mosaic is black-and-white; it gets a light salmon
colorize so it sits with the others (caption in the app says B/W mosaic).

Usage: python3 tools/make_panos.py <dir-with-source-images>
Sources named: perseverance.jpg curiosity.jpg insight.png opportunity.jpg
spirit.jpg (PIA16440 orig) viking1.jpg
"""
import os, sys
import numpy as np
from PIL import Image

W, H = 4096, 2048
# name: (source file, azimuth degrees covered, horizon row fraction, colorize)
SITES = {
    "perseverance": ("perseverance.jpg", 360, 0.09, False),
    "curiosity":    ("curiosity.jpg",    360, 0.25, False),
    "insight":      ("insight.png",      290, 0.22, False),
    "opportunity":  ("opportunity.jpg",  360, 0.18, False),
    "spirit":       ("spirit.jpg",       360, 0.12, False),
    "viking1":      ("viking1.jpg",      342.5, 0.08, True),
}

def backdrop():
    img = np.zeros((H, W, 3), np.float32)
    sky_top, sky_hor = np.array([118, 78, 54.]), np.array([205, 168, 132.])
    gnd_hor, gnd_bot = np.array([150, 88, 58.]), np.array([92, 52, 36.])
    for y in range(H):
        if y < H // 2:
            t = y / (H // 2); img[y, :] = sky_top + (sky_hor - sky_top) * t
        else:
            t = (y - H // 2) / (H // 2); img[y, :] = gnd_hor + (gnd_bot - gnd_hor) * t
    return img

def fill_black(a, top):
    """Fill near-black mosaic gaps with the sky/regolith backdrop gradient
    for that row (column interpolation streaks like curtains)."""
    mask = a.max(axis=2) < 32
    out = a.copy()
    rows = backdrop()[top:top + a.shape[0], :1].repeat(a.shape[1], axis=1)
    out[mask] = rows[mask]
    return out

def colorize(a):
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255.0
    stops = [(0.0, (58, 30, 20)), (0.45, (168, 92, 58)),
             (0.75, (216, 150, 104)), (1.0, (246, 214, 182))]
    out = np.zeros_like(a)
    for c in range(3):
        out[..., c] = np.interp(lum, [s[0] for s in stops], [s[1][c] for s in stops])
    return out

def main(src_dir):
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "..", "public", "panos")
    os.makedirs(out_dir, exist_ok=True)
    base = backdrop()
    for name, (fn, az, horizon_frac, tint) in SITES.items():
        src = Image.open(os.path.join(src_dir, fn)).convert("RGB")
        w = round(W * az / 360)
        h = round(src.height * w / src.width)
        src = src.resize((w, h), Image.LANCZOS)
        a = np.asarray(src).astype(np.float32)
        top = round(H // 2 - horizon_frac * h)
        a = fill_black(a, top)
        if tint:
            a = colorize(a)
        canvas = base.copy()
        left = (W - w) // 2
        y0, y1 = max(0, top), min(H, top + h)
        canvas[y0:y1, left:left + w] = a[y0 - top:y1 - top]
        path = os.path.join(out_dir, name + ".jpg")
        Image.fromarray(canvas.clip(0, 255).astype(np.uint8)).save(
            path, quality=82)
        print(name, src.size, "->", path, os.path.getsize(path))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/panos")
