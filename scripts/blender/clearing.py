"""Path-trace the clearing for one season.

blender -b --python scripts/blender/clearing.py -- <summer|fall|late|winter|spring|depth> <out.png> <width> <samples>

Every season uses the same seeds and viewpoint, so the plates line up and the
site can morph between them.
"""
import math, os, sys
import bpy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flora

season, out, width, samples = sys.argv[sys.argv.index('--') + 1:][:4]
width, samples = int(width), int(samples)
DEPTH = season == 'depth'
S = 'summer' if DEPTH else season
R = np.random.default_rng(7)

LOOK = {
    #          sun colour          str  angle  sky colour          str   exposure
    'summer': ((1.0, 0.86, 0.62), 9.0, 0.02, (0.52, 0.70, 1.0), 1.7, 0.0),
    'fall':   ((1.0, 0.74, 0.44), 8.5, 0.03, (0.62, 0.72, 0.95), 0.95, 0.0),
    'late':   ((1.0, 0.82, 0.66), 3.0, 0.10, (0.70, 0.76, 0.88), 1.05, 0.0),
    'winter': ((1.0, 0.86, 0.74), 2.6, 0.10, (0.72, 0.82, 1.0), 0.95, -0.15),
    'spring': ((1.0, 0.95, 0.86), 2.2, 0.25, (0.74, 0.84, 0.94), 1.25, 0.0),
}
LEAF = {  # ramp over a random value per leaf
    'summer': [(0.045, 0.095, 0.02), (0.085, 0.16, 0.03), (0.16, 0.22, 0.045)],
    'fall': [(0.30, 0.055, 0.02), (0.50, 0.16, 0.025), (0.55, 0.31, 0.05), (0.42, 0.34, 0.06), (0.17, 0.20, 0.04)],
    'late': [(0.20, 0.07, 0.02), (0.30, 0.13, 0.03), (0.33, 0.20, 0.06)],
    'winter': [(0.12, 0.06, 0.03)] * 3,
    'spring': [(0.15, 0.22, 0.05), (0.22, 0.30, 0.07), (0.32, 0.36, 0.11)],
}
BIRCH = {  # smaller, paler leaves that turn gold earlier than the oaks
    'summer': [(0.075, 0.14, 0.028), (0.12, 0.21, 0.04), (0.20, 0.27, 0.06)],
    'fall': [(0.52, 0.33, 0.035), (0.62, 0.44, 0.06), (0.36, 0.33, 0.06)],
    'late': [(0.36, 0.22, 0.05)] * 3,
    'winter': [(0.12, 0.06, 0.03)] * 3,
    'spring': [(0.20, 0.30, 0.06), (0.30, 0.40, 0.09), (0.38, 0.42, 0.14)],
}
LEAF_KEEP = {'summer': 1.0, 'fall': 0.86, 'late': 0.05, 'winter': 0.0, 'spring': 0.62}
LEAF_SIZE = {'summer': 1.0, 'fall': 0.98, 'late': 0.9, 'winter': 1.0, 'spring': 0.74}
GRASS = {  # (root, tip, dry tip, dry amount)
    'summer': ((0.03, 0.075, 0.012), (0.15, 0.27, 0.035), (0.42, 0.34, 0.12), 0.42),
    'fall': ((0.04, 0.05, 0.015), (0.19, 0.20, 0.05), (0.44, 0.30, 0.11), 0.55),
    'late': ((0.05, 0.045, 0.02), (0.22, 0.17, 0.07), (0.36, 0.26, 0.12), 0.85),
    'winter': ((0.12, 0.09, 0.05), (0.34, 0.26, 0.15), (0.42, 0.33, 0.2), 0.9),
    'spring': ((0.03, 0.065, 0.016), (0.13, 0.22, 0.045), (0.27, 0.30, 0.10), 0.42),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
COL = scene.collection


# ---------- materials ----------
def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new('ShaderNodeOutputMaterial')

    def N(kind, **kw):
        n = nt.nodes.new(kind)
        for k, v in kw.items():
            if k.startswith('i_'):
                n.inputs[k[2:].replace('_', ' ')].default_value = v
            else:
                setattr(n, k, v)
        return n
    return m, nt, N, lambda a, b: nt.links.new(a, b), out_n


def ramp(N, cols, stops=None):
    n = N('ShaderNodeValToRGB')
    e = n.color_ramp.elements
    stops = stops or [i / (len(cols) - 1) for i in range(len(cols))]
    while len(e) < len(cols):
        e.new(0.5)
    for el, s, c in zip(e, stops, cols):
        el.position, el.color = s, (*c, 1)
    return n


def foliage(N, L, color, rough=0.5, trans=0.5):
    p = N('ShaderNodeBsdfPrincipled', i_Roughness=rough)
    t = N('ShaderNodeBsdfTranslucent')
    mix = N('ShaderNodeMixShader')
    mix.inputs[0].default_value = trans
    bright = N('ShaderNodeHueSaturation')
    bright.inputs['Value'].default_value = 1.9
    bright.inputs['Saturation'].default_value = 1.08
    L(color, p.inputs['Base Color']); L(color, bright.inputs['Color'])
    L(bright.outputs[0], t.inputs['Color'])
    # some leaves are waxy, some dull, so the light breaks up across a crown
    g = N('ShaderNodeNewGeometry'); mr = N('ShaderNodeMapRange'); mr.inputs[3].default_value = rough * 0.62; mr.inputs[4].default_value = min(1, rough * 1.5)
    L(g.outputs['Random Per Island'], mr.inputs[0]); L(mr.outputs[0], p.inputs['Roughness'])
    L(p.outputs[0], mix.inputs[1]); L(t.outputs[0], mix.inputs[2])
    return mix.outputs[0]


def mat_leaf(name, tint=1.0, cols=None):
    m, nt, N, L, o = material(name)
    a = N('ShaderNodeAttribute', attribute_name='rnd')
    oi = N('ShaderNodeObjectInfo')
    add = N('ShaderNodeMath', operation='MULTIPLY_ADD')
    L(oi.outputs['Random'], add.inputs[0]); add.inputs[1].default_value = 0.6
    half = N('ShaderNodeMath', operation='MULTIPLY'); half.inputs[1].default_value = 0.4
    L(a.outputs['Fac'], half.inputs[0]); L(half.outputs[0], add.inputs[2])
    c = ramp(N, [tuple(x * tint for x in col) for col in (cols or LEAF)[S]])
    L(add.outputs[0], c.inputs[0])
    L(foliage(N, L, c.outputs[0], 0.42), o.inputs[0])
    return m


def mat_bark(birch=False):
    m, nt, N, L, o = material('birch' if birch else 'bark')
    tc = N('ShaderNodeTexCoord')
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9; n.inputs['Detail'].default_value = 8
    L(tc.outputs['UV'], n.inputs['Vector'])
    c = ramp(N, [(0.022, 0.017, 0.012), (0.12, 0.095, 0.07)], [0.3, 0.75])
    L(n.outputs[0], c.inputs[0])
    p = N('ShaderNodeBsdfPrincipled', i_Roughness=0.9 if S != 'spring' else 0.45)
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.6; b.inputs['Distance'].default_value = 0.03
    L(n.outputs[0], b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    col = c.outputs[0]
    pos = N('ShaderNodeNewGeometry')
    if birch:  # chalky bark with dark bands across it
        mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 9, 1); L(tc.outputs['UV'], mp.inputs[0])
        bn = N('ShaderNodeTexNoise'); bn.inputs['Scale'].default_value = 1.6; bn.inputs['Detail'].default_value = 5; L(mp.outputs[0], bn.inputs['Vector'])
        bc = ramp(N, [(0.05, 0.04, 0.035), (0.42, 0.39, 0.34), (0.62, 0.59, 0.53)], [0.36, 0.46, 0.7]); L(bn.outputs[0], bc.inputs[0])
        hz = N('ShaderNodeSeparateXYZ'); L(pos.outputs['Position'], hz.inputs[0])  # only the trunk is white, the twigs are dark
        tw = N('ShaderNodeMapRange'); tw.inputs[1].default_value = 3.2; tw.inputs[2].default_value = 7.0; L(hz.outputs[2], tw.inputs[0])
        tm = N('ShaderNodeMix', data_type='RGBA'); L(tw.outputs[0], tm.inputs['Factor']); L(bc.outputs[0], tm.inputs[6]); tm.inputs[7].default_value = (0.07, 0.045, 0.035, 1); col = tm.outputs[2]
    else:  # lichen in patches, moss near the foot
        ln = N('ShaderNodeTexNoise'); ln.inputs['Scale'].default_value = 3.2; ln.inputs['Detail'].default_value = 7; L(pos.outputs['Position'], ln.inputs['Vector'])
        lk = ramp(N, [(0, 0, 0), (0.6, 0.6, 0.6)], [0.55, 0.68]); L(ln.outputs[0], lk.inputs[0])
        lm = N('ShaderNodeMix', data_type='RGBA'); L(lk.outputs[0], lm.inputs['Factor']); L(col, lm.inputs[6]); lm.inputs[7].default_value = (0.13, 0.15, 0.09, 1); col = lm.outputs[2]
    if S == 'winter':
        g = N('ShaderNodeNewGeometry'); sx = N('ShaderNodeSeparateXYZ')
        L(g.outputs['Normal'], sx.inputs[0])
        k = ramp(N, [(0, 0, 0), (1, 1, 1)], [0.25, 0.55]); L(sx.outputs[2], k.inputs[0])
        mx = N('ShaderNodeMix', data_type='RGBA')
        L(k.outputs[0], mx.inputs['Factor']); L(col, mx.inputs[6]); mx.inputs[7].default_value = (0.86, 0.9, 0.95, 1)
        col = mx.outputs[2]
    L(col, p.inputs['Base Color']); L(p.outputs[0], o.inputs[0])
    return m


def mat_grass():
    m, nt, N, L, o = material('grass')
    root, tip, dry, amount = GRASS[S]
    h = N('ShaderNodeAttribute', attribute_name='h')
    r = N('ShaderNodeAttribute', attribute_name='rnd')
    oi = N('ShaderNodeObjectInfo')
    big = N('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 0.16; big.inputs['Detail'].default_value = 3
    L(oi.outputs['Location'], big.inputs['Vector'])
    s = N('ShaderNodeMath', operation='MULTIPLY_ADD'); s.inputs[1].default_value = 0.45
    L(r.outputs['Fac'], s.inputs[0]); L(big.outputs[0], s.inputs[2])
    k = ramp(N, [(0, 0, 0), (1, 1, 1)], [1.02 - amount * 0.62, 1.22 - amount * 0.55]); L(s.outputs[0], k.inputs[0])
    tipmix = N('ShaderNodeMix', data_type='RGBA')
    L(k.outputs[0], tipmix.inputs['Factor']); tipmix.inputs[6].default_value = (*tip, 1); tipmix.inputs[7].default_value = (*dry, 1)
    g = N('ShaderNodeMix', data_type='RGBA'); L(h.outputs['Fac'], g.inputs['Factor'])
    g.inputs[6].default_value = (*root, 1); L(tipmix.outputs[2], g.inputs[7])
    L(foliage(N, L, g.outputs[2], 0.5 if S != 'spring' else 0.28, 0.45), o.inputs[0])
    return m


def mat_ground():
    m, nt, N, L, o = material('ground')
    tc = N('ShaderNodeTexCoord')
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.4; n.inputs['Detail'].default_value = 12
    L(tc.outputs['Object'], n.inputs['Vector'])
    cols = [(0.6, 0.68, 0.8), (0.86, 0.9, 0.96)] if S == 'winter' else [(0.018, 0.016, 0.008), (0.05, 0.05, 0.018)]
    c = ramp(N, cols, [0.3, 0.7]); L(n.outputs[0], c.inputs[0])
    p = N('ShaderNodeBsdfPrincipled', i_Roughness=1.0); p.inputs['Specular IOR Level'].default_value = 0.0
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.35; b.inputs['Distance'].default_value = 0.12
    L(n.outputs[0], b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    L(c.outputs[0], p.inputs['Base Color']); L(p.outputs[0], o.inputs[0])
    return m


def mat_flat(name, col, trans=0.35):
    m, nt, N, L, o = material(name)
    rgb = N('ShaderNodeRGB'); rgb.outputs[0].default_value = (*col, 1)
    L(foliage(N, L, rgb.outputs[0], 0.5, trans), o.inputs[0])
    return m


# ---------- meshes ----------
def mesh(name, v, f, mats, attrs=None, uv=None, midx=None, smooth=False):
    me = bpy.data.meshes.new(name)
    v, f = np.asarray(v, np.float32), np.asarray(f, np.int32)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    k = f.shape[1]
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f), dtype=np.int32) * k)
    if uv is not None:
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(uv, np.float32)[f.ravel()].ravel())
    for key, val in (attrs or {}).items():
        me.attributes.new(key, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(val, np.float32))
    for m in mats:
        me.materials.append(m)
    if midx is not None:
        me.polygons.foreach_set('material_index', np.asarray(midx, np.int32))
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    me.update(calc_edges=True); me.validate()
    return bpy.data.objects.new(name, me)


def plant(name, t, leaf_size, outline, bark, leaf, keep=None):
    a = t.arrays()
    keep = LEAF_KEEP[S] if keep is None else keep
    V, F, rnd, mi, uv = [a['v']], [a['f']], [np.zeros(len(a['v']))], [np.zeros(len(a['f']))], [a['uv']]
    if keep > 0:
        lv, lf, lr = flora.bake_leaves(a, outline, leaf_size * LEAF_SIZE[S], keep, 3)
        V.append(lv); F.append(lf + len(a['v'])); rnd.append(lr); mi.append(np.ones(len(lf))); uv.append(np.zeros((len(lv), 2)))
    return mesh(name, np.concatenate(V), np.concatenate(F), [bark, leaf], {'rnd': np.concatenate(rnd)},
                np.concatenate(uv), np.concatenate(mi), smooth=True)


def ground_z(x, y):
    return 0.16 * np.sin(x * 0.21 + 1) * np.cos(y * 0.17) + 0.07 * np.sin(x * 0.6 + y * 0.43) + np.clip(y - 30, 0, 60) * 0.022


def scatter(name, objs, x, y, scale, tilt=0.0, sink=0.0, rz=None, seed=1):
    """Instance objs on points through a small geometry-nodes graph."""
    r = np.random.default_rng(seed)
    n = len(x)
    lib = bpy.data.collections.new(name + '_lib')
    for o in objs:
        lib.objects.link(o)
    pts = bpy.data.meshes.new(name)
    pts.vertices.add(n)
    pts.vertices.foreach_set('co', np.stack([x, y, ground_z(x, y) - sink], 1).astype(np.float32).ravel())
    rot = np.stack([r.normal(0, tilt, n), r.normal(0, tilt, n), r.uniform(0, 6.283, n) if rz is None else rz], 1)
    pts.attributes.new('rot', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', rot.astype(np.float32).ravel())
    pts.attributes.new('scl', 'FLOAT', 'POINT').data.foreach_set('value', np.broadcast_to(scale, n).astype(np.float32))
    pts.attributes.new('pick', 'INT', 'POINT').data.foreach_set('value', r.integers(0, len(objs), n).astype(np.int32))
    ob = bpy.data.objects.new(name, pts); COL.objects.link(ob)
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nn = g.nodes.new
    gi, go, iop, ci = nn('NodeGroupInput'), nn('NodeGroupOutput'), nn('GeometryNodeInstanceOnPoints'), nn('GeometryNodeCollectionInfo')
    ci.inputs[0].default_value = lib
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True

    def attr(nm, ty):
        a = nn('GeometryNodeInputNamedAttribute'); a.data_type = ty; a.inputs[0].default_value = nm
        return next(s for s in a.outputs if s.enabled and s.name == 'Attribute')
    e2r = nn('FunctionNodeEulerToRotation')
    lk = g.links.new
    lk(gi.outputs[0], iop.inputs['Points']); lk(ci.outputs[0], iop.inputs['Instance'])
    iop.inputs['Pick Instance'].default_value = True
    lk(attr('pick', 'INT'), iop.inputs['Instance Index'])
    lk(attr('rot', 'FLOAT_VECTOR'), e2r.inputs[0]); lk(e2r.outputs[0], iop.inputs['Rotation'])
    lk(attr('scl', 'FLOAT'), iop.inputs['Scale']); lk(iop.outputs[0], go.inputs[0])
    ob.modifiers.new('scatter', 'NODES').node_group = g


# ---------- scene ----------
bark, leaf, leaf_dark, grass, ground = mat_bark(), mat_leaf('leaf'), mat_leaf('leafd', 0.62), mat_grass(), mat_ground()
birch, birch_leaf = mat_bark(True), mat_leaf('birchleaf', 1.0, BIRCH)

gx, gy = np.meshgrid(np.linspace(-90, 90, 220), np.linspace(-6, 120, 180))
v = np.stack([gx.ravel(), gy.ravel(), ground_z(gx, gy).ravel()], 1)
i = np.arange(179)[:, None] * 220 + np.arange(219)[None]
f = np.stack([i, i + 1, i + 221, i + 220], -1).reshape(-1, 4)
COL.objects.link(mesh('ground', v, f, [ground], smooth=True))

T = flora.Tree
trees = [plant(f'tree{k}', T(20 + k, levels=5, length=ln, radius=0.24, kids=(8, 6, 5, 4), leaf_level=3, leaves=13,
                             spread=sp, gnarl=0.17, up=up, ratio=0.6, trunk_clear=tc).grow(), 0.36, flora.OAK_LOW, bark, lf)
         for k, (ln, sp, up, tc, lf) in enumerate([(7.5, 0.95, 0.07, 0.3, leaf), (9.5, 0.7, 0.14, 0.32, leaf_dark),
                                                   (8.2, 0.85, 0.1, 0.22, leaf), (10.5, 0.55, 0.18, 0.28, leaf_dark)])]
young = plant('young', T(41, levels=5, length=3.4, radius=0.07, kids=(9, 5, 4, 3), leaf_level=3, leaves=9, spread=0.75,
                         gnarl=0.14, up=0.14, ratio=0.5, trunk_clear=0.3).grow(), 0.17, flora.OAK_LOW, bark, leaf)


birches = [plant(f'birch{k}', T(120 + k, levels=5, length=ln, radius=0.13, kids=(10, 6, 5, 3), leaf_level=3, leaves=11, spread=0.62,
                                gnarl=0.1, up=0.1, ratio=0.44, trunk_clear=0.26).grow(), 0.17, flora.OAK_LOW, birch, birch_leaf) for k, ln in enumerate((9.5, 8.2))]


def bush(seed, h):
    t = T(seed, levels=4, length=h, radius=0.03, kids=(6, 5, 4), leaf_level=2, leaves=11, spread=0.7, gnarl=0.25,
          up=0.08, ratio=0.55, trunk_clear=0.1)
    r = np.random.default_rng(seed)
    for _ in range(9):
        a = r.uniform(0, 6.28)
        t.grow((0.25 * math.cos(a), 0.25 * math.sin(a), 0), (math.cos(a) * 0.6, math.sin(a) * 0.6, 1))
    return t


bushes = [plant(f'bush{k}', bush(60 + k, 1.5 + 0.35 * k), 0.17, flora.OAK_LOW, bark, [leaf, leaf_dark, leaf][k]) for k in range(3)]
sapling = [plant(f'sap{k}', T(80 + k, levels=3, length=1.0, radius=0.011, kids=(7, 4), leaf_level=1, leaves=6, spread=0.8,
                              gnarl=0.12, up=0.16, ratio=0.4).grow(), 0.1, flora.OAK, bark, leaf) for k in range(3)]

# tree wall: three staggered rows that close in at the sides, leaving sky in the middle left
tx, ty, ts = [], [], []
for row, (y0, step) in enumerate([(46, 5.2), (54, 4.6), (64, 4.4)]):
    for x in np.arange(-62, 62, step):
        xx = x + R.uniform(-1.6, 1.6)
        yy = y0 + R.uniform(-2.5, 2.5) - (abs(xx) / 60) ** 2 * 20
        dip = 1 - 0.34 * math.exp(-((xx + 12) / 13) ** 2)
        tx.append(xx); ty.append(yy); ts.append(R.uniform(0.8, 1.15) * dip * (0.92 + row * 0.1))
scatter('trees', trees, np.array(tx), np.array(ty), np.array(ts), 0.04, 0.1, seed=5)
scatter('young', [young], np.array([-9.5, 6.5, -17.0]), np.array([27.0, 38.0, 34.0]), np.array([1.15, 0.9, 1.0]), 0.03, 0.05, seed=8)
# small stands of birch just in front of the oaks
scatter('birches', birches, np.array([-18.5, -16.2, -13.6, 15.5, 18.2, 20.4, 36.0]), np.array([33.0, 36.0, 34.0, 41.0, 39.0, 42.0, 31.0]), np.array([1.0, 0.86, 1.1, 0.95, 1.08, 0.84, 1.0]), 0.05, 0.1, seed=21)
bx = R.uniform(-55, 55, 150)
by = 43 - (np.abs(bx) / 55) ** 2 * 18 + R.uniform(-3, 6, 150)
scatter('bushes', bushes, bx, by, R.uniform(0.7, 1.5, 150), 0.08, 0.1, seed=9)
scatter('sap', sapling, np.array([-1.35, 1.75, 2.5, -3.6, 4.4, -5.8, 0.6]), np.array([4.4, 5.0, 6.3, 7.4, 8.6, 10.0, 11.5]),
        np.array([0.95, 0.85, 0.7, 0.9, 1.0, 1.1, 0.8]), 0.08, 0.02, seed=10)

wet = {'winter': 0.4, 'fall': 0.8, 'late': 0.55, 'spring': 0.66}.get(S, 1.0)


def clumps(n, blades, rad, h, w, seeds, heads):
    res = []
    for k in range(n):
        gv, gf, gh = flora.grass_clump(seeds + k, blades, rad, h * wet, w, 0.7, 4, heads if k % 2 else 0)
        res.append(mesh(f'g{seeds + k}', gv, gf, [grass], {'h': np.clip(gh[:, 0], 0, 1), 'rnd': gh[:, 1]}))
    return res


def field(n, y0, y1, wide):
    y = y0 + (y1 - y0) * R.random(n) ** 0.75
    return R.uniform(-1, 1, n) * (y * wide + 2.5), y


keep = 0.16 if S == 'winter' else 1.0
x, y = field(int(9500 * keep), 1.2, 13, 0.85)
scatter('near', clumps(5, 130, 0.22, 0.36, 0.0024, 100, 0.10), x, y, R.uniform(0.6, 1.25, len(x)), 0.1, 0.01, seed=11)
x, y = field(int(17000 * keep), 11, 50, 0.95)
scatter('far', clumps(4, 130, 0.45, 0.46, 0.0055, 200, 0.22), x, y, R.uniform(0.6, 1.3, len(x)), 0.1, 0.02, seed=12)


def flower(name, col, centre, petals, size, h):
    V, F, M = [], [], []
    def quad(a, b, c, d, m):
        n = len(V); V.extend([a, b, c, d]); F.append((n, n + 1, n + 2, n + 3)); M.append(m)
    V2 = 0.0016
    quad((-V2, 0, 0), (V2, 0, 0), (V2, 0.02, h), (-V2, 0.02, h), 0)
    quad((0, -V2, 0), (0, V2, 0), (0.0, 0.02 + V2, h), (0.0, 0.02 - V2, h), 0)
    for k in range(petals):
        a = 6.283 * k / petals; b = 2.6 / petals
        p = lambda ang, q, z: (math.cos(ang) * q * size, 0.02 + math.sin(ang) * q * size, h + z * size)
        quad(p(a, 0.15, 0), p(a - b, 0.75, 0.25), p(a, 1.0, 0.3), p(a + b, 0.75, 0.25), 1)
    for k in range(4):
        a = 1.571 * k; p = lambda ang, q, z: (math.cos(ang) * q * size, 0.02 + math.sin(ang) * q * size, h + z * size)
        quad(p(a, 0.28, 0.1), p(a + 1.571, 0.28, 0.1), p(a + 1.571, 0.1, 0.3), p(a, 0.1, 0.3), 2)
    stem = mat_flat(name + 's', (0.06, 0.14, 0.02))
    return mesh(name, V, F, [stem, mat_flat(name, col), mat_flat(name + 'c', centre)], midx=M)


if S in ('summer', 'spring'):
    kinds = [((0.85, 0.85, 0.82), (0.8, 0.5, 0.02), 11, 0.026, 0.46), ((0.16, 0.12, 0.62), (0.1, 0.05, 0.3), 9, 0.024, 0.5),
             ((0.85, 0.62, 0.02), (0.6, 0.35, 0.01), 6, 0.018, 0.42), ((0.72, 0.04, 0.02), (0.02, 0.01, 0.02), 4, 0.036, 0.52)]
    if S == 'spring':
        kinds = [((0.85, 0.7, 0.04), (0.7, 0.45, 0.01), 8, 0.02, 0.2)]
    fl = [flower(f'fl{k}', *a) for k, a in enumerate(kinds)]
    c = R.integers(0, 40, 2600)
    cx, cy = field(40, 3, 34, 0.75)
    x, y = cx[c] + R.normal(0, 1.3, 2600), cy[c] + R.normal(0, 1.3, 2600)
    ok = y > 2.6
    scatter('flowers', fl, x[ok], y[ok], R.uniform(0.8, 1.35, ok.sum()), 0.16, 0, seed=13)

if S in ('fall', 'late'):
    lv, lf = flora.leaf_mesh(flora.OAK)
    lv = (lv - [0, 0.5, 0]) * 0.11
    litter = [mesh(f'lit{k}', lv * [1, 1, 1 + k], lf, [leaf], {'rnd': np.full(len(lv), k / 2)}) for k in range(3)]
    n = 45000 if S == 'fall' else 90000
    x, y = field(n, 1.6, 40, 0.95)
    scatter('litter', litter, x, y, R.uniform(0.7, 1.4, n), 0.6, -R.uniform(0.05, 0.3 if S == 'fall' else 0.2, n), seed=14)

# ---------- light, camera, render ----------
sc, ss, sa, kc, ks, ex = LOOK[S]
sun = bpy.data.lights.new('sun', 'SUN'); sun.color, sun.energy, sun.angle = sc, ss, sa
so = bpy.data.objects.new('sun', sun); COL.objects.link(so)
az, el = math.radians(20), math.radians(24)
from mathutils import Vector
so.rotation_euler = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))).to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value, bg.inputs[1].default_value = (*kc, 1), ks

cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); COL.objects.link(co); scene.camera = co
cam.sensor_width, cam.lens = 36, 26
co.location = (0, 0, 1.6); co.rotation_euler = (math.radians(90.5), 0, 0)

scene.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
pr.compute_device_type = 'METAL'; pr.get_devices()
for d in pr.devices:
    d.use = d.type == 'METAL'
cy_ = scene.cycles
cy_.device = 'GPU'; cy_.samples = samples; cy_.use_denoising = not DEPTH; cy_.use_adaptive_sampling = True
cy_.max_bounces, cy_.transmission_bounces, cy_.diffuse_bounces, cy_.glossy_bounces = 6, 4, 4, 2
scene.render.resolution_x, scene.render.resolution_y = width, round(width * 9 / 16)
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
vs = scene.view_settings
vs.view_transform = 'AgX'; vs.look = 'AgX - Medium High Contrast'; vs.exposure = ex + 0.35

if DEPTH:  # brightness = 2 m / distance
    m, nt, N, L, o = material('depth')
    c = N('ShaderNodeCameraData'); d = N('ShaderNodeMath', operation='DIVIDE'); d.inputs[0].default_value = 2.0
    e = N('ShaderNodeEmission'); L(c.outputs['View Z Depth'], d.inputs[1]); L(d.outputs[0], e.inputs['Color']); L(e.outputs[0], o.inputs[0])
    bpy.context.view_layer.material_override = m
    vs.view_transform, vs.look, vs.exposure = 'Raw', 'None', 0
    scene.render.image_settings.color_depth = '16'
scene.render.filepath = os.path.abspath(out)
bpy.ops.render.render(write_still=True)
