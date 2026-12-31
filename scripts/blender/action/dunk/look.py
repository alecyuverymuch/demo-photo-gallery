"""Camera, light and air. Kept apart from the build so they can be tuned without baking again."""
import bpy,math
from mathutils import Vector
def look(c):
    sc=bpy.context.scene;cam=sc.camera;O=bpy.data.objects
    cam.data.lens=25;cam.location=c+Vector((2.75,-2.75,-3.05+.45));at=c+Vector((1.02,.75,-1.02));cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.dof.focus_distance=(c+Vector((0,.5,-.6))-cam.location).length;cam.data.dof.aperture_fstop=.42;cam.data.dof.aperture_blades=9
    L=lambda n:[o for o in O if o.type=='LIGHT' and o.name.split('.')[0]==n]
    def put(n,p,e,s=None,col=None):
        for o in L(n):
            o.data.energy=e;o.location=c+Vector(p);o.rotation_euler=(c+Vector((0,.7,-.9))-o.location).to_track_quat('-Z','Y').to_euler()
            if s:o.data.size=s
            if col:o.data.color=col
    put('RimL',(-5.5,5.5,4.5),2600,1.2);put('RimR',(5.5,6.5,5),2600,1.2);put('Key',(4.6,-2.6,3.2),620,1.3);put('Fill',(-1,-5,-1.2),70,3)
    for n in('Crowd','CrowdEnd'):
        for o in L(n):o.data.energy*=.55
    # hall walls fall off from a cool wash near the stands to dark at the roof
    m=bpy.data.materials['Hall'];N=m.node_tree.nodes;K=m.node_tree.links;q=N['Principled BSDF'];g=N.new('ShaderNodeNewGeometry');s=N.new('ShaderNodeSeparateXYZ');r=N.new('ShaderNodeMapRange')
    r.inputs[1].default_value=3;r.inputs[2].default_value=19;r.inputs[3].default_value=.30;r.inputs[4].default_value=.035;K.new(g.outputs['Position'],s.inputs[0]);K.new(s.outputs[2],r.inputs[0]);K.new(r.outputs[0],q.inputs['Emission Strength']);q.inputs['Emission Color'].default_value=(.10,.17,.34,1)
    # soft shafts from the lamps
    b=bpy.data.materials.new('Shaft');b.use_nodes=True;N=b.node_tree.nodes;K=b.node_tree.links;N.clear();o=N.new('ShaderNodeOutputMaterial');e=N.new('ShaderNodeEmission');t=N.new('ShaderNodeBsdfTransparent');a=N.new('ShaderNodeAddShader');u=N.new('ShaderNodeTexCoord');s=N.new('ShaderNodeSeparateXYZ');w=N.new('ShaderNodeLayerWeight');w.inputs[0].default_value=.5
    p=N.new('ShaderNodeMath');p.operation='POWER';p.inputs[1].default_value=2.5;f=N.new('ShaderNodeMath');f.operation='SUBTRACT';f.inputs[0].default_value=1;K.new(w.outputs['Facing'],f.inputs[1]);K.new(f.outputs[0],p.inputs[0]);x=N.new('ShaderNodeMath');x.operation='MULTIPLY';y=N.new('ShaderNodeMath');y.operation='MULTIPLY';y.inputs[1].default_value=.10
    K.new(u.outputs['Generated'],s.inputs[0]);K.new(s.outputs[2],x.inputs[0]);K.new(p.outputs[0],x.inputs[1]);K.new(x.outputs[0],y.inputs[0]);e.inputs[0].default_value=(.62,.76,1,1);K.new(y.outputs[0],e.inputs[1]);K.new(e.outputs[0],a.inputs[0]);K.new(t.outputs[0],a.inputs[1]);K.new(a.outputs[0],o.inputs[0])
    for i,(x0,y0,x1,y1) in enumerate(((-9,15,-4,9),(-3.5,21,-1,12),(3.5,21,2,12),(9,15,4,9),(7,27,8,17),(-7,27,-9,17))):
        A=c+Vector((x0,y0,11.3));B=Vector((c.x+x1,c.y+y1,0));d=B-A;bpy.ops.mesh.primitive_cone_add(radius1=2.6,radius2=.15,depth=d.length,vertices=48,end_fill_type='NOTHING',location=(A+B)/2);h=bpy.context.object;h.rotation_euler=(-d).to_track_quat('Z','Y').to_euler();h.data.materials.append(b);h.visible_shadow=False
        for q in h.data.polygons:q.use_smooth=True
    bpy.data.materials['Lamp'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=28
    # the other players' cropped hair
    si=O['Player'].vertex_groups['scalp'].index;hm=bpy.data.materials['Hair']
    for o in O:
        if o.name.startswith('Mate') and any('Skin' in (m.name if m else '') for m in o.data.materials):
            V={v.index for v in o.data.vertices if any(g.group==si and g.weight>.4 for g in v.groups)};o.data.materials.append(hm);k=len(o.data.materials)-1
            for p in o.data.polygons:
                if all(i in V for i in p.vertices):p.material_index=k
def bloom(p,out,q=94):
    """a little lens glow, vignette and grain"""
    import numpy as np
    from PIL import Image,ImageFilter
    im=Image.open(p).convert('RGB');a=np.asarray(im).astype('f4')/255;w=im.width;hi=np.clip((a-.72)/.28,0,1)*a;g=0
    for r,k in((.004,.35),(.014,.3),(.045,.32)): g=g+k*np.asarray(Image.fromarray((hi*255).astype('u1')).filter(ImageFilter.GaussianBlur(w*r))).astype('f4')/255
    a=1-(1-a)*(1-np.clip(g,0,1));y,x=np.mgrid[-1:1:a.shape[0]*1j,-1:1:a.shape[1]*1j];a*=(1-.16*np.clip(x*x*.6+y*y*.5,0,1))[...,None];a+=np.random.default_rng(1).normal(0,.008,a.shape[:2])[...,None]
    Image.fromarray((np.clip(a,0,1)*255).astype('u1')).save(out,quality=q)
