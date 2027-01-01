"""eyes.py: living eyes for the MPFB eyeballs, applied when a frame renders.
The asset puts the wet shine on the hollow iris, which then mirrors the sky. Here the iris is matt and dark-ringed, the clear cornea in front carries one small
highlight, the lids shade the whites, and both eyes turn a little towards what the person is looking at."""
import bpy, os, numpy as np
from mathutils import Vector, Matrix, kdtree
import real
UV_C = ((.2925, .2975), (.705, .705)); IRIS = .1135            # where the two irises sit in the texture, and how big they are
def parts(me):
    """loose pieces of the eye mesh: [(is cornea, vertex numbers)]"""
    n = len(me.vertices); up = list(range(n))
    def top(a):
        while up[a] != a: up[a] = up[up[a]]; a = up[a]
        return a
    for e in me.edges: up[top(e.vertices[0])] = top(e.vertices[1])
    r = np.array([top(a) for a in range(n)]); uv = np.zeros((n, 2))
    for l in me.loops: uv[l.vertex_index] = me.uv_layers[0].data[l.index].uv
    return [(uv[r == k][:, 0].min() > .85 and uv[r == k][:, 1].max() < .15, np.flatnonzero(r == k)) for k in np.unique(r)], uv
def sphere(q):
    A = np.c_[2 * q, np.ones(len(q))]; s = np.linalg.lstsq(A, (q ** 2).sum(1), rcond=None)[0]; return s[:3]
def turn(o, skin, target=None, side=9., down=4., up=8.):
    """aim both eyes at the target, as far as the still eyelids allow (degrees), and note how close each point is to a lid"""
    me = o.data; P, uv = parts(me); M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; rep = []
    balls = []
    for cornea, i in P:
        if cornea: continue
        k = min((0, 1), key=lambda j: np.linalg.norm(uv[i].mean(0) - UV_C[j])); d = np.linalg.norm(uv[i] - UV_C[k], axis=1); c = sphere(v[i[d > 1.3 * IRIS]]); f = v[i[d < IRIS]].mean(0) - c; balls.append((i, c, f / np.linalg.norm(f)))
    if target is not None:
        a, b = balls; f = a[2] + b[2]; f /= np.linalg.norm(f); mid = (a[1] + b[1]) / 2; x = b[1] - a[1]; x /= np.linalg.norm(x); z = np.cross(x, f); z /= np.linalg.norm(z)
        if (z @ M[:3, 2]) < 0 and z[2] < 0: z = -z
        w = np.asarray(target, float) - mid; w /= np.linalg.norm(w); s = np.cross(f, z); az = np.degrees(np.arctan2(w @ s, w @ f)); el = np.degrees(np.arcsin(np.clip(w @ z, -1, 1))); az_, el_ = side * np.tanh(az / side), (up * np.tanh(el / up) if el > 0 else down * np.tanh(el / down)); rep = [round(float(q), 1) for q in (az, el, az_, el_)]
        g = np.cos(np.radians(el_)) * (np.cos(np.radians(az_)) * f + np.sin(np.radians(az_)) * s) + np.sin(np.radians(el_)) * z
        for i, c, h in balls:
            Q = np.array(Vector(h).rotation_difference(Vector(g)).to_matrix())
            for cornea, j in P:
                if j is i or (cornea and np.linalg.norm(v[j].mean(0) - c) < .02): v[j] = (v[j] - c) @ Q.T + c
        me.vertices.foreach_set('co', ((v - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T).astype('f4').ravel()); me.update()
    S = np.empty(len(skin.data.vertices) * 3); skin.data.vertices.foreach_get('co', S); K = np.array(skin.matrix_world); S = S.reshape(-1, 3) @ K[:3, :3].T + K[:3, 3]; S = S[(np.abs(S - v.mean(0)) < .07).all(1)]; t = kdtree.KDTree(len(S))
    for j, q in enumerate(S): t.insert(q, j)
    t.balance(); me.attributes.new('lid', 'FLOAT', 'POINT').data.foreach_set('value', np.array([t.find(q)[2] for q in v], 'f4')); return rep
def paint(m, img, tone, pupil=.40):
    """tone darkens the iris picture"""
    m.node_tree.nodes.clear(); t = real.T(m); out = t.n('OutputMaterial'); uv = t.n('UVMap').outputs[0]
    dist = lambda c: t.n('VectorMath', {0: uv, 1: (*c, 0)}, operation='DISTANCE').outputs['Value']
    d = t.math('DIVIDE', t.math('MINIMUM', dist(UV_C[0]), dist(UV_C[1])), IRIS); tex = t.n('TexImage', {'Vector': uv}, image=img).outputs[0]
    lid = t.n('Attribute', attribute_name='lid').outputs['Fac']; shade = t.map(lid, .0006, .0050, .30, 1.)
    iris = t.mix(1., t.n('HueSaturation', {'Color': tex, 'Saturation': .8}).outputs[0], (*tone, 1), 'MULTIPLY'); iris = t.mix(t.map(d, .72, .98, 0., .85), iris, (.012, .010, .010, 1)); iris = t.mix(t.map(d, pupil, pupil + .06, 1., 0.), iris, (.002, .002, .002, 1))
    white = t.mix(1., tex, t.mix(t.map(d, 1., 2.1, 0., 1.), (.74, .68, .65, 1), (.50, .38, .35, 1)), 'MULTIPLY'); c = t.mix(t.map(d, .97, 1.08, 0., 1.), iris, white); g = t.n('CombineColor', {0: shade, 1: shade, 2: shade}).outputs[0]
    q = t.n('BsdfPrincipled', {'Base Color': t.mix(1., c, g, 'MULTIPLY'), 'Roughness': .45, 'Specular IOR Level': .12})
    gl = t.n('BsdfGlossy', {'Color': (1, 1, 1, 1), 'Roughness': .09}); shell = t.n('MixShader', {0: t.math('MULTIPLY', t.n('Fresnel', {'IOR': 1.34}).outputs[0], .32), 1: t.n('BsdfTransparent').outputs[0], 2: gl.outputs[0]}).outputs[0]
    s = t.n('SeparateXYZ', {0: uv}); clear = t.math('MULTIPLY', t.math('GREATER_THAN', s.outputs[0], .87), t.math('LESS_THAN', s.outputs[1], .13)); t.L.new(t.n('MixShader', {0: clear, 1: q.outputs[0], 2: shell}).outputs[0], out.inputs[0]); m['real'] = 1
def matt(m, alpha=1., colour=None):
    """brows and lashes are flat cards: without shine they stop looking blue-grey against the sky"""
    q = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); t = real.T(m); q.inputs['Roughness'].default_value = .95; q.inputs['Specular IOR Level'].default_value = .03; a = q.inputs['Alpha']
    if colour and not q.inputs['Base Color'].links: q.inputs['Base Color'].default_value = (*colour, 1)
    if alpha != 1. and a.links: t.set(a, t.math('MULTIPLY', a.links[0].from_socket, alpha))
    m['real'] = 1
