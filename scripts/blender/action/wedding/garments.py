"""Clothes: CC0 suits and dresses from the MakeHuman packs, plus vests and the wedding dress made here."""
import bpy,os,json,math,numpy as np
from mathutils import Vector
from bl_ext.user_default.mpfb.services.humanservice import HumanService as HS
from wmat import *
from rigpose import short
ramp=lambda z,a,c:max(0.,min(1.,(z-a)/(c-a)))
def cut(b,rig,name,keep,co,shift):
    """a new object from the suit faces of the base mesh whose corners all pass keep()"""
    me=b.data; names={g.index:g.name for g in b.vertex_groups}; dom={};W={}
    for v in me.vertices:
        w={names[q.group]:q.weight for q in v.groups}
        if 'helper-tights' in w:
            W[v.index]={k:x for k,x in w.items() if k.startswith('mixamo')}
            if W[v.index]: dom[v.index]=short(max(W[v.index],key=W[v.index].get))
    F=[list(q.vertices) for q in me.polygons if all(i in dom and keep(co[i],dom[i]) for i in q.vertices)]
    ids=sorted({i for f in F for i in f}); at={i:k for k,i in enumerate(ids)}; N={i:Vector() for i in ids}
    for f in F:
        n=(co[f[1]]-co[f[0]]).cross(co[f[-1]]-co[f[0]])
        for i in f: N[i]+=n
    m=bpy.data.meshes.new(name); m.from_pydata([co[i]+shift(co[i],N[i].normalized(),dom[i]) for i in ids],[],[[at[i] for i in f] for f in F]); m.update()
    o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o); o.parent=rig
    for i in ids:
        for k,x in W[i].items(): (o.vertex_groups.get(k) or o.vertex_groups.new(name=k)).add([at[i]],x,'REPLACE')
    return o
def cloth(o,rig,pin,fine=0,mass=.2,stiff=10,bend=.3,drag=1.,quality=6,thick=.003,soft=1,dist=.005,shrink=0):
    g=o.vertex_groups.new(name='pin')
    for v in o.data.vertices: g.add([v.index],pin(v.co),'REPLACE')
    if fine:
        s=o.modifiers.new('fine','SUBSURF'); s.levels=s.render_levels=fine; k=[m.name for m in o.modifiers].index('fine'); 
        if any(m.type=='ARMATURE' for m in o.modifiers): o.modifiers.move(k,0)
    if not any(m.type=='ARMATURE' for m in o.modifiers): o.modifiers.new('rig','ARMATURE').object=rig
    c=o.modifiers.new('cloth','CLOTH'); S=c.settings; S.quality=quality; S.mass=mass; S.air_damping=drag; S.tension_stiffness=S.compression_stiffness=stiff; S.shear_stiffness=stiff*.5; S.bending_stiffness=bend
    S.vertex_group_mass='pin'; S.pin_stiffness=1; c.collision_settings.distance_min=dist; c.collision_settings.collision_quality=3; c.collision_settings.use_self_collision=False
    if thick: t=o.modifiers.new('thick','SOLIDIFY'); t.thickness=thick; t.offset=1
    if soft: s=o.modifiers.new('soft','SUBSURF'); s.levels=0; s.render_levels=soft
    return o
def asset(b,DATA,n,name): o=HS.add_mhclo_asset(DATA+f'clothes/{n}/{n}.mhclo',b,asset_type='Clothes',subdiv_levels=0,material_type='MAKESKIN'); o.name=name; return o
def relax(o):
    """spreads the stretch at armpits and crotch over the cloth around it"""
    m=o.modifiers.new('relax','CORRECTIVE_SMOOTH'); m.factor=.6; m.iterations=14; m.use_pin_boundary=True
def setm(o,m): o.data.materials.clear(); o.data.materials.append(m)
def ntex(d):
    L=[f for f in os.listdir(d) if any(w in f.lower() for w in('norm','nrm')) and f.lower().endswith(('png','jpg'))]; return d+'/'+L[0] if L else None
def wear(p,b,rig,co,R,DATA,out,rng):
    z=lambda n:R.h(n)[2]; hip=z('LeftUpLeg'); knee=z('LeftLeg'); neck=z('Neck'); arm=R.h('LeftArm'); waist=hip+.16*(neck-knee)/1.
    limb=('LeftForeArm','RightForeArm','LeftHand','RightHand','LeftHandThumb1','RightHandThumb1','Head')
    C=cut(b,rig,'Collide',lambda c,d:c.z>.1 and d not in limb,co,lambda c,n,d:n*-.004); C.modifiers.new('rig','ARMATURE').object=rig; C.modifiers.new('hit','COLLISION'); C.collision.thickness_outer=.006; C.collision.thickness_inner=.03; C.collision.cloth_friction=4; C.hide_render=True
    s=asset(b,DATA,p.shoes,p.name+'_shoes'); s.modifiers.new('soft','SUBSURF').render_levels=1; f=diffuse(s)
    setm(s,cloth_mat(p.name+'_shoes',f,getattr(p,'shoecol',None),.35 if not p.fem else .45,0,0,.7 if not p.fem else 1.,0))
    if hasattr(p,'suit'):
        o=asset(b,DATA,p.suit,p.name+'_suit'); d=DATA+'clothes/'+p.suit; f=diffuse(o); setm(o,cloth_mat(p.name+'_suit',f,None,.70,.35,0,1.,nor=ntex(d),wr=.55,fab='poly_wool_herringbone' if p.name=='groom' else 'terlenka',depth=.002)); relax(o); o.modifiers.new('soft','SUBSURF').render_levels=1; out.append(o)
    if hasattr(p,'dress'):
        o=asset(b,DATA,p.dress,p.name+'_dress'); d=DATA+'clothes/'+p.dress; f=diffuse(o); setm(o,cloth_mat(p.name+'_dress',f,p.hue,.62,.35,.36,1.,nor=ntex(d),wr=.3,fab='crepe_georgette',depth=.0015,glow=1.7))
        fl_=json.loads(os.environ.get('SKIRT','{}')) or (dict(bend=.4,drag=.9,web=1) if p.name=='peach' else {}); cloth(o,rig,lambda c:ramp(c.z,waist-.10,waist-.01),0,.16,12,fl_.get('bend',.12),fl_.get('drag',1.2)); out.append(o)
        if fl_.get('web'): web(b,rig,R,co)
    if hasattr(p,'vest'): shirtsleeves(p,b,rig,co,R,DATA,out,hip,knee,neck,arm,waist)
    if hasattr(p,'gown'):
        from gown import gown; gown(p,b,rig,co,R,out,hip,knee,neck,arm,waist,rng)
def web(b,rig,R,co):
    """an unseen panel between the thighs, like the petticoat under a full skirt: the cloth cannot be sucked in between the legs"""
    a,c=(np.array(R.h(n)) for n in('LeftUpLeg','LeftLeg')); a2,c2=(np.array(R.h(n)) for n in('RightUpLeg','RightLeg')); nx,nz=9,9; V=[];F=[];W=[]
    for k,off in enumerate((-.075,.06)):
        for j in range(nz):
            u=j/(nz-1); L_=a+(c-a)*u*.98; R_=a2+(c2-a2)*u*.98
            for i in range(nx): t=i/(nx-1); q=L_*(1-t)+R_*t; V.append((q[0],q[1]+off*(1-.25*u),q[2]-.03*(1-u))); W.append((1-t,u))
    G=nx*nz
    for k in(0,1):
        for j in range(nz-1):
            for i in range(nx-1): f=[k*G+j*nx+i,k*G+j*nx+i+1,k*G+(j+1)*nx+i+1,k*G+(j+1)*nx+i]; F.append(f if k==0 else f[::-1])
    for j in range(nz-1):
        for i,s in((0,1),(nx-1,-1)): f=[j*nx+i,(j+1)*nx+i,G+(j+1)*nx+i,G+j*nx+i]; F.append(f[::s])
    for i in range(nx-1): F.append([i,G+i,G+i+1,i+1]); q=(nz-1)*nx; F.append([q+i,q+i+1,G+q+i+1,G+q+i])
    m=bpy.data.meshes.new('Web'); m.from_pydata(V,[],F); m.update(); o=bpy.data.objects.new('Web',m); bpy.context.scene.collection.objects.link(o); o.parent=rig
    gl,gr=(o.vertex_groups.new(name=R.B[n].name) for n in('LeftUpLeg','RightUpLeg'))
    for i,(l,u) in enumerate(W): gl.add([i],l,'REPLACE'); gr.add([i],1-l,'REPLACE')
    o.modifiers.new('rig','ARMATURE').object=rig; o.modifiers.new('hit','COLLISION'); o.collision.thickness_outer=.006; o.collision.thickness_inner=.03; o.collision.cloth_friction=2; o.hide_render=True
def shirtsleeves(p,b,rig,co,R,DATA,out,hip,knee,neck,arm,waist):
    """white shirt and dark trousers from a CC0 outfit, with a waistcoat cut from the body"""
    n='male_casualsuit03'; o=asset(b,DATA,n,p.name+'_shirt'); f=diffuse(o); d=DATA+'clothes/'+n; nt=ntex(d)
    o.data.materials.clear(); tone=tuple(x*.9 for x in p.vest) if p.name=='vest1' else (.045,.045,.05)
    o.data.materials.append(cloth_mat(p.name+'_white',f,(.80,.79,.76),.62,.2,.22,1.,nor=nt,wr=.5,fab='stretch_poplin',glow=1.1)); o.data.materials.append(cloth_mat(p.name+'_trousers',None,tone,.72,.35,0,1.,nor=nt,wr=.55,fab='terlenka',depth=.002))
    belt=waist-.075
    for q in o.data.polygons: q.material_index=int(o.data.vertices[q.vertices[0]].co.z<belt)
    relax(o); o.modifiers.new('soft','SUBSURF').render_levels=1; out.append(o)
    V=cut(b,rig,p.name+'_waistcoat',lambda c,d:c.z>hip-.06 and c.z<neck+.02 and abs(c.x)<arm[0]+.05 and d not in('LeftForeArm','RightForeArm','LeftUpLeg','RightUpLeg'),co,lambda c,n,d:n*(.017 if c.z>waist else .021))
    s=V.modifiers.new('s','SUBSURF'); s.levels=2; dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(V.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); V.modifiers.clear(); V.data=me
    def g(c):                                   # positive inside the waistcoat
        x=abs(c[0]); fr=c[1]<arm[1]; hem=hip+.055-(.055*max(0,1-x/.07) if fr else 0); v=[c[2]-hem,arm[0]*.80-x-.10*max(0,(c[2]-(arm[2]-.10)))*(-1 if c[2]>arm[2] else .3)]
        if fr: v.append((x-.012)*1.0-.40*(c[2]-(waist+.10)))
        v.append(neck-.015-c[2]+.0); return min(v)
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[v for v in bm.verts if g(v.co)<-.004],context='VERTS')
    for v in bm.verts:
        if v.is_boundary:
            for _ in range(3):
                e=.002; g0=g(v.co); gr=Vector([(g(v.co+Vector(a)*e)-g0)/e for a in((1,0,0),(0,1,0),(0,0,1))]); 
                if gr.length>.05: v.co-=gr*(g0/gr.length_squared)*.8
    bm.to_mesh(me); bm.free()
    setm(V,cloth_mat(p.name+'_vest',None,p.vest,.66,.4,0,1.,wr=.4,fab='poly_wool_herringbone' if p.name=='vest1' else 'floral_jacquard',depth=.002)); V.modifiers.new('rig','ARMATURE').object=rig; t=V.modifiers.new('thick','SOLIDIFY'); t.thickness=.005; t.offset=1; V.modifiers.new('soft','SUBSURF').render_levels=1; out.append(V)
    # buttons down the front, and a bow tie for one of them
    from mathutils.bvhtree import BVHTree
    tr=BVHTree.FromPolygons([v.co for v in me.vertices],[list(q.vertices) for q in me.polygons]); bt=mat('Button',(.03,.025,.02),.25)
    def rigid(o,bone): o.parent=rig; o.vertex_groups.new(name=R.B[bone].name).add(list(range(len(o.data.vertices))),1,'REPLACE'); o.modifiers.new('rig','ARMATURE').object=rig
    for i in range(5):
        h=tr.ray_cast(Vector((0,-1,hip+.045+i*.052+.02)),Vector((0,1,0)))
        if h[0]: bpy.ops.mesh.primitive_cylinder_add(radius=.0065,depth=.004,vertices=16,location=h[0]+Vector((0,-.006,0)),rotation=(1.571,0,0)); o=bpy.context.object; bpy.ops.object.transform_apply(location=True,rotation=True); o.name=p.name+'_btn%d'%i; setm(o,bt); rigid(o,'Spine' if i<2 else 'Spine1')
    if p.name=='none':
        P=[(0,.0),(.012,.012),(.045,.024),(.060,.022),(.056,0),(.060,-.022),(.045,-.024),(.012,-.012)]; me=bpy.data.meshes.new('bow'); V2=[];F=[]
        for s in(1,-1):
            b0=len(V2); V2+=[(s*x,-.006*(1 if 0<x<.05 else .2),z) for x,z in P]+[(s*x,.006,z) for x,z in P]; n=len(P); F+=[tuple(b0+i for i in range(n)),tuple(b0+n+i for i in range(n))]+[(b0+i,b0+(i+1)%n,b0+n+(i+1)%n,b0+n+i) for i in range(n)]
        me.from_pydata(V2,[],F); o=bpy.data.objects.new(p.name+'_bow',me); bpy.context.scene.collection.objects.link(o); Nk=min((c for c in co if abs(c.x)<.01 and abs(c.z-(neck-.012))<.012),key=lambda c:c.y); me.transform(__import__('mathutils').Matrix.Translation(Vector((0,Nk.y-.022,neck-.018)))); setm(o,cloth_mat('Bow',None,(.16,.02,.03),.5,.3,0,1.,900)); o.modifiers.new('b','BEVEL').width=.002; rigid(o,'Neck')
