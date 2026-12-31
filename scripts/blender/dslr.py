"""Model the DSLR and export it as GLB.

blender -b --python scripts/blender/dslr.py -- <out.glb> [preview_dir]

Units are decimetres. Lens points to -Y (viewer), rear faces +Y, Z is up.
The body is sculpted as a signed distance field so the prism hump, grip and
thumb rest flow into each other, then the hard parts are added as bevelled solids.
"""
import math, os, sys
import bpy, bmesh
import numpy as np
import openvdb

args = sys.argv[sys.argv.index('--') + 1:]
OUT, PREVIEW = os.path.abspath(args[0]), (os.path.abspath(args[1]) if len(args) > 1 else None)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def mat(name, color, rough, metal=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = 1
    return m


M = dict(
    body=mat('body', (0.022, 0.022, 0.023), 0.48), leather=mat('leather', (0.016, 0.016, 0.017), 0.72),
    rubber=mat('rubber', (0.012, 0.012, 0.012), 0.8), lens=mat('lens', (0.018, 0.018, 0.019), 0.38),
    metal=mat('metal', (0.62, 0.62, 0.63), 0.28, 1.0), red=mat('red', (0.55, 0.015, 0.012), 0.35),
    button=mat('button', (0.02, 0.02, 0.021), 0.32), paint=mat('paint', (0.75, 0.75, 0.73), 0.5),
    ring_seasons=mat('ring_seasons', (0.75, 0.75, 0.73), 0.5), ring_cities=mat('ring_cities', (0.75, 0.75, 0.73), 0.5), ring_action=mat('ring_action', (0.75, 0.75, 0.73), 0.5),
    glass=mat('glass', (0.02, 0.03, 0.03), 0.04), lcd=mat('lcd', (0.01, 0.01, 0.01), 0.08),
    finder=mat('finder', (0.01, 0.01, 0.01), 0.1), dark=mat('dark', (0.004, 0.004, 0.004), 0.6),
)


# ---------- SDF body ----------
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def box(p, c, h, r):
    q = [np.abs(p[i] - c[i]) - (h[i] - r) for i in range(3)]
    return np.sqrt(sum(np.maximum(x, 0) ** 2 for x in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r


def cyl(p, c, r, h, axis, rd=0.02):
    o = [i for i in range(3) if i != axis]
    d = np.sqrt((p[o[0]] - c[o[0]]) ** 2 + (p[o[1]] - c[o[1]]) ** 2) - (r - rd)
    e = np.abs(p[axis] - c[axis]) - (h - rd)
    return np.sqrt(np.maximum(d, 0) ** 2 + np.maximum(e, 0) ** 2) + np.minimum(np.maximum(d, e), 0) - rd


VOX = 0.0085
lo, hi = np.array([-0.95, -0.62, -0.62]), np.array([0.95, 0.56, 0.78])
ax = [np.arange(lo[i], hi[i], VOX, dtype=np.float32) for i in range(3)]
P = np.meshgrid(*ax, indexing='ij', sparse=True)
X, Y, Z = P

# X: grip side is -X when seen from the front (viewer sees it on the left)
d = box(P, (0.02, 0.0, -0.06), (0.72, 0.25, 0.47), 0.10)
# shoulders slope down to the sides
d = smax(d, (Z - 0.40) + 0.16 * np.abs(X) ** 1.6 * 1.0 - 0.02, 0.06)
# prism hump: tapering block with a rounded front
hw = 0.35 - 0.42 * np.clip(Z - 0.36, 0, 1)
hump = np.maximum(np.maximum(np.abs(X - 0.04) - hw, np.abs(Y + 0.02) - (0.31 - 0.25 * np.clip(Z - 0.38, 0, 1))), np.maximum(Z - 0.66, 0.1 - Z)) * 0.88
hump = smax(smax(hump, np.sqrt((X - 0.04) ** 2 + (Z - 0.12) ** 2) - 0.56, 0.08), np.sqrt((Y - 0.05) ** 2 + (Z - 0.18) ** 2) - 0.50, 0.10)
d = smin(d, hump, 0.10)
# lens throat
d = smin(d, cyl(P, (0.04, -0.27, -0.08), 0.43, 0.10, 1, 0.03), 0.07)
# grip
grip = np.sqrt(((X + 0.60) / 0.9) ** 2 + ((Y + 0.24) / 1.05) ** 2) - 0.185
grip = smax(grip, np.abs(Z + 0.09) - 0.43, 0.10)
d = smin(d, grip, 0.10)
# finger scoop under the shutter, thumb rest on the back
d = smax(d, -(np.sqrt((X + 0.36) ** 2 + (Y + 0.44) ** 2) - 0.10), 0.05)
thumb = box(P, (-0.60, 0.23, 0.14), (0.13, 0.09, 0.14), 0.06)
d = smin(d, thumb, 0.08)
# rear plate that carries the screen, and the eyepiece housing
d = smin(d, box(P, (0.13, 0.25, -0.17), (0.47, 0.055, 0.30), 0.04), 0.03)
d = smin(d, box(P, (0.04, 0.27, 0.38), (0.25, 0.10, 0.15), 0.06), 0.05)
# recess for the screen, tunnel for the finder, seam under the top plate
d = smax(d, -box(P, (0.14, 0.31, -0.165), (0.365, 0.03, 0.255), 0.015), 0.012)
d = smax(d, -box(P, (0.04, 0.40, 0.385), (0.118, 0.15, 0.082), 0.03), 0.012)
seam = np.maximum(np.abs(Z - (0.205 + 0.03 * X)) - 0.006, -(d + 0.012))
d = np.maximum(d, -np.where(np.abs(X - 0.04) > 0.40, seam, 1))
# memory-card door seam on the grip side
door = np.maximum(np.abs(np.abs(Z + 0.13) - 0.22) - 0.005, np.maximum(-(d + 0.010), X + 0.66))
d = np.maximum(d, -np.where((Y > -0.02) & (Y < 0.13), door, 1))

g = openvdb.FloatGrid(1.0)
g.copyFromArray(np.asarray(d, dtype=np.float32))
pts, tris, quads = g.convertToPolygons(isovalue=0.0, adaptivity=0.0)
pts = pts * VOX + lo


def add(name, me, m, smooth=True, bevel=0.0, seg=2, parent=None):
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    for x in (m if isinstance(m, (list, tuple)) else [m]):
        me.materials.append(M[x])
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments, b.limit_method, b.angle_limit = bevel, seg, 'ANGLE', 0.6
        b.harden_normals = False
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    return o


me = bpy.data.meshes.new('body')
me.from_pydata(pts.tolist(), [], [tuple(int(i) for i in q[::-1]) for q in quads] + [tuple(int(i) for i in t[::-1]) for t in tris])
me.update()
body = add('body', me, ['body', 'leather'])
s = body.modifiers.new('s', 'SMOOTH'); s.factor, s.iterations = 0.5, 4
dm = body.modifiers.new('d', 'DECIMATE'); dm.ratio = 0.34
bpy.context.view_layer.objects.active = body
for m in ('s', 'd'):
    bpy.ops.object.modifier_apply(modifier=m)
me = body.data
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
for p in me.polygons:  # leather wraps the grip, the front cheek and the thumb area
    x, y, z = p.center
    low = z < 0.19 + 0.03 * x and z > -0.47
    lens_r = math.hypot(x - 0.04, z + 0.08)
    if low and ((y < 0.12 and lens_r > 0.47) or (x < -0.42 and y > 0.1 and z < 0.0)):
        p.material_index = 1
uv = me.uv_layers.new(name='UVMap')  # box projection for the leather grain
co = np.array([v.co for v in me.vertices]); nr = np.array([p.normal for p in me.polygons])
for p in me.polygons:
    k = int(np.argmax(np.abs(nr[p.index]))); a, b = [i for i in range(3) if i != k]
    for li in p.loop_indices:
        c = co[me.loops[li].vertex_index]; uv.data[li].uv = (c[a] * 2.2, c[b] * 2.2)


# ---------- helpers for hard parts ----------
def lathe(name, prof, m, center=(0.04, -0.08), segs=128, axis='Y', knurl=None):
    """Spin (radius, y) pairs around the lens axis; knurl = (y0, y1, count, depth)."""
    bm = bmesh.new(); rings = []
    for r, y in prof:
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            rr = r
            if knurl and knurl[0] <= y <= knurl[1]:
                rr = r - knurl[3] * (0.5 + 0.5 * math.copysign(min(1, abs(math.sin(a * knurl[2] / 2)) * 3), math.sin(a * knurl[2] / 2)))
            ring.append(bm.verts.new((center[0] + math.cos(a) * rr, y, center[1] + math.sin(a) * rr)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = add(name, me, m)
    e = o.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = math.radians(38)
    return o


def slab(name, c, h, m, bevel=0.01, rot=(0, 0, 0), seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2)
    for v in bm.verts:
        v.co = (v.co.x * h[0], v.co.y * h[1], v.co.z * h[2])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = add(name, me, m, bevel=bevel, seg=seg); o.location = c; o.rotation_euler = rot
    return o


def disc(name, c, r, h, m, axis='Y', bevel=0.008, segs=48, knurl=0, depth=0.0, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=h * 2)
    if knurl:
        for v in bm.verts:
            a = math.atan2(v.co.y, v.co.x); k = 1 - depth / r * (math.cos(a * knurl) > 0); v.co.x *= k; v.co.y *= k
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = add(name, me, m, bevel=bevel, seg=2); o.location = c
    o.rotation_euler = rot or {'Y': (math.pi / 2, 0, 0), 'Z': (0, 0, 0), 'X': (0, math.pi / 2, 0)}[axis]
    return o


def text(s, c, size, m, rot, ext=0.0015, align='CENTER', bold=0.0, space=1.0):
    cu = bpy.data.curves.new(s, 'FONT'); cu.body, cu.size, cu.extrude = s, size, ext
    cu.align_x, cu.align_y, cu.offset, cu.space_character, cu.resolution_u = align, 'CENTER', bold, space, 3
    o = bpy.data.objects.new('t_' + s, cu); scene.collection.objects.link(o)
    o.location, o.rotation_euler = c, rot
    bpy.context.view_layer.objects.active = o
    for q in bpy.context.selected_objects:
        q.select_set(False)
    o.select_set(True); bpy.ops.object.convert(target='MESH')
    o = bpy.context.object; o.data.materials.append(M[m])
    return o


FRONT, BACK, TOP = (math.pi / 2, 0, 0), (math.pi / 2, 0, math.pi), (0, 0, 0)

# ---------- lens ----------
lathe('mount', [(0.40, -0.34), (0.40, -0.385), (0.385, -0.39)], 'metal')
lathe('barrel', [(0.36, -0.36), (0.395, -0.40), (0.40, -0.52), (0.405, -0.53)], 'lens')
lathe('zoom', [(0.40, -0.53), (0.428, -0.535), (0.428, -0.55), (0.428, -0.5501), (0.428, -0.80), (0.428, -0.8001), (0.428, -0.815), (0.41, -0.82)],
      'rubber', segs=360, knurl=(-0.8, -0.55, 60, 0.012))
lathe('collar', [(0.41, -0.82), (0.415, -0.825), (0.418, -0.93), (0.41, -0.935)], 'lens')
lathe('focus', [(0.41, -0.935), (0.432, -0.94), (0.432, -0.95), (0.432, -0.9501), (0.432, -1.07), (0.432, -1.0701), (0.432, -1.08), (0.42, -1.085)],
      'rubber', segs=360, knurl=(-1.07, -0.95, 90, 0.008))
lathe('redring', [(0.42, -1.088), (0.4365, -1.09), (0.4365, -1.106), (0.42, -1.108)], 'red')
lathe('nose', [(0.42, -1.108), (0.437, -1.112), (0.445, -1.20), (0.445, -1.235), (0.438, -1.243), (0.418, -1.243), (0.412, -1.236),
               (0.405, -1.20), (0.402, -1.195), (0.335, -1.165), (0.328, -1.16)], 'lens')
steps = []
for k in range(7):  # stepped baffle running into the lens
    steps += [(0.328 - k * 0.010, -1.16 + k * 0.012), (0.328 - k * 0.010, -1.149 + k * 0.012)]
lathe('baffle', steps + [(0.255, -1.07), (0.25, -0.98)], 'dark')
lathe('innerring', [(0.262, -1.075), (0.262, -1.088), (0.246, -1.09), (0.24, -1.075)], 'metal')
lathe('throat', [(0.24, -1.08), (0.20, -0.95), (0.15, -0.80), (0.0, -0.78)], 'dark')


def dome(name, r, y, bulge, m='glass'):
    n = 18
    return lathe(name, [(max(r * math.sin(t), 0.0005), y - bulge * (math.cos(t) - 0) ) for t in np.linspace(math.pi / 2, 0, n)], m, segs=96)


dome('glass_front', 0.328, -1.10, 0.055)
dome('glass_mid', 0.235, -1.00, 0.05)
dome('glass_rear', 0.13, -0.86, 0.05)
# the year, the itinerary or three shutter speeds are engraved around the front ring in place of a maker's name; the site shows one
RINGS = {'ring_seasons': 'SUMMER     FALL     WINTER     SPRING     24-105mm  1:4     ', 'ring_cities': 'NEW YORK      JIUFEN      BARCELONA      24-105mm  1:4      ', 'ring_action': '1/1000     1/500     1/60     24-105mm  1:4     '}
for which, ring, i, ch in ((w, r, i, ch) for w, r in RINGS.items() for i, ch in enumerate(r)):
    if ch == ' ':
        continue
    a = math.radians(158) - 2 * math.pi * i / len(ring)
    q = 0.370
    o = text(ch, (0.04 + math.cos(a) * q, -1.1835, -0.08 + math.sin(a) * q), 0.043, which, (0, 0, 0), 0.001, bold=0.0004)
    o.rotation_mode = 'XYZ'; o.rotation_euler = (math.pi / 2 + 0.0, 0, 0)
    from mathutils import Matrix
    tilt = Matrix.Translation((0.04 + math.cos(a) * q, -1.1835, -0.08 + math.sin(a) * q)) @ Matrix.Rotation(-(a - math.pi / 2), 4, 'Y') @ Matrix.Rotation(math.pi / 2 + 0.42, 4, 'X')
    o.matrix_world = tilt
# focal length scale on the collar, visible from above and three-quarter views
for i, s_ in enumerate(['24', '35', '50', '70', '105']):
    a = math.radians(128 - i * 19)
    o = text(s_, (0, 0, 0), 0.055, 'paint', (0, 0, 0), 0.001)
    from mathutils import Matrix
    o.matrix_world = Matrix.Translation((0.04 + math.cos(a) * 0.4185, -0.878, -0.08 + math.sin(a) * 0.4185)) @ Matrix.Rotation(-(a - math.pi / 2), 4, 'Y')
slab('switchplate', (0.455, -0.88, -0.08), (0.012, 0.05, 0.15), 'button', 0.01)
for z in (0.0, -0.16):
    slab(f'switch{z}', (0.468, -0.88, z), (0.010, 0.018, 0.034), 'metal', 0.006)
disc('lensdot', (0.04, -0.46, 0.322), 0.016, 0.006, 'red', 'Z', 0.003, 24)

# ---------- top ----------
slab('shoe', (0.04, 0.0, 0.612), (0.115, 0.125, 0.022), 'metal', 0.003)
for sx in (-1, 1):
    slab(f'rail{sx}', (0.04 + sx * 0.112, 0.0, 0.645), (0.008, 0.125, 0.022), 'metal', 0.003)
    slab(f'lip{sx}', (0.04 + sx * 0.098, 0.0, 0.664), (0.022, 0.125, 0.005), 'metal', 0.002)
disc('shutter_ring', (-0.60, -0.27, 0.352), 0.082, 0.020, 'metal', rot=(0.32, 0, 0), bevel=0.006)
disc('shutter', (-0.60, -0.277, 0.374), 0.062, 0.018, 'button', rot=(0.32, 0, 0), bevel=0.010)
disc('topdial', (-0.60, -0.10, 0.375), 0.075, 0.045, 'rubber', 'X', 0.004, 96, 24, 0.007)
slab('toplcd', (-0.50, 0.08, 0.365), (0.165, 0.105, 0.012), 'lcd', 0.008, (0, -0.10, 0))
for k in range(4):
    slab(f'topbtn{k}', (-0.62 + k * 0.075, -0.045, 0.372 + k * 0.007), (0.024, 0.014, 0.010), 'button', 0.006, (0, -0.10, 0))
disc('modebase', (0.55, 0.02, 0.352), 0.155, 0.020, 'body', 'Z', 0.006, 64)
disc('mode', (0.55, 0.02, 0.405), 0.142, 0.038, 'button', 'Z', 0.006, 144, 36, 0.005)
for k, s_ in enumerate(['M', 'Av', 'Tv', 'P', 'B', 'C1', 'C2']):
    a = 2 * math.pi * k / 7
    text(s_, (0.55 + math.sin(a) * 0.098, 0.02 + math.cos(a) * 0.098, 0.4445), 0.044, 'paint', (0, 0, -a), 0.001)
for sx, x in ((-1, -0.735), (1, 0.755)):  # strap lugs
    o = lathe(f'lug{sx}', [(0.034, -0.008), (0.044, -0.008), (0.044, 0.008), (0.034, 0.008), (0.034, -0.008)], 'metal', center=(x, 0.215), segs=32)
    o.rotation_euler = (0, 0, 0)

# ---------- front details ----------
disc('release', (0.555, -0.262, -0.10), 0.075, 0.025, 'button', bevel=0.012)
disc('preview', (-0.41, -0.262, -0.33), 0.040, 0.018, 'button', bevel=0.008)
disc('lamp', (-0.40, -0.258, 0.13), 0.026, 0.012, 'red', bevel=0.006)

# ---------- rear ----------
slab('lcd', (0.14, 0.292, -0.165), (0.352, 0.006, 0.242), 'lcd', 0.004)
bm = bmesh.new(); vs = [bm.verts.new(v) for v in ((0.45, 0.2995, -0.372), (-0.17, 0.2995, -0.372), (-0.17, 0.2995, 0.042), (0.45, 0.2995, 0.042))]
fc = bm.faces.new(vs); ul = bm.loops.layers.uv.new('UVMap')
for l, q in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
    l[ul].uv = q
me = bpy.data.meshes.new('screen'); bm.to_mesh(me); bm.free(); M['screen'] = mat('screen', (0.1, 0.1, 0.1), 0.2); add('screen', me, 'screen', smooth=False)
bm = bmesh.new(); vs = [bm.verts.new(v) for v in ((0.165, 0.33, 0.297), (-0.085, 0.33, 0.297), (-0.085, 0.33, 0.473), (0.165, 0.33, 0.473))]
fc = bm.faces.new(vs); ul = bm.loops.layers.uv.new('UVMap')
for l, q in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
    l[ul].uv = q
me = bpy.data.meshes.new('finder'); bm.to_mesh(me); bm.free(); add('finder', me, 'finder', smooth=False)


def eyecup():
    """Soft rubber surround: rounded-rect rings swept outwards."""
    bm = bmesh.new(); rings = []
    prof = [(0.0, 0.355), (0.0, 0.405), (0.006, 0.425), (0.02, 0.442), (0.045, 0.448), (0.07, 0.440), (0.088, 0.415), (0.094, 0.37), (0.092, 0.33)]
    n = 72
    for off, y in prof:
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n; c, s_ = math.cos(a), math.sin(a)
            e = 0.42
            x = math.copysign(abs(c) ** e, c) * (0.122 + off); z = math.copysign(abs(s_) ** e, s_) * (0.086 + off * (1.0 if s_ > 0 else 0.75))
            ring.append(bm.verts.new((0.04 + x, y, 0.385 + z)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n):
            j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('eyecup'); bm.to_mesh(me); bm.free(); add('eyecup', me, 'rubber')


eyecup()
# rear is mirrored compared to the front: the grip (-X) is on the viewer's right
for k in range(5):
    disc(f'rb{k}', (0.658, 0.258, 0.055 - k * 0.112), 0.034, 0.018, 'button', bevel=0.008)
for k in range(2):
    disc(f'rt{k}', (0.635 - k * 0.120, 0.262, 0.195), 0.036, 0.018, 'button', bevel=0.008)
disc('dial_well', (-0.45, 0.262, -0.17), 0.150, 0.016, 'body', bevel=0.008, segs=64)
disc('dial', (-0.45, 0.280, -0.17), 0.132, 0.014, 'rubber', bevel=0.004, segs=144, knurl=36, depth=0.005)
disc('dial_in', (-0.45, 0.292, -0.17), 0.094, 0.012, 'button', bevel=0.012, segs=64)
disc('set', (-0.45, 0.304, -0.17), 0.040, 0.010, 'button', bevel=0.007)
disc('stick', (-0.36, 0.268, 0.095), 0.042, 0.022, 'rubber', bevel=0.012)
disc('lock', (-0.45, 0.262, -0.385), 0.030, 0.016, 'button', bevel=0.007)
for k in range(3):
    disc(f'rz{k}', (-0.40 - k * 0.105, 0.272 + (k > 0) * 0.02, 0.232 + k * 0.004), 0.032, 0.02, 'button', bevel=0.008)
disc('diopter', (-0.245, 0.27, 0.43), 0.034, 0.03, 'rubber', bevel=0.004, segs=48, knurl=12, depth=0.004)
for s_, x, z, sz in (('MENU', 0.635, 0.249, 0.028), ('INFO', 0.515, 0.249, 0.028), ('SET', -0.45, -0.17, 0.028)):
    text(s_, (x, 0.3155 if s_ == 'SET' else 0.2535, z), sz, 'paint', BACK, 0.001)
slab('foot', (0.04, 0.0, -0.535), (0.16, 0.16, 0.012), 'metal', 0.004)

for o in list(scene.objects):
    if o.type == 'MESH' and not o.data.uv_layers:
        o.data.uv_layers.new(name='UVMap')

# join everything per material so the site draws few meshes
bpy.ops.object.select_all(action='DESELECT')
dep = bpy.context.evaluated_depsgraph_get()
groups = {}
for o in list(scene.objects):
    ev = o.evaluated_get(dep); me = bpy.data.meshes.new_from_object(ev, depsgraph=dep)
    me.transform(o.matrix_world)
    no = bpy.data.objects.new(o.name + '_e', me); scene.collection.objects.link(no)
    key = 'body' if o.name == 'body' else me.materials[0].name
    groups.setdefault(key, []).append(no); bpy.data.objects.remove(o)
for key, obs in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    bpy.context.object.name = 'dslr_' + key
print('TRIS', sum(len(p.vertices) - 2 for o in scene.objects for p in o.data.polygons))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=True, export_yup=True, export_attributes=False)

if PREVIEW:
    from mathutils import Vector
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True
    nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(PREVIEW, '..', 'tex', 'meadow_2_1k.hdr'))
    nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.6
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); scene.collection.objects.link(cam); scene.camera = cam; cam.data.lens = 60
    scene.render.engine = 'BLENDER_EEVEE'; scene.render.resolution_x, scene.render.resolution_y = 760, 640
    scene.render.film_transparent = True
    for nm, loc in (('front', (1.9, -4.6, 0.9)), ('back', (0.3, 4.9, 0.5)), ('grip', (-3.4, -3.4, 1.8)), ('backq', (-2.6, 3.9, 1.6))):
        cam.location = loc; cam.rotation_euler = (Vector((0, -0.25 if loc[1] < 0 else 0, 0.05)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(PREVIEW, nm + '.png'); bpy.ops.render.render(write_still=True)
