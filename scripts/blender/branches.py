"""Export the two live oak boughs that frame the hero.

blender -b --python scripts/blender/branches.py -- <out_dir>

boughs.json describes float32 ranges inside boughs.bin: wood (position, normal,
uv, index) and one row per leaf (position 3, direction 3, normal 3, size 1).
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flora

out = sys.argv[sys.argv.index('--') + 1]
yup = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
blob, meta, off = [], {}, 0


def put(a, kind=np.float32):
    global off
    b = np.ascontiguousarray(a, kind).tobytes(); start = off
    blob.append(b); off += len(b)
    return [start, a.size]


SPEC = {  # origin is where the bough leaves the frame
    'right': dict(seed=5, dirs=[((0, 0, 0), (-0.75, 0.05, -0.42), 1.9, 0.05), ((0.1, 0.1, 0.35), (-0.9, 0.0, 0.02), 1.7, 0.042), ((0.15, 0.0, -0.3), (-0.35, 0.05, -0.9), 1.35, 0.036)]),
    'left': dict(seed=12, dirs=[((0, 0, 0), (0.85, 0.05, -0.18), 1.35, 0.04), ((-0.1, 0.1, -0.35), (0.6, 0.0, -0.45), 1.05, 0.03), ((0, 0.1, 0.3), (0.9, 0.0, 0.05), 1.2, 0.034)]),
}
for name, spec in SPEC.items():
    W, N, U, I, L = [], [], [], [], []
    n = 0
    for k, (o, d, ln, rad) in enumerate(spec['dirs']):
        t = flora.Tree(spec['seed'] + k, levels=4, length=ln, radius=rad, kids=(8, 6, 4), spread=0.75, gnarl=0.2, up=-0.03,
                       ratio=0.42, leaf_level=2, leaves=8, trunk_clear=0.15, sides=9).grow(o, d)
        a = t.arrays(); v, f = a['v'], a['f']
        tri = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
        fn = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
        vn = np.zeros_like(v)
        for c in range(3):
            np.add.at(vn, tri[:, c], fn)
        W.append(yup(v)); N.append(yup(flora.norm(vn))); U.append(a['uv']); I.append(tri + n); n += len(v)
        L.append(np.concatenate([yup(a['lp']), yup(a['ld']), yup(a['ln']), a['ls'][:, None]], 1))
    leaves = np.concatenate(L)
    np.random.default_rng(1).shuffle(leaves)
    meta[name] = dict(position=put(np.concatenate(W)), normal=put(np.concatenate(N)), uv=put(np.concatenate(U)),
                      index=put(np.concatenate(I), np.uint32), leaves=put(leaves), count=len(leaves))
    print(name, 'verts', n, 'leaves', len(leaves))
v, f = flora.leaf_mesh(flora.OAK)
meta['leaf'] = dict(position=[round(float(x), 4) for x in yup(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)).ravel()],
                    index=np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]).ravel().tolist())
open(os.path.join(out, 'boughs.bin'), 'wb').write(b''.join(blob))
json.dump(meta, open(os.path.join(out, 'boughs.json'), 'w'), separators=(',', ':'))
