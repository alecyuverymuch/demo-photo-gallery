"""Shoes that behave like shoes: a stiff sole that only flexes at the ball of the foot during push-off, flat feet while standing, and no jitter."""
import math
from mathutils import Matrix,Quaternion,Vector
from player import order,short
sm=lambda x:(lambda x:x*x*(3-2*x))(max(0.,min(1.,x)));UP=Vector((0,0,1));deg=math.degrees
def firm(rig,shoe,N,log=True):
    C={(c.data_path,c.array_index):c for c in rig.animation_data.action.layers[0].strips[0].channelbags[0].fcurves};O=order(rig);B={short(b.name):b for b in O}
    pth=lambda b,p='rotation_quaternion':f'pose.bones["{b.name}"].{p}';ev=lambda b,p,n,f:[C[pth(b,p),i].evaluate(f) if (pth(b,p),i) in C else (1. if p[0]=='r' and i==0 else 0.) for i in range(n)]
    rest={b.name:b.matrix_local.to_3x3() for b in O};rel={b.name:(b.parent.matrix_local.to_3x3().inverted() if b.parent else None) for b in O};leg=[b for b in O if short(b.name) in('Hips',)or short(b.name)[-5:] in('UpLeg',)or short(b.name) in('LeftLeg','RightLeg','LeftFoot','RightFoot')]
    D={'Left':[],'Right':[]};A={'Left':[],'Right':[]};S={'Left':[],'Right':[]}
    for f in range(1,N+1):
        G={};P={}
        for b in leg:
            q=Quaternion(ev(b,'rotation_quaternion',4,f)).normalized().to_matrix()
            if b.parent: base=G[b.parent.name]@(rel[b.name]@rest[b.name]);P[b.name]=P[b.parent.name]+G[b.parent.name]@(rel[b.name]@(b.head_local-b.parent.head_local))
            else: base=rest[b.name];P[b.name]=b.head_local+rest[b.name]@Vector(ev(b,'location',3,f))
            G[b.name]=base@q
        for s in D: ft=B[s+'Foot'];D[s].append((G[ft.name]@rest[ft.name].inverted()).to_quaternion());A[s].append(P[ft.name]);S[s].append(G[B[s+'Leg'].name])
    rep=[]
    for s in D:
        ft,tb=B[s+'Foot'],B[s+'ToeBase'];fr=tb.head_local-ft.head_local;fr.z=0;fr.normalize();side=fr.cross(UP);h0=ft.head_local;pts=[Vector((h0.x,h0.y,0))-fr*.045,Vector((tb.head_local.x,tb.head_local.y,0))]
        Q=[]
        for f in range(N):                                       # smooth over about 1/20 s
            r=D[s][f];acc=Vector((0,0,0,0))
            for k in range(-5,6):
                q=D[s][max(0,min(N-1,f+k))];q=q if q.dot(r)>0 else -q;acc+=Vector(q)*math.exp(-(k/2.2)**2)
            Q.append(Quaternion(acc).normalized())
        low=9;toes=[];flat=0
        for f in range(N):
            q=Q[f];p=lambda q:[A[s][f]+q@(x-h0) for x in pts];z=p(q);h=min(x.z for x in z);g=sm(1-(h-.015)/.06);w=q@fr;pitch=deg(math.asin(max(-1,min(1,w.z))))
            yaw=Vector((w.x,w.y,0)).normalized();level=Quaternion(UP,math.atan2(fr.cross(yaw).z,fr.dot(yaw)));q=q.slerp(level if q.dot(level)>0 else -level,g*.9*sm((pitch+22)/12));flat+=g*.9*sm((pitch+22)/12)>.5
            w=q@fr;pitch=deg(math.asin(max(-1,min(1,w.z))));z=p(q);ball=sm(1-(z[1].z-.01)/.05);t=min(26,max(0,-pitch-6))*ball;toes.append(t);low=min(low,min(x.z for x in z))
            Gl=S[s][f];base=Gl@(rel[ft.name]@rest[ft.name]);Gf=q.to_matrix()@rest[ft.name];a=(base.inverted()@Gf).to_quaternion();Gt=q.to_matrix()@Quaternion(side,math.radians(t)).to_matrix()@rest[tb.name];b_=((Gf@(rel[tb.name]@rest[tb.name])).inverted()@Gt).to_quaternion()
            for bn,v,o in((ft,a,0),(tb,b_,1)):
                if f and v.dot(last[o])<0: v=-v
                if not f and not o: last=[None,None]
                last[o]=v
                for i in range(4):
                    k=C[pth(bn),i].keyframe_points[f];assert round(k.co.x)==f+1;k.co.y=v[i]
        for bn in(ft,tb):
            for i in range(4): C[pth(bn),i].update()
        rep.append((s,'toe bend max',round(max(toes)),'flat frames',flat,'lowest sole',round(low,3)))
    # the shoe hangs on the foot alone; only the sock above the ankle follows the shin
    names={g.index:short(g.name) for g in shoe.vertex_groups};full={short(g.name):g for g in shoe.vertex_groups}
    for v in shoe.data.vertices:
        w={names[q.group]:q.weight for q in v.groups};s='Left' if v.co.x>0 else 'Right';l=w.get(s+'Leg',0.)
        if not l: continue
        up=sm((v.co.z-B[s+'Foot'].head_local.z-.005)/.055);k=l*up;full[s+'Leg'].add([v.index],k,'REPLACE');full[s+'Foot'].add([v.index],w.get(s+'Foot',0.)+l-k,'REPLACE')
    if log: print('FEET',rig.name,rep)
