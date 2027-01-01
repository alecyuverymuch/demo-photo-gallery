"""finishing for the side view: beams in the air, a used court, sweat, a varied crowd, motion blur"""
import bpy,math,random
from mathutils import Vector,Matrix
def beams(c):
    """soft shafts below the far spot rows, as additive cones: no volume noise and hardly any render time"""
    m=bpy.data.materials.new('Beam');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear()
    o=N.new('ShaderNodeOutputMaterial');e=N.new('ShaderNodeEmission');t=N.new('ShaderNodeBsdfTransparent');a=N.new('ShaderNodeAddShader');u=N.new('ShaderNodeTexCoord');s=N.new('ShaderNodeSeparateXYZ');w=N.new('ShaderNodeLayerWeight');w.inputs[0].default_value=.5
    f=N.new('ShaderNodeMapRange');f.interpolation_type='SMOOTHERSTEP'
    for i,x in((1,.75),(2,0.),(3,0),(4,1)): f.inputs[i].default_value=x
    p=N.new('ShaderNodeMath');p.operation='POWER';p.inputs[1].default_value=2.2;n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=.45;n.inputs['Detail'].default_value=3
    M=[N.new('ShaderNodeMath') for _ in range(3)]
    for x in M:x.operation='MULTIPLY'
    M[2].inputs[1].default_value=.42;g=N.new('ShaderNodeNewGeometry')
    L.new(u.outputs['UV'],s.inputs[0]);L.new(s.outputs[1],p.inputs[0]);L.new(w.outputs['Facing'],f.inputs[0]);L.new(p.outputs[0],M[0].inputs[0]);L.new(f.outputs[0],M[0].inputs[1]);L.new(g.outputs['Position'],n.inputs[0]);L.new(M[0].outputs[0],M[1].inputs[0]);L.new(n.outputs[0],M[1].inputs[1]);L.new(M[1].outputs[0],M[2].inputs[0]);L.new(M[2].outputs[0],e.inputs[1]);e.inputs[0].default_value=(.72,.84,1,1)
    L.new(e.outputs[0],a.inputs[0]);L.new(t.outputs[0],a.inputs[1]);L.new(a.outputs[0],o.inputs[0])
    r=random.Random(8);k=36
    for i in range(9):
        y=-17+i*5.2+r.uniform(-1,1);top=c+Vector((20.5,y,7.4));foot=c+Vector((9.5+r.uniform(-1,2),y*.55+r.uniform(-3,3),-2.6));d=foot-top;X=d.orthogonal().normalized();Y=d.normalized().cross(X);V=[];F=[];U=[]
        for h,R in((0,.10),(1,1.5+r.random()*.7)):
            for j in range(k+1): q=j/k*2*math.pi;V.append(top+d*h+(X*math.cos(q)+Y*math.sin(q))*R);U.append((j/k,1-h))
        F=[(j,j+1,k+2+j,k+1+j) for j in range(k)];me=bpy.data.meshes.new('Beam');me.from_pydata(V,[],F);l=me.uv_layers.new()
        for q in me.loops:l.data[q.index].uv=U[q.vertex_index]
        for q in me.polygons:q.use_smooth=True
        me.materials.append(m);b=bpy.data.objects.new('Beam',me);bpy.context.scene.collection.objects.link(b);b.visible_shadow=False;b.visible_glossy=False;b.visible_diffuse=False
def court():
    m=bpy.data.materials['Court'];N=m.node_tree.nodes;L=m.node_tree.links;q=N['Principled BSDF'];g=N.new('ShaderNodeNewGeometry')
    def noise(sc,sx,rot,det):
        mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(sc,sc*sx,1);mp.inputs['Rotation'].default_value=(0,0,rot);n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1;n.inputs['Detail'].default_value=det;L.new(g.outputs['Position'],mp.inputs[0]);L.new(mp.outputs[0],n.inputs[0]);return n.outputs[0]
    def rng(x,a,b,c,d):
        r=N.new('ShaderNodeMapRange');[setattr(r.inputs[i],'default_value',v) for i,v in((1,a),(2,b),(3,c),(4,d))];L.new(x,r.inputs[0]);return r.outputs[0]
    def mth(op,a,b):
        n=N.new('ShaderNodeMath');n.operation=op;L.new(a,n.inputs[0])
        if isinstance(b,float):n.inputs[1].default_value=b
        else:L.new(b,n.inputs[1])
        return n.outputs[0]
    worn=rng(noise(.8,1,.3,6),.38,.66,0,1);sc=mth('MAXIMUM',rng(noise(2.2,14,.5,3),.66,.72,0,1),rng(noise(2.6,12,-.9,3),.67,.73,0,1))
    rough=mth('ADD',rng(worn,0,1,.17,.36),mth('MULTIPLY',sc,.16));L.new(rough,q.inputs['Roughness']);L.new(rng(mth('ADD',worn,sc),0,2,.05,.26),q.inputs['Coat Roughness'])
    src=q.inputs['Base Color'].links[0].from_socket;x=N.new('ShaderNodeMix');x.data_type='RGBA';x.inputs[7].default_value=(.05,.035,.025,1);L.new(src,x.inputs[6]);L.new(mth('MULTIPLY',sc,.28),x.inputs[0]);L.new(x.outputs[2],q.inputs['Base Color'])
def sweat():
    for m in bpy.data.materials:
        if not(m.name.startswith('Skin') and m.node_tree): continue
        N=m.node_tree.nodes;L=m.node_tree.links;q=N['Principled BSDF'];t=[n for n in N if n.type=='TEX_COORD'][0]
        a=N.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=5.5;a.inputs['Detail'].default_value=5;L.new(t.outputs['Object'],a.inputs[0]);r=N.new('ShaderNodeMapRange')
        for i,v in((1,.46),(2,.62),(3,.03),(4,.34)): r.inputs[i].default_value=v
        L.new(a.outputs[0],r.inputs[0]);L.new(r.outputs[0],q.inputs['Coat Weight']);q.inputs['Coat Roughness'].default_value=.20
def crowd():
    m=bpy.data.materials['Shirt'];N=m.node_tree.nodes;L=m.node_tree.links;q=N['Principled BSDF'];i=[n for n in N if n.type=='OBJECT_INFO'][0];src=q.inputs['Base Color'].links[0].from_socket;t=N.new('ShaderNodeTexCoord');s=N.new('ShaderNodeSeparateXYZ');L.new(t.outputs['Object'],s.inputs[0])
    def mth(op,a,b):
        n=N.new('ShaderNodeMath');n.operation=op
        for k,v in enumerate((a,b)):
            if isinstance(v,float):n.inputs[k].default_value=v
            else:L.new(v,n.inputs[k])
        return n.outputs[0]
    pick=mth('FRACT',mth('MULTIPLY',i.outputs['Random'],37.),0.);stripe=mth('MULTIPLY',mth('GREATER_THAN',mth('FRACT',mth('MULTIPLY',s.outputs[2],9.),0.),.5),mth('GREATER_THAN',pick,.78))
    front=mth('MULTIPLY',mth('LESS_THAN',mth('ABSOLUTE',s.outputs[0],0.),.09),mth('LESS_THAN',pick,.30));h=N.new('ShaderNodeHueSaturation');L.new(src,h.inputs['Color']);L.new(mth('ADD',mth('MULTIPLY',mth('FRACT',mth('MULTIPLY',i.outputs['Random'],91.),0.),.8),.55),h.inputs['Value'])
    x=N.new('ShaderNodeMix');x.data_type='RGBA';x.inputs[7].default_value=(.46,.45,.42,1);L.new(h.outputs[0],x.inputs[6]);L.new(mth('MULTIPLY',mth('MAXIMUM',stripe,front),.8),x.inputs[0]);L.new(x.outputs[2],q.inputs['Base Color'])
    for n,k in(('CHair',(.02,.014,.01)),):
        m=bpy.data.materials[n];N=m.node_tree.nodes;i=N.new('ShaderNodeObjectInfo');r=N.new('ShaderNodeValToRGB');r.color_ramp.interpolation='CONSTANT';e=r.color_ramp.elements;e[0].color=(*k,1);e[1].position=.55;e[1].color=(.09,.045,.02,1)
        for p,cc in((.72,(.30,.19,.09)),(.82,(.02,.03,.09)),(.9,(.32,.31,.30))): y=e.new(p);y.color=(*cc,1)
        a=N.new('ShaderNodeMath');a.operation='FRACT';b=N.new('ShaderNodeMath');b.operation='MULTIPLY';b.inputs[1].default_value=53.;m.node_tree.links.new(i.outputs['Random'],b.inputs[0]);m.node_tree.links.new(b.outputs[0],a.inputs[0]);m.node_tree.links.new(a.outputs[0],r.inputs[0]);m.node_tree.links.new(r.outputs[0],N['Principled BSDF'].inputs['Base Color'])
def folds():
    """deeper creases in the shorts, running down from the waist, with soft shading in the hollows"""
    for m in bpy.data.materials:
        if 'horts' not in m.name or not m.node_tree: continue
        for n in m.node_tree.nodes:
            if n.type=='BUMP' and abs(n.inputs['Distance'].default_value-.012)<1e-4: n.inputs['Distance'].default_value=.016;n.inputs['Strength'].default_value=.6;print('FOLDS',m.name)
def finish(c): beams(c);court();sweat();crowd();folds()
def blur(sc,f,peak):
    """sharp at the freeze, a sports shutter of 1/250 s once the action moves again (60 frames a second)"""
    k=min(1,abs(f-peak)/9);k=k*k*(3-2*k);sc.render.use_motion_blur=k>.01;sc.render.motion_blur_shutter=max(.01,.24*k);sc.render.motion_blur_position='CENTER'
