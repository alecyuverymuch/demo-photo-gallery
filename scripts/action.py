"""Pack the rendered frames of one Action scene for the site.

python scripts/action.py <key> <peak> <tall_centre> <pattern with %03d> <depth.png|-> <out_dir>

Wide frames are for landscape screens; tall ones are a 2:3 crop around tall_centre (0..1 across).
"""
import os, sys
import numpy as np
from PIL import Image

key, peak, centre, pattern, depth, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), *sys.argv[4:7]


def crop(im):
    w = im.height * 2 / 3
    x = min(max(centre * im.width - w / 2, 0), im.width - w)
    return im.crop((round(x), 0, round(x + w), im.height))


sizes = {}
for kind, width, height, q, q_peak in (('wide', 1600, 900, 74, 86), ('tall', 640, 960, 68, 82)):
    d = os.path.join(out, kind)
    os.makedirs(d, exist_ok=True)
    fit = (lambda im: im) if kind == 'wide' else crop
    for i in range(48):
        im = fit(Image.open(pattern % i).convert('RGB'))
        if i == peak:
            im = im.resize((1920, 1080) if kind == 'wide' else (720, 1080), Image.LANCZOS)
            im.save(os.path.join(d, f'{key}_peak.webp'), quality=q_peak, method=6)
        else:
            im.resize((width, height), Image.LANCZOS).save(os.path.join(d, f'{key}_{i}.webp'), quality=q, method=6)
    if depth == '-':
        dm = Image.fromarray(np.repeat((np.linspace(0, 1, 540) ** 1.5 * 200).astype('u1')[:, None], 960, 1))
    else:
        dm = Image.open(depth).convert('L')
    dm = fit(dm)
    dm.resize((960, 540) if kind == 'wide' else (360, 540), Image.LANCZOS).save(os.path.join(d, f'{key}_depth.webp'), lossless=True)
    sizes[kind] = sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d) if f.startswith(key + '_')) / 1e6
print(key, {k: round(v, 2) for k, v in sizes.items()}, 'MB')
