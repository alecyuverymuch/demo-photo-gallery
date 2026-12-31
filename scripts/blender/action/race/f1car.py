"""An original open-wheel car. Local axes: +X forward, +Y left, ground z = 0. build(i) returns (chassis empty, wheel empties)."""
import bpy, json, math, os
import numpy as np
from mathutils import Vector
D = os.path.dirname(os.path.abspath(__file__)); LIV = json.load(open(D + '/tex/liveries.json')); TAU = math.tau; M = {}
lin = lambda c: tuple((v / 255) ** 2.2 for v in c)

# ---------- materials ----------
def new(n):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; return m, t, t.nodes['Principled BSDF'], (lambda k, **a: (lambda q: ([setattr(q, x, y) for x, y in a.items()], q)[1])(t.nodes.new('ShaderNode' + k)))
def img(p, nc=False, ext='REPEAT'):
    i = bpy.data.images.load(p, check_existing=True); i.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return i
def simple(n, col, rough=.5, metal=0, coat=0, glow=0, noise=0, scale=40, bump=0, coatr=.05, rv=.22, wear=None):
    if n in M: return M[n]
    m, t, p, N = new(n); p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal; p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = coatr
    if glow: p.inputs['Emission Color'].default_value = (*col, 1); p.inputs['Emission Strength'].default_value = glow
    if not glow:
        c = N('TexCoord'); z = N('TexNoise'); z.inputs['Scale'].default_value = scale; z.inputs['Detail'].default_value = 6; t.links.new(c.outputs['Object'], z.inputs['Vector'])
        if noise: r = N('MapRange'); r.inputs['To Min'].default_value = 1 - noise; r.inputs['To Max'].default_value = 1 + noise; t.links.new(z.outputs[0], r.inputs[0]); h = N('VectorMath', operation='SCALE'); h.inputs[0].default_value = col; t.links.new(r.outputs[0], h.inputs['Scale']); t.links.new(h.outputs[0], p.inputs['Base Color'])
        q = N('MapRange'); q.inputs[1].default_value, q.inputs[2].default_value = .3, .7; q.inputs['To Min'].default_value = max(.02, rough * (1 - rv)); q.inputs['To Max'].default_value = min(1, rough * (1 + rv)); t.links.new(z.outputs[0], q.inputs[0]); t.links.new(q.outputs[0], p.inputs['Roughness'])
        if 1: b = N('Bump'); b.inputs['Strength'].default_value = bump or .06; b.inputs['Distance'].default_value = .004; t.links.new(z.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal'])
    if wear: finish(t, p, N, wear, rough)
    M[n] = m; return m
def finish(t, p, N, kind, rough, weave=None):
    """Race use on top of a base colour: road film low down, rubber streaks along the airflow, stone chips toward the nose, orange peel; or brake dust and tyre graining."""
    L = t.links.new; c = N('TexCoord').outputs['Object']; s = N('SeparateXYZ'); L(c, s.inputs[0]); sock = p.inputs['Base Color']; base = sock.links[0].from_socket if sock.links else None
    def rg(v, a, b, lo=0., hi=1.): q = N('MapRange', interpolation_type='SMOOTHSTEP'); L(v, q.inputs[0]); q.inputs[1].default_value, q.inputs[2].default_value, q.inputs[3].default_value, q.inputs[4].default_value = a, b, lo, hi; return q.outputs[0]
    def mt(op, a, b, d=None):
        q = N('Math', operation=op)
        for i, v in enumerate((a, b, d)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L(v, q.inputs[i])
        return q.outputs[0]
    def ns(sc, st=(1, 1, 1), det=4): m = N('Mapping'); m.inputs['Scale'].default_value = st; L(c, m.inputs[0]); q = N('TexNoise'); q.inputs['Scale'].default_value = sc; q.inputs['Detail'].default_value = det; L(m.outputs[0], q.inputs['Vector']); return q.outputs[0]
    def mix(f, a, col):
        q = N('Mix', data_type='RGBA'); L(f, q.inputs['Factor'])
        if a is None: q.inputs[6].default_value = sock.default_value
        else: L(a, q.inputs[6])
        q.inputs[7].default_value = (*col, 1); return q.outputs[2]
    def bump(h, st, di, nrm=None):
        q = N('Bump'); q.inputs['Strength'].default_value = st; q.inputs['Distance'].default_value = di; L(h, q.inputs['Height'])
        if nrm is not None: L(nrm, q.inputs['Normal'])
        return q.outputs[0]
    if kind in ('paint', 'carbon', 'panel'):
        film = mt('MULTIPLY', rg(s.outputs[2], .44, .07), rg(ns(4.5), .32, .72, .15, .5)); streak = mt('MULTIPLY', rg(ns(3, (.7, 5, 14)), .6, .76), rg(s.outputs[2], .62, .2, .05, .42))
        v = N('TexVoronoi'); v.inputs['Scale'].default_value = 70; L(c, v.inputs['Vector']); sc = N('SeparateColor'); L(v.outputs['Color'], sc.inputs[0]); ax = N('Math', operation='ABSOLUTE'); L(s.outputs[0], ax.inputs[0]); chip = mt('MULTIPLY', mt('MULTIPLY', rg(v.outputs['Distance'], .3, .2), rg(sc.outputs[0], .9, .93)), rg(s.outputs[0], .7, 2.3, .12, .85))
        o = mix(film, base, (.15, .125, .1)); o = mix(streak, o, (.018, .017, .017)); o = mix(chip, o, (.5, .48, .45) if kind != 'carbon' else (.2, .2, .2)); L(o, sock)
        sm = rg(ns(2.3, (1, 1, 1.6), 6), .35, .7); r = mt('ADD', rg(ns(9), .3, .7, rough * .8, rough * 1.2), mt('MULTIPLY', mt('ADD', film, streak), .5))
        if weave is not None: r = mt('ADD', r, mt('MULTIPLY', weave, .16))
        L(r, p.inputs['Roughness']); cr0 = p.inputs['Coat Roughness'].default_value; L(mt('ADD', mt('MULTIPLY_ADD', sm, .07, cr0), mt('MULTIPLY', film, .7)), p.inputs['Coat Roughness']); L(mt('SUBTRACT', p.inputs['Coat Weight'].default_value, mt('ADD', film, mt('MULTIPLY', chip, .8))), p.inputs['Coat Weight'])
        L(bump(ns(240, (1, 1, 1), 1), .16, .0006), p.inputs['Coat Normal']); ch = mt('SUBTRACT', 1., chip); nn = bump(ch, .5, .001); L(bump(weave, .35, .0009, nn) if weave is not None else nn, p.inputs['Normal'])
    elif kind == 'cover':
        r = mt('SQRT', mt('ADD', mt('POWER', s.outputs[0], 2.), mt('POWER', s.outputs[2], 2.)), None); d = mt('MULTIPLY', rg(r, .05, .23, .25, .8), rg(ns(14), .3, .7, .4, 1.)); L(mix(d, base, (.075, .05, .034)), sock); L(mt('MULTIPLY_ADD', d, .4, .36), p.inputs['Roughness']); L(bump(ns(60), .1, .001), p.inputs['Normal'])
    elif kind == 'tread':
        g = ns(7, (1, 9, 1), 5); w = rg(ns(3, (1, 5, 1)), .4, .62); v = N('TexVoronoi'); v.inputs['Scale'].default_value = 34; L(c, v.inputs['Vector']); pick = rg(v.outputs['Distance'], .3, .12); o = mix(mt('MULTIPLY', w, .6), base, (.075, .068, .06)); L(mix(mt('MULTIPLY', pick, .5), o, (.012, .012, .012)), sock); L(mt('ADD', rg(g, .3, .7, .58, .92), mt('MULTIPLY', w, -.12)), p.inputs['Roughness']); L(bump(pick, .5, .003, bump(g, .7, .003)), p.inputs['Normal'])
def carbon():
    if 'carbon' in M: return M['carbon']
    m, t, p, N = new('carbon'); c = N('TexCoord'); s = N('Mapping'); s.inputs['Scale'].default_value = (28,) * 3; i = N('TexImage', projection='BOX', image=img(D + '/tex/twill.png', True)); t.links.new(c.outputs['Object'], s.inputs[0]); t.links.new(s.outputs[0], i.inputs[0])
    r = N('ValToRGB'); r.color_ramp.elements[0].color = (.006, .006, .007, 1); r.color_ramp.elements[1].color = (.035, .036, .04, 1); t.links.new(i.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .38; p.inputs['Metallic'].default_value = .4; p.inputs['Coat Weight'].default_value = .7; p.inputs['Coat Roughness'].default_value = .12; finish(t, p, N, 'carbon', .36, i.outputs[0]); M['carbon'] = m; return m
def paint(i):
    k = 'paint%d' % i
    if k in M: return M[k]
    m, t, p, N = new(k); c = N('TexCoord'); s = N('SeparateXYZ'); o = N('CombineXYZ'); u = N('Math', operation='MULTIPLY_ADD'); u.inputs[1].default_value = -1 / 5.8; u.inputs[2].default_value = .5; v = N('Math', operation='MULTIPLY'); v.inputs[1].default_value = 1 / 1.1
    t.links.new(c.outputs['Object'], s.inputs[0]); t.links.new(s.outputs[0], u.inputs[0]); t.links.new(s.outputs[2], v.inputs[0]); t.links.new(u.outputs[0], o.inputs[0]); t.links.new(v.outputs[0], o.inputs[1]); im = N('TexImage', image=img(D + '/tex/car%d.png' % i), extension='EXTEND'); t.links.new(o.outputs[0], im.inputs[0]); t.links.new(im.outputs[0], p.inputs['Base Color'])
    f = N('TexNoise'); f.inputs['Scale'].default_value = 900; b = N('Bump'); b.inputs['Strength'].default_value = .12; b.inputs['Distance'].default_value = .001; t.links.new(c.outputs['Object'], f.inputs[0]); t.links.new(f.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal'])
    p.inputs['Metallic'].default_value = .35; p.inputs['Roughness'].default_value = .36; p.inputs['Coat Weight'].default_value = 1; p.inputs['Coat Roughness'].default_value = .03; finish(t, p, N, 'paint', .34); M[k] = m; return m
def slot(n, i):
    l = LIV[i]; g = lambda k, **a: simple(k, **a)
    return {'paint': lambda: paint(i), 'carbon': carbon, 'A': lambda: g('A%d' % i, col=lin(l['a']), rough=.34, metal=.2, coat=1, wear='panel'), 'B': lambda: g('B%d' % i, col=lin(l['b']), rough=.34, metal=.15, coat=1, wear='panel'), 'C': lambda: g('C%d' % i, col=lin(l['c']), rough=.35, coat=1, wear='panel'), 'helmet': lambda: g('H%d' % i, col=lin(l['helmet']), rough=.2, coat=1), 'band': lambda: g('band%d' % i, col=lin(l['band']), rough=.6),
        'tread': lambda: g('tread', col=(.03, .029, .029), rough=.8, wear='tread'), 'wall': lambda: g('wall', col=(.018, .018, .019), rough=.62, noise=.25, scale=14, bump=.15), 'cover': lambda: g('cover', col=(.016, .016, .018), rough=.5, metal=.2, wear='cover'), 'dark': lambda: g('dark', col=(.004, .004, .005), rough=.8), 'visor': lambda: g('visor', col=(.03, .012, .05), rough=.04, metal=.85, coat=1), 'metal': lambda: g('metal', col=(.6, .58, .55), rough=.28, metal=1), 'ti': lambda: g('ti', col=(.35, .3, .27), rough=.35, metal=1), 'glass': lambda: g('mirror', col=(.8, .82, .85), rough=.03, metal=1), 'lamp': lambda: g('lamp', col=(1, .03, .01), glow=14), 'suit': lambda: g('suit', col=(.12, .12, .14), rough=.8), 'plank': lambda: g('plank', col=(.09, .06, .04), rough=.8)}[n]()

# ---------- geometry ----------
class Batch:
    def __init__(s): s.b = {}
    def add(s, m, v, f, smooth=True):
        q = s.b.setdefault(m, [[], [], [], 0]); v = np.asarray(v, float).reshape(-1, 3); q[0].append(v); q[1] += [[i + q[3] for i in g] for g in f]; q[2] += [smooth] * len(f); q[3] += len(v)
    def meshes(s, name):
        out = []
        for m, (v, f, sm, _) in s.b.items():
            me = bpy.data.meshes.new(name + m); me.from_pydata(np.concatenate(v).tolist(), [], f); me.polygons.foreach_set('use_smooth', sm); me.materials.append(slot(m, 0)); me.update(); out.append((m, me))
        return out
def grid(n, m, wrap=True, flip=False): q = [(i * m + k, (i + 1) * m + k, (i + 1) * m + (k + 1) % m, i * m + (k + 1) % m) for i in range(n - 1) for k in range(m if wrap else m - 1)]; return [g[::-1] for g in q] if flip else q
def cr(P, n):
    """Catmull-Rom through stations, ends clamped, n steps per span."""
    P = np.asarray(P, float); Q = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); o = []
    for i in range(len(P) - 1):
        a, b, c, d = Q[i:i + 4]
        for t in np.arange(n) / n: o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return np.array(o + [P[-1]])
def ring(p, n=6):
    """Closed quadratic B-spline round a control polygon: taut flats, soft corners."""
    p = np.asarray(p, float); L = len(p); o = []
    for i in range(L):
        a, b, c = p[i - 1], p[i], p[(i + 1) % L]; s, e = (a + b) / 2, (b + c) / 2
        o += [(1 - t)**2 * s + 2 * t * (1 - t) * b + t * t * e for t in np.arange(n) / n]
    return np.array(o)
def skin(B, m, st, ns=8, nr=6, caps=True, mirror=False):
    for s in ((1, -1) if mirror else (1,)):
        R_ = np.array([ring(q, nr) for q in st]); S_ = cr(R_, ns); S_ = S_ * [1, s, 1]; n, k = S_.shape[:2]; B.add(m, S_, grid(n, k, flip=s < 0) + ([tuple(range(k)), tuple(range((n - 1) * k, n * k))[::-1]] if caps else []))
def tube(B, m, p, r, n=10, flat=1., sm=5):
    p = cr(p, sm) if len(p) > 2 and sm > 1 else np.asarray(p, float); v = []; r = np.broadcast_to(r, len(p))
    for i, q in enumerate(p):
        d = Vector(p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized(); u = d.cross(Vector((0, 0, 1))) if abs(d.z) < .95 else d.cross(Vector((1, 0, 0))); u.normalize(); w = u.cross(d); v += [Vector(q) + (u * math.cos(k * TAU / n) + w * math.sin(k * TAU / n) * flat) * r[i] for k in range(n)]
    L = len(p); B.add(m, [tuple(q) for q in v], [f[::-1] for f in grid(L, n)] + [tuple(range(n))[::-1], tuple(range((L - 1) * n, L * n))])
def plate(B, m, poly, y, th, axis='y', bend=None, n=4):
    """Rounded flat panel in the xz plane (axis y) or xy plane (axis z)."""
    q = ring(poly, n); k = len(q); bend = bend or (lambda a, b: 0); v = []
    for d in (-th / 2, th / 2): v += [(a, y + d + bend(a, b), b) if axis == 'y' else (a, b, y + d + bend(a, b)) for a, b in q]
    B.add(m, v, [tuple(range(k)), tuple(range(k, 2 * k))[::-1]] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)], False)
def foil(B, m, prof, hw, n=33, k=18, half=None):
    """prof(s) with s = -1..1 across the span gives (x, z, chord, pitch)."""
    v = []; S_ = np.linspace(-1, 1, n) if half is None else np.linspace(half, 1, n)
    for s in S_:
        x, z, c, p = prof(s)
        for j in range(k): t = j * TAU / k; u = math.cos(t) * c / 2; w = math.sin(t) * c * .06 * (1 + .5 * math.cos(t)) - (1 - (2 * u / c)**2) * c * .11; v.append((x + u * math.cos(p) + w * math.sin(p), s * hw, z - u * math.sin(p) + w * math.cos(p)))
    B.add(m, v, grid(n, k) + [tuple(range(k)), tuple(range((n - 1) * k, n * k))[::-1]])
def lathe(B, m, pr, n=96, s=1, o=(0, 0, 0)): B.add(m, [(o[0] + r * math.cos(j * TAU / n), o[1] + y * s, o[2] + r * math.sin(j * TAU / n)) for r, y in pr for j in range(n)], grid(len(pr), n, flip=s < 0))
def ball(B, m, c, r, n=28, k=16, part=None):
    v = []; a0, a1 = part or (0, TAU); wrap = part is None
    for i in range(k + 1):
        for j in range(n): a = a0 + (a1 - a0) * j / (n if wrap else n - 1); t = math.pi * i / k; v.append((c[0] + r[0] * math.cos(a) * math.sin(t), c[1] + r[1] * math.sin(a) * math.sin(t), c[2] + r[2] * math.cos(t)))
    B.add(m, v, grid(k + 1, n, wrap, True))

RF, FW, RW, XA = .36, .325, .42, 1.8
def body(B):
    # nose and tub: eight control points per station, wide shoulders and a narrow keel
    def tub(x, wt, wb, lo, hi, sh=.62): m_ = lo + (hi - lo) * sh; return [(x, wt * .62, hi), (x, wt, hi - (hi - lo) * .12), (x, wt * 1.02, m_), (x, wb, lo + (hi - lo) * .1), (x, wb * .5, lo), (x, -wb * .5, lo), (x, -wb, lo + (hi - lo) * .1), (x, -wt * 1.02, m_), (x, -wt, hi - (hi - lo) * .12), (x, -wt * .62, hi)]
    skin(B, 'paint', [tub(*s) for s in ((2.83, .05, .045, .2, .25), (2.8, .085, .07, .175, .275), (2.6, .115, .09, .18, .335), (2.25, .145, .115, .2, .425), (1.8, .175, .15, .215, .515), (1.35, .215, .185, .19, .575), (.95, .265, .23, .15, .625), (.62, .3, .26, .12, .655), (.2, .315, .28, .1, .66), (-.25, .31, .28, .1, .64), (-.8, .26, .25, .1, .56))])
    # cockpit: dark well, padded collar, headrest
    a = np.linspace(0, TAU, 40, endpoint=False); e = lambda rx, ry, z: [(.27 + rx * math.cos(t) * (1 if math.cos(t) > 0 else .8), ry * math.sin(t), z) for t in a]; B.add('dark', e(.4, .215, .668), [tuple(range(40))]); tube(B, 'A', [(.27 + .42 * math.cos(t) * (1 if math.cos(t) > 0 else .84), .232 * math.sin(t), .665 + .02 * math.cos(t + math.pi)) for t in np.linspace(0, TAU, 25)], .026, 10, .8, 3)
    for s in (-1, 1): skin(B, 'suit', [[(x, s * (.14 + q * w), .65 + h) for q, h in ((0, 0), (1, 0), (1, .085), (0, .085))] for x, w in ((-.1, .07), (.1, .075), (.32, .05))], 5)
    ball(B, 'dark', (.05, 0, .6), (.16, .2, .1))
    ball(B, 'helmet', (.15, 0, .775), (.142, .118, .135), 36, 22); ball(B, 'visor', (.152, 0, .782), (.146, .121, .088), 26, 14, (-1.15, 1.15)); ball(B, 'B', (.143, 0, .79), (.147, .05, .138), 24, 18, (1.8, TAU - 1.8)); tube(B, 'C', [(.15 + .149 * math.cos(t), .124 * math.sin(t), .728) for t in np.linspace(-2, 2, 15)], .007, 6)
    # engine cover and airbox
    def cov(x, wt, wm, lo, hi): return [(x, wt * .7, hi), (x, wt, hi - .035), (x, wt * 1.25 + wm * .1, lo + (hi - lo) * .62), (x, wm, lo + (hi - lo) * .25), (x, wm, lo), (x, -wm, lo), (x, -wm, lo + (hi - lo) * .25), (x, -wt * 1.25 - wm * .1, lo + (hi - lo) * .62), (x, -wt, hi - .035), (x, -wt * .7, hi)]
    skin(B, 'paint', [cov(*s) for s in ((-.1, .095, .12, .7, .955), (-.13, .105, .16, .62, .965), (-.3, .105, .25, .5, .965), (-.6, .085, .29, .42, .93), (-.95, .06, .27, .36, .85), (-1.35, .045, .2, .3, .735), (-1.75, .04, .14, .25, .6), (-2.12, .035, .085, .24, .47))])
    q = [(-.094, *p[1:]) for p in ring([(0, .066, .945), (0, .08, .9), (0, .075, .8), (0, .03, .765), (0, -.03, .765), (0, -.075, .8), (0, -.08, .9), (0, -.066, .945)], 5)]; B.add('dark', q, [tuple(range(len(q)))]); tube(B, 'B', q + q[:1], .011, 8, sm=1)
    plate(B, 'paint', [(-.5, .9), (-.62, .955), (-1.2, .885), (-1.86, .79), (-1.98, .74), (-1.95, .5), (-1.7, .55), (-1.1, .72)], 0, .014); B.add('ti', [(-2.13, .035 * math.cos(t), .36 + .035 * math.sin(t)) for t in a], [tuple(range(40))]); tube(B, 'ti', [(-1.95, 0, .36), (-2.2, 0, .365)], .045, 20)
    tube(B, 'carbon', [(-.3, 0, .95), (-.31, 0, 1.0)], .02, 8); skin(B, 'band', [[(x, w, z) for w, z in ((.03, -.012), (.03, .012), (-.03, .012), (-.03, -.012))] for x in (0,)] if 0 else [[(-.31 + dx, y, 1.008 + z) for dx, z in ((-.045, -.014), (.045, -.014), (.05, .012), (-.05, .012))] for y in (-.12, -.06, 0, .06, .12)], 3)
    # sidepods: high letterbox inlet, deep undercut, long downwash ramp
    def pod(x, yi, yo, zt, zb, uc): return [(x, yi, zt), (x, yo * .8, zt), (x, yo, zt - .035), (x, yo * 1.0, zt - (zt - zb) * .45), (x, yo * uc, zb + .05), (x, yo * uc * .92, zb), (x, yi, zb)]
    skin(B, 'paint', [pod(*s) for s in ((.62, .24, .66, .6, .45, .97), (.55, .22, .7, .622, .42, .95), (.35, .2, .745, .63, .3, .84), (0, .15, .765, .615, .15, .76), (-.45, .12, .74, .56, .09, .78), (-.9, .1, .64, .47, .08, .86), (-1.35, .08, .47, .37, .08, .92), (-1.8, .05, .29, .29, .09, .95), (-2.05, .03, .2, .25, .1, .95))], mirror=True, nr=7)
    for s in (-1, 1):
        q = ring([(.628, s * .27, .59), (.628, s * .62, .588), (.628, s * .655, .55), (.628, s * .64, .47), (.628, s * .28, .465)], 5); B.add('dark', q, [tuple(range(len(q)))]); tube(B, 'carbon', list(q) + [q[0]], .01, 6, sm=1)
        for j in range(6): plate(B, 'dark', [(-.42 - j * .085, .3 - 0), (-.36 - j * .085, .3), (-.36 - j * .085, .42), (-.42 - j * .085, .42)], .0, .004, 'z') if 0 else tube(B, 'dark', [(-.5 - j * .09, s * .3, .575 - j * .017), (-.54 - j * .09, s * .46, .548 - j * .018)], .009, 6, .6)
        # mirrors
        skin(B, 'B', [[(x, s * .56 + y * k, .735 + z * k) for y, z in ((-.095, -.032), (.1, -.036), (.105, .03), (-.085, .034))] for x, k in ((.72, .35), (.69, .85), (.62, 1.05), (.575, 1.0))], 4); B.add('glass', [(.572, s * .56 + y, .735 + z) for y, z in ((-.078, -.022), (.08, -.024), (.084, .02), (-.07, .023))], [(0, 1, 2, 3)]); tube(B, 'carbon', [(.62, s * .3, .645), (.63, s * .42, .7), (.63, s * .5, .725)], .011, 8, .45); tube(B, 'carbon', [(.6, s * .6, .615), (.625, s * .6, .7)], .01, 8, .45)
        # floor edge, fences, tyre-squirt lip
        fl = [(1.12, .3), (1.05, .62), (.82, .76), (.3, .8), (-.95, .8), (-1.28, .74), (-1.36, .53), (-2.0, .5), (-2.05, .0), (1.0, .0)]; plate(B, 'carbon', [(x, s * y) for x, y in fl], .062, .016, 'z', lambda x, y: max(0, -x - 1.45)**1.5 * .22 + max(0, x - .7) * .16)
        tube(B, 'carbon', [(.84, s * .765, .1), (.3, s * .81, .1), (-.4, s * .812, .088), (-1.0, s * .8, .1), (-1.27, s * .74, .125)], .017, 8, .6); [plate(B, 'carbon', [(1.1 - j * .05, .05), (.55, .05), (.55, .1), (.95, .17 + j * .015), (1.12 - j * .05, .19 + j * .015)], s * (.36 + j * .12), .006) for j in range(4)]
        plate(B, 'carbon', [(-2.0, .06), (-2.35, .2), (-2.35, .36), (-1.95, .3)], s * .5, .012)
        for j in range(2): plate(B, 'carbon', [(-1.95, .08), (-2.32, .19), (-2.3, .3), (-1.95, .22)], s * (.15 + j * .17), .008)
    B.add('carbon', [(x, y, z) for x, z in ((-1.5, .07), (-1.8, .1), (-2.1, .17), (-2.35, .27)) for y in (-.5, .5)], [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)]); plate(B, 'plank', [(1.0, -.14), (1.0, .14), (-1.7, .14), (-1.7, -.14)], .044, .014, 'z')
    # halo
    h = [(-.16, .285, .73), (.02, .3, .8), (.28, .27, .845), (.5, .17, .855), (.62, .06, .85), (.645, 0, .848)]; tube(B, 'A', h + [(x, -y, z) for x, y, z in h[-2::-1]], .036, 14, .8, 6); tube(B, 'A', [(.645, 0, .84), (.75, 0, .74), (.86, 0, .635)], [.024] * 11, 12, 1.5)
    tube(B, 'metal', [(1.45, 0, .57), (1.45, 0, .7), (1.5, 0, .7)], .006, 6, sm=1); tube(B, 'carbon', [(1.95, .06, .49), (1.95, .06, .56)], .004, 5); tube(B, 'metal', [(-.18, .2, .72), (-.18, .2, .85)], .003, 5)
    # front wing: four arched elements, sweeping back and up outboard
    for j, (x, z, c, p, m) in enumerate(((2.78, .095, .27, .05, 'carbon'), (2.6, .13, .19, .26, 'paintB'), (2.475, .185, .16, .44, 'A'), (2.37, .25, .13, .6, 'B'))):
        foil(B, 'B' if m == 'paintB' else m, lambda s, x=x, z=z, c=c, p=p, j=j: (x - .2 * abs(s)**1.7 - .02 * j * abs(s), z + .035 * math.cos(s * math.pi * 1.0) * (1 if j < 2 else .6) - .025 * j * abs(s)**3 + .012, c * (1 - .18 * abs(s)**2), p * (1 - .45 * abs(s)**2)), .955, 45)
    for s in (-1, 1):
        plate(B, 'A', [(2.2, .045), (2.66, .045), (2.7, .1), (2.58, .2), (2.33, .3), (2.19, .3)], s * .965, .012, bend=lambda a, b, s=s: s * (.05 * (2.5 - a) + .06 * max(0, b - .12))); plate(B, 'carbon', [(2.2, .04), (2.68, .04), (2.66, .05), (2.2, .05)], s * .95, .07)
        for y in (.32, .62): plate(B, 'metal', [(2.5, .19), (2.6, .15), (2.62, .165), (2.5, .215)], s * y, .006)
    # rear wing: main plane and flap rolling into curled endplates, beam wing, swan neck
    up = lambda s: max(0, abs(s) - .86) / .14
    foil(B, 'A', lambda s: (-2.4, .845 - .03 * (1 - s * s) - .06 * up(s)**2, .3, .16), .5, 41); foil(B, 'B', lambda s: (-2.61, .93 - .012 * (1 - s * s) - .05 * up(s)**2, .16, .62), .5, 41); foil(B, 'carbon', lambda s: (-2.27, .4 + .02 * abs(s), .17, .35), .43); foil(B, 'carbon', lambda s: (-2.4, .46 + .02 * abs(s), .12, .7), .43)
    for s in (-1, 1): plate(B, 'paint', [(-2.16, .4), (-2.2, .78), (-2.3, .935), (-2.7, .985), (-2.74, .9), (-2.66, .7), (-2.62, .52), (-2.5, .3), (-2.25, .28)], s * .5, .014, bend=lambda a, b, s=s: -s * .05 * max(0, .62 - b) * 1.5); tube(B, 'carbon', [(-2.0, s * .05, .38), (-2.12, s * .055, .7), (-2.3, s * .055, .86), (-2.38, s * .055, .82)], .02, 10, .5); [plate(B, 'dark', [(-2.6, .56 + j * .035), (-2.45, .56 + j * .035), (-2.45, .568 + j * .035), (-2.6, .568 + j * .035)], s * .503, .02) for j in range(4)]
    tube(B, 'metal', [(-2.42, 0, .85), (-2.56, 0, .95)], .018, 8); skin(B, 'carbon', [[(x, y, z) for y, z in ((.05, .2), (.05, .37), (-.05, .37), (-.05, .2))] for x in (-1.9, -2.2, -2.36)], 3); B.add('lamp', [(-2.372, y, z) for y, z in ((-.035, .25), (.035, .25), (.035, .34), (-.035, .34))], [(0, 1, 2, 3)])
    # suspension
    for x, y, w, inn, f in ((XA, 1.0 - FW / 2, FW, .16, 1), (-XA, 1.0 - RW / 2, RW, .13, 0)):
        for s in (-1, 1):
            hub = s * (y - w * .32); up_, lo = (.53, .2) if f else (.52, .2)
            for (dx, zi), zo in (((.34, up_ + (-.04 if f else -.02)), up_ - .01), ((-.3, up_ - (.0 if f else .06)), up_ - .01), ((.4, lo + .06), lo), ((-.36, lo + .05), lo)): tube(B, 'carbon', [(x + dx, s * inn, zi), (x + dx * .1, hub, zo)], .021, 10, .38)
            tube(B, 'carbon', [(x + .06, s * inn, lo + .02 if f else up_ - .05), (x + .02, hub, up_ - .05 if f else lo + .03)], .017, 8, .6); tube(B, 'carbon', [(x + (.13 if f else -.2), s * inn, .38), (x + (.13 if f else -.16), hub, .36)], .013, 8, .5)
            lathe(B, 'carbon', [(.03, -w * .62), (.17, -w * .6), (.215, -w * .45), (.215, -w * .1)], 48, s, (x, s * y, RF))
            if f:
                v = [(x + r * math.cos(t), s * (y - w * .5 + q), RF + r * math.sin(t)) for t in np.linspace(1.25, 2.3, 18) for r, q in ((.378, -.05), (.382, .0), (.378, .06))]; B.add('dark', v, [g for i in range(17) for k in range(2) for g in [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3)]]); plate(B, 'carbon', [(x - .28, .55), (x - .1, .4), (x - .05, .55), (x - .2, .7)], s * (y - w * .5 - .04), .008)
def wheel(B, w, s):
    lathe(B, 'wall', [(.245, -.5 * w), (.29, -.505 * w), (.33, -.485 * w), (.349, -.455 * w)], 96, s); lathe(B, 'tread', [(.349, -.455 * w), (.357, -.42 * w), (.36, -.3 * w), (.3605, 0), (.36, .3 * w), (.357, .42 * w), (.349, .455 * w)], 96, s); lathe(B, 'wall', [(.349, .455 * w), (.33, .485 * w), (.29, .505 * w), (.245, .5 * w)], 96, s)
    lathe(B, 'dark', [(.245, .5 * w), (.24, .44 * w), (.232, .43 * w)], 96, s); lathe(B, 'metal', [(.246, .497 * w), (.243, .507 * w), (.238, .497 * w)], 96, s)
    lathe(B, 'cover', [(.236, .455 * w), (.2, .44 * w), (.12, .37 * w), (.07, .34 * w), (.045, .34 * w)], 96, s); lathe(B, 'metal', [(.045, .33 * w), (.045, .39 * w), (.03, .4 * w), (.028, .36 * w), (0, .36 * w)], 24, s); lathe(B, 'carbon', [(.0, -.3 * w), (.24, -.35 * w), (.245, -.5 * w)], 64, s)
    for j in range(10):                                                # cooling slots in the cover
        t0 = j * TAU / 10; B.add('dark', [(r * math.cos(t0 + d), s * w * (.372 + (r - .12) * .85 + .012), r * math.sin(t0 + d)) for r, d in ((.135, 0), (.205, .05), (.21, .17), (.14, .14))], [(0, 1, 2, 3)], False)
    for t0 in (.3, .3 + math.pi):
        t = np.linspace(0, 1.15, 30); B.add('band', [(r * math.cos(t0 + a), s * w * .5075, r * math.sin(t0 + a)) for a in t for r in (.29, .306)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(29)], False)
    t = np.linspace(0, TAU, 97); B.add('band', [(r * math.cos(a), s * w * .5065, r * math.sin(a)) for a in t for r in (.267, .274)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(96)], False)
CACHE = {}
def build(i):
    if not CACHE:
        b = Batch(); body(b); CACHE['body'] = b.meshes('b')
        for f, w in ((1, FW), (0, RW)):
            for s in (1, -1): b = Batch(); wheel(b, w, s); CACHE[f, s] = b.meshes('w')
    C = bpy.context.scene.collection; e = lambda n, p, l=(0, 0, 0): (lambda o: (C.objects.link(o), setattr(o, 'parent', p), setattr(o, 'location', l), o)[3])(bpy.data.objects.new(n, None))
    def put(ms, par):
        for m, me in ms: o = bpy.data.objects.new(m, me); C.objects.link(o); o.parent = par; o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = slot(m, i)
    root = e('car%d' % i, None); ch = e('chassis%d' % i, root); put(CACHE['body'], ch); wh = []
    for x, w, f in ((XA, FW, 1), (-XA, RW, 0)):
        for s in (1, -1): h = e('wheel', root, (x, s * (1.0 - w / 2), RF)); put(CACHE[f, s], h); wh.append((h, f))
    return root, ch, wh
