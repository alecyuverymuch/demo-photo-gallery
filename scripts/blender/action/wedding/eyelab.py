"""eyelab.py <tag> [folder] [names]: the eyes of every guest from the shot's camera, close up, in one sheet"""
import sys,os;D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D)
import bpy, numpy as np; from mathutils import Vector; from cast import *; from real_wed import dress
a=sys.argv[sys.argv.index('--')+1:]; F=a[1] if len(a)>1 else 'figs'; who=a[2].split(',') if len(a)>2 else [p.name for p in P]; sc=bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R=sc.render; R.engine='CYCLES'; C=sc.cycles; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='METAL'; pr.get_devices(); [setattr(d,'use',True) for d in pr.devices]; C.device='GPU'; C.samples=32; C.use_denoising=True; R.resolution_x=640; R.resolution_y=400
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.45,.46,.48,1)
for e,rot,c in((3.2,(.9,0,-.7),(1,.95,.88)),(3.,(-1.2,0,.3),(1,.75,.5))): l=bpy.data.lights.new('k','SUN');l.angle=.2;l.energy=e;l.color=c;o=bpy.data.objects.new('k',l);o.rotation_euler=rot;sc.collection.objects.link(o)
c=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',c); sc.collection.objects.link(cam); sc.camera=cam
for n in who:
    with bpy.data.libraries.load(D+'/%s/%s.blend'%(F,n)) as (x,t): t.collections=x.collections
    g=t.collections[0]; sc.collection.children.link(g); dress(g.all_objects); bpy.context.view_layer.update()
    e=next(o for o in g.all_objects if '_eyes' in o.name); v=np.array([e.matrix_world@q.co for q in e.data.vertices]); at_=Vector(v.mean(0)); print(n,'eyes',len(v),(v.max(0)-v.min(0)).round(3),[m.name for m in e.data.materials],flush=True)
    cam.location=(.12,CAM[1],1.); d=at_-cam.location; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); c.lens=36*d.length/.17; R.filepath=D+'/out/eye_%s_%s.png'%(a[0],n); bpy.ops.render.render(write_still=True)
    for o in list(g.all_objects): bpy.data.objects.remove(o)
    bpy.data.collections.remove(g)
