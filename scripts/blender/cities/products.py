"""Studio shots of Poly Haven props for the invented adverts. Needs CITY_ASSETS, filled by get_assets.py."""
import bpy, math, sys, os
from mathutils import Vector
import numpy as np
A=os.environ['CITY_ASSETS']; os.makedirs(A+'/ads',exist_ok=True)
SH=[('digital_wrist_watch',(.01,.012,.02),(.2,.5,1),35,15),('boombox',(1,.32,.02),(1,.8,.5),20,8),('round_spectacles',(.95,.72,.62),(1,.9,.85),25,14),('croissant',(.96,.62,.16),(1,.9,.7),30,32),('Camera_01',(.6,.02,.03),(1,.5,.4),-28,8),('mid_century_lounge_chair',(.03,.2,.17),(1,.85,.6),32,8),('Ukulele_01',(.02,.25,.6),(1,.8,.5),0,4),('pocket_watch',(.05,.03,.02),(1,.7,.35),20,40),('gamepad',(.25,.04,.6),(.4,.8,1),25,38),('tea_set_01',(.62,.72,.6),(1,.95,.85),20,16)]
for k,bgc,rim,az,el in SH:
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=f'{A}/mod/{k}/{k}.gltf')
    P=np.array([o.matrix_world@Vector(c) for o in sc.objects if o.type=='MESH' for c in o.bound_box]); lo,hi=P.min(0),P.max(0); c=Vector((lo+hi)/2); r=float(np.linalg.norm(hi-lo))/2
    m=bpy.data.materials.new('b'); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*bgc,1); p.inputs['Roughness'].default_value=.45
    n=24; prof=[(-8*r,0)]+[(3*r+2*r*math.sin(a),2*r-2*r*math.cos(a)) for a in np.linspace(0,math.pi/2,12)]+[(5*r,14*r)]
    V=[(x,y,z+lo[2]) for x in(-20*r,20*r) for y,z in prof]; q=len(prof); me=bpy.data.meshes.new('s'); me.from_pydata(V,[],[(i,i+q,i+q+1,i+1) for i in range(q-1)]); me.polygons.foreach_set('use_smooth',[True]*(q-1)); me.materials.append(m); s=bpy.data.objects.new('s',me); sc.collection.objects.link(s)
    a,e=math.radians(az),math.radians(el); cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=85; d=r*5.6; loc=c+Vector((math.sin(a)*math.cos(e)*d,-math.cos(a)*math.cos(e)*d,math.sin(e)*d)); cam.location=loc; cam.rotation_euler=(c-loc).to_track_quat('-Z','Y').to_euler(); s.rotation_euler[2]=a; cam.data.clip_end=1000*r; cam.data.clip_start=r*.01
    for off,col,w,sz in(((-2.4,-1.6,3),(1,.97,.93),1,2.2),((2.6,.8,1.6),rim,1.5,1.0),((0,-3,1),(1,1,1),.25,3)):
        l=bpy.data.lights.new('l','AREA'); l.size=sz*r; l.energy=w*170*r*r; l.color=col; o=bpy.data.objects.new('l',l); v=Vector(off); v.rotate(__import__('mathutils').Euler((0,0,a))); o.location=c+v*r; o.rotation_euler=(c-o.location).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(*[x*.5+.05 for x in bgc],1); w.node_tree.nodes['Background'].inputs[1].default_value=.6
    sc.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='METAL'; pr.get_devices(); sc.cycles.device='GPU'; sc.cycles.samples=40; sc.cycles.use_denoising=True
    sc.render.resolution_x=sc.render.resolution_y=900; sc.render.image_settings.file_format='JPEG'; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.6; sc.render.filepath=f'{A}/ads/p_{k}.jpg'; bpy.ops.render.render(write_still=True)
