"""Shared kit for the city plates: scanned materials, batched geometry, modules, crowds, hours.

CITY_ASSETS must point at the folder filled by get_assets.py.
"""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import flora
A = os.environ['CITY_ASSETS']
R = np.random.default_rng(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene; COL = scene.collection
VAL, RGB, LAMPS = [], [], []     # node values and lamps that change with the hour
MATS, BATCH = {}, {}


def image(path, raw=False):
    im = bpy.data.images.load(path if os.path.isabs(path) else os.path.join(A, path), check_existing=True)
    if raw: im.colorspace_settings.name = 'Non-Color'
    return im


class Nodes:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear(); MATS[name] = s.m
        s.L = s.nt.links.new
    def N(s, k, inputs=None, **kw):
        n = s.nt.nodes.new(k)
        for a, b in kw.items(): setattr(n, a, b)
        for i, x in (inputs or {}).items():
            if hasattr(x, 'links') or hasattr(x, 'is_linked'): s.L(x, n.inputs[i])
            else: n.inputs[i].default_value = x
        return n
    def M(s, op, *a): return s.N('ShaderNodeMath', dict(enumerate(a)), operation=op).outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        c = lambda x: (*x, 1) if isinstance(x, tuple) and len(x) == 3 else x
        return s.N('ShaderNodeMix', {0: f, 6: c(a), 7: c(b)}, data_type='RGBA', blend_type=mode).outputs[2]
    def level(s, d):
        v = s.N('ShaderNodeValue'); VAL.append((v, d)); return v.outputs[0]
    def noise(s, scale, detail=5, vec=None, squash=None):
        if vec is None: vec = s.N('ShaderNodeNewGeometry').outputs['Position']
        if squash: vec = s.N('ShaderNodeMapping', {0: vec, 3: squash}).outputs[0]
        return s.N('ShaderNodeTexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail}).outputs[0]
    def step(s, x, a, b): return s.N('ShaderNodeMapRange', {0: x, 1: a, 2: b}).outputs[0]
    def finish(s, shader):
        cd = s.N('ShaderNodeCameraData'); lp = s.N('ShaderNodeLightPath')
        g = s.N('ShaderNodeNewGeometry'); z = s.N('ShaderNodeSeparateXYZ', {0: g.outputs['Position']}).outputs[2]
        low = s.N('ShaderNodeMapRange', {0: z, 1: 0, 2: 34, 3: 1.1, 4: .75}).outputs[0]; low = s.M('MULTIPLY', low, s.N('ShaderNodeMapRange', {0: s.noise(.045, 2), 1: .3, 2: .7, 3: .75, 4: 1.25}).outputs[0])
        f = s.M('SUBTRACT', 1, s.M('EXPONENT', s.M('MULTIPLY', s.M('MULTIPLY', cd.outputs['View Distance'], low), s.M('MULTIPLY', -1, s.level('haze')))))
        c = s.N('ShaderNodeRGB'); RGB.append((c, 'haze_col')); d = s.N('ShaderNodeRGB'); RGB.append((d, 'sun_dir')); w = s.N('ShaderNodeRGB'); RGB.append((w, 'sun_glow'))
        un = s.N('ShaderNodeVectorMath', {0: d.outputs[0], 1: (2, 2, 2), 2: (-1, -1, -1)}, operation='MULTIPLY_ADD').outputs[0]
        k = s.M('POWER', s.M('MAXIMUM', s.M('MULTIPLY', s.N('ShaderNodeVectorMath', {0: g.outputs['Incoming'], 1: un}, operation='DOT_PRODUCT').outputs['Value'], -1), 0), 5)
        e = s.N('ShaderNodeEmission', {0: s.mix(k, c.outputs[0], s.mix(1.0, c.outputs[0], w.outputs[0], 'ADD'))})
        o = s.N('ShaderNodeOutputMaterial')
        s.L(s.N('ShaderNodeMixShader', {0: s.M('MULTIPLY', f, lp.outputs['Is Camera Ray']), 1: shader, 2: e.outputs[0]}).outputs[0], o.inputs[0]); return s.m


def scan(name, tex, size=2.0, tint=.0, grime=.6, moss=0, wet=0, bevel=.012, rough=1.0, bump=1.0, gain=1.0, glow=None, sat=1.0, tiles=None):
    """Scanned material in metres. `tint` pulls towards the vertex colour, grime gathers in corners and streaks down walls."""
    s = Nodes(name); uv = s.N('ShaderNodeUVMap', uv_map='m').outputs[0]
    uv = s.N('ShaderNodeMapping', {0: uv, 3: (1 / size,) * 3}).outputs[0]
    T = lambda k, raw: s.N('ShaderNodeTexImage', {0: uv}, image=image(f'tex/{tex}_{k}.jpg', raw)).outputs[0]
    col = T('d', False); vc = s.N('ShaderNodeAttribute', attribute_name='col').outputs[0]
    if gain != 1 or sat != 1: col = s.N('ShaderNodeHueSaturation', {'Saturation': sat, 'Value': gain, 'Color': col}).outputs[0]
    if tint:
        bw = s.N('ShaderNodeRGBToBW', {0: col}).outputs[0]
        soft = s.mix(1.0, vc, s.N('ShaderNodeCombineColor', {0: s.step(bw, 0, .36), 1: s.step(bw, 0, .36), 2: s.step(bw, 0, .36)}).outputs[0], 'MULTIPLY'); col = s.mix(tint, col, soft)
    big = s.noise(.35, 4); streak = s.noise(1.0, 5, squash=(2.6, 2.6, .16))
    ro = s.M('MULTIPLY', T('r', True), rough)
    if grime:
        ao = s.N('ShaderNodeAmbientOcclusion', {'Distance': .7}, samples=4).outputs['AO']
        d = s.M('MULTIPLY', s.M('ADD', s.M('MULTIPLY', s.M('SUBTRACT', 1, s.step(ao, .25, .95)), .9), s.M('MULTIPLY', s.step(streak, .5, .78), .55)), grime)
        col = s.mix(s.M('MINIMUM', d, .85), col, s.mix(1.0, col, (.23, .19, .15), 'MULTIPLY'))
        col = s.mix(.5, col, s.mix(1.0, col, s.N('ShaderNodeCombineColor', {i: s.step(big, .1, .75) for i in range(3)}).outputs[0], 'MULTIPLY'))
        if moss:
            up = s.N('ShaderNodeSeparateXYZ', {0: s.N('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]
            g = s.M('MULTIPLY', s.step(s.noise(2.4, 8), .46, .66), s.M('SUBTRACT', 1, s.step(ao, .3, 1.0))); col = s.mix(s.M('MINIMUM', s.M('MULTIPLY', g, moss * 2.5), .9), col, (.035, .06, .016))
    if wet:                                   # damp patches: darker and glossy
        w = s.M('MULTIPLY', s.step(s.noise(.55, 4), .40, .54), s.level(wet) if isinstance(wet, dict) else wet); col = s.mix(s.M('MULTIPLY', w, .45), col, (.012, .012, .014)); ro = s.M('ADD', s.M('MULTIPLY', ro, s.M('SUBTRACT', 1, w)), s.M('MULTIPLY', w, .06))
    nm = s.N('ShaderNodeNormalMap', {'Strength': s.M('MULTIPLY', bump, s.M('SUBTRACT', 1, s.M('MULTIPLY', w, .8))) if wet else bump, 'Color': T('n', True)}, uv_map='m').outputs[0]   # water fills the grain
    if bevel: nm = s.N('ShaderNodeBevel', {'Radius': bevel, 'Normal': nm}, samples=4).outputs[0]
    if tiles:                                  # laid tiles: (length, row height, wave height, wave frequency), each with its own shade and a sunken joint
        ln, rh, amp, fr = tiles; q = s.N('ShaderNodeSeparateXYZ', {0: s.N('ShaderNodeNewGeometry').outputs['Position']}); y = s.M('SUBTRACT', q.outputs[1], s.M('MULTIPLY', amp, s.M('SINE', s.M('MULTIPLY', q.outputs[0], fr))))
        b = s.N('ShaderNodeTexBrick', {'Vector': s.N('ShaderNodeCombineXYZ', {0: q.outputs[0], 1: s.M('ADD', y, 1)}).outputs[0], 'Color1': (.86, .86, .86, 1), 'Color2': (1.1, 1.1, 1.1, 1), 'Mortar': (.42, .38, .34, 1), 'Scale': 1, 'Mortar Size': .006, 'Mortar Smooth': .4, 'Bias': 0, 'Brick Width': ln, 'Row Height': rh})
        col = s.mix(.9, col, s.mix(1.0, col, b.outputs[0], 'MULTIPLY')); ro = s.M('MINIMUM', s.M('ADD', ro, s.M('MULTIPLY', b.outputs[1], .4)), 1)
        nm = s.N('ShaderNodeBump', {'Strength': .8, 'Distance': .006, 'Height': s.M('SUBTRACT', 1, b.outputs[1]), 'Normal': nm}).outputs[0]
    p = s.N('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': ro, 'Normal': nm})
    if glow: s.L(col, p.inputs['Emission Color']); s.L(s.level(glow), p.inputs['Emission Strength'])
    return s.finish(p.outputs[0])


def plain(name, rough=.6, metal=0, glow=None, bevel=.008, tex=None, dirt=.35, trans=0, coat=0, wear=None):
    """Vertex-coloured paint, metal, cloth or a lit picture."""
    s = Nodes(name)
    col = s.N('ShaderNodeTexImage', {0: s.N('ShaderNodeUVMap', uv_map='uv').outputs[0]}, image=image(tex)).outputs[0] if tex else s.N('ShaderNodeAttribute', attribute_name='col').outputs[0]
    base = col
    if dirt: n = s.noise(6, 6); base = s.mix(dirt, col, s.mix(1.0, col, s.N('ShaderNodeCombineColor', {i: s.step(n, .25, .7) for i in range(3)}).outputs[0], 'MULTIPLY'))
    ge = s.N('ShaderNodeNewGeometry'); leafy_ = name in ('leaf', 'petal')
    if leafy_:
        i = ge.outputs['Random Per Island']; j = s.M('FRACT', s.M('MULTIPLY', i, 13.7))
        base = s.N('ShaderNodeHueSaturation', {'Hue': s.N('ShaderNodeMapRange', {0: i, 3: .475, 4: .515}).outputs[0], 'Saturation': s.N('ShaderNodeMapRange', {0: j, 3: .8, 4: 1.12}).outputs[0], 'Value': s.N('ShaderNodeMapRange', {0: s.M('FRACT', s.M('MULTIPLY', i, 5.3)), 3: .72, 4: 1.3}).outputs[0], 'Color': base}).outputs[0]
        ro = s.N('ShaderNodeMapRange', {0: j, 3: rough * .7, 4: min(1, rough * 1.4)}).outputs[0]
    else:
        ro = s.M('MINIMUM', s.M('MULTIPLY', rough, s.M('ADD', s.N('ShaderNodeMapRange', {0: s.noise(2.3, 6), 1: .3, 2: .7, 3: .7, 4: 1.35}).outputs[0], s.N('ShaderNodeMapRange', {0: s.noise(38, 3), 1: .35, 2: .7, 3: -.08, 4: .22}).outputs[0])), 1)
    nm = s.N('ShaderNodeBevel', {'Radius': bevel}, samples=3).outputs[0] if bevel else None
    wear = (.55 if name in ('paint', 'redm', 'iron', 'gloss', 'dark', 'steel', 'alu') else 0) if wear is None else wear
    if wear and nm:
        edge = s.N('ShaderNodeMapRange', {0: s.N('ShaderNodeVectorMath', {0: nm, 1: ge.outputs['Normal']}, operation='DOT_PRODUCT').outputs['Value'], 1: .995, 2: .86, 3: 0, 4: 1}).outputs[0]
        k = s.M('MULTIPLY', s.M('MULTIPLY', edge, s.step(s.noise(14, 5), .42, .6)), wear); base = s.mix(k, base, (.34, .32, .29) if metal > .2 else (.17, .13, .10)); ro = s.M('ADD', ro, s.M('MULTIPLY', k, .2))
        run = s.M('MULTIPLY', s.step(s.noise(2.2, 5, squash=(3, 3, .2)), .56, .76), .38 * wear); base = s.mix(run, base, s.mix(1.0, base, (.34, .23, .15), 'MULTIPLY'))
    p = s.N('ShaderNodeBsdfPrincipled', {'Base Color': base, 'Roughness': ro, 'Metallic': metal, 'Transmission Weight': 0, 'Coat Weight': coat})
    if nm: s.L(s.N('ShaderNodeBump', {'Strength': .12, 'Distance': .004, 'Height': s.noise(55, 3), 'Normal': nm}).outputs[0] if not tex and not glow else nm, p.inputs['Normal'])
    if glow: s.L(col, p.inputs['Emission Color']); s.L(s.level(glow), p.inputs['Emission Strength'])
    out = p.outputs[0]
    if trans: out = s.N('ShaderNodeMixShader', {0: trans, 1: out, 2: s.N('ShaderNodeBsdfTranslucent', {0: base}).outputs[0]}).outputs[0]
    return s.finish(out)


def rooms(name, files, lit, glow, dark=.03, tint=(1, .72, .42)):
    """Pictures behind glass. Each instance picks its own room and whether the light is on."""
    s = Nodes(name); uv = s.N('ShaderNodeUVMap', uv_map='uv').outputs[0]
    ge = s.N('ShaderNodeObjectInfo'); r = ge.outputs['Random']; at = s.N('ShaderNodeAttribute', attribute_name='col').outputs[0]
    k = s.M('FRACT', s.M('ADD', r, s.N('ShaderNodeSeparateColor', {0: at}).outputs[0])); col = None
    for i, f in enumerate(files):
        t = s.N('ShaderNodeTexImage', {0: uv}, image=image(f)).outputs[0]
        col = t if col is None else s.mix(s.M('GREATER_THAN', s.M('FRACT', s.M('MULTIPLY', k, 7.31)), i / len(files)), col, t)
    on = s.M('LESS_THAN', s.M('FRACT', s.M('MULTIPLY', k, 3.77)), lit)
    e = s.M('MULTIPLY', s.M('ADD', s.M('MULTIPLY', on, s.M('ADD', .55, s.M('FRACT', s.M('MULTIPLY', k, 11.3)))), dark), s.level(glow))
    p = s.N('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .8, 'Emission Color': s.mix(.55, col, s.mix(1.0, col, tint, 'MULTIPLY')), 'Emission Strength': e})
    gl = s.N('ShaderNodeBsdfGlossy', {0: (.9, .95, 1, 1), 1: .03, 'Normal': s.N('ShaderNodeBump', {'Strength': .06, 'Distance': .05, 'Height': s.noise(1.1, 1)}).outputs[0]})
    fr = s.N('ShaderNodeFresnel', {0: 1.6}); return s.finish(s.N('ShaderNodeMixShader', {0: fr.outputs[0], 1: p.outputs[0], 2: gl.outputs[0]}).outputs[0])


# ---------- geometry ----------
def add(m, v, f, col=(1, 1, 1), uv=None, smooth=False):
    b = BATCH.setdefault(m, dict(v=[], f=[], c=[], u=[], s=[], n=0)); v = np.asarray(v, float); n = len(v)
    b['v'].append(v); b['f'] += [tuple(i + b['n'] for i in q) for q in f]; b['n'] += n; b['s'] += [smooth] * len(f)
    b['c'].append(np.broadcast_to(np.array([*col, 1.]), (n, 4)) if len(np.shape(col)) == 1 else col); b['u'].append(np.zeros((n, 2)) if uv is None else np.asarray(uv, float))
BOX = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
def box(m, c, s, col=(1, 1, 1), rz=0, taper=1, tilt=0):
    x, y, z = np.array(s) / 2; t = taper
    v = np.array([(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x * t, -y * t, z), (x * t, -y * t, z), (x * t, y * t, z), (-x * t, y * t, z)])
    if tilt: v = v @ np.array([[1, 0, 0], [0, math.cos(tilt), math.sin(tilt)], [0, -math.sin(tilt), math.cos(tilt)]])
    if rz: v[:, :2] = v[:, :2] @ np.array([[math.cos(rz), math.sin(rz)], [-math.sin(rz), math.cos(rz)]])
    add(m, v + np.array(c), BOX, col)
def bx(m, a, b, col=(1, 1, 1)): a, b = np.array(a, float), np.array(b, float); box(m, (a + b) / 2, np.abs(b - a), col)
def tube(m, pts, r, n=8, col=(1, 1, 1)):
    pts = np.array(pts, float); r = np.broadcast_to(r, len(pts)); t = np.arange(n) * 2 * math.pi / n; V = []; ref = flora.perp(flora.norm(pts[1] - pts[0]))
    for i, p in enumerate(pts):
        d = flora.norm(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); ref = flora.norm(ref - d * np.dot(ref, d)); b = np.cross(d, ref); V.append(p + (np.cos(t)[:, None] * ref + np.sin(t)[:, None] * b) * r[i])
    k = len(pts); add(m, np.vstack(V), [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((k - 1) * n, k * n))], col, smooth=True)
def cyl(m, p, q, r0, r1=None, n=12, col=(1, 1, 1)): tube(m, [p, q], [r0, r0 if r1 is None else r1], n, col)
def lathe(m, c, prof, n=16, col=(1, 1, 1), uvs=False):
    """prof: (radius, height) pairs from bottom to top."""
    k = len(prof); w = n + 1; a = np.arange(w) * 2 * math.pi / n; V = np.array([(math.cos(t) * r, math.sin(t) * r, z) for r, z in prof for t in a]) + np.array(c)
    z0, z1 = prof[0][1], prof[-1][1]; U = [(j / n * 2, (z - z0) / (z1 - z0)) for r, z in prof for j in range(w)]
    add(m, V, [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(k - 1) for j in range(n)], col, U, True)
def ball(m, c, r, col=(1, 1, 1), n=12, k=8):
    r = np.broadcast_to(r, 3); a = [(math.pi * (i + .02) / (k + .04)) for i in range(k + 1)]
    v = np.array([(math.cos(j * 2 * math.pi / n) * math.sin(t) * r[0], math.sin(j * 2 * math.pi / n) * math.sin(t) * r[1], math.cos(t) * r[2]) for t in a for j in range(n)])
    add(m, v + np.array(c), [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k) for j in range(n)], col, smooth=True)
def quad(m, a, b, c, d, col=(1, 1, 1), uv=((0, 0), (1, 0), (1, 1), (0, 1))): add(m, [a, b, c, d], [(0, 1, 2, 3)], col, uv)
def molding(m, p, q, prof, out, col=(1, 1, 1)):
    """Extrude a cornice profile (out, up) from p to q."""
    p, q, out = np.array(p, float), np.array(q, float), np.array(out, float); up = np.array([0, 0, 1.]); P = [out * a + up * b for a, b in prof]; k = len(P)
    add(m, [p + x for x in P] + [q + x for x in P], [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)] + [tuple(range(k)), tuple(range(k, 2 * k))[::-1]], col)
CORNICE = [(0, 0), (.08, .02), (.1, .1), (.2, .16), (.3, .28), (.42, .32), (.44, .42), (.5, .44), (.5, .54), (0, .58)]


def flush(name=None):
    """Turn the batch into meshes. With a name they come back as a module to place; otherwise they go in the scene."""
    out = []
    for mt, b in BATCH.items():
        me = bpy.data.meshes.new(mt); V = np.vstack(b['v']); me.from_pydata(V.tolist(), [], b['f'])
        me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.vstack(b['c']).ravel())
        me.polygons.foreach_set('use_smooth', b['s'])
        li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li); me.uv_layers.new(name='uv').data.foreach_set('uv', np.vstack(b['u'])[li].ravel())
        no = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', no); no = np.abs(no.reshape(-1, 3)); tot = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', tot); ax = np.repeat(no.argmax(1), tot); P = V[li]
        me.uv_layers.new(name='m').data.foreach_set('uv', np.where(ax[:, None] == 0, P[:, [1, 2]], np.where(ax[:, None] == 1, P[:, [0, 2]], P[:, [0, 1]])).ravel())
        me.materials.append(MATS[mt]); out.append(me)
        if not name: COL.objects.link(bpy.data.objects.new(mt, me))
    BATCH.clear(); return out
def place(meshes, loc, s=1, rz=0, rx=0, ry=0):
    obs = []
    for me in meshes:
        o = bpy.data.objects.new(me.name, me); o.location = loc; o.scale = (s, s, s) if np.isscalar(s) else s; o.rotation_euler = (rx, ry, rz); COL.objects.link(o); obs.append(o)
    return obs


def begin():
    """Settle loose geometry into the scene before starting a module, so the two never mix."""
    if BATCH: flush()


LIB = {}
def model(k, only=None):
    """A Poly Haven model as placeable meshes, hazed like everything else."""
    if k in LIB: return LIB[k]
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(A, 'mod', k, k + '.gltf')); out = []
    for o in [o for o in bpy.data.objects if o not in old]:
        if o.type == 'MESH' and (only is None or only in o.name): me = o.data.copy(); me.transform(o.matrix_world); out.append(me)
    for o in [o for o in bpy.data.objects if o not in old]: bpy.data.objects.remove(o)
    LIB[k] = out; return out


def text(s, loc, size, m, rot=(math.pi / 2, 0, 0), font=None, depth=.02, spacing=1):
    cu = bpy.data.curves.new(s, 'FONT'); cu.body = s; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = depth; cu.bevel_depth = depth * .25; cu.space_line = spacing
    if font: cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.materials.append(MATS[m]); o = bpy.data.objects.new(s, cu); o.location = loc; o.rotation_euler = rot; COL.objects.link(o); return o
def lamp(loc, col, watts, size=.2, day=0):
    l = bpy.data.lights.new('l', 'POINT'); l.color = col; l.shadow_soft_size = size; o = bpy.data.objects.new('l', l); o.location = loc; COL.objects.link(o); LAMPS.append((l, watts, day))


# ---------- people ----------
CLOTH = [(.02, .024, .035), (.42, .41, .38), (.12, .03, .035), (.05, .08, .16), (.24, .19, .13), (.012, .012, .013), (.09, .11, .07), (.55, .55, .56), (.05, .05, .055), (.03, .035, .05), (.3, .32, .36), (.2, .15, .08)]
BODIES = []
def bodies(n=10):
    """Walking figures grown with the skin modifier, so they have shoulders, hips and folds of cloth instead of tubes."""
    s = Nodes('cloth'); at = s.N('ShaderNodeAttribute', attribute_name='col').outputs[0]
    pick = lambda k: s.M('FRACT', s.M('MULTIPLY', s.N('ShaderNodeObjectInfo').outputs['Random'], k))
    def ramp(k):
        r = s.N('ShaderNodeValToRGB', {0: pick(k)}); e = r.color_ramp; e.interpolation = 'CONSTANT'
        while len(e.elements) < len(CLOTH): e.elements.new(.5)
        for i, c in enumerate(CLOTH): e.elements[i].position = i / len(CLOTH); e.elements[i].color = (*c, 1)
        return r.outputs[0]
    sp = s.N('ShaderNodeSeparateColor', {0: at}); skin = s.mix(pick(17.3), (.42, .25, .17), (.13, .07, .045)); c = s.mix(sp.outputs[0], ramp(5.1), ramp(9.7)); c = s.mix(sp.outputs[1], c, skin); c = s.mix(sp.outputs[2], c, (.02, .014, .01))
    b = s.N('ShaderNodeBump', {'Strength': .5, 'Distance': .03, 'Height': s.noise(9, 3, squash=(1, 1, .5))}); s.finish(s.N('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': s.mix(sp.outputs[1], s.N('ShaderNodeMapRange', {0: pick(23.1), 3: .55, 4: .95}).outputs[0], (.48, .48, .48)), 'Sheen Weight': .15, 'Normal': b.outputs[0]}).outputs[0])
    for i in range(n):
        r = np.random.default_rng(i); st = r.uniform(.1, .32) * (1 if i % 5 else .25); sw = st * .9; w = r.uniform(.92, 1.08); f = i % 2
        P = [(0, 0, .95), (0, 0, 1.18), (0, -.01, 1.40), (0, -.02, 1.52), (0, -.03, 1.62), (0, -.03, 1.74)]; S = [(.165 * w, .125), (.145 * w, .11), (.17 * w, .115), (.06, .06), (.082, .1), (.075, .09)]; E = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)]
        for k in (-1, 1):
            a = len(P); P += [(k * .09, 0, .88), (k * .095, -k * st * .55, .5), (k * .1, -k * st + .06 * (k > 0), .09), (k * .11, -k * st - .14, .035)]; S += [(.1, .11), (.072, .078), (.05, .055), (.05, .035)]; E += [(0, a), (a, a + 1), (a + 1, a + 2), (a + 2, a + 3)]
            b_ = len(P); P += [(k * .185 * w, 0, 1.38), (k * .235 * w, k * sw * .4 + .03, 1.12), (k * .225 * w, k * sw - .08, .9), (k * .22 * w, k * sw * 1.1 - .12, .82)]; S += [(.068, .068), (.05, .052), (.036, .038), (.03, .042)]; E += [(2, b_), (b_, b_ + 1), (b_ + 1, b_ + 2), (b_ + 2, b_ + 3)]
        me = bpy.data.meshes.new(f'b{i}'); me.from_pydata(P, E, []); o = bpy.data.objects.new('b', me); COL.objects.link(o); md = o.modifiers.new('s', 'SKIN')
        for v, q in zip(me.skin_vertices[0].data, S): v.radius = q
        me.skin_vertices[0].data[0].use_root = True; o.modifiers.new('ss', 'SUBSURF').levels = 2
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m2 = bpy.data.meshes.new_from_object(ev); bpy.data.objects.remove(o)
        n_ = len(m2.vertices); co = np.empty(n_ * 3); m2.vertices.foreach_get('co', co); co = co.reshape(-1, 3); z = co[:, 2]; ax = np.abs(co[:, 0]); c = np.zeros((n_, 4)); c[:, 3] = 1
        c[:, 0] = (z < .93) & (ax < .2) ; arm = (ax > .19) & (z < 1.3); c[arm, 0] = 0; c[(z > 1.5) | (arm & (z < (.86 if f else 1.12))), 1] = 1
        c[(z < .09) | (z > 1.685) | ((z > (1.45 if i % 3 == 0 else 1.6)) & (co[:, 1] > .015)), 2] = 1
        if i % 4 == 1: bag = (z > 1.0) & (z < 1.42) & (co[:, 1] > .05) & (ax < .15); co[bag, 1] += .11; c[bag, :3] = (0, 0, .8); m2.vertices.foreach_set('co', co.ravel())
        if i % 4 == 2: sk = (z > .55) & (z < 1.02) & (ax < .3) & ~arm; co[sk, 0] *= 1.25; co[sk, 1] = co[sk, 1] * .8; m2.vertices.foreach_set('co', co.ravel()); c[sk, 0] = 0
        m2.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel()); m2.polygons.foreach_set('use_smooth', [True] * len(m2.polygons)); m2.materials.clear(); m2.materials.append(MATS['cloth']); BODIES.append(m2)
def statue():
    """A standing figure cast in bronze."""
    st = BODIES[0].copy(); st.materials.clear(); st.materials.append(MATS['bronze'])
    for d in st.color_attributes['col'].data: d.color = (.08, .065, .045, 1)
    return [st]


def person(x, y, z=0, rz=None, blur=None, climb=0):
    """Placed mid-stride and moved during the exposure, so the shutter smears them."""
    rz = (0 if R.random() < .5 else math.pi) + R.normal(0, .35) if rz is None else rz; b = R.uniform(.25, 1.1) if blur is None else blur
    o = place([BODIES[R.integers(len(BODIES))]], (x, y, z), R.uniform(.9, 1.05), rz)[0]; d = np.array([math.sin(rz), -math.cos(rz)]) * b; w = R.choice([-1, 1], 2) * (.03 + b * R.uniform(.06, .2, 2))
    for fr, k in ((0, -.5), (1, 0), (2, .5)):
        o.location = (x + d[0] * k + w[0] * k, y + d[1] * k, z + d[1] * k * climb + (.03 if k == 0 else 0)); o.rotation_euler[2] = rz + k * w[1]; o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_euler', frame=fr)


def car(x, y, face, col, taxi=None, blur=0):
    """Lofted body with real arches of glass, lamps and wheels; optional movement during the exposure."""
    begin(); st = [(-2.3, .42, .62, .74), (-2.22, .3, .82, .84), (-1.6, .24, .93, .9), (-.9, .22, .95, .92), (.2, .22, .93, .92), (1.0, .22, .9, .91), (1.7, .25, .8, .88), (2.15, .32, .68, .82), (2.28, .42, .56, .7)]
    V = []; ring = lambda y0, lo, hi, w: [(w * .82, y0, lo), (w, y0, lo + .1), (w * 1.02, y0, (lo + hi) / 2), (w * .97, y0, hi - .07), (w * .82, y0, hi), (-w * .82, y0, hi), (-w * .97, y0, hi - .07), (-w * 1.02, y0, (lo + hi) / 2), (-w, y0, lo + .1), (-w * .82, y0, lo)]
    def loft(m, rs, c):
        k = len(rs[0]); add(m, np.array([p for r in rs for p in r]), [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)[::-1] for i in range(len(rs) - 1) for j in range(k)] + [tuple(range(k)), tuple(range((len(rs) - 1) * k, len(rs) * k))[::-1]], c, smooth=True)
    loft('carpaint', [ring(*s) for s in st], col); cab = lambda y0, z0, z1, w0, w1: [(w0, y0, z0), (w1, y0, z1), (-w1, y0, z1), (-w0, y0, z0)]
    loft('carglass', [cab(-1.75, .88, .93, .8, .76), cab(-1.15, .88, 1.34, .82, .64), cab(-.5, .88, 1.42, .83, .65), cab(.25, .88, 1.38, .83, .65), cab(1.05, .86, .92, .8, .76)], (.015, .018, .02)); loft('carpaint', [cab(-1.2, 1.33, 1.37, .66, .6), cab(-.5, 1.4, 1.46, .67, .6), cab(.28, 1.36, 1.41, .67, .6)], col)
    for sy in (-1.42, 1.38):
        for k in (-1, 1): tube('rubber', [(k * .72, sy, .33), (k * .93, sy, .33)], .34, 20, (.012, .012, .012)); tube('chrome', [(k * .9, sy, .33), (k * .945, sy, .33)], .2, 12, (.35, .35, .36))
    for k in (-1, 1): ball('head', (k * .62, 2.17, .62), (.17, .09, .08), (1, .9, .72), 10, 6); ball('tail', (k * .66, -2.24, .72), (.16, .06, .09), (1, .02, .006), 10, 6); box('carpaint', (k * 1.0, .75, .98), (.16, .12, .12), col)
    box('rubber', (0, 2.27, .44), (.9, .06, .12), (.01, .01, .01)); box('sign', (0, -2.3, .55), (.5, .02, .12), (.7, .68, .6))
    if taxi: box('taxi', (0, -.45, 1.53), (.62, .22, .15), taxi)
    obs = place(flush('car'), (x, y, 0), 1, 0 if face > 0 else math.pi)
    if blur:
        for o in obs:
            for fr, k in ((0, -.5), (2, .5)): o.location[1] = y + k * blur; o.keyframe_insert('location', frame=fr)


def leafy(name, seed, size, cols, outline=flora.OAK_LOW, mats=('bark', 'leaf'), **kw):
    a = flora.Tree(seed, **kw).grow().arrays(); lv, lf, lr = flora.bake_leaves(a, outline, size, 1, seed); k = lr[:, None]; c = np.array(cols[0]) * (1 - k) + np.array(cols[1]) * k; out = []
    for m, v, f, col, uv in ((mats[0], a['v'], a['f'], np.tile([1, 1, 1, 1.], (len(a['v']), 1)), a['uv']), (mats[1], lv, lf, np.c_[c, np.ones(len(c))], None)):
        me = bpy.data.meshes.new(name + m); me.from_pydata(v.tolist(), [], f.tolist()); me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', col.ravel())
        if uv is not None: li = f.ravel(); u = uv[li] * [.7, 1]; [me.uv_layers.new(name=q).data.foreach_set('uv', u.ravel()) for q in ('uv', 'm')]
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(MATS[m]); out.append(me)
    return out


# ---------- hours ----------
def sky(h):
    w = scene.world or bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); L = nt.links.new; N = nt.nodes.new; tc = N('ShaderNodeTexCoord')
    def hdri(f, rot, gain, tint):
        e = N('ShaderNodeTexEnvironment'); e.image = image(f'hdr/{f}.hdr'); mp = N('ShaderNodeMapping'); mp.inputs[2].default_value[2] = math.radians(rot); L(tc.outputs['Generated'], mp.inputs[0]); L(mp.outputs[0], e.inputs[0])
        m = N('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs[0].default_value = 1; L(e.outputs[0], m.inputs[6]); m.inputs[7].default_value = (*[t * gain for t in tint], 1); return m.outputs[2]
    bg = N('ShaderNodeBackground'); L(hdri(*h['hdri']), bg.inputs[0]); sh = bg.outputs[0]
    if h.get('glow'):                          # city light on the low sky
        sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sp.inputs[0]); rp = N('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (*h['glow'], 1); rp.color_ramp.elements[1].color = (0, 0, 0, 1); rp.color_ramp.elements[1].position = .55; L(sp.outputs[2], rp.inputs[0])
        b2 = N('ShaderNodeBackground'); L(rp.outputs[0], b2.inputs[0]); ad = N('ShaderNodeAddShader'); L(sh, ad.inputs[0]); L(b2.outputs[0], ad.inputs[1]); sh = ad.outputs[0]
    L(sh, N('ShaderNodeOutputWorld').inputs[0])


UNSEEN = []                                    # things without a surface, left out of the depth picture
def steam(x, y, z, h, w):
    """A soft plume on a few crossed sheets."""
    begin()
    if 'plume' not in MATS:
        s = Nodes('plume'); uv = s.N('ShaderNodeSeparateXYZ', {0: s.N('ShaderNodeUVMap', uv_map='uv').outputs[0]}); u, v = uv.outputs[0], uv.outputs[1]
        side = s.M('SUBTRACT', 1, s.M('MULTIPLY', s.M('ABSOLUTE', s.M('SUBTRACT', u, .5)), 2)); fall = s.M('MULTIPLY', s.M('POWER', s.step(side, 0, 1), 1.7), s.M('MULTIPLY', s.step(v, 0, .06), s.M('POWER', s.M('SUBTRACT', 1, v), 1.3)))
        a = s.M('MULTIPLY', s.M('MULTIPLY', fall, s.step(s.noise(.95, 7, squash=(1, 1, .7)), .38, .74)), .34)
        d = s.N('ShaderNodeAddShader', {0: s.N('ShaderNodeBsdfDiffuse', {0: (.8, .8, .8, 1)}).outputs[0], 1: s.N('ShaderNodeBsdfTranslucent', {0: (.8, .8, .8, 1)}).outputs[0]}).outputs[0]
        s.L(s.N('ShaderNodeMixShader', {0: a, 1: s.N('ShaderNodeBsdfTransparent').outputs[0], 2: d}).outputs[0], s.N('ShaderNodeOutputMaterial').inputs[0])
    for k in range(4): r = w * (.7 + .2 * k); dx = .25 * k * w; quad('plume', (x - r + dx, y + k * .3, z), (x + r + dx, y + k * .3, z), (x + r * 2.4 + dx * 5, y + k * .3, z + h), (x - r * 1.4 + dx * 5, y + k * .3, z + h))
    for o in place(flush('plume'), (0, 0, 0)): o.visible_shadow = False; UNSEEN.append(o)


def lens_glow(amount, size=.55):
    t = bpy.data.node_groups.new('post', 'CompositorNodeTree'); t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    r = t.nodes.new('CompositorNodeRLayers'); g = t.nodes.new('CompositorNodeGlare'); o = t.nodes.new('NodeGroupOutput')
    for k, v in (('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', 1.0), ('Strength', amount), ('Size', size)):
        try: g.inputs[k].default_value = v
        except Exception as e: print('glare', k, e)
    t.links.new(r.outputs[0], g.inputs[0]); t.links.new(g.outputs[0], o.inputs[0]); scene.compositing_node_group = t


ARGS = sys.argv[sys.argv.index('--') + 1:]; OUT, WIDTH, SAMPLES = ARGS[0], int(ARGS[1]), int(ARGS[2]); ONLY = ARGS[3].split(',') if len(ARGS) > 3 else None
def shoot(city, cam_loc, pitch, hours):
    flush(); cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); COL.objects.link(co); scene.camera = co
    cam.sensor_width, cam.lens = 36, 26; co.location = cam_loc; co.rotation_euler = (math.radians(90 + pitch), 0, 0); cam.clip_end = 2000
    sl = bpy.data.lights.new('sun', 'SUN'); so = bpy.data.objects.new('sun', sl); COL.objects.link(so)
    rd = scene.render; rd.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'METAL'
    c = scene.cycles; c.device = 'GPU'; c.samples = SAMPLES; c.use_denoising = True; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.sample_clamp_indirect = 4; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_light_tree = True
    rd.use_motion_blur = True; rd.motion_blur_shutter = 1; scene.frame_set(1); rd.use_persistent_data = True; rd.resolution_x, rd.resolution_y = WIDTH, round(WIDTH * 9 / 16)
    rd.image_settings.file_format = 'PNG'; vs = scene.view_settings; vs.view_transform = 'AgX'; vs.look = 'AgX - Medium High Contrast'; lens_glow(.35)
    for name, h in hours.items():
        if ONLY and name not in ONLY: continue
        base = name.replace('alt', '')
        if h.get('swap'): h['swap']()
        for o in UNSEEN: o.hide_render = name == 'depth'
        if name == 'depth':                     # brightness = sqrt(2 m / distance)
            s = Nodes('depth'); e = s.N('ShaderNodeEmission', {0: s.M('SQRT', s.M('DIVIDE', 2.0, s.N('ShaderNodeCameraData').outputs['View Z Depth']))}); s.L(e.outputs[0], s.N('ShaderNodeOutputMaterial').inputs[0]); bpy.context.view_layer.material_override = s.m
            vs.view_transform, vs.look, vs.exposure = 'Raw', 'None', 0; scene.compositing_node_group = None; rd.use_motion_blur = False; c.use_denoising = False; c.samples = 16; [w.node_tree.nodes.clear() for w in bpy.data.worlds if w.node_tree]
        else:
            for v, d in VAL: v.outputs[0].default_value = h['haze'] if d == 'haze' else d[base]
            for l, w, dy in LAMPS: l.energy = w * {'day': dy, 'dusk': .5, 'night': 1}[base]
            az, el = map(math.radians, h['sun_at']); sd = (math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)); h['sun_dir'] = tuple(q * .5 + .5 for q in sd); h['sun_glow'] = tuple(q * min(h['sun_power'], 3) * .10 for q in h['sun'])
            for n, k in RGB: n.outputs[0].default_value = (*h[k], 1)
            sl.color, sl.energy, sl.angle = h['sun'], h['sun_power'], .012
            lens_glow(*h.get('bloom', (.35, .55))); so.rotation_euler = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))).to_track_quat('Z', 'Y').to_euler(); vs.exposure = h['exp']; sky(h)
        rd.filepath = os.path.join(OUT, f'{city}_{name}.png'); bpy.ops.render.render(write_still=True)
