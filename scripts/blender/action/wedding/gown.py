"""The wedding dress: a lace bodice, a satin skirt under two loose layers of tulle, a sash and a veil."""
import bpy, math, numpy as np
from mathutils import Vector
from garments import asset, cloth, setm, ramp, diffuse
from wmat import *
def grid(name,rig,V,ring,groups,m,cuv=None):
    r,n,_=V.shape; f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(r-1) for i in range(n if ring else n-1)]
    me=bpy.data.meshes.new(name); me.from_pydata(V.reshape(-1,3).tolist(),[],f); me.materials.append(m); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=rig
    if cuv is not None: a=me.attributes.new('cuv','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',cuv.reshape(-1,3).astype('f4').ravel())
    for g,w in groups: o.vertex_groups.new(name=g).add(list(range(r*n)),w,'REPLACE')
    return o
def gown(p,b,rig,co,R,out,hip,knee,neck,arm,waist,rng):
    DATA=__import__('os').environ['BLENDER_USER_RESOURCES']+'/extensions/.user/user_default/mpfb/data/'
    B=lambda n:R.B[n].name; W=(1.,.965,.91)
    n='toigo_bodice_dress_with_lace_ruffle_skirt'; o=asset(b,DATA,n,'bride_bodice'); f=diffuse(o); setm(o,cloth_mat('Bodice',f,(.93,.89,.83),.48,.4,.16,1.,fab='floral_jacquard',size=.25,depth=.0025,glow=1.05))
    ps=[tuple(co[v.index]) for v in b.data.vertices if any(q.group==b.vertex_groups['helper-tights'].index for q in v.groups)]; ps=[c for c in ps if abs(c[0])<.2]; wz=min((max([abs(c[0]) for c in ps if abs(c[2]-h)<.018] or [9]),h) for h in np.arange(hip+.10,arm[2]-.17,.008)); z=wz[1]; import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<z-.05],context='VERTS'); bm.to_mesh(o.data); bm.free(); o.modifiers.new('soft','SUBSURF').render_levels=1
    # waist outline from the body itself
    tg=b.vertex_groups['helper-tights'].index; pts=np.array([tuple(co[v.index]) for v in b.data.vertices if any(q.group==tg for q in v.groups) and abs(co[v.index].z-z)<.03 and abs(co[v.index].x)<.2]); c=np.array([0,(pts[:,1].min()+pts[:,1].max())/2]); rx_=np.abs(pts[:,0]).max()+.007; ry_=(pts[:,1].max()-pts[:,1].min())/2+.007
    print('waist',round(z,2),round(rx_,3),round(ry_,3))
    def skirt(name,L,flare,pleats,amp,cols,rows,m,off,mass,drag,bend,gw):
        a=np.linspace(0,2*np.pi,cols,endpoint=False); vv=np.linspace(0,L,rows)[:,None]*np.ones(cols); per=round((flare+rx_)*6.283*2)/2; cu=np.stack([np.tile(np.abs(a/6.28318-.5)*per,(rows,1)),vv,L-vv],-1); ph=rng.uniform(0,6.28,4); wob=1+.35*np.sin(3*a+ph[0])+.25*np.sin(5*a+ph[1]); V=[]
        for j in range(rows):
            u=j/(rows-1); g=flare*(u**1.05); w=amp*min(1,u*2.2)*np.sin(pleats*a+.8*np.sin(2*a+ph[2]))*wob; r=off+g+w; V.append(np.stack([np.sin(a)*(rx_+r),c[1]-np.cos(a)*(ry_+r),np.full(cols,z+.012-L*u)-.0*a],1))
        o=grid('bride_'+name,rig,np.array(V),True,[(B('Hips'),.55),(B('Spine'),.45)],m,cu); cloth(o,rig,lambda q:ramp(q.z,z-.045,z-.01),0,mass,9,bend,drag,6,0,1,.004); o.modifiers['cloth'].settings.effector_weights.gravity=gw; out.append(o); return o
    L=(z-.05)*.83
    skirt('satin',L*.97,.46,16,.014,132,40,cloth_mat('Satin',None,(.90,.86,.79),.33,.25,.34,1.,fab='crepe_satin',depth=.0012,aniso=.55,glow=1.08),.003,.14,2.2,6.,.62)
    skirt('tulle1',L,.60,21,.022,168,42,tulle('Tulle1',W,.34,dots=0,border=0),.006,.06,3.4,2.5,.5)
    skirt('tulle2',L*1.02,.74,25,.028,200,42,tulle('Tulle2',W,.24,dots=.075,border=.085),.010,.045,3.8,1.8,.42)
    a=np.linspace(0,2*np.pi,72,endpoint=False); S=np.array([np.stack([np.sin(a)*(rx_+.017+.004*math.sin(j*1.05)),c[1]-np.cos(a)*(ry_+.017+.004*math.sin(j*1.05)),np.full(72,z+.03-.045*j/3)+.004*np.sin(a*3)],1) for j in range(4)]); s=grid('bride_sash',rig,S,True,[(B('Hips'),.5),(B('Spine'),.5)],cloth_mat('Sash',None,(.88,.82,.74),.28,.2,0,1.,fab='crepe_satin',aniso=.6,wr=.35)); s.modifiers.new('rig','ARMATURE').object=rig; s.modifiers.new('soft','SUBSURF').render_levels=2
    # head collider and veil
    hb=R.h('Head'); top=max(co[v.index].z for v in b.data.vertices if any(b.vertex_groups[q.group].name=='body' for q in v.groups)); Lz=top-hb[2]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=(0,hb[1]+.012,hb[2]+.56*Lz)); h=bpy.context.object; h.scale=(.088,.108,.128); bpy.ops.object.transform_apply(location=True,scale=True); h.vertex_groups.new(name=B('Head')).add(list(range(len(h.data.vertices))),1,'REPLACE'); h.parent=rig; h.modifiers.new('rig','ARMATURE').object=rig; h.modifiers.new('hit','COLLISION'); h.collision.thickness_outer=.008; h.hide_render=True
    nc,nr=84,56; u=np.linspace(-1,1,nc); V=[]; vc=[]; cb=np.array([0,hb[1]+.115,hb[2]+.86*Lz]); Lv=1.22
    for j in range(nr):
        t=j/(nr-1); w=.055+.58*t**.8; fold=(.010+.022*t)*np.sin(u*26+1.5*np.sin(u*5)); vc.append(np.stack([u*.63,np.full(nc,Lv*t),np.minimum(Lv*(1-t),(1-np.abs(u))*max(.05,w))],1)); V.append(np.stack([u*w,cb[1]+.02+.16*t**.6+fold-.10*(u**2)*(.3+t*.6),np.full(nc,cb[2]-Lv*t)-.03*t*u*u],1))
    v=grid('bride_veil',rig,np.array(V),False,[(B('Head'),1.)],tulle('Veil',W,.30,dots=.06,border=.055),np.array(vc)); cloth(v,rig,lambda q:ramp(q.z,cb[2]-.045,cb[2]-.015),0,.030,7,.05,4.5,6,0,1,.004); v.modifiers['cloth'].settings.effector_weights.gravity=.30; v.modifiers['cloth'].settings.effector_weights.wind=2.6 if hasattr(v.modifiers['cloth'].settings.effector_weights,'wind') else 1; out.append(v)
    # flower comb where the veil meets the hair
    from flowers import rose
    for i in range(7): x=(i-3)*.021; f=rose(.013+.004*(i%2),(.95,.90,.84) if i%3 else (.90,.72,.66),rng,'comb%d'%i); f.location=(x,cb[1]+.004-.35*x*x/.05,cb[2]+.008-.0*x); f.rotation_euler=(-.9+rng.uniform(-.3,.3),rng.uniform(-.3,.3)+x*6,0); bpy.context.view_layer.update(); f.data.transform(f.matrix_world); f.matrix_world.identity(); f.parent=rig; f.vertex_groups.new(name=B('Head')).add(list(range(len(f.data.vertices))),1,'REPLACE'); f.modifiers.new('rig','ARMATURE').object=rig; f.name='bride_comb%d'%i
