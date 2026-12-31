"""Near foreground: verge built from Poly Haven grass scans (CC0) and a raked gravel trap with real stones."""
import bpy, math
import numpy as np
from f1car import D, M, new, img, TAU
C = bpy.context.scene.collection
GY0, GY1 = 11.0, 15.25; ridge = lambda x, y: .022 * np.sin(y * TAU * 4 + .5 * np.sin(x * TAU)) - .012
def load(name):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{D}/dl/{name}/{name}.gltf'); out = {}
    for o in sorted(set(bpy.data.objects) - old, key=lambda q: q.name):                      # sorted: every run must grow the same grass
        if o.type == 'MESH':
            me = o.data; n = len(me.vertices); v = np.empty(n * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); w = np.array(o.matrix_world); v = v @ w[:3, :3].T; v -= [v[:, 0].mean(), v[:, 1].mean(), max(v[:, 2].min(), -.03) if v[:, 2].min() < 0 else v[:, 2].min()]; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', T); Lp = np.empty(len(T), int); me.loop_triangles.foreach_get('loops', Lp); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); out[o.name] = (v, T.reshape(-1, 3), uv.reshape(-1, 2)[Lp], me.materials[0])
        bpy.data.objects.remove(o)
    return out
def tint(m, name):
    """Per-patch and per-plant colour drift from fresh to dry, plus light through the blades."""
    t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); L = t.links.new; N = t.nodes.new; b0 = p.inputs['Base Color'].links[0].from_socket; lift = N('ShaderNodeVectorMath'); lift.operation = 'MULTIPLY'; lift.inputs[1].default_value = (2.6, 2.3, 1.8); L(b0, lift.inputs[0]); b = lift.outputs[0]; g = N('ShaderNodeNewGeometry'); z = N('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = .8; z.inputs['Detail'].default_value = 5; L(g.outputs['Position'], z.inputs['Vector']); a = N('ShaderNodeAttribute'); a.attribute_name = 'dry'
    s = N('ShaderNodeMath'); s.operation = 'MULTIPLY_ADD'; L(z.outputs[0], s.inputs[0]); s.inputs[1].default_value = 3.2; s.inputs[2].default_value = -1.5; q = N('ShaderNodeMath'); q.operation = 'ADD'; q.use_clamp = True; L(s.outputs[0], q.inputs[0]); L(a.outputs['Fac'], q.inputs[1]); h = N('ShaderNodeHueSaturation'); h.inputs['Hue'].default_value = .455; h.inputs['Saturation'].default_value = .72; h.inputs['Value'].default_value = 1.9; L(b, h.inputs['Color']); x = N('ShaderNodeMix'); x.data_type = 'RGBA'; L(q.outputs[0], x.inputs['Factor']); L(b, x.inputs[6]); L(h.outputs[0], x.inputs[7]); L(x.outputs[2], p.inputs['Base Color'])
    tr = N('ShaderNodeBsdfTranslucent'); L(x.outputs[2], tr.inputs[0]); mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = .42; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); L(p.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); al = N('ShaderNodeTexImage'); al.image = img(f'{D}/dl/{name}/alpha.png', True); al.interpolation = 'Closest' if 0 else 'Linear'; tp = N('ShaderNodeBsdfTransparent'); m2 = N('ShaderNodeMixShader'); L(al.outputs[0], m2.inputs[0]); L(tp.outputs[0], m2.inputs[1]); L(mx.outputs[0], m2.inputs[2]); L(m2.outputs[0], o.inputs['Surface'])
def patch(name, plants, R):
    """plants: (source, x, y, scale, turn, lean, dry). One mesh per 1 m square, one slot per species."""
    V, F, U, S, Dr, mats, o = [], [], [], [], [], [], 0
    for (v, T, uv, m), x, y, s, r, le, dr in plants:
        if m not in mats: mats.append(m)
        c, k = math.cos(r), math.sin(r); q = v * s; q = np.c_[q[:, 0] * c - q[:, 1] * k + le * q[:, 2], q[:, 0] * k + q[:, 1] * c, q[:, 2]] + [x, y, 0]; V.append(q); F.append(T + o); U.append(uv); S.append(np.full(len(T), mats.index(m))); Dr.append(np.full(len(q), dr)); o += len(q)
    V, F, U, S = np.concatenate(V), np.concatenate(F), np.concatenate(U), np.concatenate(S); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F)) * 3); me.uv_layers.new().data.foreach_set('uv', U.ravel()); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index', S); me.attributes.new('dry', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(Dr)); me.update(); me.validate(); return me
def inst(me, x, y, z, r, s): o = bpy.data.objects.new(me.name, me); C.objects.link(o); o.location = (x, y, z); o.rotation_euler[2] = r; o.scale = (s, s, s)
def build(R):
    bpy.ops.preferences.addon_enable(module='io_scene_gltf2'); be, g1, g2, we, da = (load(n) for n in ('grass_bermuda_01', 'grass_medium_01', 'grass_medium_02', 'weed_plant_02', 'dandelion_01'))
    for d, n in ((be, 'grass_bermuda_01'), (g1, 'grass_medium_01'), (g2, 'grass_medium_02'), (we, 'weed_plant_02'), (da, 'dandelion_01')):
        for m in sorted({q[3] for q in d.values()}, key=lambda q: q.name): tint(m, n)
    pick = lambda d, *k: [q for n, q in d.items() if any(w in n for w in k)]
    short, dead, seed, tiny, small, tall, mid = pick(be, 'medium', 'small'), pick(be, 'dead', 'flattened'), pick(be, 'seedling'), pick(g1, 'tiny'), pick(g1, 'small', 'mid_b'), pick(g1, 'tall'), pick(g2, '_a', '_b', '_c')[:3] + pick(g2, '_d')
    mid = [g2[k] for k in g2 if k[-1] in 'abc']; big = [g2[k] for k in g2 if k[-1] in 'de']; weed = [q for n, q in sorted({**we, **da}.items()) if len(q[1]) < 5000 and '02_c' not in n]
    def rec(*mix): return [(src[R.integers(len(src))], *R.uniform(-.55, .55, 2), R.uniform(*sc), R.uniform(0, TAU), R.normal(0, .18), np.clip(R.normal(dr, .22), -.3, 1)) for src, n, sc, dr in mix for _ in range(n)]
    lawn = [patch('lawn', rec((short, 420, (.7, 1.3), .0), (tiny, 130, (.6, 1.1), .1), (dead, 90, (.8, 1.5), .6), (small, 7, (.5, .9), .0), (weed, k % 3, (.6, 1.), 0)), R) for k in range(5)]
    rough = [patch('rough', rec((short, 260, (1, 1.8), .1), (tiny, 120, (1, 1.7), .15), (small, 22, (.8, 1.4), .1), (mid, 4 + 2 * k, (.6, 1.1), .15), (tall, 9 + 4 * k, (.8, 1.5), .5), (seed, 26, (1.4, 2.6), .6), (dead, 60, (1, 1.8), .8)), R) for k in range(5)]
    edge = [patch('edge', rec((small, 16, (.8, 1.4), .2), (mid, 6, (.7, 1.2), .2), (big, 1 + k % 2, (.6, 1.), .3), (tall, 26, (.9, 1.7), .7), (seed, 34, (1.6, 3.), .75), (tiny, 90, (1, 1.6), .3), (dead, 60, (1, 2), .9)), R) for k in range(4)]
    for x in np.arange(-36, 74, 1.):
        for y in np.arange(1.2, 11.1, 1.):
            q = math.sin(x * .33 + 1.7 * math.sin(y * .5)) + .7 * math.sin(x * .11 + y * .8) + (y - 7) * .28; s = edge if y > 9.6 and R.random() < .75 else rough if q + R.normal(0, .25) > .55 else lawn; inst(s[R.integers(len(s))], x + R.uniform(-.1, .1), y + R.uniform(-.1, .1), -.02, R.uniform(0, TAU), R.uniform(.9, 1.15))
    R2 = np.random.default_rng(5)                                                        # the same turf along the rest of the straight, for the start and the end of the pan
    for x0, x1, y0, y1 in ((74, 175, 1.2, 11.1), (6, 175, -13.8, 1.2), (-75, -36, 1.2, 11.1)):
        for x in np.arange(x0, x1, 1.):
            for y in np.arange(y0, y1, 1.): s = edge if y > 9.6 else (rough if math.sin(x * .33 + 1.7 * math.sin(y * .5)) + .7 * math.sin(x * .11 + y * .8) + (y - 7) * .28 * (y > 1) > .55 else lawn); inst(s[R2.integers(len(s))], x + R2.uniform(-.1, .1), y + R2.uniform(-.1, .1), -.02, R2.uniform(0, TAU), R2.uniform(.9, 1.15))
    # gravel: raked bed with a scanned surface, loose stones on top
    m, t, p, N = new('gravelbed'); L = t.links.new; g = N('NewGeometry'); mp = N('Mapping'); mp.inputs['Scale'].default_value = (.55, .55, .55); L(g.outputs['Position'], mp.inputs[0]); T = lambda k, nc: (lambda i: (L(mp.outputs[0], i.inputs[0]), i.outputs[0])[1])(N('TexImage', image=img(f'{D}/dl/gravel_floor_02_{k}.jpg', nc)))
    z = N('TexNoise'); z.inputs['Scale'].default_value = .9; z.inputs['Detail'].default_value = 6; L(g.outputs['Position'], z.inputs['Vector']); r = N('ValToRGB'); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .35, .68; r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (.62, .5, .36, 1), (1.05, .92, .74, 1); L(z.outputs[0], r.inputs[0]); x = N('VectorMath', operation='MULTIPLY'); L(T('d', False), x.inputs[0]); L(r.outputs[0], x.inputs[1]); L(x.outputs[0], p.inputs['Base Color']); L(T('r', True), p.inputs['Roughness']); nm = N('NormalMap'); nm.inputs['Strength'].default_value = 1.2; L(T('n', True), nm.inputs['Color']); b = N('Bump'); b.inputs['Strength'].default_value = .8; b.inputs['Distance'].default_value = .02; L(T('h', True), b.inputs['Height']); L(nm.outputs[0], b.inputs['Normal']); L(b.outputs[0], p.inputs['Normal'])
    xs = np.r_[-260, np.arange(-40, 90, .14), 460]; ys = np.linspace(GY0, GY1, 76); X, Y = np.meshgrid(xs, ys, indexing='ij'); Z = ridge(X, Y) + .012 * np.sin(X * 1.3 + Y * 2.1); fade = np.clip(np.minimum(Y - GY0, GY1 - Y) / .25, 0, 1); Z = Z * fade - .012; n = len(ys); me = bpy.data.meshes.new('gravel'); me.from_pydata(np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), [], [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(xs) - 1) for j in range(n - 1)]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m); o = bpy.data.objects.new('gravel', me); C.objects.link(o); M['gravelbed'] = m
    m, t, p, N = new('stone'); L = t.links.new; a = N('Attribute', attribute_name='col'); tc = N('TexCoord'); z = N('TexNoise'); z.inputs['Scale'].default_value = 70; z.inputs['Detail'].default_value = 5; L(tc.outputs['Object'], z.inputs['Vector']); r = N('MapRange'); r.inputs[3].default_value, r.inputs[4].default_value = .6, 1.35; L(z.outputs[0], r.inputs[0]); x = N('VectorMath', operation='SCALE'); L(a.outputs[0], x.inputs[0]); L(r.outputs[0], x.inputs['Scale']); L(x.outputs[0], p.inputs['Base Color']); r2 = N('MapRange'); r2.inputs[3].default_value, r2.inputs[4].default_value = .6, .98; L(z.outputs[0], r2.inputs[0]); L(r2.outputs[0], p.inputs['Roughness']); b = N('Bump'); b.inputs['Strength'].default_value = .5; b.inputs['Distance'].default_value = .004; L(z.outputs[0], b.inputs['Height']); L(b.outputs[0], p.inputs['Normal']); M['stone'] = m
    import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); I = np.array([v.co for v in bm.verts]); IF = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); base = []
    for _ in range(14):                                                        # facetted pebbles: a sphere cut by random planes
        v = I.copy()
        for _ in range(9): d = R.normal(size=3); d /= np.linalg.norm(d); h = R.uniform(.55, .9); e = v @ d; v -= np.outer(np.clip(e - h, 0, None), d)
        base.append(v * R.uniform(.6, 1.1, 3))
    pal = np.array([(.36, .3, .22), (.45, .4, .32), (.26, .22, .17), (.5, .47, .42), (.3, .27, .25), (.4, .28, .18), (.19, .17, .15)]); ps = []
    for k in range(6):
        V, F, K = [], [], []
        for i in range(900 if k < 5 else 45):
            q = base[R.integers(14)]; a = R.uniform(0, TAU); c, s = math.cos(a), math.sin(a); r = np.clip(R.lognormal(-4.15, .42), .007, .042); x, y = R.uniform(0, 1, 2); q = q @ np.array([(c, -s, 0), (s, c, 0), (0, 0, .75)]).T * r + [x, y, float(ridge(np.float64(0), np.float64(y))) + r * .25 - .01]; F.append(IF + len(V) * len(I)); V.append(q); K.append(np.tile([*(pal[R.integers(7)] * R.uniform(.75, 1.2)), 1], (len(I), 1)))
        me = bpy.data.meshes.new('stones'); me.from_pydata(np.concatenate(V).tolist(), [], np.concatenate(F).tolist()); me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate(K).ravel()); me.materials.append(M['stone']); ps.append(me)
    for x in np.arange(-38, 80, 1.):
        for y in (11., 12., 13., 14.): o = bpy.data.objects.new('stones', ps[R.integers(5)]); C.objects.link(o); o.location = (x, y, 0)
    for _ in range(260): x, y = R.uniform(-36, 74), R.choice([R.uniform(10.2, 11.1), R.uniform(15.2, 16.4)]); o = bpy.data.objects.new('strays', ps[5]); C.objects.link(o); o.location = (x, y, .012); o.rotation_euler[2] = R.uniform(0, 6)
