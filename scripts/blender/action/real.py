"""real.py: skin, cloth and hair that stop people looking like plastic. Applied when a frame renders, so no simulation has to run again.
At this distance one pixel is about 4 mm of skin, so the detail that counts is 5 mm to 5 cm: veins, blotches, broken shine, creases."""
import bpy, numpy as np
def rest_of(o, name='rest'):
    """remember where each point of the unposed mesh sits, so patterns stay put on a moving body"""
    me = o.data
    if name in me.attributes: return
    v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); me.attributes.new(name, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v)
class T:
    """short names for building a node tree"""
    def __init__(s, m): s.N, s.L = m.node_tree.nodes, m.node_tree.links
    def n(s, t, inp={}, **k):
        x = s.N.new('ShaderNode' + t)
        for a, v in k.items(): setattr(x, a, v)
        for a, v in inp.items(): s.set(x.inputs[a], v)
        return x
    def set(s, i, v): s.L.new(v, i) if hasattr(v, 'node') else setattr(i, 'default_value', v)
    def at(s, scale, attr='rest'): a = s.n('Attribute', attribute_name=attr); return s.n('Mapping', {'Vector': a.outputs['Vector'], 'Scale': scale if isinstance(scale, tuple) else (scale,) * 3}).outputs[0]
    def noise(s, scale, detail=3., dist=0., attr='rest', off=0.): m = s.at(scale, attr); m.node.inputs['Location'].default_value = (off,) * 3; return s.n('TexNoise', {'Vector': m, 'Scale': 1., 'Detail': detail, 'Distortion': dist}).outputs[0]
    def map(s, v, a, b, c, d): return s.n('MapRange', {0: v, 1: a, 2: b, 3: c, 4: d}).outputs[0]
    def math(s, op, a, b=0.): return s.n('Math', {0: a, 1: b}, operation=op).outputs[0]
    def mix(s, f, a, b, mode='MIX'): return s.n('Mix', {0: f, 6: a, 7: b}, data_type='RGBA', blend_type=mode).outputs[2]
    def bump(s, h, dist, strength=1., normal=None): x = s.n('Bump', {'Height': h, 'Distance': dist, 'Strength': strength}); normal and s.L.new(normal, x.inputs['Normal']); return x.outputs[0]
def skin(m, sweat=0., gain=1., sat=.95, head=None, veins=.55, relief=1.):
    """head: height of the chin on the unposed body; above it the marks and relief fade, because on a small face they read as dirt"""
    img = next(n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'); m.node_tree.nodes.clear(); t = T(m); q = t.n('BsdfPrincipled'); t.L.new(q.outputs[0], t.n('OutputMaterial').inputs[0])
    tex = t.n('TexImage', image=img); c = t.n('HueSaturation', {'Color': tex.outputs[0], 'Saturation': sat, 'Value': gain}).outputs[0]
    face = 0. if head is None else t.map(t.n('SeparateXYZ', {0: t.n('Attribute', attribute_name='rest').outputs['Vector']}).outputs[2], head - .03, head + .04, 0., 1.); calm = lambda k, left: k if head is None else t.math('MULTIPLY', k, t.map(face, 0., 1., 1., left))
    dark = t.map(t.n('RGBToBW', {0: tex.outputs[0]}).outputs[0], .08, .45, 1., 0.)
    # blood and melanin: broad flush, blotches of 1 to 3 cm, freckle-sized specks
    c = t.mix(calm(t.map(t.noise(9., 3.), .42, .68, 0., .55), .5), c, (1.04, .93, .90, 1), 'MULTIPLY'); c = t.mix(calm(t.map(t.noise(55., 4., off=3.), .40, .66, 0., .60), .3), c, (.80, .72, .70, 1), 'MULTIPLY'); c = t.mix(calm(t.map(t.noise(210., 2., off=7.), .56, .70, 0., .35), .3), c, (.72, .60, .54, 1), 'MULTIPLY'); t.set(q.inputs['Base Color'], c)
    q.subsurface_method = 'RANDOM_WALK'; q.inputs['Subsurface Weight'].default_value = .5; q.inputs['Subsurface Radius'].default_value = (1., .45, .28); q.inputs['Subsurface Scale'].default_value = .004
    # shine: matt skin, with oil or sweat only in broken patches
    fine = t.noise(170., 3., off=5.); patch = t.math('ADD', t.math('MULTIPLY', t.noise(13., 5., .8, off=11.), .62), t.math('MULTIPLY', t.noise(75., 3., off=2.), .38)); wet = t.map(patch, .50, .62, 0., 1.)
    t.set(q.inputs['Roughness'], t.math('ADD', t.map(wet, 0., 1., .66, .50 - .16 * sweat), t.map(fine, .3, .7, -.08, .08))); t.set(q.inputs['Specular IOR Level'], t.map(wet, 0., 1., .26, .40 + .10 * sweat))
    q.inputs['Sheen Weight'].default_value = .10; q.inputs['Sheen Roughness'].default_value = .4; q.inputs['Sheen Tint'].default_value = (1, .8, .7, 1)     # down hair catching light at the edges
    # relief: soft muscle and tendon, winding veins on the limbs, creases, pores
    vein = t.math('ABSOLUTE', t.math('SUBTRACT', t.noise((26., 26., 15.), 1.5, 1.4, off=21.), .5)); vein = t.map(vein, 0., .035, 1., 0.); b = t.bump(t.noise(30., 3., .6, off=1.), .0045 * relief, calm(.8, .2)); b = t.bump(vein, .0011, calm(veins, 0.), b); b = t.bump(t.noise((160., 160., 90.), 4., off=9.), .0012 * relief, .8, b); t.set(q.inputs['Normal'], t.bump(t.n('RGBToBW', {0: tex.outputs[0]}).outputs[0], .002, calm(.7, .15), b)); return m
def cloth(m, crease=0., sheen=.35):
    """existing fabric: no waxy sheen on the threads, more fuzz at the edges, and creases where the cloth is squeezed"""
    t = T(m); q = next((n for n in t.N if n.type == 'BSDF_PRINCIPLED'), None)
    if not q: return
    q.inputs['Specular IOR Level'].default_value = .22; q.inputs['Coat Weight'].default_value = 0; q.inputs['Sheen Weight'].default_value = sheen; q.inputs['Sheen Roughness'].default_value = .55
    if crease:
        l = q.inputs['Normal'].links; old = l[0].from_socket if l else None; sq = t.n('Attribute', attribute_name='squeeze').outputs['Fac']
        f = t.noise((52., 15., 15.), 2.5, 1.1, 'limb'); g = t.noise((22., 7., 7.), 2., .9, 'limb', 4.); h = t.math('ADD', t.math('MULTIPLY', t.math('ABSOLUTE', t.math('SUBTRACT', f, .5)), -1.4), g); h = t.math('MULTIPLY', h, t.map(sq, 0., 1., .30, 1.)); t.set(q.inputs['Normal'], t.bump(h, crease, .9, old))
def drape(m, amp=.011):
    """a loose jersey in motion: long slanting pulls from the shoulders and hips, finer crumples between them"""
    t = T(m); q = next(n for n in t.N if n.type == 'BSDF_PRINCIPLED'); l = q.inputs['Normal'].links; old = l[0].from_socket if l else None
    def ridge(sc, off, rot): m_ = t.at(sc, 'rest'); m_.node.inputs['Location'].default_value = (off,) * 3; m_.node.inputs['Rotation'].default_value = rot; return t.math('POWER', t.math('SUBTRACT', 1., t.math('MULTIPLY', t.math('ABSOLUTE', t.math('SUBTRACT', t.n('TexNoise', {'Vector': m_, 'Scale': 1., 'Detail': 1.5, 'Distortion': .9}).outputs[0], .5)), 2.6)), 1.6)
    h = t.math('ADD', ridge((13., 13., 3.6), 2., (0, .35, 0)), t.math('MULTIPLY', ridge((11., 11., 4.2), 9., (0, -.5, 0)), .8)); t.set(q.inputs['Normal'], t.bump(h, amp, .75, old))
def squeeze(o):
    """per point: how much the cloth is compressed against its resting shape, and a coordinate that runs along the limb"""
    me = o.data; n = len(me.vertices); P, R = np.empty(n * 3, 'f4'), np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', P); me.attributes['rest'].data.foreach_get('vector', R); P, R = P.reshape(-1, 3), R.reshape(-1, 3); E = np.empty(len(me.edges) * 2, 'i4'); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
    l0 = np.linalg.norm(R[E[:, 0]] - R[E[:, 1]], axis=1); l1 = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); k = np.clip(1 - l1 / np.maximum(l0, 1e-5), 0, .6); c = np.bincount(E.ravel(), minlength=n); s = np.bincount(E.ravel(), np.repeat(k, 2), n) / np.maximum(c, 1)
    for _ in range(14): s = .4 * s + .6 * np.bincount(E.ravel(), s[E[:, ::-1]].ravel(), n) / np.maximum(c, 1)
    s = np.clip(s / .12, 0, 1); sh = .17; a = np.clip((np.abs(R[:, 0]) - sh) / .08, 0, 1); ax = (np.abs(R[:, 0]) - sh) * .75 - (R[:, 2] - 1.4) * .66; L = np.c_[a * ax + (1 - a) * R[:, 2], R[:, 1], a * (R[:, 2] * .75 + np.abs(R[:, 0]) * .66) + (1 - a) * R[:, 0]]
    for name, kind, v, f in (('squeeze', 'FLOAT', s, 'value'), ('limb', 'FLOAT_VECTOR', L, 'vector')):
        at = me.attributes.get(name) or me.attributes.new(name, kind, 'POINT'); at.data.foreach_set(f, v.astype('f4').ravel())
def pin(m):
    """patterns that followed the object's box now follow the cloth itself"""
    t = T(m)
    for l in list(m.node_tree.links):
        if l.from_node.type == 'TEX_COORD' and l.from_socket.name == 'Object': a = t.n('Attribute', attribute_name='rest'); t.L.new(a.outputs['Vector'], l.to_socket)
def crop_hair(m):
    """short curls: matt, uneven, lighter where the scalp shows through"""
    m.node_tree.nodes.clear(); t = T(m); q = t.n('BsdfPrincipled'); t.L.new(q.outputs[0], t.n('OutputMaterial').inputs[0]); c = t.noise(260., 3.)
    t.set(q.inputs['Base Color'], t.mix(t.map(c, .35, .7, 0., 1.), (.006, .0045, .004, 1), (.035, .024, .018, 1))); q.inputs['Roughness'].default_value = .85; q.inputs['Specular IOR Level'].default_value = .15; q.inputs['Sheen Weight'].default_value = .15; t.set(q.inputs['Normal'], t.bump(c, .004, 1., t.bump(t.noise(70., 3., off=3.), .006, .7)))

def fold(o, amp=.010, calm=.20):
    """push real creases into the cloth: rings around a bent limb, strongest where it is squeezed; valleys are remembered so they can be darkened"""
    from mathutils import noise, Vector
    me = o.data; n = len(me.vertices); g = lambda a, k, f: (lambda v: (me.attributes[a].data.foreach_get(f, v), v.reshape(-1, k))[1])(np.empty(n * k, 'f4')); s = g('squeeze', 1, 'value')[:, 0]; L = g('limb', 3, 'vector'); seed = sum(map(ord, o.name)) % 97
    N = np.empty(n * 3, 'f4'); me.vertex_normals.foreach_get('vector', N); N = N.reshape(-1, 3); P = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
    h = np.empty(n)
    for i, (a, b, c) in enumerate(L.tolist()):
        w = noise.noise((a * 5 + seed, b * 7, c * 7)); h[i] = 1.25 * (1 - 2 * abs(noise.noise((a * 8.5 + w * 1.5, b * 4 + seed, c * 4)))) - .75 + .18 * (1 - 2 * abs(noise.noise((a * 19 + w * 2, b * 8, c * 8 + seed)))) - .15
    k = calm + (1 - calm) * s; d = np.clip(h, -1.1, .8) * k * amp
    E = np.empty(len(me.edges) * 2, 'i4'); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); c_ = np.maximum(np.bincount(E.ravel(), minlength=n), 1)
    for _ in range(5): d = .5 * d + .5 * np.bincount(E.ravel(), d[E[:, ::-1]].ravel(), n) / c_
    me.vertices.foreach_set('co', (P + N * d[:, None]).astype('f4').ravel()); me.update()
    at = me.attributes.get('valley') or me.attributes.new('valley', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.clip(-h * k * 1.1, 0, 1).astype('f4'))
def shade_valleys(m, depth=.45):
    t = T(m); q = next(n for n in t.N if n.type == 'BSDF_PRINCIPLED'); i = q.inputs['Base Color']; c = i.links[0].from_socket if i.links else tuple(i.default_value); v = t.math('MAXIMUM', t.n('Attribute', attribute_name='valley').outputs['Fac'], t.math('MULTIPLY', t.n('Attribute', attribute_name='seam').outputs['Fac'], 1.6))
    t.set(i, t.mix(t.math('MULTIPLY', v, depth), c, (.12, .11, .11, 1), 'MULTIPLY'))
