"""Procedural plants shared by the clearing plates and the live foreground branches.

Everything returns plain numpy arrays so the same tree can be rendered in Cycles
and exported to WebGL.
"""
import math
import numpy as np


def norm(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def perp(d):
    a = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    return norm(np.cross(d, a))


def rotate(v, axis, ang):
    c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * np.dot(axis, v) * (1 - c)


class Tree:
    """Recursive branching with gravity, light seeking and gnarl."""

    def __init__(self, seed, levels=4, length=3.2, radius=0.2, spread=0.85, kids=(5, 5, 5, 4),
                 gnarl=0.22, up=0.12, ratio=0.62, leaf_level=2, leaves=9, trunk_clear=0.35, sides=7):
        self.r = np.random.default_rng(seed)
        self.kids, self.gnarl, self.up, self.ratio = kids, gnarl, up, ratio
        self.levels, self.spread, self.leaf_level = levels, spread, leaf_level
        self.leaves, self.trunk_clear, self.sides = leaves, trunk_clear, sides
        self.v, self.f, self.uv = [], [], []
        self.n = 0
        self.lp, self.ld, self.ln, self.ls = [], [], [], []
        self.length, self.radius = length, radius

    def grow(self, pos=(0, 0, 0), direction=(0, 0, 1)):
        self._branch(np.array(pos, float), norm(np.array(direction, float)), self.length, self.radius, 0)
        return self

    def _branch(self, p, d, length, rad, level):
        r = self.r
        segs = max(3, 9 - level * 2)
        pts, rads, dirs = [p.copy()], [rad], [d.copy()]
        for i in range(segs):
            t = (i + 1) / segs
            d = norm(d + r.normal(0, self.gnarl * (0.6 + level * 0.25), 3) + np.array([0, 0, self.up]))
            p = p + d * length / segs
            pts.append(p.copy())
            rads.append(rad * (1 - 0.72 * t))
            dirs.append(d.copy())
        self._tube(pts, rads, max(3, self.sides - level * 2))
        if level < self.levels - 1:
            k = self.kids[min(level, len(self.kids) - 1)]
            start = self.trunk_clear if level == 0 else 0.18
            phase = r.uniform(0, 6.28)
            for j in range(k):
                t = start + (1 - start) * (j + r.uniform(0.2, 1.0)) / k
                x = min(t, 0.999) * segs
                i = int(x)
                q = pts[i] + (pts[i + 1] - pts[i]) * (x - i)
                base = dirs[i]
                side = rotate(perp(base), base, phase + j * 2.4 + r.normal(0, 0.3))
                a = self.spread * r.uniform(0.75, 1.25)
                nd = norm(base * math.cos(a) + side * math.sin(a))
                self._branch(q, nd, length * self.ratio * r.uniform(0.75, 1.2) * (1.15 - 0.4 * t),
                             max(rads[i] * 0.55, 0.004), level + 1)
        if level >= self.leaf_level:
            m = self.leaves if level == self.levels - 1 else self.leaves // 2
            for _ in range(m):
                t = r.uniform(0.25, 1.0) * segs
                i = min(int(t), segs - 1)
                q = pts[i] + (pts[i + 1] - pts[i]) * (t - i)
                out = norm(dirs[i] * 0.5 + r.normal(0, 0.75, 3) + np.array([0, 0, -0.12]))
                nn = norm(np.array([0, 0, 1.0]) + r.normal(0, 0.55, 3))
                self.lp.append(q)
                self.ld.append(out)
                self.ln.append(nn)
                self.ls.append(r.uniform(0.7, 1.25))

    def _tube(self, pts, rads, sides):
        ring = []
        ref = perp(norm(pts[1] - pts[0]))
        dist = 0
        for i, (p, r) in enumerate(zip(pts, rads)):
            d = norm(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            ref = norm(ref - d * np.dot(ref, d))
            b = np.cross(d, ref)
            if i:
                dist += np.linalg.norm(p - pts[i - 1])
            for s in range(sides + 1):
                a = 2 * math.pi * s / sides
                self.v.append(p + (ref * math.cos(a) + b * math.sin(a)) * r)
                self.uv.append((s / sides * 2, dist * 1.2))
            ring.append(self.n)
            self.n += sides + 1
        for a, b in zip(ring[:-1], ring[1:]):
            for s in range(sides):
                self.f.append((a + s, a + s + 1, b + s + 1, b + s))

    def arrays(self):
        lp, ld, ln = map(np.array, (self.lp, self.ld, self.ln))
        ld = norm(ld)
        ln = norm(ln - ld * np.sum(ln * ld, 1, keepdims=True))
        return dict(v=np.array(self.v), f=np.array(self.f), uv=np.array(self.uv),
                    lp=lp, ld=ld, ln=ln, ls=np.array(self.ls))


# half outline of an English oak leaf: (along, half width)
OAK = [(0.0, 0.012), (0.14, 0.018), (0.2, 0.09), (0.28, 0.15), (0.34, 0.09), (0.43, 0.2), (0.52, 0.25),
       (0.57, 0.14), (0.67, 0.27), (0.76, 0.27), (0.8, 0.16), (0.9, 0.17), (0.97, 0.09), (1.0, 0.0)]
OAK_LOW = [(0.0, 0.015), (0.28, 0.15), (0.5, 0.25), (0.57, 0.15), (0.74, 0.27), (1.0, 0.0)]


def leaf_mesh(outline):
    """Leaf along +Y with normal +Z, folded a little at the midrib."""
    v, f = [], []
    for y, w in outline:
        curl = -0.12 * y * y
        v += [(-w, y, curl + w * 0.25), (0, y, curl), (w, y, curl + w * 0.25)]
    for i in range(len(outline) - 1):
        a, b = i * 3, i * 3 + 3
        f += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1)]
    return np.array(v), np.array(f)


def bake_leaves(t, outline, size, keep=1.0, seed=0):
    """All leaves of a tree as one mesh, plus a random value per leaf."""
    r = np.random.default_rng(seed)
    n = len(t['lp'])
    idx = np.where(r.random(n) < keep)[0]
    lv, lf = leaf_mesh(outline)
    x = np.cross(t['ld'][idx], t['ln'][idx])
    s = (t['ls'][idx] * size)[:, None, None]
    V = (lv[None, :, 0:1] * x[:, None] + lv[None, :, 1:2] * t['ld'][idx][:, None]
         + lv[None, :, 2:3] * t['ln'][idx][:, None]) * s + t['lp'][idx][:, None]
    F = lf[None] + (np.arange(len(idx)) * len(lv))[:, None, None]
    return V.reshape(-1, 3), F.reshape(-1, 4), np.repeat(r.random(len(idx)), len(lv))


def grass_clump(seed, blades=60, radius=0.22, height=0.4, width=0.006, lean=0.5, segs=4, seedheads=0.0):
    r = np.random.default_rng(seed)
    V, F, H = [], [], []
    n = 0
    for _ in range(blades):
        a, q = r.uniform(0, 6.28), radius * math.sqrt(r.random())
        base = np.array([math.cos(a) * q, math.sin(a) * q, 0])
        h = height * r.uniform(0.45, 1.15)
        dr = r.uniform(0, 6.28)
        d = np.array([math.cos(dr), math.sin(dr), 0])
        side = np.array([-d[1], d[0], 0])
        bend = lean * r.uniform(0.2, 1.2) * h
        rnd = r.random()
        stalk = r.random() < seedheads
        for i in range(segs + 1):
            t = i / segs
            w = width * (1 - t ** 2) * r.uniform(0.9, 1.1) + 0.0004
            if stalk:
                h2, w = h * 1.7, width * 0.35 + (width * 1.5 if 0.7 < t < 0.98 else 0)
            else:
                h2 = h
            c = base + d * bend * t * t + np.array([0, 0, h2 * (t - 0.25 * lean * t * t)])
            V += [c - side * w, c + side * w]
            H += [t * 0.98 + (1 if stalk else 0), rnd]
        for i in range(segs):
            b = n + i * 2
            F.append((b, b + 1, b + 3, b + 2))
        n += (segs + 1) * 2
    # H holds (height, random) per ring; expand to per-vertex
    H = np.array(H).reshape(-1, 2)
    return np.array(V), np.array(F), np.repeat(H, 2, axis=0)
