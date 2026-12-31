"""Track, kerbs, barriers, catch fences, grandstand with seated and standing people, trees, litter. Camera at y = 0 looking +Y; cars run toward -X."""
import bpy, math
import numpy as np
from f1car import Batch, new, simple, img, grid, tube, lathe, ball, ring, D, TAU, M, slot
import f1car
TX = D + '/../../city/tex/'; C = bpy.context.scene.collection
KY, TY0, TY1, BY, SY = 17.0, 18.2, 31.5, 35.4, 42.8                # near kerb, track edges, barrier, stand
X0, X1 = -260, 460
def tex(n, d, scale, r=None, nm=None, tint=(1, 1, 1), var=0, mul=None, bump=1., axis='xy', rough=None):
    """World-space tiled material. mul = (file, x length, y origin, y length) multiplies a second map."""
    m, t, p, N = new(n); c = N('NewGeometry'); s = N('SeparateXYZ'); o = N('CombineXYZ'); L = t.links.new; L(c.outputs['Position'], s.inputs[0])
    for k, a in enumerate(axis): q = N('Math', operation='MULTIPLY'); q.inputs[1].default_value = 1 / scale; L(s.outputs['xyz'.index(a)], q.inputs[0]); L(q.outputs[0], o.inputs[k])
    im = N('TexImage', image=img(d)); L(o.outputs[0], im.inputs[0]); mx = N('VectorMath', operation='MULTIPLY'); mx.inputs[1].default_value = tint; L(im.outputs[0], mx.inputs[0]); out = mx.outputs[0]
    if var: z = N('TexNoise'); z.inputs['Scale'].default_value = .35; z.inputs['Detail'].default_value = 5; L(c.outputs['Position'], z.inputs['Vector']); g = N('MapRange'); g.inputs[1].default_value, g.inputs[2].default_value = .3, .7; g.inputs[3].default_value, g.inputs[4].default_value = 1 - var, 1 + var; L(z.outputs[0], g.inputs[0]); h = N('VectorMath', operation='SCALE'); L(out, h.inputs[0]); L(g.outputs[0], h.inputs['Scale']); out = h.outputs[0]
    if mul:
        f, xl, y0, yl = mul; u = N('Math', operation='MULTIPLY'); u.inputs[1].default_value = 1 / xl; v = N('MapRange', clamp=False); v.inputs[1].default_value, v.inputs[2].default_value = y0, y0 + yl; L(s.outputs[0], u.inputs[0]); L(s.outputs[1], v.inputs[0]); w = N('CombineXYZ'); L(u.outputs[0], w.inputs[0]); L(v.outputs[0], w.inputs[1]); i2 = N('TexImage', image=img(f, True)); L(w.outputs[0], i2.inputs[0]); h = N('VectorMath', operation='MULTIPLY'); L(out, h.inputs[0]); L(i2.outputs[0], h.inputs[1]); out = h.outputs[0]
    L(out, p.inputs['Base Color'])
    if r: i3 = N('TexImage', image=img(r, True)); L(o.outputs[0], i3.inputs[0]); L(i3.outputs[0], p.inputs['Roughness'])
    if rough: p.inputs['Roughness'].default_value = rough
    if nm: i4 = N('TexImage', image=img(nm, True)); L(o.outputs[0], i4.inputs[0]); nn = N('NormalMap'); nn.inputs['Strength'].default_value = bump; L(i4.outputs[0], nn.inputs['Color']); L(nn.outputs[0], p.inputs['Normal'])
    M[n] = m; return m
def uvmat(n, f, rough=.5, coat=0):
    m, t, p, N = new(n); z = N('TexNoise'); z.inputs['Scale'].default_value = 3; z.inputs['Detail'].default_value = 6; g = N('NewGeometry'); q = N('MapRange'); q.inputs[3].default_value, q.inputs[4].default_value = rough * .6, min(1, rough * 1.4); b = N('Bump'); b.inputs['Strength'].default_value = .15; b.inputs['Distance'].default_value = .01; t.links.new(g.outputs['Position'], z.inputs['Vector']); t.links.new(z.outputs[0], q.inputs[0]); t.links.new(q.outputs[0], p.inputs['Roughness']); t.links.new(z.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal']); i = N('TexImage', image=img(f)); t.links.new(i.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough; p.inputs['Coat Weight'].default_value = coat; M[n] = m; return m
def obj(n, v, f, m, uv=None, smooth=False):
    me = bpy.data.meshes.new(n); me.from_pydata(np.asarray(v, float).reshape(-1, 3).tolist(), [], f); me.materials.append(m)
    if uv is not None: me.uv_layers.new().data.foreach_set('uv', np.asarray(uv, float).ravel())
    me.polygons.foreach_set('use_smooth', [smooth] * len(f)); o = bpy.data.objects.new(n, me); C.objects.link(o); return o
BX = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
class G(Batch):
    def box(s, m, lo, hi): (x, y, z), (X, Y, Z) = lo, hi; s.add(m, [(x, y, z), (X, y, z), (X, Y, z), (x, Y, z), (x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)], BX, False)
    def out(s):
        for m, (v, f, sm, _) in s.b.items(): o = obj(m, np.concatenate(v), f, M[m]); o.data.polygons.foreach_set('use_smooth', sm)
def fence(b, x0, x1, y, lean, pitch, step, w=.0035):
    for x in np.arange(x0, x1 + .01, step): tube(b, 'galv', [(x, y, 0), (x, y, 3.1)], .06, 14, sm=1); tube(b, 'galv', [(x, y, 3.05), (x, y + lean * .25, 3.45), (x, y + lean, 3.95)], .05, 8, sm=3)
    for z in np.arange(1.1, 3.95, .47): yy = y + (lean * ((z - 3.05) / .9)**1.3 if z > 3.05 else 0) - .06; b.box('cable', (x0, yy - .006, z - .008), (x1, yy + .006, z + .008))
    v, f = [], []
    for d in (1, -1):
        for x in np.arange(x0 - 2.2, x1, pitch):
            a, c = (x, x + 2.2) if d > 0 else (x + 2.2, x); n = 8; q = np.linspace(0, 1, n + 1); X = a + (c - a) * q; Z = 1.05 + 2.2 * q; ok = (X >= x0) & (X <= x1)
            if ok.sum() < 2: continue
            X, Z = X[ok][[0, -1]], Z[ok][[0, -1]]; i = len(v); v += [(X[0] - w, y + d * .003, Z[0]), (X[0] + w, y + d * .003, Z[0]), (X[1] + w, y + d * .003, Z[1]), (X[1] - w, y + d * .003, Z[1])]; f.append((i, i + 1, i + 2, i + 3))
    b.add('wire', v, f, False)
def person(k, R):
    """Seated or cheering figure, about 1.75 m standing. Attribute col.r marks shirt, .g skin, .b hair, none = trousers."""
    b = Batch(); stand = k % 3 == 0; hip = .92 if stand else .47; sh = hip + .5; w = R.uniform(.17, .22); ln = R.uniform(-.04, .1)
    tube(b, 'shirt', [(0, 0, hip - .02), (0, -.01, hip + .22), (0, -ln, sh - .05), (0, -ln, sh + .05)], [w * .85] * 5 + [w * .95] * 5 + [w] * 3 + [w * .6, w * .35, w * .3], 10, .62) if 0 else lathe(b, 'shirt', [(0, 0), (0, 0)], 3)
    prof = [(hip - .05, .15, .12), (hip + .1, .155, .11), (hip + .3, w * .98, .12), (hip + .43, w * 1.02, .11), (hip + .5, w * .62, .08), (hip + .55, .055, .055)]; n = 12; b.add('shirt', [(a * math.cos(j * TAU / n), -ln * (z - hip) * 2 + c * math.sin(j * TAU / n), z) for z, a, c in prof for j in range(n)], grid(len(prof), n))
    yh = -ln * 1.2; ball(b, 'skin', (0, yh - .01, hip + .69), (.078, .095, .115), 12, 9); tube(b, 'skin', [(0, yh * .9, hip + .52), (0, yh, hip + .62)], .05, 8, sm=1); ball(b, 'hair', (0, yh + .015, hip + .725), (.088, .1, .1), 12, 8)
    if k % 4 == 1: b.add('shirt', [(.09 * math.cos(t), yh - .07 + -.11 * abs(math.sin(t)), hip + .745) for t in np.linspace(0, math.pi, 8)] + [(0, yh - .02, hip + .76)], [(i, i + 1, 8) for i in range(7)])
    for s in (-1, 1):
        S_ = (s * (w + .02), yh * .8, sh - .06); pose = (k + (s > 0)) % 5
        E_, H_ = {0: ((s * .36, -.08, sh + .2), (s * .3, -.1, sh + .5)), 1: ((s * .25, -.12, sh - .3), (s * .09, -.32, sh - .27)), 2: ((s * .27, -.05, sh - .32), (s * .14, -.28, sh - .42)), 3: ((s * .3, -.16, sh - .16), (s * .1, -.2, sh + .1)), 4: ((s * .28, -.02, sh - .33), (s * .2, -.24, sh - .4))}[pose]
        tube(b, 'shirt', [S_, tuple(np.add(S_, np.subtract(E_, S_) * .6))], [.058, .05], 7, sm=1); tube(b, 'skin', [tuple(np.add(S_, np.subtract(E_, S_) * .55)), E_, H_], [.042, .038, .03], 7, sm=1); ball(b, 'skin', H_, (.04, .035, .05), 7, 5)
        if stand: tube(b, 'legs', [(s * .085, 0, hip), (s * .1, -.02, .48), (s * .1, .02, .05)], [.085, .065, .05], 8, sm=1); ball(b, 'legs', (s * .1, -.05, .04), (.05, .12, .045), 7, 5)
        else: tube(b, 'legs', [(s * .09, 0, hip), (s * .11, -.42, hip + .03), (s * .11, -.44, .06)], [.09, .07, .05], 8, sm=1); ball(b, 'legs', (s * .11, -.5, .04), (.05, .12, .045), 7, 5)
    v, f, c, sm, o = [], [], [], [], 0; cm = dict(shirt=(1, 0, 0), skin=(0, 1, 0), hair=(0, 0, 1), legs=(0, 0, 0))
    for m, (vv, ff, s_, n_) in b.b.items(): vv = np.concatenate(vv); v.append(vv); f += [[i + o for i in g] for g in ff]; c.append(np.tile((*cm[m], 1), (len(vv), 1))); sm += s_; o += n_
    me = bpy.data.meshes.new('person%d' % k); me.from_pydata(np.concatenate(v).tolist(), [], f); me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate(c).ravel()); me.polygons.foreach_set('use_smooth', sm); me.materials.append(M['people']); return me
def people_mat():
    m, t, p, N = new('people'); L = t.links.new; oi = N('ObjectInfo'); at = N('Attribute', attribute_name='col'); sp = N('SeparateColor'); L(at.outputs[0], sp.inputs[0]); wn = N('TexWhiteNoise', noise_dimensions='1D'); L(oi.outputs['Random'], wn.inputs['W']); sc = N('SeparateColor'); L(wn.outputs['Color'], sc.inputs[0])
    def ramp(src, cols):
        r = N('ValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; e = r.color_ramp.elements
        for i, c in enumerate(cols): q = e[i] if i < 2 else e.new(i / len(cols)); q.position = i / len(cols); q.color = (*f1car.lin(c), 1)
        L(src, r.inputs[0]); return r.outputs[0]
    sh = ramp(oi.outputs['Random'], [(222, 218, 208), (40, 44, 58), (92, 20, 70), (238, 160, 30), (150, 32, 30), (200, 196, 186), (30, 92, 96), (70, 74, 80), (232, 226, 214), (120, 150, 180), (52, 96, 84), (28, 28, 32), (176, 168, 150), (60, 84, 60), (84, 88, 120), (240, 236, 228)])
    sk = ramp(sc.outputs[0], [(226, 178, 150), (198, 146, 114), (150, 100, 72), (232, 190, 166), (104, 68, 50), (178, 124, 92)]); ha = ramp(sc.outputs[1], [(36, 26, 20), (70, 46, 30), (22, 18, 18), (150, 112, 66), (120, 116, 112), (200, 40, 40), (236, 232, 224)]); le = ramp(sc.outputs[2], [(38, 46, 70), (30, 30, 34), (120, 106, 84), (62, 74, 100), (160, 150, 130)]); o = le
    for ch, c in ((0, sh), (1, sk), (2, ha)): x = N('Mix', data_type='RGBA'); L(sp.outputs[ch], x.inputs['Factor']); L(o, x.inputs[6]); L(c, x.inputs[7]); o = x.outputs[2]
    tc = N('TexCoord'); xz = N('SeparateXYZ'); L(tc.outputs['Object'], xz.inputs[0]); rn = N('TexWhiteNoise', noise_dimensions='1D'); a7 = N('Math', operation='MULTIPLY'); a7.inputs[1].default_value = 7.31; L(oi.outputs['Random'], a7.inputs[0]); L(a7.outputs[0], rn.inputs['W']); rs = N('SeparateColor'); L(rn.outputs['Color'], rs.inputs[0])
    def ma(op, a, b_, c_=None):
        q = N('Math', operation=op)
        for i, v in enumerate((a, b_, c_)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            elif v is not None: L(v, q.inputs[i])
        return q.outputs[0]
    hoop = ma('GREATER_THAN', ma('SINE', ma('MULTIPLY', xz.outputs[2], 26.), None), .1); panel = ma('LESS_THAN', ma('ABSOLUTE', xz.outputs[0], None), .055); yoke = ma('GREATER_THAN', xz.outputs[2], .82)   # hooped, open-jacket and yoked tops
    pat = ma('ADD', ma('ADD', ma('MULTIPLY', hoop, ma('LESS_THAN', rs.outputs[0], .08)), ma('MULTIPLY', panel, ma('GREATER_THAN', rs.outputs[0], .72))), ma('MULTIPLY', yoke, ma('MULTIPLY', ma('GREATER_THAN', rs.outputs[0], .45), ma('LESS_THAN', rs.outputs[0], .58))))
    c2 = ramp(rs.outputs[1], [(236, 232, 222), (30, 32, 40), (180, 40, 36), (236, 176, 50), (60, 90, 130), (120, 116, 108)]); x = N('Mix', data_type='RGBA'); L(ma('MULTIPLY', pat, sp.outputs[0]), x.inputs['Factor']); L(o, x.inputs[6]); L(c2, x.inputs[7]); o = x.outputs[2]
    L(o, p.inputs['Base Color']); cl = ma('MULTIPLY_ADD', rs.outputs[2], .4, .52); L(ma('SUBTRACT', cl, ma('MULTIPLY', ma('ADD', sp.outputs[1], sp.outputs[2]), .2)), p.inputs['Roughness']); fz = N('TexNoise'); fz.inputs['Scale'].default_value = 16; fz.inputs['Detail'].default_value = 3; L(tc.outputs['Object'], fz.inputs['Vector']); bp = N('Bump'); bp.inputs['Strength'].default_value = .45; bp.inputs['Distance'].default_value = .02; L(fz.outputs[0], bp.inputs['Height']); L(bp.outputs[0], p.inputs['Normal']); M['people'] = m
def tree(k, R):
    b = Batch(); h = R.uniform(9, 14); tube(b, 'bark', [(0, 0, 0), (.1, 0, h * .3), (R.normal(0, .3), 0, h * .7)], [.26] * 5 + [.18] * 5 + [.05], 8); v, f = [], []
    cl = [(R.normal(0, h * .15), R.normal(0, h * .15), h * R.uniform(.38, .95), h * R.uniform(.1, .19)) for _ in range(20)]
    for x, y, z, r in cl:
        for _ in range(230):
            d = R.normal(size=3); d /= np.linalg.norm(d); q = np.array([x, y, z]) + d * r * R.uniform(.7, 1.08); a = R.normal(size=3); a = np.cross(d + R.normal(0, .5, 3), a); a /= np.linalg.norm(a); c = np.cross(a, d); s = R.uniform(.12, .26); i = len(v); v += [q - a * s, q - c * s * .5, q + a * s, q + c * s * .5]; f.append((i, i + 1, i + 2, i + 3))
    b.add('leaf', v, f, False); return b
def build(R):
    simple('galv', (.3, .31, .315), .55, .8, noise=.25, scale=6); simple('cable', (.3, .3, .31), .4, .9); simple('wire', (.34, .35, .36), .45, .8); simple('navy', (.03, .045, .075), .5, noise=.2, scale=2); simple('white', (.5, .49, .46), .6, noise=.2, scale=3); simple('conc', (.33, .32, .3), .85, noise=.25, scale=1.2); simple('seat', f1car.lin((24, 60, 84)), .5); simple('seat2', f1car.lin((150, 146, 138)), .5); simple('roof', (.62, .62, .6), .5, .2); simple('beam', (.5, .51, .52), .4, .5); simple('back', (.05, .055, .065), .7); simple('bark', (.07, .05, .035), .9); simple('leaf', (.045, .085, .018), .6, noise=.6, scale=.9); simple('rub', (.012, .012, .012), .9); uvmat('banner', D + '/tex/banners.png', .85); simple('paintw', (.62, .62, .6), .6, noise=.25, scale=2); simple('tyrew', (.016, .016, .017), .75)
    tex('grass', D + '/dl/leafy_grass_d.jpg', 2.6, D + '/dl/leafy_grass_r.jpg', D + '/dl/leafy_grass_n.jpg', (.85, 1.0, .6), .35); tex('track', D + '/dl/asphalt_track_d.jpg', 3.2, D + '/dl/asphalt_track_r.jpg', D + '/dl/asphalt_track_n.jpg', (2.9, 2.95, 2.85), .12, (D + '/tex/rubber.png', 64, TY0, TY1 - TY0), .7); tex('apron', TX + 'asphalt_02_d.jpg', 4, TX + 'asphalt_02_r.jpg', TX + 'asphalt_02_n.jpg', (1.1, 1.05, 1.), .2)
    uvmat('kerb', D + '/tex/kerb.png', .55); uvmat('board', D + '/tex/boards.png', .4, .3); people_mat(); b = G()
    P = lambda m, y0, y1, z=0, x0=X0, x1=X1: b.add(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], False)
    P('grass', -60, 11.1, -.02); P('apron', 15.2, KY + .1, -.01); P('track', TY0, TY1); P('apron', TY1, BY + 8, -.012); P('grass', BY + 1.5, 400, -.03, -900, 1200); [P('paintw', y, y + .15, .004) for y in (TY0 + .05, TY1 - .2)]
    for y0, y1, h in ((KY, TY0, .07), (TY1, TY1 + 1.1, .05)):                      # ramped, ribbed kerbs
        xs = np.arange(X0, X1, 1 / 3); n = len(xs); prof = ((0, -.02), (.12, h), (.6, h * .75), (1, .004)); v = [(x, y0 + (y1 - y0) * (q if y0 < 10 else 1 - q), z + (.012 if i % 2 else 0) * (0 < q < 1)) for i, x in enumerate(xs) for q, z in prof]; f, uv = [], []
        for i in range(n - 1):
            for k in range(3): g = (i * 4 + k, (i + 1) * 4 + k, (i + 1) * 4 + k + 1, i * 4 + k + 1); u0, u1 = xs[i] / 8, xs[i + 1] / 8; q0, q1 = 1 - prof[k][0], 1 - prof[k + 1][0]; f.append(g if y0 < 10 else g[::-1]); u = [(u0, q0), (u1, q0), (u1, q1), (u0, q1)]; uv += u if y0 < 10 else u[::-1]
        obj('kerb', v, f, M['kerb'], uv)
    # barrier: concrete wall with printed boards, tyre stacks at intervals, debris fence
    b.box('conc', (X0, BY, 0), (X1, BY + .35, 1.12)); v, f, uv = [], [], []
    for i, x in enumerate(np.arange(X0, X1 - 12, 12.4)): j = 9 - (i * 7) % 10; n = len(v); y = BY - .03; v += [(x, y, .05), (x + 12, y, .05), (x + 12, y, 1.08), (x, y, 1.08)]; f.append((n, n + 1, n + 2, n + 3)); uv += [(0, (j + .01) / 10), (1, (j + .01) / 10), (1, (j + .99) / 10), (0, (j + .99) / 10)]
    obj('board', v, f, M['board'], uv); fence(b, -170, 330, BY + .45, -.8, .16, 4., .005)
    # grandstand
    a0, a1, nr = -120, 250, 18
    for i in range(nr): y, z = SY + 1.2 + i * .85, 2.0 + i * .46; b.box('conc', (a0, y, z - .5), (a1, y + .87, z))
    b.box('navy', (a0, SY + 1.0, 0), (a1, SY + 1.2, 2.9)); b.box('white', (a0, SY + .97, 1.0), (a1, SY + 1.0, 1.12)); [b.box('galv', (a0, SY + .98, z), (a1, SY + 1.03, z + .04)) for z in (3.1, 3.3)]; b.box('back', (a0, SY + 17, 0), (a1, SY + 17.3, 13.6)); b.box('roof', (a0 - 2, SY + 1, 14.6), (a1 + 2, SY + 19, 14.8)); b.box('white', (a0 - 2, SY + .85, 14.2), (a1 + 2, SY + 1, 14.95))
    for x in np.arange(a0, a1 + 1, 10): b.box('beam', (x - .2, SY + 16.4, 0), (x + .2, SY + 16.9, 14.6)); [tube(b, 'beam', [(x, SY + 16.6, 11.5), (x, SY + 1.4, 14.2)], .09, 6, sm=1), tube(b, 'beam', [(x, SY + 16.6, 14.3), (x, SY + 1.4, 14.4)], .09, 6, sm=1)]; [tube(b, 'beam', [(x, SY + 16.6 - q * 3.6, 11.5 + q * .64), (x, SY + 14.8 - q * 3.6, 14.3)], .05, 5, sm=1) for q in range(4)]
    seat = Batch(); seat.add('s', [(-.21, -.2, .42), (.21, -.2, .42), (.21, .18, .4), (-.21, .18, .4), (-.2, .24, .78), (.2, .24, .78)], [(0, 1, 2, 3), (3, 2, 5, 4)], False); sm = [bpy.data.meshes.new('seat') for _ in 'ab']
    v, f = {0: [], 1: []}, {0: [], 1: []}; S0 = np.concatenate(seat.b['s'][0])
    ms = [person(k, R) for k in range(15)]; np_ = 0
    for i in range(nr):
        y, z = SY + 1.62 + i * .85, 2.0 + i * .46
        for x in np.arange(a0 + .4, a1, .52):
            if (x - a0) % 13 < 1.3: continue                                             # aisles
            c = int(math.sin(x * .09 + i * .4) + math.sin(x * .031) > .7); n = len(v[c]); v[c] += (S0 + [x, y, z]).tolist(); f[c] += [(n, n + 1, n + 2, n + 3), (n + 3, n + 2, n + 5, n + 4)]
            if R.random() < .8 - .25 * (abs(x - 60) > 130): o = bpy.data.objects.new('p', ms[R.integers(15)]); C.objects.link(o); o.location = (x + R.normal(0, .04), y - .02 + R.normal(0, .03), z); o.rotation_euler[2] = R.normal(0, .3); s = R.uniform(.92, 1.06); o.scale = (s, s, s); np_ += 1
    for c in (0, 1): obj('seats', v[c], f[c], M[('seat', 'seat2')[c]])
    # flags and banners on the stand rail, marshal post, trees, marbles
    for x in np.arange(a0 + 6, a1, 8.5): k = int(R.integers(10)); nu = 24; g_ = R.uniform(5, 9); sg = R.uniform(.03, .09); q = [(x + u * 3.4, SY + .9 - .05 * math.sin(u * g_ * 2 + w) * (.3 + w), 2.96 - w * 1.0 - sg * math.sin(u * math.pi) * (1 - w * .4) - .02 * math.sin(u * 23) * w) for u in np.linspace(0, 1, nu) for w in (0, .5, 1)]; f_ = [(3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3) for i in range(nu - 1) for j in range(2)]; obj('banner', q, f_, M['banner'], [((v_ // 3) / (nu - 1), (9 - k + 1 - (v_ % 3) / 2 * .98 - .01) / 10) for g in f_ for v_ in g], True)
    b.out(); T = []
    for k in range(4):
        q = tree(k, R); es = []
        for m, (vv, ff, s_, _) in q.b.items(): me = bpy.data.meshes.new('tree'); me.from_pydata(np.concatenate(vv).tolist(), [], ff); me.materials.append(M[m]); es.append(me)
        T.append(es)
    for _ in range(150):
        x = R.uniform(-420, 620); y = R.uniform(68, 105) if a0 - 5 < x < a1 + 5 else R.uniform(48, 105); s = R.uniform(.8, 1.35); r = R.uniform(0, 6)
        for me in T[R.integers(4)]: o = bpy.data.objects.new('t', me); C.objects.link(o); o.location = (x, y, -.1); o.scale = (s, s, s); o.rotation_euler[2] = r
    R3 = np.random.default_rng(77)                                                       # a tree line closing the infield, seen when the camera looks up or down the straight
    for sgn in (1, -1):
        for _ in range(110):
            x = sgn * R3.uniform(150, 330); y = R3.uniform(-60, 9) if abs(x) < 240 else R3.uniform(-60, 14); s = R3.uniform(.9, 1.5); r = R3.uniform(0, 6)
            for me in T[R3.integers(4)]: o = bpy.data.objects.new('t', me); C.objects.link(o); o.location = (x, y, -.1); o.scale = (s, s, s); o.rotation_euler[2] = r
        for _ in range(160):                                                             # undergrowth, so no sky shows between the trunks
            x = sgn * R3.uniform(165, 345); y = R3.uniform(-70, 12); s = R3.uniform(.38, .6); r = R3.uniform(0, 6)
            for me in T[R3.integers(4)]: o = bpy.data.objects.new('t', me); C.objects.link(o); o.location = (x, y, -2.2 * s - .4); o.scale = (s * 1.7, s * 1.7, s); o.rotation_euler[2] = r
    import f1ground; f1ground.build(R)
    n = 9000; x, y = R.uniform(-60, 160, n), np.where(R.random(n) < .6, TY0 + R.exponential(.9, n), TY1 - R.exponential(1.0, n)); r = R.uniform(.006, .022, n); T_ = np.array([(1, 0, 0), (-.5, .8, 0), (-.5, -.8, .1), (0, 0, 1.)]); v = np.stack([x, y, 0 * x + .003], 1)[:, None] + T_[None] * r[:, None, None] * R.uniform(.6, 1.6, (n, 4, 1)); obj('marbles', v, [tuple(i * 4 + q for q in t) for i in range(n) for t in ((0, 1, 3), (1, 2, 3), (2, 0, 3))], M['rub'])
    print('people', np_, flush=True)
