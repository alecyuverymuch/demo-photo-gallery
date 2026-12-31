"""depth_pass.py: depth of the current scene and frame, near things bright, for the frozen moments on the site"""
import bpy
def shoot(path, sc, far):
    r = sc.render; vl = sc.view_layers[0]; vl.use_pass_mist = True
    if not sc.world: sc.world = bpy.data.worlds.new('w')
    m = sc.world.mist_settings; m.start, m.depth, m.falloff = 0, far, 'LINEAR'
    r.resolution_x, r.resolution_y, r.use_motion_blur = 960, 540, False
    c = sc.cycles; c.samples, c.use_adaptive_sampling, c.use_denoising, c.max_bounces = 12, False, False, 0
    r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.filepath = path; bpy.ops.render.render(write_still=True)
def pack(exr, png, far, near, wash=0):
    """near: distance drawn as 1; anything beyond `far` is 0. Stored as a square root, like the other plates"""
    import OpenImageIO as oiio, numpy as np
    i = oiio.ImageInput.open(exr); k = 0; d = None
    while i.seek_subimage(k, 0):
        n = i.spec().channelnames
        for j, c in enumerate(n):
            if c.endswith('Mist.Z'): d = i.read_image(k, 0, 0, len(n), oiio.FLOAT)[..., j]
        k += 1
    z = np.clip(d, 1e-4, 1) * far; v = np.clip((1 / z - 1 / far) / (1 / near - 1 / far), 0, 1); s = max(1, d.shape[1] // 960); v = v[:d.shape[0] // s * s, :d.shape[1] // s * s].reshape(d.shape[0] // s, s, d.shape[1] // s, s).mean((1, 3))
    p = np.pad(v, 2, 'edge'); v = np.max([p[a:a + v.shape[0], b:b + v.shape[1]] for a in range(5) for b in range(5)], 0)      # grow near shapes a little, so their edges move with them
    p = np.pad(v, 2, 'edge'); v = np.mean([p[a:a + v.shape[0], b:b + v.shape[1]] for a in range(5) for b in range(5)], 0)
    o = oiio.ImageOutput.create(png); h, w = v.shape; o.open(png, oiio.ImageSpec(w, h, 1, oiio.UINT8)); o.write_image((np.sqrt(v) * 255 + .5).astype('u1')[..., None]); o.close(); print('depth', png, 'near', round(float(z.min()), 2), 'mean', round(float(v.mean()), 3))
