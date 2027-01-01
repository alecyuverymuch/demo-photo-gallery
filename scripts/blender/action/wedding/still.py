"""still.py <width> <samples> <name> [x0 y0 x1 y1]: the frozen frame; optional crop as fractions from the top left.
still.py <width> <samples> seq:<folder>:<how many>: the next missing frames of the whole jump"""
import sys,os,time;D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);T_=time.time()
from setting import *
a=sys.argv[sys.argv.index('--')+1:]; W,S,name=int(a[0]),int(a[1]),a[2]; crop=list(map(float,a[3:7])); SQ=name.split(':') if name.startswith('seq:') else None; name='seq' if SQ else name
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc=bpy.context.scene; rng=np.random.default_rng(11); sky(); lawn(rng); trees(rng); lights_marquee(rng); bouquet(rng); confetti(rng)
for p in P if not SQ else ():
    f=D+'/figs/%s.blend'%p.name
    if not os.path.exists(f): print('missing',p.name); continue
    with bpy.data.libraries.load(f) as (x,t): t.collections=x.collections
    sc.collection.children.link(t.collections[0])
    if os.environ.get('REAL','1')=='1': from real_wed import dress; dress(t.collections[0].all_objects)
    if os.environ.get('DROP'):                              # preview only: lowers a finished figure to a smaller jump
        bpy.context.view_layer.update()
        for o in t.collections[0].all_objects:
            if not o.parent: o.location.z-=p.h*(1-float(os.environ['DROP']))
l=bpy.data.lights.new('Fill','AREA'); l.energy=float(os.environ.get('FILL','640')); l.shape='DISK'; l.size=3.4; l.color=(1,.90,.78); o=link(bpy.data.objects.new('Fill',l)); o.location=(float(os.environ.get('FX','-3.7')),CY-1.2,3.3); o.rotation_euler=(Vector((-1.1,0,1.6))-o.location).to_track_quat('-Z','Y').to_euler()
# the sky's sun is so low that shadows miss the picture: a warm lamp from the same side, higher, puts them just in front of the feet
l=bpy.data.lights.new('Sun','SUN'); l.energy=float(os.environ.get('SUN','10')); l.angle=math.radians(1.6); l.color=(1,.80,.55); o=link(bpy.data.objects.new('Sun',l)); az,el=math.radians(-17),math.radians(float(os.environ.get('SUNEL','32'))); o.rotation_euler=Vector((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el))).to_track_quat('Z','Y').to_euler()
c=bpy.data.cameras.new('Cam'); c.lens=26; c.sensor_width=36; cam=link(bpy.data.objects.new('Cam',c)); sc.camera=cam; cam.location=(.12,CY,float(os.environ.get('CAMZ','1.0'))); cam.rotation_euler=(math.radians(90+float(os.environ.get('TILT','2.4'))),0,math.radians(-1.)); c.dof.use_dof=True; c.dof.focus_distance=5.28; c.dof.aperture_fstop=.55; c.dof.aperture_blades=9
R=sc.render; R.engine='CYCLES'; C=sc.cycles; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='METAL'; pr.get_devices(); [setattr(d,'use',True) for d in pr.devices]; C.device='GPU'; C.samples=S; C.use_adaptive_sampling=True; C.adaptive_threshold=.02; C.use_denoising=True; C.denoiser='OPENIMAGEDENOISE'; C.max_bounces=8; C.transparent_max_bounces=16; C.transmission_bounces=6; C.sample_clamp_indirect=6; C.caustics_reflective=C.caustics_refractive=False
R.resolution_x=W; R.resolution_y=W*9//16; R.image_settings.file_format='PNG'; R.film_transparent=False; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=float(os.environ.get('EXPO','0')); R.filepath=D+'/still/%s.png'%name
if crop: R.use_border=R.use_crop_to_border=True; R.border_min_x,R.border_max_x=crop[0],crop[2]; R.border_min_y,R.border_max_y=1-crop[3],1-crop[1]
for m in bpy.data.materials:
    if m.node_tree and m.name.split('.')[0] in('DaisyW','DaisyY','Stem','Stems','Pole','Rope','Chair','Wire','Cap','Button'): surface(m,40 if 'Pole' in m.name else 300,.0015 if 'Pole' in m.name else .0004)
HAZE=os.environ.get('HAZE','depth')
if HAZE=='vol':
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,33,3)); o=bpy.context.object; o.scale=(110,78,6.4); vm=bpy.data.materials.new('Haze'); vm.use_nodes=True; N=vm.node_tree.nodes; N.clear(); v=N.new('ShaderNodeVolumeScatter'); v.inputs['Color'].default_value=(1,.86,.66,1); v.inputs['Density'].default_value=.0055; v.inputs['Anisotropy'].default_value=.72; u=N.new('ShaderNodeOutputMaterial'); vm.node_tree.links.new(v.outputs[0],u.inputs['Volume']); o.data.materials.append(vm); C.volume_bounces=0
sc.view_layers[0].use_pass_mist=True; sc.world.mist_settings.start=0; sc.world.mist_settings.depth=90; sc.world.mist_settings.falloff='LINEAR'
if HAZE=='depth': R.image_settings.media_type='MULTI_LAYER_IMAGE'; R.image_settings.file_format='OPEN_EXR_MULTILAYER'; R.filepath=D+'/still/%s.exr'%name
print('built %.1fs'%(time.time()-T_),flush=True)
def shoot(png,exr):
    t=time.time(); R.image_settings.media_type='MULTI_LAYER_IMAGE'; R.image_settings.file_format='OPEN_EXR_MULTILAYER'; R.filepath=exr; bpy.ops.render.render(write_still=True); print('render %.1fs'%(time.time()-t),flush=True)
    from haze import haze; haze(exr,png,cam,crop,sc); im=bpy.data.images.get('hz'); bpy.data.images.remove(im) if im else None
if not SQ: shoot(D+'/still/%s.png'%name,D+'/still/%s.exr'%name)
else:
    import json; TM_=json.load(open(D+'/timing.json')); T=TM_['times']; out=D+'/'+SQ[1]; os.makedirs(out,exist_ok=True); left=int(SQ[2]); SOLE=json.load(open(D+'/figs/seq/sole.json')) if os.path.exists(D+'/figs/seq/sole.json') else {}
    PICK=[int(q) for q in os.environ['PICK'].split(',')] if os.environ.get('PICK') else range(len(T))
    def drop(p,k,tm):
        z=SOLE[p.name]; down=[j for j,u in enumerate(T) if (u<=p.O-.02 or u>=p.L+.02)]; j=k if k in down else (max(q for q in down if q<k) if tm<(p.O+p.L)/2 else min(q for q in down if q>k))
        return (z[j]+.008)*(1-ss(p.O-.02,p.O+.14,tm)*(1-ss(p.L-.14,p.L+.02,tm)))
    for k,tm in enumerate(T):
        png=out+'/r_%03d.png'%k
        if os.path.exists(png) or not left or k not in PICK: continue
        left-=1; old=set(bpy.data.objects)
        for n in('bouquet','confetti'):
            for o in [o for o in bpy.data.objects if o.name.split('.')[0]==n]:
                for q in list(o.children_recursive)+[o]: bpy.data.objects.remove(q)
        old=set(bpy.data.objects); bouquet(np.random.default_rng(12),tm); confetti(np.random.default_rng(13),tm); cols=[]
        for m in bpy.data.materials: m.use_fake_user=True      # the flower and paper colours are reused in every frame
        for p in P:
            with bpy.data.libraries.load(D+'/figs/seq/%s_%d.blend'%(p.name,k)) as (x,t): t.collections=x.collections
            col=t.collections[0]; sc.collection.children.link(col); cols.append(col); dz=drop(p,k,tm)      # soles on the grass while standing, the approved height in the air
            for o in col.all_objects:
                if not o.parent: o.location.z-=dz
            if os.environ.get('REAL','1')=='1': from real_wed import dress; dress(col.all_objects)
        cam.location.x=.12+.055*(tm-TP)
        exr=out+'/tmp.exr'; shoot(png,exr)
        for c_ in cols: [bpy.data.objects.remove(o) for o in list(c_.all_objects)]; bpy.data.collections.remove(c_)
        for o in [o for o in bpy.data.objects if o not in old]: bpy.data.objects.remove(o)
        bpy.data.orphans_purge(do_recursive=True)
