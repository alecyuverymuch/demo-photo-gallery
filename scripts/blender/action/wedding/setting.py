"""Sky, lawn, trees, marquee, lights, bouquet and confetti."""
import bpy, math, os, numpy as np
from mathutils import Vector, Matrix, Euler
from cast import *; from wmat import *; from flowers import rose, fm
D=os.path.dirname(os.path.abspath(__file__)); CY=CAM[1]
def link(o): bpy.context.scene.collection.objects.link(o); return o
def mesh(name,v,f,m,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata(np.asarray(v,float).tolist(),[],[tuple(map(int,q)) for q in f]); 
    for x in(m if isinstance(m,list) else [m]): me.materials.append(x)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return link(bpy.data.objects.new(name,me))
def tube(P,r,m,name='tube'):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=2
    for L in P:
        s=c.splines.new('POLY'); s.points.add(len(L)-1)
        for q,p in zip(s.points,L): q.co=(*p,1)
    c.materials.append(m); return link(bpy.data.objects.new(name,c))
SX=lambda s,y:at(s,y)
def sky(strength=1.):
    w=bpy.data.worlds.new('Sky'); bpy.context.scene.world=w; w.use_nodes=True; N=w.node_tree.nodes; L=w.node_tree.links; e=N.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(D+'/dl/ph/sky2.exr'); t=N.new('ShaderNodeTexCoord'); m=N.new('ShaderNodeMapping'); m.inputs['Rotation'].default_value[2]=math.radians(217.1); L.new(t.outputs['Generated'],m.inputs[0]); L.new(m.outputs[0],e.inputs[0]); L.new(e.outputs[0],N['Background'].inputs[0]); N['Background'].inputs[1].default_value=strength
def lawn(rng):
    g=surface(mat('Soil',(.045,.055,.018),.9),30,.01,.09,'Object',.3); mesh('soil',[(-80,CY-6,0),(80,CY-6,0),(80,75,0),(-80,75,0)],[(0,1,2,3)],g)
    m=bpy.data.materials.new('Blade'); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; q=N['Principled BSDF']; a=N.new('ShaderNodeAttribute'); a.attribute_name='tone'; oi=N.new('ShaderNodeObjectInfo'); r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(.040,.085,.014,1); r.color_ramp.elements[1].color=(.20,.23,.055,1); e=r.color_ramp.elements.new(.6); e.color=(.085,.15,.026,1); L.new(a.outputs['Fac'],r.inputs[0]); L.new(r.outputs[0],q.inputs['Base Color']); q.inputs['Roughness'].default_value=.42; q.inputs['Specular IOR Level'].default_value=.35; tc=N.new('ShaderNodeTexCoord'); nz_=N.new('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value=55; L.new(tc.outputs['Object'],nz_.inputs[0]); L.new(rng_(N,L,nz_.outputs[0],.26,.62,.3,.7),q.inputs['Roughness']); wv=N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value=900; L.new(tc.outputs['Object'],wv.inputs[0]); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.0003; L.new(wv.outputs[1],bp.inputs['Height']); L.new(bp.outputs[0],q.inputs['Normal'])
    tr=N.new('ShaderNodeBsdfTranslucent'); hs=N.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value=.478; hs.inputs['Saturation'].default_value=.90; hs.inputs['Value'].default_value=1.75; L.new(r.outputs[0],hs.inputs['Color']); L.new(hs.outputs[0],tr.inputs[0]); mx=N.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.52; L.new(q.outputs[0],mx.inputs[1]); L.new(tr.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],N['Material Output'].inputs[0])
    def patch(n,size,hm,wd,name):
        x=rng.uniform(-size/2,size/2,(n,2)); cl=.5+.5*np.sin(x[:,0]*5.3/size*6.28/5+1)*np.sin(x[:,1]*4.1/size*6.28/4); h=rng.lognormal(0,.28,n)*hm*(.8+.4*cl); a=rng.uniform(0,6.283,n); d=np.stack([np.cos(a),np.sin(a),0*a],1); w=np.stack([-np.sin(a),np.cos(a),0*a],1)*wd*rng.uniform(.7,1.3,n)[:,None]; b=rng.uniform(.1,.9,n)[:,None]*h[:,None]; o=np.stack([x[:,0],x[:,1],0*a],1); V=[]
        for t,k in((0,1.),(.4,.95),(.75,.65)): c=o+d*b*t*t+np.array([0,0,1.])*h[:,None]*(t-.18*t*t*(b/h[:,None])); V+=[c-w*k,c+w*k]
        V.append(o+d*b+np.array([0,0,1.])*h[:,None]*.86); V=np.stack(V,1); i=np.arange(n)[:,None]*7; F=np.concatenate([i+np.array([[0,1,3]]),i+np.array([[0,3,2]]),i+np.array([[2,3,5]]),i+np.array([[2,5,4]]),i+np.array([[4,5,6]])],1).reshape(-1)
        me=bpy.data.meshes.new(name); me.vertices.add(n*7); me.vertices.foreach_set('co',V.astype('f4').ravel()); me.loops.add(len(F)); me.loops.foreach_set('vertex_index',F.astype('i4')); me.polygons.add(len(F)//3); me.polygons.foreach_set('loop_start',np.arange(0,len(F),3,dtype='i4')); me.update(); at_=me.attributes.new('tone','FLOAT','POINT'); tn=np.clip(rng.beta(2,2.6,n)+(rng.random(n)<.05)*.5,0,1); at_.data.foreach_set('value',np.repeat(tn,7).astype('f4')); me.materials.append(m); return me
    near=[patch(9500,.8,.052,.0014,'near%d'%i) for i in range(5)]; far=[patch(9000,2.4,.062,.0034,'far%d'%i) for i in range(3)]; vf=[patch(9000,8.,.10,.011,'vfar%d'%i) for i in range(2)]; k=0
    def lay(L,s,y0,y1):
        nonlocal k
        for y in np.arange(y0,y1,s):
            hw=.72*(y-CY+s)+s
            for x in np.arange(-hw,hw,s): o=link(bpy.data.objects.new('g',L[rng.integers(len(L))])); o.location=(CAM[0]+x+rng.uniform(-.04,.04)*s,y,0); o.rotation_euler=(0,0,rng.integers(4)*1.5708+rng.uniform(-.1,.1)); z=rng.uniform(.85,1.2); o.scale=(1.16,1.16,z); k+=1
    lay(near,.8,CY+.5,3.2); lay(far,2.4,4.0,20); lay(vf,8.,22,66); print('grass tiles',k)
    # a few daisies
    w=mat('DaisyW',(.85,.84,.80),.6); yl=mat('DaisyY',(.75,.45,.03),.6); st=mat('Stem',(.08,.16,.03),.6); V=[];F=[];mi=[]; n=11
    for i in range(n):
        a=i/n*6.283; c,s=math.cos(a),math.sin(a); b=len(V); V+=[(c*.003-s*.0012,s*.003+c*.0012,0),(c*.011-s*.0022,s*.011+c*.0022,.002),(c*.012+s*.0022,s*.012-c*.0022,.002),(c*.003+s*.0012,s*.003-c*.0012,0)]; F.append((b,b+1,b+2,b+3)); mi.append(0)
    b=len(V); V+=[(math.cos(a)*.0036,math.sin(a)*.0036,.0014) for a in np.arange(8)*.785]+[(0,0,.0035)]; F+=[(b+i,b+(i+1)%8,b+8) for i in range(8)]; mi+=[1]*8
    me=mesh('daisy',V,F,[w,yl]).data; me.polygons.foreach_set('material_index',mi); bpy.data.objects.remove(bpy.data.objects['daisy'])
    for i in range(150):
        y=CY+1.0+9*rng.random()**1.3; x=CAM[0]+rng.uniform(-.7,.7)*(y-CY); h=rng.uniform(.05,.085); o=link(bpy.data.objects.new('dz',me)); o.location=(x,y,h); o.rotation_euler=(rng.uniform(-.5,.5),rng.uniform(-.5,.5),rng.uniform(0,6)); s=rng.uniform(.9,1.3); o.scale=(s,s,s)
def trees(rng):
    with bpy.data.libraries.load(D+'/dl/tree/jacaranda.blend') as (f,t): t.objects=['jacaranda_tree_LOD1']
    T=t.objects[0]; T.data.update()
    for m in T.data.materials:
        if 'leaves' in m.name and 0: pass
    for s,y,k in((-.06,40,.62),(.045,47,.60),(.125,58,.55),(.40,56,.60),(.47,44,.50),(.56,52,.62),(.66,60,.7),(.75,46,.55),(.86,54,.72),(.97,44,.62),(1.06,50,.7),(.19,75,.45),(.335,78,.45)):
        o=link(bpy.data.objects.new('tree',T.data)); o.location=(SX(s,y),y,-.1); o.rotation_euler=(0,0,rng.uniform(0,6.28)); k*=rng.uniform(.9,1.1); o.scale=(k,k,k*rng.uniform(.85,1.0))
def lights_marquee(rng):
    wood=mat('Pole',(.22,.12,.055),.55); rope=mat('Rope',(.55,.48,.36),.9); canvas=cloth_mat('Canvas',None,(.86,.80,.69),.80,.1,.45,1.,attr=None,fab='hessian_230',size=.5,wr=.3,glow=1.1)
    G=bpy.data.objects.new('marquee',None); link(G); mine=[]
    nx,ny=96,44; W,Hh=6.4,3.4; pk=(-3.4,0,3.4); V=[];F=[]
    def top(x,y):
        ex=max(0,abs(x)-W+1.6)/1.6; z=2.55+.35*(1-(y/Hh)**2)*(1-ex*ex)
        for a in pk: r=math.hypot((x-a)/1.0,y/1.02); z+=1.75*math.exp(-r/.95)*(1 if 1 else 0)
        sc=min(W-abs(x),Hh-abs(y)); 
        return z
    for j in range(ny+1):
        for i in range(nx+1): x=-W+2*W*i/nx; y=-Hh+2*Hh*j/ny; V.append((x,y,top(x,y)))
    F=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]; mine.append(mesh('roof',V,F,canvas))
    V=[];F=[]                                              # scalloped edge all round
    P=[(-W+2*W*i/120,-Hh) for i in range(121)]+[(W,-Hh+2*Hh*i/64) for i in range(65)]+[(W-2*W*i/120,Hh) for i in range(121)]+[(-W,Hh-2*Hh*i/64) for i in range(65)]
    for i,(x,y) in enumerate(P): z=top(x,y); V+=[(x,y,z+.01),(x*1.004,y*1.004,z-.12),(x*1.006,y*1.006,z-.17-.10*abs(math.sin(i*math.pi/10)))]
    for i in range(len(P)-1): F+=[(3*i,3*i+3,3*i+4,3*i+1),(3*i+1,3*i+4,3*i+5,3*i+2)]
    mine.append(mesh('valance',V,F,canvas)); ps=[(x,y) for x in(-W,-W/3*1.02,W/3*1.02,W) for y in(-Hh,Hh)]
    mine.append(tube([[(x,y,0),(x,y,top(x,y))] for x,y in ps],.04,wood,'poles')); mine.append(tube([[(a,0,0),(a,0,top(a,0)+.12)] for a in pk],.055,wood,'masts')); mine.append(tube([[(x,y,top(x,y)-.02),(x+math.copysign(1.3,x)*(abs(x)==W),y+math.copysign(1.5,y),0)] for x,y in ps],.008,rope,'guys'))
    linen=cloth_mat('Linen',None,(.84,.80,.73),.75,.2,.18,1.,attr=None,fab='rough_linen',wr=.4); gold=mat('Chair',(.50,.33,.14),.35); glass=mat('Glow',(1,.72,.38),.4,Emission_Color=(1,.62,.28,1),Emission_Strength=14.)
    leaf=fm((.10,.17,.07)); 
    for x,y in((-4.4,-1.5),(-1.5,.9),(1.4,-1.4),(4.4,.7)):
        n=64; a=np.arange(n)/n*6.283; V=[np.stack([np.cos(a)*r,np.sin(a)*r,np.full(n,z)],1) for r,z in((.02,.76),(.88,.76),(.905,.74),(.92+.0,.5),(.95,.02))]; V[3]+=np.stack([np.cos(a),np.sin(a),0*a],1)*(.03*np.sin(12*a))[:,None]; V[4]+=np.stack([np.cos(a),np.sin(a),0*a],1)*(.07*np.sin(12*a))[:,None]; V=np.concatenate(V)+np.array([x,y,0]); mine.append(mesh('table',V,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(4) for i in range(n)],linen))
        for q in range(9): f=rose(.05,[(.80,.52,.50),(.86,.78,.70),(.75,.42,.36)][q%3],rng,'cen',layers=((3,.2,1,.05),(5,.6,.9,.45),(6,.95,.65,1.0))); f.location=(x+rng.normal(0,.09),y+rng.normal(0,.09),.86+rng.uniform(0,.10)); f.rotation_euler=(rng.uniform(-.7,.7),rng.uniform(-.7,.7),0); mine.append(f)
        L=[]
        for k in range(7):
            a=k/7*6.283+.3; ca,sa=math.cos(a),math.sin(a); T=lambda u,v,z:(x+ca*(1.12+u)-sa*v,y+sa*(1.12+u)+ca*v,z)
            L+=[[T(0,-.19,0),T(0,-.19,.45)],[T(0,.19,0),T(0,.19,.45)],[T(.38,-.18,0),T(.38,-.17,.45),T(.44,-.16,.92)],[T(.38,.18,0),T(.38,.17,.45),T(.44,.16,.92)],[T(.44,-.16,.92),T(.44,.16,.92)],[T(.42,-.17,.72),T(.42,.17,.72)],[T(0,-.19,.45),T(0,.19,.45),T(.38,.17,.45),T(.38,-.17,.45),T(0,-.19,.45)]]+[[T(.40,v,.47),T(.44,v,.92)] for v in(-.08,0,.08)]
        mine.append(tube(L,.011,gold,'chairs')); 
        for k in range(4): bpy.ops.mesh.primitive_uv_sphere_add(radius=.028,segments=10,ring_count=6,location=(x+.33*math.cos(k*1.57),y+.33*math.sin(k*1.57),.82)); o=bpy.context.object; o.data.materials.append(glass); mine.append(o)
    G.location=(SX(.875,15.),15.,0); G.rotation_euler=(0,0,math.radians(-10))
    for o in mine: o.parent=G
    bpy.context.view_layer.update(); TM=G.matrix_world
    # festoon lights
    wire=mat('Wire',(.02,.018,.016),.6); bulb=mat('Bulb',(1,.75,.42),.2,Emission_Color=(1,.60,.25,1),Emission_Strength=30.); cap=mat('Cap',(.03,.03,.03),.4)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.03,segments=16,ring_count=10); B=bpy.context.object.data; B.materials.append(bulb)
    for v in B.vertices: v.co.z*=1.25 if v.co.z<0 else 1.
    bpy.data.objects.remove(bpy.context.object); bpy.ops.mesh.primitive_cylinder_add(radius=.013,depth=.05,vertices=10); CP=bpy.context.object.data; CP.materials.append(cap); bpy.data.objects.remove(bpy.context.object)
    posts={'a':(SX(-.03,4.6),4.6,3.75),'b':(SX(.765,4.4),4.4,3.55),'c':(SX(.70,11.),11.,3.6)}
    tube([[(x,y,0),(x+.02,y,z+.06)] for x,y,z in posts.values()],.042,wood,'posts')
    def cable(a,b,sag,n):
        a,b=Vector(a),Vector(b); Q=[a.lerp(b,i/n)-Vector((0,0,4*sag*(i/n)*(1-i/n))) for i in range(n+1)]; tube([[tuple(q) for q in Q]],.0055,wire,'cable')
        for q in Q[1:-1]:
            for me,z in((CP,-.028),(B,-.078)): o=link(bpy.data.objects.new('bulb',me)); o.location=q+Vector((0,0,z)); o.rotation_euler=(rng.uniform(-.12,.12),rng.uniform(-.12,.12),0)
    cable(posts['a'],posts['b'],.42,34); cable(posts['b'],TM@Vector((-W,-Hh,2.6)),.16,15); cable(posts['c'],TM@Vector((-3.4,0,4.6)),.3,14); cable(posts['a'],(SX(-.1,14.),14.,4.),.3,16); cable(posts['c'],(SX(.30,20.),20.,4.2),.5,24)
KR=P[BRIDE].O+.05
def handtip(t,i,s): J=joints(t)[i]; return J['hand'][s]+J['hdir'][s]*.07
def bouquet(rng,t=TP):
    b0=handtip(KR,BRIDE,1); v=V(.18,-.95,2.75); u=t-KR; td=(v[2]+math.sqrt(v[2]**2+2*G*(b0[2]-.11)))/G; c=handtip(t,BRIDE,1) if u<0 else b0+v*min(u,td)-V(0,0,G*min(u,td)**2/2)+(V(0,-.12,0)*(1-math.exp(-4*(u-td))) if u>td else 0); print('bouquet at',c.round(2)); E_=bpy.data.objects.new('bouquet',None); link(E_)
    pal=[(.88,.80,.72),(.83,.55,.52),(.90,.70,.60),(.62,.20,.24),(.93,.89,.82)]; pts=[]; n=26; k=[]
    for i in range(n):
        z=1-(i+.5)/n*.95; r=math.sqrt(1-z*z); a=i*2.39996; d=np.array([r*math.cos(a),r*math.sin(a),z]); f=rose([.034,.028,.031,.024][i%4],pal[int(rng.integers(5))],rng,'bq'); f.location=d*np.array([.105,.105,.08])+np.array([0,0,.02]); f.rotation_euler=Vector(d*np.array([1,1,1.3])).to_track_quat('Z','Y').to_euler(); f.parent=E_
    lf=cloth_mat('Leaf',None,(.075,.13,.05),.42,.1,.42,1.,180,attr=None,wr=.3,glow=2.2); V_=[];F=[]
    for i in range(46):
        a=rng.uniform(0,6.28); el=rng.uniform(-.35,.75); d=np.array([math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el)]); s=nz(np.cross(d,[0,0,1.])); up=np.cross(s,d); L=rng.uniform(.05,.085); w=L*.23; o=d*np.array([.085,.085,.06]); b=len(V_)
        for q in range(6): t_=q/5; ww=w*math.sin(math.pi*min(1,t_*.93+.06))**.8; c_=o+d*L*t_+up*(.012*math.sin(t_*3)-.02*t_*t_); V_+=[c_-s*ww+up*.004,c_,c_+s*ww+up*.004]
        F+=[(b+3*q+j,b+3*q+j+1,b+3*q+j+4,b+3*q+j+3) for q in range(5) for j in range(2)]
    o=mesh('leaves',V_,F,lf); o.parent=E_; st=mat('Stems',(.10,.17,.06),.5); o=tube([[tuple(np.array([math.cos(a)*.05*r,math.sin(a)*.05*r,.0])),tuple(np.array([math.cos(a)*.012,math.sin(a)*.012,-.09])),tuple(np.array([-math.cos(a)*.03*r,-math.sin(a)*.03*r,-.21-.02*r]))] for a,r in zip(rng.uniform(0,6.28,22),rng.uniform(.3,1,22))],.0024,st,'stems'); o.parent=E_
    rb=cloth_mat('Ribbon',None,(.90,.84,.76),.32,.3,.3,1.,attr=None,fab='crepe_satin'); n=20; a=np.arange(n)/n*6.283; V_=np.concatenate([np.stack([np.cos(a)*r,np.sin(a)*r,np.full(n,z)],1) for r,z in((.021,-.055),(.019,-.075),(.0185,-.095),(.020,-.118))]); o=mesh('wrap',V_,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(3) for i in range(n)],rb); o.parent=E_
    for s in(-1,1,.4):
        q=np.linspace(0,1,24); L=.34+.05*s; c_=np.stack([.02*s+.09*s*q+.02*np.sin(q*9+s),-.02-.05*q+.02*np.cos(q*8),-.07-L*q*.55+.10*q*q+.012*np.sin(q*13)],1); n_=np.stack([np.cos(q*5+s),np.sin(q*5+s),0*q],1)*.008; V_=np.concatenate([np.stack([c_[i]-n_[i],c_[i]+n_[i]]) for i in range(24)]); o=mesh('tail',V_,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(23)],rb); o.parent=E_
    E_.location=c; E_.rotation_euler=(.75+2.2*(min(t,KR+td)-TP),.35+.8*(min(t,KR+td)-TP),.4); E_.scale=(1.05,)*3
PAPER={}
def papers(rng):
    """every piece of confetti: where it is at each moment, how it turns, its size and colour. Drawn once, so pieces keep their path"""
    B=[]
    for i,s,n in((0,0,120),(0,1,60),(1,0,90),(4,1,70),(5,0,80),(6,1,110),(7,0,60),(7,1,110)):
        t0=P[i].O-.05+.05*rng.random(); o=handtip(t0,i,s); hv=(handtip(t0+.015,i,s)-handtip(t0-.015,i,s))/.03
        B.append((t0,np.repeat(o[None],n,0)+rng.normal(0,.03,(n,3)),V(0,-.35,4.4)+hv*.3+rng.normal(0,1,(n,3))*V(1.9,1.3,1.9),rng.uniform(1.1,2.3,n)[:,None]))
    n=1500; y=rng.uniform(-.9,1.6,n); s=rng.beta(1.3,1.5,n)*.92-.06; A=np.stack([np.array([SX(a,b) for a,b in zip(s,y)]),y,1.0+4.0*rng.beta(1.9,1.3,n)],1)              # thrown a moment earlier by people outside the frame
    n=12; y=rng.uniform(CY+1.1,CY+2.8,n); s=rng.uniform(.74,1.03,n); A=np.concatenate([A,np.stack([np.array([SX(a,b) for a,b in zip(s,y)]),y,1.+(y-CY)*rng.uniform(.0,.36,n)],1)])   # close to the lens, out of focus
    PAPER.update(B=B,A=A,fall=rng.uniform(.75,1.45,len(A)),ph=rng.uniform(0,6.28,(len(A),2)),w=rng.uniform(4,8,len(A))); N=len(A)+sum(len(b[1]) for b in B)
    PAPER.update(e=rng.uniform(0,6.28,(N,3)),spin=rng.normal(0,5.,(N,3)),sz=rng.uniform(.0085,.0150,N),cu=rng.uniform(0,.9,N),rd=rng.random(N)<.45,col=rng.integers(6,size=N))
    X,_=where(TP); cam=V(CAM[0],CY,1.); ok=np.ones(len(X),bool); Q=(X-cam)/np.maximum(.05,X[:,1:2]-CY)
    for J in joints(TP): h=(J['Hd']-cam)/(J['Hd'][1]-CY); d=np.hypot(Q[:,0]-h[0],(Q[:,2]-h[2])*.8); ok&=~((d<.030)&(X[:,1]<J['Hd'][1]))      # keep faces clear at the frozen frame
    PAPER['ok']=ok
def where(t):
    X=[];S=[]
    for t0,x,v,vt in PAPER['B']:
        x=x.copy();v=v.copy()
        for _ in range(int(max(0,t-t0)*HZ)): v=v+(V(0,0,-G)-G*v*np.linalg.norm(v,axis=1,keepdims=True)/vt**2)/HZ; x=x+v/HZ
        X.append(x);S.append(np.full(len(x),t>t0))
    A=PAPER['A'];d=t-TP;ph,w=PAPER['ph'],PAPER['w'];q=A.copy();q[:,2]-=PAPER['fall']*d
    for k,a in((0,.045),(1,.03)): q[:,k]+=a*(np.sin(w*d+ph[:,k])-np.sin(ph[:,k]))
    X=np.concatenate([q]+X);S=np.concatenate([np.ones(len(q),bool)]+S);low=X[:,2]<.05;X[low,2]=.05;return X,S
def confetti(rng,t=TP):
    if not PAPER: papers(rng)
    X,S=where(t); S&=PAPER['ok']; still=X[:,2]<=.0501
    C=[(.88,.80,.70),(.80,.38,.40),(.82,.50,.14),(.72,.70,.84),(.62,.72,.60),(.88,.72,.62)]; M_=[bpy.data.materials.get('Paper%d'%i) or cloth_mat('Paper%d'%i,None,c,.58,0,.5,1.,900,attr=None,glow=1.35) for i,c in enumerate(C)]; V_=[];F=[];mi=[]
    for n in np.flatnonzero(S):
        x=X[n]; R=np.array(Euler(PAPER['e'][n]+PAPER['spin'][n]*(0 if still[n] else t-TP)).to_matrix()); sz,cu=PAPER['sz'][n],PAPER['cu'][n]; b=len(V_)
        if PAPER['rd'][n]: # petal or round
            for r_ in(0,.55,1.):
                for a in np.arange(8)*.7854: q=np.array([r_*math.cos(a)*1.0,r_*math.sin(a)*.8,0]); q[2]=cu*.5*(q[0]**2); V_.append(x+R@(q*sz))
            F+=[(b+8*j+i,b+8*j+(i+1)%8,b+8*(j+1)+(i+1)%8,b+8*(j+1)+i) for j in range(2) for i in range(8)]; k=16
        else:
            for i in range(5): u=i/2-1; V_+=[x+R@(np.array([u,-.6,cu*.6*u*u])*sz),x+R@(np.array([u,.6,cu*.6*u*u])*sz)]
            F+=[(b+2*i,b+2*i+1,b+2*i+3,b+2*i+2) for i in range(4)]; k=4
        mi+=[int(PAPER['col'][n])]*k
    o=mesh('confetti',V_,F,M_); o.data.polygons.foreach_set('material_index',mi); print('confetti',int(S.sum()))
