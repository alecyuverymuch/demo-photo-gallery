"""Pack rendered plates for the web.

python scripts/plates.py <render_dir> <out_dir> [prefix]        the clearing, one plate per season
python scripts/plates.py --cities <render_dir> <out_dir>        three streets by day, dusk and night
"""
import os, sys
import numpy as np
from PIL import Image


def pack_depth(png, webp):
    d = np.asarray(Image.open(png))
    d = d[..., 0] if d.ndim == 3 else d
    d = np.sqrt(d / (65535 if d.dtype == np.uint16 else 255)) * 255  # square root keeps steps fine in the distance
    Image.fromarray(np.round(d).astype(np.uint8)).resize((1280, 720)).save(webp, lossless=True)


if sys.argv[1] == '--cities':
    src, out = sys.argv[2:4]
    os.makedirs(out, exist_ok=True)
    for f in sorted(os.listdir(src)):
        n, ext = os.path.splitext(f)
        if ext != '.png':
            continue
        if n.endswith('_depth'):
            d = np.asarray(Image.open(os.path.join(src, f)).convert('L'))  # already stored as a square root
            Image.fromarray(d).resize((960, 540)).save(os.path.join(out, n + '.webp'), lossless=True)
        else:
            Image.open(os.path.join(src, f)).convert('RGB').save(os.path.join(out, n + '.webp'), quality=82, method=6)
    sys.exit()
src, out = sys.argv[1:3]
pre = sys.argv[3] if len(sys.argv) > 3 else ''
for s in ('summer', 'fall', 'late', 'winter', 'spring'):
    p = os.path.join(src, f'{pre}{s}.png')
    if not os.path.exists(p):
        continue
    Image.open(p).convert('RGBA').save(os.path.join(out, s + '.webp'), quality=80, alpha_quality=85, method=5)
pack_depth(os.path.join(src, 'depth.png'), os.path.join(out, 'depth.webp'))
