"""Crop portfolio frames out of CC0 Poly Haven panoramas.

python scripts/photos.py <pano_dir> <out_dir>
"""
import sys, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageEnhance
Image.MAX_IMAGE_PIXELS = None
src, out = sys.argv[1:3]
only = set(sys.argv[3:])

#        yaw, pitch, hfov, portrait?, contrast, saturation
SHOTS = {
    'meadow': (125, 2, 62, 0, 1.08, 1.0), 'je_gray_02': (45, 6, 66, 0, 1.05, 1.0), 'river_walk_1': (100, 8, 50, 1, 1.08, 1.02),
    'lakeside': (150, 0, 60, 0, 1.06, .95), 'autumn_forest_01': (20, 6, 60, 0, 1.08, 1.0), 'autumn_forest_04': (30, 6, 48, 1, 1.05, 1.0),
    'sunny_vondelpark': (40, 6, 66, 0, 1.05, .95), 'dresden_moat': (100, 2, 58, 0, 1.08, 1.0), 'snowy_forest_path_01': (100, 8, 50, 1, 1.05, .9),
    'snowy_park_01': (-90, 10, 62, 0, 1.05, .85), 'winter_lake_01': (60, 3, 60, 0, 1.12, .9), 'birchwood': (-10, 4, 46, 0, 1.08, .9),
    'misty_pines': (30, 12, 50, 1, 1.1, 1.0), 'mossy_forest': (60, 0, 60, 0, 1.08, 1.0), 'lush_dirt_path': (0, 2, 62, 0, 1.05, .95),
    'xanderklinge': (80, -2, 50, 1, 1.08, 1.0), 'lauter_waterfall': (80, 0, 58, 0, 1.08, 1.0),
}


def shoot(name):
    if only and name not in only:
        return
    yaw, pitch, fov, tall, con, sat = SHOTS[name]
    pano = np.asarray(Image.open(os.path.join(src, name + '.jpg')).convert('RGB'), np.float32)
    H, W, _ = pano.shape
    w, h = (1024, 1280) if tall else (1440, 960)
    f = (w / 2) / np.tan(np.radians(fov) / 2)
    x, y = np.meshgrid((np.arange(w) - w / 2 + .5) / f, (h / 2 - np.arange(h) - .5) / f)
    d = np.stack([x, y, np.ones_like(x)], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True)
    p = np.radians(pitch); a = np.radians(yaw)
    yy = d[..., 1] * np.cos(p) + d[..., 2] * np.sin(p); zz = d[..., 2] * np.cos(p) - d[..., 1] * np.sin(p)
    lon = np.arctan2(d[..., 0], zz) + a; lat = np.arcsin(np.clip(yy, -1, 1))
    u = (lon / (2 * np.pi) + .5) % 1 * W - .5; v = (.5 - lat / np.pi) * H - .5
    x0, y0 = np.floor(u).astype(int), np.clip(np.floor(v).astype(int), 0, H - 2); fx, fy = (u - x0)[..., None], (v - y0)[..., None]
    x1, x0 = (x0 + 1) % W, x0 % W
    im = (pano[y0, x0] * (1 - fx) + pano[y0, x1] * fx) * (1 - fy) + (pano[y0 + 1, x0] * (1 - fx) + pano[y0 + 1, x1] * fx) * fy
    im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(con)).enhance(sat)
    im.save(os.path.join(out, name + '.webp'), quality=82, method=4)


with ThreadPoolExecutor(3) as ex:
    list(ex.map(shoot, SHOTS))
