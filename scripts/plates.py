"""Pack rendered plates for the web: python scripts/plates.py <render_dir> <out_dir> [prefix]"""
import os, sys
import numpy as np
from PIL import Image
src, out = sys.argv[1:3]
pre = sys.argv[3] if len(sys.argv) > 3 else ''
for s in ('summer', 'fall', 'late', 'winter', 'spring'):
    p = os.path.join(src, f'{pre}{s}.png')
    if not os.path.exists(p):
        continue
    Image.open(p).convert('RGBA').save(os.path.join(out, s + '.webp'), quality=80, alpha_quality=85, method=5)
d = np.asarray(Image.open(os.path.join(src, 'depth.png')))
d = d[..., 0] if d.ndim == 3 else d
d = np.sqrt(d / (65535 if d.dtype == np.uint16 else 255)) * 255  # square root keeps steps fine in the distance
d = np.round(d).astype(np.uint8)
Image.fromarray(d).resize((1280, 720)).save(os.path.join(out, 'depth.webp'), lossless=True)
