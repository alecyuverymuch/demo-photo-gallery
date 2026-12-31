"""blender -b --python scene.py -- mode=still|seq|test out=PATH [frames=..] [w=..] [spp=..] [eng=C|E] [fr=0] (fr picks a framing)"""
import bpy, json, math, os, sys, time
import numpy as np
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D); from mathutils import Vector
A = dict(mode='seq', out='fr/x', w='960', spp='32', eng='E', fr='0', frames='', set='1', air='cards', lock='1', crop=''); A.update(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; C = S.collection; import f1car, f1set
R = np.random.default_rng(4); V, FPS, F0 = 60., 60, 1000; fr = lambda t: F0 + t * FPS
#            car line y, lens, lead x at the peak, lead centre on screen (-1..1), eye height, car height on screen
YL, LENS, XP, UX, EYE, UY = [(26., 45, 8.0, float(A.get('ux', -.04)), 2.7, -.02), (26., 50, 8.0, -.52, 1.9, .10), (23., 44, 8.0, -.50, 2.4, .08)][int(A['fr'])]
TP = -XP / V; NB, NA = 31, 16
times = [TP - (1.5 * (k / NB)**2.2 + .0055 * k) for k in range(NB, 0, -1)] + [TP] + [TP + 3.4 * (k / NA)**2.5 + .0055 * k for k in range(1, NA + 1)]
# livery, gap in seconds behind the lead, sideways offset in metres (+ = farther from the camera)
CARS = [(0, 0, 0), (1, .205, 3.0), (3, .245, -1.5), (2, .52, 1.2), (4, .70, -.6), (5, 1.0, .9)]
def key(o, path, idx, F, vals, interp='LINEAR', ext='LINEAR'):
    """Bulk linear keys straight on the f-curves."""
    vals = np.asarray(vals, float); vals = vals[:, None] if vals.ndim == 1 else vals
    if not o.animation_data: o.animation_data_create()
    if not o.animation_data.action: o.animation_data.action = bpy.data.actions.new('a')
    if not o.animation_data.action.layers: o.keyframe_insert(path, index=-1 if idx is None else idx, frame=0) ; [cb.fcurves.remove(fc) for cb in o.animation_data.action.layers[0].strips[0].channelbags for fc in list(cb.fcurves)]
    cb = o.animation_data.action.layers[0].strips[0].channelbags[0]
    for c in range(vals.shape[1]):
        fc = cb.fcurves.new(path, index=c if idx is None else idx); fc.keyframe_points.add(len(F)); fc.keyframe_points.foreach_set('co', np.c_[F, vals[:, c]].ravel()); fc.extrapolation = ext
        for k in fc.keyframe_points: k.interpolation = interp
        fc.update()
off = math.atan(-UX * 18 / LENS); LIM = 1.44
def bearing(t):
    """camera heading: on the lead car from the far end of the straight until just after the shutter, then the pan eases off and the pack runs through"""
    t0, T_ = .16, .34; u = t if t < t0 else t0 + T_ * (1 - math.exp(-(t - t0) / T_)); return min(math.atan2(-V * u, YL) + off, LIM)
ts = np.unique(np.r_[np.arange(-5, -1.2, .02), np.arange(-1.2, 1., .002), np.arange(1., 5, .02), [t + d / FPS for t in times for d in (-.5, 0, .5)]])
def weight(i): a = np.clip((11 - abs(i - NB)) / 8, 0, 1); return float(a * a * (3 - 2 * a)) * (A['lock'] == '1')   # pan lock: full for the 3 frames either side of the peak, gone by the 11th
wt = np.interp(ts, times, [weight(i) for i in range(len(times))])
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); C.objects.link(cam); S.camera = cam; cd.sensor_width, cd.lens, cd.clip_end = 36, LENS, 2500; cam.location = (0, 0, EYE)
def tilt(t): d = math.hypot(V * min(max(t, -.45), .35), YL); return math.pi / 2 + math.atan2(.45 - EYE, d) - math.atan(UY * 20.25 / LENS)
key(cam, 'rotation_euler', 0, fr(ts), [tilt(t) for t in ts]); key(cam, 'rotation_euler', 2, fr(ts), [-bearing(t) for t in ts])
rig = []; tracks = []
for n, (i, gap, dy) in enumerate(CARS):
    root, ch, wh = f1car.build(i); x = -V * (ts - gap); y = YL + dy + .12 * np.sin(ts * 1.7 + n) - .12 * math.sin(TP * 1.7 + n); yaw = np.full(len(ts), math.pi)
    key(root, 'location', None, fr(ts), np.c_[x, y, 0 * x]); key(root, 'rotation_euler', 2, fr(ts), yaw); ph = R.uniform(0, 6, 4); w0 = 1 - wt * (n == 0); tracks.append((root, x, y * np.ones(len(ts)), gap, dy, 1 if n == 0 else .5))
    key(ch, 'location', 2, fr(ts), -.006 + w0 * (.005 * np.sin(ts * 47 + ph[0]) + .003 * np.sin(ts * 83 + ph[1]))); key(ch, 'rotation_euler', 1, fr(ts), w0 * .0022 * np.sin(ts * 39 + ph[2])); key(ch, 'rotation_euler', 0, fr(ts), w0 * .002 * np.sin(ts * 31 + ph[3]))
    for h, f in wh:
        key(h, 'rotation_euler', 1, fr(ts), V * (ts - gap) / .36)                           # no slip: angle = distance / radius
        if f: key(h, 'rotation_euler', 2, fr(ts), .012 * np.sin(ts * 5 + ph[1]))
    rig.append(root)
def lock(i):
    """Hold the lead (and half hold the two nearest chasers) to the panning camera while this frame's shutter is open. The position at mid-exposure never changes."""
    t, w = times[i], weight(i); q = np.abs(ts - t) <= .5001 / FPS; b0 = bearing(t); a = -np.array([bearing(u) - b0 for u in ts[q]])
    for root, x, y, gap, dy, k in tracks[:3]:
        X, Y, W = x.copy(), y.copy(), np.full(len(ts), math.pi); xc, yc = np.interp(t, ts, x), np.interp(t, ts, y); k = k * w; X[q] += k * (xc * np.cos(a) - yc * np.sin(a) - X[q]); Y[q] += k * (xc * np.sin(a) + yc * np.cos(a) - Y[q]); W[q] += k * a; cb = root.animation_data.action.layers[0].strips[0].channelbags[0]
        for p, c, v in (('location', 0, X), ('location', 1, Y), ('rotation_euler', 2, W)): fc = cb.fcurves.find(p, index=c); fc.keyframe_points.foreach_set('co', np.c_[fr(ts), v].ravel()); fc.update()
# sparks off the plank, thrown back, bouncing once
M = f1car.M; f1car.simple('spark', (1, .4, .08), glow=60); sm = bpy.data.meshes.new('sp'); sm.from_pydata([(-.03, 0, 0), (0, .003, .003), (0, -.003, .003), (0, 0, -.004), (.03, 0, 0)], [], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3)]); sm.materials.append(M['spark'])
def spark(gap, dy, t0, life):
    v = (-V * R.uniform(.55, .95), R.normal(0, 1.5), R.uniform(.3, 3.6)); p = (-V * (t0 - gap) + R.uniform(.2, 2.0), YL + dy + R.normal(0, .25), .035); u = np.linspace(0, life, 7); z = p[2] + v[2] * u - 4.9 * u * u; o = bpy.data.objects.new('s', sm); C.objects.link(o); s = R.uniform(.4, 1.3); F = fr(t0 + u)
    key(o, 'location', None, F, np.c_[p[0] + v[0] * u * (1 - .35 * u), p[1] + v[1] * u, np.abs(z) * np.where(z > 0, 1, .35)], ext='CONSTANT'); key(o, 'scale', None, [F[0] - 1, F[0], F[-1]], [[0] * 3, [s] * 3, [0] * 3], 'CONSTANT', 'CONSTANT')
for n, (i, gap, dy) in enumerate(CARS):
    for lo, hi, k in (((-1.3, -.9, 60), (TP - .22, TP + .03, 150), (TP, .2, 70)) if n == 0 else ((TP - .2, TP + .02, 60), (gap - .3, gap + .1, 60))):
        for _ in range(k): spark(gap, dy, R.uniform(lo, hi), R.uniform(.1, .42))
if A['set'] == '1': f1set.build(R)
R = np.random.default_rng(11)
def airmat(n, col, dens, vol=False):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; L = t.links.new; N = t.nodes.new; o = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL'); t.nodes.remove(t.nodes['Principled BSDF']); c = N('ShaderNodeTexCoord'); oi = N('ShaderNodeObjectInfo'); z = N('ShaderNodeTexNoise'); z.noise_dimensions = '4D'; z.inputs['Scale'].default_value = 1.1; z.inputs['Detail'].default_value = 5; L(c.outputs['Object'], z.inputs['Vector']); w = N('ShaderNodeMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = 50; L(oi.outputs['Random'], w.inputs[0]); L(w.outputs[0], z.inputs['W'])
    ln = N('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(c.outputs['Object'], ln.inputs[0]); f = N('ShaderNodeMapRange'); f.interpolation_type = 'SMOOTHSTEP'; L(ln.outputs['Value'], f.inputs[0]); f.inputs[1].default_value, f.inputs[2].default_value, f.inputs[3].default_value, f.inputs[4].default_value = .25, 1, 1, 0; g = N('ShaderNodeMapRange'); g.interpolation_type = 'SMOOTHSTEP'; L(z.outputs[0], g.inputs[0]); g.inputs[1].default_value, g.inputs[2].default_value = .36, .72; a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; L(f.outputs[0], a.inputs[0]); L(g.outputs[0], a.inputs[1]); b = N('ShaderNodeMath'); b.operation = 'MULTIPLY'; L(a.outputs[0], b.inputs[0]); b.inputs[1].default_value = dens; b.name = 'density'; m['dens'] = dens; e = N('ShaderNodeMath'); e.operation = 'MULTIPLY'; L(b.outputs[0], e.inputs[0]); L(oi.outputs['Alpha'], e.inputs[1])
    if vol: v = N('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (*col, 1); v.inputs['Anisotropy'].default_value = .3; L(e.outputs[0], v.inputs['Density']); L(v.outputs[0], o.inputs['Volume']); return m
    d = N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (*col, 1); u = N('ShaderNodeBsdfTranslucent'); u.inputs[0].default_value = (*col, 1); q = N('ShaderNodeMixShader'); L(d.outputs[0], q.inputs[1]); L(u.outputs[0], q.inputs[2]); tr = N('ShaderNodeBsdfTransparent'); x = N('ShaderNodeMixShader'); L(e.outputs[0], x.inputs[0]); L(tr.outputs[0], x.inputs[1]); L(q.outputs[0], x.inputs[2]); L(x.outputs[0], o.inputs[0]); m.surface_render_method = 'BLENDED'; return m
if A['air'] != 'none':                                                                    # tyre dust: puffs shed along the track, swelling, drifting and thinning
    VOL = A['air'] == 'vol'; pm = bpy.data.meshes.new('puff'); pm.from_pydata([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)] if not VOL else [(x, y, z) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)] if not VOL else f1set.BX); pm.materials.append(airmat('dust', (.62, .55, .46), 1.1 if VOL else 1.25, VOL))
    for n, (i, gap, dy) in enumerate(CARS):
        for xr in np.arange(84, -70, -3.1):
            t0 = -(xr + R.uniform(-1, 1)) / V + gap + 1.9 / V; u = np.array([0, .03, .08, .18, .4, .8, 1.5]); o = bpy.data.objects.new('puff', pm); C.objects.link(o); sz = R.uniform(.8, 1.25); hh = (.26 + .75 * u**.6) * sz; ww = (.9 + 1.7 * u**.6) * sz; F = fr(t0 + u); sd = R.choice([-.8, .8])
            key(o, 'location', None, F, np.c_[-V * (t0 - gap) + 2.2 - 7 * (1 - np.exp(-u * 3)), YL + dy + sd + .3 * u, hh * .82], ext='CONSTANT'); key(o, 'scale', None, np.r_[F[0] - .01, F, F[-1] + .01], np.r_[[[0, 0, 0]], np.c_[ww, ww * .5, hh], [[0, 0, 0]]], ext='CONSTANT'); st = R.uniform(.45, 1.) * (1.15 if n == 0 else .55); key(o, 'color', 3, F, st * np.array([.0, .8, 1, .72, .4, .16, 0]), ext='CONSTANT')
            if not VOL: q = o.constraints.new('LOCKED_TRACK'); q.target = cam; q.track_axis = 'TRACK_NEGATIVE_Y'; q.lock_axis = 'LOCK_Z'
    for y, s_ in ((f1set.BY + 1.6, .035), (f1set.SY + 18.6, .14), (56, .12)):               # aerial haze: thin warm sheets between track, stand and trees
        m = bpy.data.materials.new('haze'); m.use_nodes = True; t = m.node_tree; L = t.links.new; N = t.nodes.new; t.nodes.remove(t.nodes['Principled BSDF']); o = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL'); g = N('ShaderNodeNewGeometry'); z = N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], z.inputs[0]); a = N('ShaderNodeMapRange'); L(z.outputs[2], a.inputs[0]); a.inputs[1].default_value, a.inputs[2].default_value, a.inputs[3].default_value, a.inputs[4].default_value = 0, 17, s_, 0; e = N('ShaderNodeEmission'); e.inputs[0].default_value = (1, .74, .5, 1); e.inputs[1].default_value = .75; tr = N('ShaderNodeBsdfTransparent'); x = N('ShaderNodeMixShader'); L(a.outputs[0], x.inputs[0]); L(tr.outputs[0], x.inputs[1]); L(e.outputs[0], x.inputs[2]); L(x.outputs[0], o.inputs[0]); m.surface_render_method = 'BLENDED'
        q = f1set.obj('haze', [(-400, y, 0), (700, y, 0), (700, y, 17), (-400, y, 17)], [(0, 1, 2, 3)], m); q.visible_shadow = q.visible_diffuse = q.visible_glossy = False
lit = []
for k, c in enumerate(((.7, .68, .62), (.8, .4, .02), (.5, .1, .08))): m = bpy.data.meshes.new('l'); m.from_pydata([(-.07, -.1, 0), (0, -.1, .015), (.075, -.1, -.01), (-.07, .1, .01), (0, .1, -.01), (.075, .1, .025)], [], [(0, 1, 4, 3), (1, 2, 5, 4)]); m.materials.append(f1car.simple('lit%d' % k, c, .8)); lit.append(m)
for _ in range(90):                                                                        # litter lifted by the wake
    x, side = R.uniform(-45, 12), R.random() < .5; y = R.uniform(15, 18) if side else R.uniform(32, 35); o = bpy.data.objects.new('l', lit[R.integers(3)]); C.objects.link(o); tp = -x / V + R.choice([.05, .4, .9, 1.2]); h, w, ph, dr = R.uniform(.3, 1.8), R.uniform(2, 5), R.uniform(0, 6.28), R.uniform(2, 9); u = np.linspace(0, 4, 48); e = 1 - np.exp(-u * 3); s = R.uniform(.4, .8)
    key(o, 'location', None, fr(tp + u), np.c_[x - dr * e + .8 * np.sin(w * u + ph) * e, y + (4 if side else -4) * e + .8 * (np.cos(w * u + ph) - math.cos(ph)) * e, .03 + h * 2.2 * e * np.exp(-u * .5) * (.75 + .25 * np.sin(w * 1.4 * u))], ext='CONSTANT'); key(o, 'rotation_euler', None, fr(tp + u), np.c_[w * 2.2 * u, w * 1.5 * u, ph + w * u]); key(o, 'scale', None, [fr(tp) - 1, fr(tp)], [[0] * 3, [s] * 3], 'CONSTANT', 'CONSTANT')
# light
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; nt = w.node_tree; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(D + '/../../city/hdr/qwantani_sunset_puresky.hdr'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = float(A.get('rot', 0)); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = float(A.get('sky', .5))
sl = bpy.data.lights.new('s', 'SUN'); sl.energy, sl.color, sl.angle = float(A.get('sun', 5.)), (1, .82, .62), .012; so = bpy.data.objects.new('s', sl); C.objects.link(so); so.rotation_euler = Vector((-.62, -.66, .36)).to_track_quat('Z', 'Y').to_euler()
if A['set'] == '1':                                                                       # cool light under the grandstand roof, so the top rows are not lit by the orange sky alone
    ul = bpy.data.lights.new('under', 'AREA'); ul.shape = 'RECTANGLE'; ul.size, ul.size_y = 370, 14; ul.energy, ul.color = float(A.get('under', 24000)), (.72, .84, 1); uo = bpy.data.objects.new('under', ul); C.objects.link(uo); uo.location = (65, f1set.SY + 11, 14.1); uo.visible_camera = False
r = S.render; r.resolution_x = int(A['w']); r.resolution_y = r.resolution_x * 9 // 16; r.fps = FPS; r.use_motion_blur = True; r.motion_blur_shutter = 1.; r.motion_blur_position = 'CENTER'; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 92; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = float(A.get('ev', -.1)); S.frame_start, S.frame_end = 0, 2000
if A['eng'] == 'C':
    r.engine = 'CYCLES'; cy = S.cycles; p = bpy.context.preferences.addons['cycles'].preferences if 'cycles' in bpy.context.preferences.addons else (bpy.ops.preferences.addon_enable(module='cycles'), bpy.context.preferences.addons['cycles'].preferences)[1]; p.compute_device_type = 'METAL'; p.get_devices(); [setattr(d, 'use', d.type == 'METAL') for d in p.devices]; cy.device = 'GPU'
    cy.samples = int(A['spp']); cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 5; cy.transparent_max_bounces = 32; cy.volume_bounces = 0; cy.diffuse_bounces = 2; cy.glossy_bounces = 3; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False
    for o in rig:
        for q in o.children_recursive:
            if q.type == 'MESH' and q.parent.name.startswith('wheel'): q.cycles.use_motion_blur = True; q.cycles.motion_steps = 5
else: r.engine = 'BLENDER_EEVEE'; S.eevee.motion_blur_steps = 32; S.eevee.taa_render_samples = int(A['spp']); S.eevee.use_raytracing = False
out = A['out'] if A['out'].startswith('/') else D + '/' + A['out']
if A['mode'] == 'seq': json.dump({'times': [round(t, 5) for t in times], 'peak': NB}, open(D + '/timing.json', 'w'))
if A['crop']: r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, a_, b_ = [float(v) for v in A['crop'].split(',')]; r.border_min_y, r.border_max_y = 1 - b_, 1 - a_
if A['mode'] == 'depth': S.frame_set(int(fr(times[NB]) // 1), subframe=fr(times[NB]) % 1); sys.path.insert(0, D + '/..'); import depth_pass; depth_pass.shoot(D + '/../depth/race.exr', S, 150); sys.exit()
F = [int(i) for i in A['frames'].split(',')] if A['frames'] else ([NB] if A['mode'] != 'seq' else range(len(times)))
for i in F:
    lock(i); f = fr(times[i])
    if 'dust' in bpy.data.materials: m = bpy.data.materials['dust']; m.node_tree.nodes['density'].inputs[1].default_value = m['dens'] * min(1, math.cos(math.atan2(V * times[i], YL)) / .95)**1.6     # seen end-on the cards stack, so thin them
    S.frame_set(int(f // 1), subframe=f % 1); r.filepath = out if A['mode'] == 'still' else f'{out}_{i:03d}.jpg'; t0 = time.time(); bpy.ops.render.render(write_still=True); print('TIME', i, round(time.time() - t0, 1), flush=True)
