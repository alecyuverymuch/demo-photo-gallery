"""The arena around the dunk. Everything is placed from the rim; the court runs away from the camera (+y)."""
import bpy,math,random,os
from mathutils import Vector,Matrix
from player import *
T=D+'/tex/'
def mat(name,c=(.5,.5,.5),r=.6,emit=0,metal=0,tex=None,scale=(1,1),nor=None,**k):
    m=bpy.data.materials.new(name);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;q=N['Principled BSDF']
    q.inputs['Base Color'].default_value=(*c,1);q.inputs['Roughness'].default_value=r;q.inputs['Metallic'].default_value=metal
    if emit: q.inputs['Emission Color'].default_value=(*c,1);q.inputs['Emission Strength'].default_value=emit
    if tex:
        u=N.new('ShaderNodeTexCoord');p=N.new('ShaderNodeMapping');p.inputs['Scale'].default_value=(*scale,1);L.new(u.outputs['UV'],p.inputs[0])
        i=N.new('ShaderNodeTexImage');i.image=bpy.data.images.load(tex,check_existing=True);L.new(p.outputs[0],i.inputs[0]);L.new(i.outputs[0],q.inputs['Base Color'])
        if emit: L.new(i.outputs[0],q.inputs['Emission Color'])
        if nor:
            i=N.new('ShaderNodeTexImage');i.image=bpy.data.images.load(nor,check_existing=True);i.image.colorspace_settings.name='Non-Color';L.new(p.outputs[0],i.inputs[0]);n=N.new('ShaderNodeNormalMap');L.new(i.outputs[0],n.inputs[1]);n.inputs[0].default_value=k.get('ns',.4);L.new(n.outputs[0],q.inputs['Normal'])
    return m
def put(o,m): o.data.materials.clear();o.data.materials.append(m);return o
def box(c,s,m,name='box'):
    x,y,z=[a/2 for a in s];v=[(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)];me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);o=bpy.data.objects.new(name,me);o.location=c;bpy.context.scene.collection.objects.link(o);me.materials.append(m);return o
def quad(P,m,uv=((0,0),(1,0),(1,1),(0,1)),name='quad'):
    me=bpy.data.meshes.new(name);me.from_pydata(P,[],[(0,1,2,3)]);l=me.uv_layers.new()
    for i,t in enumerate(uv): l.data[i].uv=t
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);me.materials.append(m);return o
def tube(P,r,m,closed=False,name='tube'):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=3
    for pts in P:
        s=c.splines.new('POLY');s.points.add(len(pts)-1);s.use_cyclic_u=closed
        for q,p in zip(s.points,pts): q.co=(*p,1)
    o=bpy.data.objects.new(name,c);bpy.context.scene.collection.objects.link(o);c.materials.append(m);return o

def skin(tex):
    m=bpy.data.materials.new('Skin');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;q=N['Principled BSDF']
    i=N.new('ShaderNodeTexImage');i.image=bpy.data.images.load(tex,check_existing=True)
    h=N.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=.86;h.inputs['Value'].default_value=.82;L.new(i.outputs[0],h.inputs['Color']);L.new(h.outputs[0],q.inputs['Base Color'])
    q.inputs['Subsurface Weight'].default_value=.12;q.inputs['Subsurface Radius'].default_value=(1,.35,.2);q.inputs['Subsurface Scale'].default_value=.008
    t=N.new('ShaderNodeTexCoord');a=N.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=9;a.inputs['Detail'].default_value=5;L.new(t.outputs['Object'],a.inputs[0])
    r=N.new('ShaderNodeMapRange');r.inputs[3].default_value=.27;r.inputs[4].default_value=.52;r.inputs[1].default_value=.35;r.inputs[2].default_value=.65;L.new(a.outputs[0],r.inputs[0]);L.new(r.outputs[0],q.inputs['Roughness'])
    q.inputs['Coat Weight'].default_value=.22;q.inputs['Coat Roughness'].default_value=.16
    p=N.new('ShaderNodeTexVoronoi');p.inputs['Scale'].default_value=420;L.new(t.outputs['Object'],p.inputs[0]);b=N.new('ShaderNodeBump');b.inputs['Strength'].default_value=.14;b.inputs['Distance'].default_value=.0006;L.new(p.outputs[0],b.inputs['Height'])
    d=N.new('ShaderNodeTexVoronoi');d.inputs['Scale'].default_value=95;d.inputs['Randomness'].default_value=1;L.new(t.outputs['Object'],d.inputs[0]);dr=N.new('ShaderNodeMapRange');dr.inputs[1].default_value=.0;dr.inputs[2].default_value=.2;dr.inputs[3].default_value=1;dr.inputs[4].default_value=0;L.new(d.outputs[0],dr.inputs[0])
    b2=N.new('ShaderNodeBump');b2.inputs['Strength'].default_value=.35;b2.inputs['Distance'].default_value=.0012;L.new(dr.outputs[0],b2.inputs['Height']);L.new(b.outputs[0],b2.inputs['Normal']);L.new(b2.outputs[0],q.inputs['Coat Normal']);L.new(b.outputs[0],q.inputs['Normal'])
    return m

def fabric(o,m_base,trim,img,z0,z1,w,panel):
    """uv from the front and back of the rest pose, a mesh weave and a coloured trim at the open edges"""
    me=o.data;l=me.uv_layers.new()
    for p in me.polygons:
        back=p.normal.y>0
        for i in p.loop_indices:
            c=me.vertices[me.loops[i].vertex_index].co;u=(c.x/w+.5);u=1-u if back else u;l.data[i].uv=((u*.5)+(.5 if back else 0),(c.z-z0)/(z1-z0))
    m=mat(o.name,(.84,.82,.77),.82,tex=img);N=m.node_tree.nodes;L=m.node_tree.links;q=N['Principled BSDF']
    q.inputs['Sheen Weight'].default_value=.25;q.inputs['Subsurface Weight'].default_value=0
    t=N.new('ShaderNodeTexCoord');v=N.new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=1;mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(330,360,1);L.new(t.outputs['UV'],mp.inputs[0]);L.new(mp.outputs[0],v.inputs[0])
    b=N.new('ShaderNodeBump');b.inputs['Strength'].default_value=.5;b.inputs['Distance'].default_value=.0009;L.new(v.outputs[0],b.inputs['Height']);L.new(b.outputs[0],q.inputs['Normal'])
    put(o,m);tm=mat(o.name+'Trim',trim,.75);me.materials.append(tm)
    cnt={}
    for p in me.polygons:
        for e in p.edge_keys: cnt[e]=cnt.get(e,0)+1
    edge={v for e,n in cnt.items() if n==1 for v in e}
    for p in me.polygons:
        if any(v in edge for v in p.vertices) or (panel and panel(p.center)): p.material_index=1
def ball_mat():
    m=mat('Ball',(.52,.165,.045),.62);N=m.node_tree.nodes;L=m.node_tree.links;q=N['Principled BSDF']
    t=N.new('ShaderNodeTexCoord');v=N.new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=52;L.new(t.outputs['Object'],v.inputs[0]);b=N.new('ShaderNodeBump');b.inputs['Strength'].default_value=.6;b.inputs['Distance'].default_value=.0015;b.invert=True;L.new(v.outputs[0],b.inputs['Height']);L.new(b.outputs[0],q.inputs['Normal']);return m
def seams(R):
    P=[];n=64
    for ax in(0,1): P.append([((0,math.cos(a),math.sin(a)) if ax==0 else (math.cos(a),0,math.sin(a))) for a in[i/n*2*math.pi for i in range(n)]])
    for s in(-1,1):
        c=[]
        for i in range(n):
            a=i/n*2*math.pi;x=s*(.62+.2*math.cos(2*a));r=math.sqrt(1-x*x);c.append((x,r*math.cos(a),r*math.sin(a)))
        P.append(c)
    return tube([[tuple(q*R*1.001 for q in p) for p in c] for c in P],.0022,mat('Seam',(.02,.018,.016),.7),True,'Seams')

def buzz(b,rig,co,frames):
    """short real hair grown from the scalp"""
    B={short(x.name):x for x in rig.data.bones};h=B['Head'].head_local;top=max(c.z for c,v in zip(co,b.data.vertices) if any(b.vertex_groups[q.group].name=='body' for q in v.groups))
    H=[(v.index,co[v.index]) for v in b.data.vertices if co[v.index].z>h.z and any(b.vertex_groups[q.group].name=='body' for q in v.groups)]
    y0=min(c.y for _,c in H);y1=max(c.y for _,c in H);L=top-h.z;g=b.vertex_groups.new(name='scalp')
    for i,c in H:
        k=(c.y-y0)/(y1-y0);z=(c.z-h.z)/L;line=.80-.10*max(0,(k-.25)/.2) if k<.45 else .70-.62*max(0,min(1,(k-.45)/.35))
        g.add([i],max(0,min(1,(z-line)/.05)),'REPLACE')
    m=mat('Hair',(.012,.009,.008),.5);b.data.materials.append(m)
    p=b.modifiers.new('hair','PARTICLE_SYSTEM').particle_system;p.vertex_group_density='scalp';s=p.settings;s.type='HAIR';s.count=26000;s.hair_length=.006;s.hair_step=2;s.render_step=2;s.material=len(b.data.materials);s.root_radius=.12;s.tip_radius=.05;s.radius_scale=.01;s.use_modifier_stack=False;s.brownian_factor=.0;s.factor_random=.004

def hoop(rim,d=None):
    c=rim;R=.2285;O=mat('Rim',(.75,.10,.015),.35);W=mat('White',(.85,.85,.83),.4);K=mat('Dark',(.02,.022,.026),.45);ST=mat('Steel',(.35,.36,.38),.3,metal=1)
    circ=lambda r,z:[(c.x+r*math.cos(a),c.y+r*math.sin(a),c.z+z) for a in[i/48*2*math.pi for i in range(48)]]
    tube([circ(R+.009,0)],.009,O,True,'Rim');yb=c.y-.38
    tube([[(c.x+s*.075,c.y-R,c.z),(c.x+s*.075,yb,c.z)] for s in(-1,1)]+[[(c.x+s*.16,c.y-R*.72,c.z-.004),(c.x+s*.075,yb,c.z-.11)] for s in(-1,1)],.009,O);box((c.x,yb+.012,c.z-.04),(.2,.02,.19),O)
    G=mat('Glass',(.93,.98,.97),.02);q=G.node_tree.nodes['Principled BSDF'];q.inputs['Transmission Weight'].default_value=1;q.inputs['IOR'].default_value=1.02;q.inputs['Alpha'].default_value=.18
    z0=c.z-.15;box((c.x,yb,z0+.535),(1.83,.012,1.07),G,'Glass')
    for x,z,w,h in((0,z0+.025,1.83,.05),(0,z0+1.045,1.83,.05),(-.89,z0+.535,.05,1.07),(.89,z0+.535,.05,1.07),(0,z0+.175,.61,.05),(0,z0+.60,.61,.05),(-.28,z0+.387,.05,.45),(.28,z0+.387,.05,.45)): box((c.x+x,yb+.008,z),(w,.004,h),W)
    box((c.x,yb-.0,z0-.02),(1.87,.055,.055),mat('Pad',(.05,.13,.32),.6));tube([[(c.x-.93,yb-.02,z0),(c.x-.93,yb-.02,z0+1.09),(c.x+.93,yb-.02,z0+1.09),(c.x+.93,yb-.02,z0)]],.016,ST)
    for s in(-1,1): tube([[(c.x+s*.24,yb-.03,z0+.15),(c.x+s*.12,yb-1.5,z0-.1),(c.x+s*.1,yb-3.3,1.3)],[(c.x+s*.24,yb-.03,z0+.85),(c.x+s*.12,yb-1.5,z0+.15),(c.x+s*.1,yb-3.3,1.7)]],.032,K)
    return tube(net(c,None),.0032,mat('Net',(.86,.86,.84),.8),False,'Net')
def net(c,ball):
    """twelve crossing cords; they swell round the ball and flick up after it"""
    n=12;K=9;L=.42;out=[]
    def at(a,k):
        t=k/K;r=.2285*(1-t)+.125*t+.012*math.sin(t*3);z=-L*t
        if ball is not None:
            bz,after=ball
            r=max(r,math.sqrt(max(0,.124**2-(z-bz)**2))) if abs(z-bz)<.124 else r
            if after>0: s=math.exp(-after*5)*math.sin(min(after*13,9));z+=.26*s*t*t;r+=.07*s*t*math.sin(3*a+1)
        return(c.x+r*math.cos(a),c.y+r*math.sin(a),c.z-.012+z)
    for i in range(n):
        for s in(-1,1): out.append([at((i+s*k*.5)/n*2*math.pi,k) for k in range(K+1)])
    return out
def set_net(o,c,ball):
    for s,P in zip(o.data.splines,net(c,ball)):
        for q,p in zip(s.points,P): q.co=(*p,1)

def crowd_kit(b,rig):
    """six spectators, posed and thinned out, each a mesh that can be repeated"""
    out=[];rnd=random.Random(4);sk=[mat(f'Sk{i}',c,.6) for i,c in enumerate(((.42,.25,.17),(.16,.08,.05),(.55,.36,.26)))];TR=mat('Trousers',(.025,.03,.045),.8);HA=mat('CHair',(.02,.014,.01),.6)
    SH=mat('Shirt',(.5,.5,.5),.85);N=SH.node_tree.nodes;L=SH.node_tree.links;i=N.new('ShaderNodeObjectInfo');r=N.new('ShaderNodeValToRGB');e=r.color_ramp;e.interpolation='CONSTANT'
    cols=[(.7,.7,.66),(.03,.09,.30),(.6,.6,.58),(.02,.02,.03),(.05,.14,.38),(.35,.05,.04),(.75,.73,.68),(.25,.27,.3),(.6,.33,.05)]
    while len(e.elements)<len(cols): e.elements.new(.5)
    for k,c in enumerate(cols): e.elements[k].position=k/len(cols);e.elements[k].color=(*c,1)
    L.new(i.outputs['Random'],r.inputs[0]);L.new(r.outputs[0],N['Principled BSDF'].inputs['Base Color'])
    B={short(x.name):x for x in rig.data.bones};base={t:x.matrix_local.to_3x3() for t,x in B.items()}
    names={g.index:short(g.name) for g in b.vertex_groups if g.name.startswith('mixamo')};bi=b.vertex_groups['body'].index
    sub=[m for m in b.modifiers if m.type=='SUBSURF'];sv=[m.show_viewport for m in sub]
    for m in sub: m.show_viewport=False
    hd=[m for m in b.modifiers if m.type in('PARTICLE_SYSTEM','MASK')];hv=[m.show_viewport for m in hd]
    for m in hd: m.show_viewport=False
    for v in range(6):
        R=dict(base);
        for s,sg in(('Left',1),('Right',-1)):
            up=rnd.choice((150,120,60,20,160)) if v!=2 else 15;a=Matrix.Rotation(-math.radians(up-40)*sg,3,'Y')@Matrix.Rotation(rnd.uniform(-.2,.5),3,'X');c=Matrix.Rotation(-math.radians(rnd.uniform(0,40))*sg,3,'Y')@a
            R[s+'Arm']=a@R[s+'Arm']
            for t in('ForeArm','Hand'): R[s+t]=c@R[s+t]
            for t in B:
                if t.startswith(s+'Hand') and t!=s+'Hand': R[t]=c@R[t]
        apply(rig,R,B['Hips'].head_local.copy());e=b.evaluated_get(bpy.context.evaluated_depsgraph_get());me=bpy.data.meshes.new_from_object(e)
        dom={}
        for x in me.vertices:
            w={names[q.group]:q.weight for q in x.groups if q.group in names};bod=any(q.group==bi for q in x.groups)
            dom[x.index]=max(w,key=w.get) if w and bod else None
        rest=[c.co.z for c in me.vertices];hz=max(z for z,i in zip(rest,range(len(rest))) if dom[i]=='Head')
        F=[];M=[]
        for p in me.polygons:
            d=[dom[i] for i in p.vertices]
            if None in d: continue
            t=d[0];z=p.center.z;k=2 if('Leg' in t or 'Foot' in t or 'Toe' in t or t=='Hips') else 1 if('Spine' in t or 'Shoulder' in t or t.endswith('Arm') and 'Fore' not in t or t.endswith('ForeArm') and v%2) else 0
            if t=='Head' and (z>hz-.09 or (p.center.y>B['Head'].head_local.y+.03 and z>hz-.2)): k=3
            F.append(list(p.vertices));M.append(k)
        ids=sorted({i for f in F for i in f});at={i:k for k,i in enumerate(ids)};n=bpy.data.meshes.new(f'Fan{v}');n.from_pydata([me.vertices[i].co*(1.06 if dom[i] not in('Head',) else 1) for i in ids],[],[[at[i] for i in f] for f in F])
        for m in(sk[v%3],SH,TR,HA): n.materials.append(m)
        for p,k in zip(n.polygons,M): p.material_index=k;p.use_smooth=True
        o=bpy.data.objects.new('tmp',n);bpy.context.scene.collection.objects.link(o);dm=o.modifiers.new('d','DECIMATE');dm.ratio=.16;q=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o);out.append(q)
    for m,s in list(zip(sub,sv))+list(zip(hd,hv)): m.show_viewport=s
    return out

def stands(c,fans,seed=3):
    r=random.Random(seed);S=mat('Seat',(.02,.045,.11),.6);ST=mat('Step',(.05,.05,.055),.8);RB=mat('Ribbon',tex=T+'ribbon.png',emit=2.4,scale=(1,1));K=mat('Hall',(.012,.013,.017),.9)
    def bank(o,right,back,length,rows,z0=.0,dense=.93,gap=0):
        for k in range(rows):
            y=k*.86;z=z0+.12+k*.42+(1.6 if k>=11 else 0);yy=y+(1.8 if k>=11 else 0);a=o+back*yy;m=Matrix((right,back,Vector((0,0,1)))).transposed().to_4x4()
            b=box(a+Vector((0,0,z/2)),(1,1,1),ST);b.matrix_world=Matrix.Translation(a+Vector((0,0,z/2)))@m@Matrix.Diagonal((length,.86,z,1))
            n=int(length/.56)
            for i in range(n):
                x=(i+.5)/n*length-length/2
                if abs((x+400)%9-4.5)<.6 or r.random()>dense: continue
                f=bpy.data.objects.new('Fan',r.choice(fans));bpy.context.scene.collection.objects.link(f);s=r.uniform(.80,.95);dz=0 if r.random()<.72 else -.38
                f.matrix_world=Matrix.Translation(a+right*(x+r.uniform(-.08,.08))+Vector((0,0,z+dz)))@m@Matrix.Rotation(r.uniform(-.35,.35),4,'Z')@Matrix.Scale(s,4)
            if k==10:
                p=a+back*1.3+Vector((0,0,z+.35));quad([p-right*length/2,p+right*length/2,p+right*length/2+Vector((0,0,.85)),p-right*length/2+Vector((0,0,.85))],RB,((0,0),(length/30,0),(length/30,1),(0,1)))
    X,Y=Vector((1,0,0)),Vector((0,1,0))
    bank(c*1+Vector((0,30.5,-c.z)),X,Y,30,19);bank(Vector((c.x-11.5,c.y+13,0)),-Y*-1,-X,30,17);bank(Vector((c.x+11.5,c.y+13,0)),-Y,X,30,17)
    box((c.x,c.y+56,12),(110,.3,30),K);box((c.x-38,c.y+15,12),(.3,90,30),K);box((c.x+38,c.y+15,12),(.3,90,30),K);box((c.x,c.y+15,19),(110,110,.3),K)

def court(c):
    W=mat('Court',(.5,.3,.15),.2,tex=T+'wood_floor_d.jpg',nor=T+'wood_floor_n.jpg',scale=(12,20),ns=.12);q=W.node_tree.nodes['Principled BSDF'];q.inputs['Coat Weight'].default_value=.6;q.inputs['Coat Roughness'].default_value=.07
    N=W.node_tree.nodes;L=W.node_tree.links;i=[n for n in N if n.type=='TEX_IMAGE'][0];h=N.new('ShaderNodeHueSaturation');h.inputs['Value'].default_value=1.25;h.inputs['Saturation'].default_value=.95;L.new(i.outputs[0],h.inputs['Color']);L.new(h.outputs[0],q.inputs['Base Color'])
    y0=c.y-1.575;x=c.x;P=mat('Paint',(.03,.085,.26),.22);LN=mat('Line',(.82,.81,.77),.25)
    quad([(x-11,y0-3.4,0),(x+11,y0-3.4,0),(x+11,y0+31,0),(x-11,y0+31,0)],W,name='Court');quad([(x-30,y0-30,-.01),(x+30,y0-30,-.01),(x+30,y0+60,-.01),(x-30,y0+60,-.01)],mat('Apron',(.02,.03,.05),.5))
    def ln(a,b,w=.05):
        a,b=Vector((*a,.002)),Vector((*b,.002));n=(b-a).normalized().cross(Vector((0,0,1)))*w/2;quad([a-n,b-n,b+n,a+n],LN)
    quad([(x-2.44,y0,.001),(x+2.44,y0,.001),(x+2.44,y0+5.8,.001),(x-2.44,y0+5.8,.001)],P);quad([(x-11,y0-3.4,.0005),(x+11,y0-3.4,.0005),(x+11,y0,.0005),(x-11,y0,.0005)],P)
    ln((x-7.6,y0),(x+7.6,y0));ln((x-7.6,y0),(x-7.6,y0+28.6));ln((x+7.6,y0),(x+7.6,y0+28.6));ln((x-7.6,y0+14.3),(x+7.6,y0+14.3));ln((x-2.44,y0+5.8),(x+2.44,y0+5.8))
    arc=[(x+7.24*math.cos(a),c.y+7.24*math.sin(a)) for a in[math.radians(12+i*156/60) for i in range(61)]]
    for a,b in zip(arc,arc[1:]): ln(a,b)
    ft=[(x+1.83*math.cos(a),y0+5.8+1.83*math.sin(a)) for a in[i/40*2*math.pi for i in range(41)]]
    for a,b in zip(ft,ft[1:]): ln(a,b)

def lights(c):
    sc=bpy.context.scene
    def area(p,at,e,s,col,name='L'):
        l=bpy.data.lights.new(name,'AREA');l.energy=e;l.size=s;l.color=col;o=bpy.data.objects.new(name,l);o.location=p;o.rotation_euler=(Vector(at)-Vector(p)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o);o.visible_camera=False;return o
    b=c+Vector((0,.7,-.9))
    area(c+Vector((-5.5,8.5,6.5)),b,2600,1.0,(.82,.90,1),'RimL');area(c+Vector((6,8,6.5)),b,2100,1.0,(1,.93,.82),'RimR')
    area(c+Vector((3.4,-5.5,5.5)),b,620,1.8,(1,.95,.88),'Key');area(c+Vector((-4,-5,2.0)),b,110,3,(.7,.82,1),'Fill')
    for y in(6,13,20): area((c.x,c.y+y,14),(c.x,c.y+y,0),2600,7,(1,.97,.92),'Court')
    for s in(-1,1): area((c.x+s*8,c.y+14,13),(c.x+s*18,c.y+14,3),1500,8,(.75,.85,1),'Crowd')
    area((c.x,c.y+24,13),(c.x,c.y+38,3),1900,9,(.75,.85,1),'CrowdEnd')
    E=mat('Lamp',(1,.97,.9),emit=60);K=mat('Truss',(.03,.03,.035),.5)
    for y in(9,15,21,27):
        box((c.x,c.y+y,14.6),(24,.12,.12),K)
        for i in range(-6,7):
            if i==0: continue
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.16,segments=10,ring_count=6,location=(c.x+i*1.8,c.y+y,14.4));put(bpy.context.object,E)
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.02,.025,.04,1);w.node_tree.nodes['Background'].inputs[1].default_value=.6
