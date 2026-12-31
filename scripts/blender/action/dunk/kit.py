"""Clothes for the player, cut from the body's own suit mesh, then left to hang and swing."""
import bpy, math
from mathutils import Vector
from player import short

def body_coords(b):
    k=b.shape_key_add(name='mix',from_mix=True); co=[v.co.copy() for v in k.data]; b.shape_key_remove(k); return co

def cut(b,rig,name,keep,co,shift):
    """a new object from the suit faces whose corners all pass keep(index, co, dominant bone)"""
    me=b.data; names={g.index:g.name for g in b.vertex_groups}; ti=b.vertex_groups['helper-tights'].index
    dom={};W={}
    for v in me.vertices:
        w={names[q.group]:q.weight for q in v.groups}
        if 'helper-tights' in w:
            W[v.index]={k:x for k,x in w.items() if k.startswith('mixamo')}
            if W[v.index]: dom[v.index]=short(max(W[v.index],key=W[v.index].get))
    F=[list(p.vertices) for p in me.polygons if all(i in dom and keep(i,co[i],dom[i],W[i]) for i in p.vertices)]
    ids=sorted({i for f in F for i in f}); at={i:k for k,i in enumerate(ids)}
    N={i:Vector() for i in ids}
    for f in F:
        n=(co[f[1]]-co[f[0]]).cross(co[f[-1]]-co[f[0]])
        for i in f: N[i]+=n
    m=bpy.data.meshes.new(name); m.from_pydata([co[i]+shift(co[i],N[i].normalized(),dom[i]) for i in ids],[],[[at[i] for i in f] for f in F]); m.update()
    o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o); o.parent=rig
    for p in m.polygons: p.use_smooth=True
    for i in ids:
        for k,x in W[i].items(): (o.vertex_groups.get(k) or o.vertex_groups.new(name=k)).add([at[i]],x,'REPLACE')
    return o

def cloth(o,rig,pin,quality=7,stiff=8):
    g=o.vertex_groups.new(name='pin')
    for v in o.data.vertices: g.add([v.index],pin(v.co),'REPLACE')
    s=o.modifiers.new('fine','SUBSURF'); s.levels=s.render_levels=1
    a=o.modifiers.new('rig','ARMATURE'); a.object=rig
    c=o.modifiers.new('cloth','CLOTH'); S=c.settings; S.quality=quality; S.mass=.18; S.air_damping=1.2
    S.tension_stiffness=S.compression_stiffness=stiff; S.shear_stiffness=4; S.bending_stiffness=.25
    S.vertex_group_mass='pin'; S.pin_stiffness=1
    c.collision_settings.distance_min=.006; c.collision_settings.use_self_collision=False
    c.collision_settings.collision_quality=3; k=o.modifiers.new('clear','SHRINKWRAP'); k.wrap_method='NEAREST_SURFACEPOINT'; k.wrap_mode='OUTSIDE'; k.offset=.007
    t=o.modifiers.new('thick','SOLIDIFY'); t.thickness=.004; t.offset=1
    s2=o.modifiers.new('soft','SUBSURF'); s2.levels=0; s2.render_levels=1
    return o

def uniform(b,rig):
    co=body_coords(b); B={short(x.name):x for x in rig.data.bones}
    hip=B['LeftUpLeg'].head_local.z; knee=B['LeftLeg'].head_local.z; neck=B['Neck'].head_local.z; sh=B['LeftArm'].head_local
    waist=hip+.115*(neck-knee)/1.0; torso={'Spine','Spine1','Spine2','Hips','LeftShoulder','RightShoulder','LeftArm','RightArm'}
    def jersey(i,c,d,w):
        if d not in torso or c.z<hip+.0: return False
        if abs(c.x)>sh.x*.93: return False                      # armholes
        r=math.hypot(c.x,(c.y-.0)*1.0); return c.z<neck-.035-(.075 if c.y<-.02 else .0)*max(0,1-(abs(c.x)/.085)**2) and not (abs(c.x)<.075 and c.z>neck-.05)
    J=cut(b,rig,'Jersey',jersey,co,lambda c,n,d:n*(.005+max(0,min(1,(c.z-waist+.01)/.09))*(.009+.022*max(0,min(1,(sh.z-.12-c.z)/.35)))))
    hem=knee+.03
    def shorts(i,c,d,w): return hem<c.z<waist and d in('Hips','LeftUpLeg','RightUpLeg','Spine')
    def flare(c,n,d):
        t=max(0,min(1,(waist-.05-c.z)/(waist-.05-hem))); ax=B['LeftUpLeg']; k=(ax.head_local.z-c.z)/max(.01,ax.head_local.z-ax.tail_local.z)
        cx=(ax.head_local.x+(ax.tail_local.x-ax.head_local.x)*max(0,k))*(1 if c.x>0 else -1); r=Vector((c.x-cx,c.y-ax.head_local.y,0))
        inner=(r.x*(1 if c.x>0 else -1))<-.02; return n*.019+r*(t*(.30 if inner else .82))
    S=cut(b,rig,'Shorts',shorts,co,flare)
    ramp=lambda z,a,c:max(0,min(1,(z-a)/(c-a)))
    # both garments are held near their fitted shape; the simulation only adds folds and swing
    cloth(J,rig,lambda c:max(.22,ramp(c.z,sh.z-.10,sh.z-.01),1-ramp(c.z,waist-.02,waist+.07)))
    cloth(S,rig,lambda c:max(.30-.12*ramp(-c.z,-hem-.16,-hem),.65*(1-ramp(abs(c.x),.03,.08)),ramp(c.z,waist-.09,waist-.03)))
    C=cut(b,rig,'Collide',lambda i,c,d,w:c.z>.25 and d not in('LeftForeArm','RightForeArm','LeftHand','RightHand','LeftHandThumb1','RightHandThumb1','Head'),co,lambda c,n,d:n*-.004)
    C.modifiers.new('rig','ARMATURE').object=rig; q=C.modifiers.new('hit','COLLISION'); C.collision.thickness_outer=.006; C.collision.thickness_inner=.03
    C.collision.cloth_friction=4; C.hide_render=True; C.display_type='WIRE'
    for o,g in((J,.003),(S,.012)): o.modifiers['clear'].target=C; o.modifiers['clear'].offset=g
    return J,S,dict(hip=hip,knee=knee,neck=neck,waist=waist,sh=sh.z)

def cover(b,co,z):
    """leaves out the skin that is always under the uniform, so it can never show through it"""
    names={g.index:g.name for g in b.vertex_groups}; T={'Hips','Spine','Spine1','Spine2','LeftUpLeg','RightUpLeg'}; I=[]
    for v in b.data.vertices:
        w=[(q.weight,short(names[q.group])) for q in v.groups if names[q.group].startswith('mixamo')]
        if w and max(w)[1] in T and z['knee']+.18<co[v.index].z<z['sh']-.20: I.append(v.index)
    b.vertex_groups.new(name='under').add(I,1,'REPLACE'); m=b.modifiers.new('under','MASK'); m.vertex_group='under'; m.invert_vertex_group=True
