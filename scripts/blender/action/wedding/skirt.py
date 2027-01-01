"""skirt.py <out> <blend...>: dressed figures side by side from the shot's camera, quick"""
import sys,os;D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D)
import bpy; from mathutils import Vector; from cast import *
a=sys.argv[sys.argv.index('--')+1:]; sc=bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R=sc.render; R.engine='BLENDER_WORKBENCH'; R.resolution_x=460; R.resolution_y=760; sc.display.shading.light='STUDIO'; sc.display.shading.show_cavity=True; sc.display.shading.show_shadows=True
c=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',c); sc.collection.objects.link(cam); sc.camera=cam; cam.location=(.12,CAM[1],1.)
for n,f in enumerate(a[1:]):
    with bpy.data.libraries.load(D+'/'+f) as (x,t): t.collections=x.collections
    g=t.collections[0]; sc.collection.children.link(g); bpy.context.view_layer.update(); b=next(o for o in g.all_objects if o.name.split('.')[0].count('_')==1 and o.type=='MESH'); w=[b.matrix_world@v.co for v in list(b.data.vertices)[::50]]; at_=sum(w,Vector())/len(w); d=at_-cam.location; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); c.lens=36*d.length/2.3; R.filepath=D+'/out/%s_%02d.png'%(a[0],n); bpy.ops.render.render(write_still=True)
    for o in list(g.all_objects): bpy.data.objects.remove(o)
    bpy.data.collections.remove(g)
