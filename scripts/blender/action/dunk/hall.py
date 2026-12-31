"""The arena seen from the side: full stands across the court, LED boards, rows of spots, dark roof."""
from arena import *
import random
def stands2(c,fans,seed=5):
    r=random.Random(seed);sc=bpy.context.scene;ST=mat('Step',(.03,.03,.034),.8);K=mat('Hall',(.012,.013,.017),.9);RB=mat('Ribbon',tex=T+'ribbon.png',emit=1.6);SP=mat('Spot',(1,.93,.82),emit=130);FL=mat('Flash',(.9,.95,1),emit=55);TR=mat('Truss',(.03,.03,.035),.5)
    X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
    def ball_(p,s,m): 
        if m.name not in bpy.data.meshes:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1,segments=12,ring_count=8);o=bpy.context.object;o.data.name=m.name;put(o,m)
        else: o=bpy.data.objects.new(m.name,bpy.data.meshes[m.name]);sc.collection.objects.link(o)
        o.location=p;o.scale=(s,)*3
    def bank(o,right,back,length,rows):
        m=Matrix((right,back,Z)).transposed().to_4x4()
        for k in range(rows):
            hi=k>=10;yy=k*.86+(1.8 if hi else 0);z=.12+k*.42+(1.5 if hi else 0);a=o+back*yy
            b=box(a,(1,1,1),ST);b.matrix_world=Matrix.Translation(a+Z*z/2)@m@Matrix.Diagonal((length,.86,z,1));n=int(length/.54)
            for i in range(n):
                x=(i+.5)/n*length-length/2
                if abs((x+400)%9-4.5)<.5 or r.random()>.95: continue
                f=bpy.data.objects.new('Fan',r.choice(fans));sc.collection.objects.link(f);dz=-.38 if r.random()<.55 else 0
                f.matrix_world=Matrix.Translation(a+right*(x+r.uniform(-.08,.08))+Z*(z+dz))@m@Matrix.Rotation(r.uniform(-.35,.35),4,'Z')@Matrix.Scale(r.uniform(.80,.95),4)
                if r.random()<.022: ball_(a+right*x+Z*(z+1.62)-back*.3,r.uniform(.022,.045),FL)
            if k==9:
                p=a+back*1.3+Z*(z+.4);quad([p-right*length/2,p+right*length/2,p+right*length/2+Z*.6,p-right*length/2+Z*.6],RB,((0,0),(length/19,0),(length/19,1),(0,1)))
        p=o-back*1.0;quad([p-right*length/2,p+right*length/2,p+right*length/2+Z*.75,p-right*length/2+Z*.75],RB,((0,0),(length/24,0),(length/24,1),(0,1)))
    g=Vector((c.x,c.y,0));bank(g+X*10.6+Y*6,-Y,X,44,17);bank(g-Y*7.4+X*3,-X,-Y,22,14)
    for x,z,st in((21.5,10.2,1.5),(25,11.8,1.9)):
        box(g+Vector((x,5,z+.25)),(.12,60,.12),TR)
        y=-22
        while y<34:
            if r.random()>.12: ball_(g+Vector((x-.2,y,z)),r.choice((.07,.09,.12)),SP)
            y+=st
    for x,z in((9,11.5),(15,13)):
        for y in range(-14,30,5): box(g+Vector((x,y,z)),(.5,1.5,.12),SP if x==15 else FL)
    box(g+Vector((34,10,10)),(.3,130,40),K);box(g+Vector((8,-26,10)),(90,.3,40),K);box(g+Vector((8,42,10)),(90,.3,40),K);box(g+Vector((8,10,17)),(110,130,.3),K)
    N=K.node_tree.nodes;L=K.node_tree.links;q=N['Principled BSDF'];e=N.new('ShaderNodeNewGeometry');s=N.new('ShaderNodeSeparateXYZ');v=N.new('ShaderNodeMapRange')
    for i,x in((1,5),(2,17),(3,.22),(4,.02)): v.inputs[i].default_value=x
    L.new(e.outputs['Position'],s.inputs[0]);L.new(s.outputs[2],v.inputs[0]);L.new(v.outputs[0],q.inputs['Emission Strength']);q.inputs['Emission Color'].default_value=(.10,.15,.28,1)
    def area(p,at,e,s,col,n):
        l=bpy.data.lights.new(n,'AREA');l.energy=e;l.size=s;l.color=col;o=bpy.data.objects.new(n,l);o.location=c+Vector(p);o.rotation_euler=(c+Vector(at)-o.location).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o);o.visible_camera=False
    t=(0,1.3,-1.0)
    area((5.5,4.5,3.6),t,1500,1.0,(.80,.89,1),'RimL');area((5.0,-4.0,3.8),t,1300,1.0,(1,.93,.84),'RimR');area((-4.0,4.2,3.4),t,620,1.5,(1,.95,.88),'Key');area((-5,-2,.5),t,80,3,(.72,.83,1),'Fill')
    for y in(-1,6,13): area((1,y,10),(1,y,-3),1300,5,(1,.96,.9),'Court')
    area((2,5,9.5),(15,5,1),850,9,(1,.86,.68),'Crowd');area((3,3,9.5),(3,-12,1),400,8,(1,.86,.68),'CrowdB')
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(.02,.025,.04,1);b.inputs[1].default_value=.6
