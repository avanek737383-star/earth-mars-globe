#!/usr/bin/env python3
"""Pad NASA cylindrical Mars panoramas into 8192x4096 equirectangular
skyboxes (v1.4.0, Dec 25 2026). Fixes vs v1.3.0 make_panos:
- 8192 wide (was 4096): a 360 texture at 4096 gives ~420px across a phone
  Street View slice = pixelly forever, it never "finishes loading" sharp.
- Gap fill only for PURE-black mosaic gaps (max<14, feathered). The old
  <32 threshold painted over legit dark rover parts/shadows, leaving the
  flat brown splotches Andrew spotted on the Perseverance deck.
- Backdrop sky matched to mosaic sky brightness + edge rows stretched
  (horizontally blurred) into the backdrop so no hard seam line.
Sources: NASA public domain. Curiosity PIA24626 full 29163x7891 JPEG and
Opportunity PIA22909_full.tif 23123x5163 from assets.science.nasa.gov
photojournal CDN (content/dam/science/psd/photojournal/pia/...), rebuilt
8192-wide Dec 29 2026 (v1.4.7); others via images-api.nasa.gov ~orig
(PIA24264, PIA23140 InSight, PIA16440, PIA03163).
Usage: python3 tools/make_panos.py <dir-with-source-images>
"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

W, H = 8192, 4096
SITES = {
    "perseverance": ("perseverance.jpg", 360, 0.09, False),
    "curiosity":    ("curiosity.jpg",    360, 0.25, False),
    "insight":      ("insight.jpg",      290, 0.22, False),
    "opportunity":  ("opportunity.jpg",  360, 0.18, False),
    "spirit":       ("spirit.jpg",       360, 0.12, False),
    "viking1":      ("viking1.jpg",      342.5, 0.08, True),
}

def backdrop():
    img = np.zeros((H, W, 3), np.float32)
    sky_top, sky_hor = np.array([168, 126, 92.]), np.array([222, 190, 152.])
    gnd_hor, gnd_bot = np.array([150, 88, 58.]), np.array([92, 52, 36.])
    for y in range(H):
        if y < H // 2:
            t = y / (H // 2); img[y, :] = sky_top + (sky_hor - sky_top) * t
        else:
            t = (y - H // 2) / (H // 2); img[y, :] = gnd_hor + (gnd_bot - gnd_hor) * t
    return img

def fill_gaps(a, top, base):
    mask = (a.max(axis=2) < 14).astype(np.uint8) * 255
    m = np.asarray(Image.fromarray(mask).filter(
        ImageFilter.GaussianBlur(3))).astype(np.float32) / 255.0
    rows = base[top:top + a.shape[0], :1].repeat(a.shape[1], axis=1)
    return a * (1 - m[..., None]) + rows * m[..., None]

def colorize(a):
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255.0
    stops = [(0.0, (58, 30, 20)), (0.45, (168, 92, 58)),
             (0.75, (216, 150, 104)), (1.0, (246, 214, 182))]
    out = np.zeros_like(a)
    for c in range(3):
        out[..., c] = np.interp(lum, [s[0] for s in stops],
                                [s[1][c] for s in stops])
    return out

def blurred_row(band, r0, r1):
    row = band[r0:r1].mean(axis=0)  # per-column colour
    img = Image.fromarray(np.clip(row[None, :, :], 0, 255).astype(np.uint8))
    img = img.resize((max(8, band.shape[1] // 64), 1), Image.BILINEAR)
    img = img.resize((band.shape[1], 1), Image.BILINEAR)
    return np.asarray(img).astype(np.float32)[0]

def main(src_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    base = backdrop()
    for name, (fn, az, horizon_frac, tint) in SITES.items():
        path_src = os.path.join(src_dir, fn)
        if not os.path.exists(path_src):
            print(name, "no source, skipped"); continue
        src = Image.open(path_src).convert("RGB")
        w = round(W * az / 360)
        if src.width < w * 0.75:
            print(name, "source", src.size, "too small for", w,
                  "- keeping existing skybox"); continue
        h = round(src.height * w / src.width)
        a = np.asarray(src.resize((w, h), Image.LANCZOS)).astype(np.float32)
        top = round(H // 2 - horizon_frac * h)
        a = fill_gaps(a, top, base)
        if tint:
            a = colorize(a)
        canvas = base.copy(); left = (W - w) // 2
        y0, y1 = max(0, top), min(H, top + h)
        band = a[y0 - top:y1 - top]
        canvas[y0:y1, left:left + w] = band
        # stretch blurred edge rows into backdrop, long fade, no seam line
        EXT = 420
        top_row = blurred_row(band, 6, 26)
        bot_row = blurred_row(band, -26, -6)
        for i in range(1, EXT + 1):
            fade = (1 - i / EXT) ** 1.6
            y = y0 - i
            if y >= 0:
                canvas[y, left:left + w] = (top_row * fade +
                    canvas[y, left:left + w] * (1 - fade))
            y = y1 - 1 + i
            if y < H:
                canvas[y, left:left + w] = (bot_row * fade +
                    canvas[y, left:left + w] * (1 - fade))
        if az < 360:
            fs = 36; sr = np.linspace(0, 1, fs, dtype=np.float32)
            reg = canvas[:, left:left + w]; bg = base[:, left:left + w]
            alpha = np.ones((H, w), np.float32)
            alpha[:, :fs] *= sr[None, :]; alpha[:, -fs:] *= sr[::-1][None, :]
            canvas[:, left:left + w] = reg * alpha[..., None] + bg * (1 - alpha[..., None])
        path = os.path.join(out_dir, name + ".jpg")
        Image.fromarray(canvas.clip(0, 255).astype(np.uint8)).save(path, quality=87)
        print(name, src.size, "->", path, os.path.getsize(path))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/panos",
         sys.argv[2] if len(sys.argv) > 2 else
         os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "..", "public", "panos"))
