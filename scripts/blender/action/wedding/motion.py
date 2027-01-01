"""motion.py <frames,...>: all guests from the shot's camera at moments of the jump, plain grey-lit colours, a second each"""
import sys,os,json;D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D)
import bpy,math; from cast import *
K=[int(k) for k in sys.argv[sys.argv.index('--')+1].split(',')]; sc=bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R=sc.render; R.engine='BLENDER_WORKBENCH'; R.resolution_x=1280; R.resolution_y=720; s=sc.display.shading; s.light='STUDIO'; s.show_cavity=True; s.color_type='RANDOM'
c=bpy.data.cameras.new('c'); c.lens=26; cam=bpy.data.objects.new('c',c); sc.collection.objects.link(cam); sc.camera=cam; cam.location=(.12,CAM[1],1.); cam.rotation_euler=(math.radians(92.4),0,math.radians(-1.))
bpy.ops.mesh.primitive_plane_add(size=60,location=(0,20,0)); keep=set(bpy.data.objects)
for k in K:
    for p in P:
        with bpy.data.libraries.load(D+'/figs/seq/%s_%d.blend'%(p.name,k)) as (x,t): t.objects=[n for n in x.objects]
        for o in t.objects: sc.collection.objects.link(o)
    R.filepath=D+'/out/mo_%02d.png'%k; bpy.ops.render.render(write_still=True)
    for o in [o for o in bpy.data.objects if o not in keep]: bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True)
