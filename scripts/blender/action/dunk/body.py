"""Human joint limits. Every pose goes through human() last, whatever put it together."""
import math
from mathutils import Matrix,Vector,Quaternion
FWD=Vector((0,-1,0));UPV=Vector((0,0,1));rad=math.radians;deg=math.degrees
sm=lambda x:(lambda x:x*x*(3-2*x))(max(0.,min(1.,x)))
cl=lambda x,a,b:max(a,min(b,x))
def fr(d,h): h=(h-d*h.dot(d)).normalized();return Matrix((d,h,d.cross(h))).transposed()
def delta(R,B,n): return R[n]@B[n].matrix_local.to_3x3().inverted()
def rest(B,n): return B[n].matrix_local.to_3x3()
def signed(a,b,ax): return math.atan2(a.cross(b).dot(ax),a.dot(b))
def note(rep,k,v,lo,hi):
    if rep is not None: rep[k]=max(rep.get(k,0),lo-v,v-hi)
def hinge(R,B,a,b,end,bend,C,flex,ext,sgn,rep,key,clampdir=None):
    """a two-bone limb whose middle joint only folds one way. bend: the way it folds at rest"""
    d0=(B[b].head_local-B[a].head_local).normalized();e0=(B[end].head_local-B[b].head_local).normalized();h0=d0.cross(bend).normalized()
    A=delta(R,B,a);U=(A@d0).normalized();F=(delta(R,B,b)@e0).normalized();hc=A@h0
    if clampdir:
        u=C.inverted()@U;v=clampdir(u,rep)
        if (u-v).length>1e-5: q=(C@u).rotation_difference(C@v);U=q@U;F=q@F;hc=q@hc
    an=U.angle(F);hc=(hc-U*hc.dot(U)).normalized();w=sm((deg(an)-8)/22);h=U.cross(F)
    h=h.normalized() if h.length>1e-4 else hc
    if h.dot(hc)<-.95: h=hc if w<.5 else h
    h=hc.lerp(h,w);h=(h-U*h.dot(U)).normalized()
    u=C.inverted()@U;ref=C@(d0.rotation_difference(u)@h0);t=deg(signed(ref,h,U))*sgn
    note(rep,key+' twist',t,*ext);note(rep,key+' bend',deg(an),*flex)
    t2=cl(t,*ext)
    if t2!=t: h=Quaternion(U,rad((t2-t)*sgn))@h
    an=rad(cl(deg(an),*flex));F=(U*math.cos(an)+h.cross(U)*math.sin(an)).normalized()
    R[a]=fr(U,h)@fr(d0,h0).transposed()@rest(B,a);return fr(F,h)@fr(e0,h0).transposed(),e0
def tip(R,B,end,Fd,e0,tw,sw,rep,key,lower,share):
    """the hand or foot: how far it rolls about the limb and how far it folds, with part of the roll in the limb"""
    q=(Fd.inverted()@delta(R,B,end)).to_quaternion();v=Vector((q.x,q.y,q.z)).dot(e0);t=2*math.atan2(v,q.w);t=(t+math.pi)%(2*math.pi)-math.pi
    s=q@Quaternion(e0,t).inverted()
    if s.w<0: s.negate()
    ax,an=s.to_axis_angle();note(rep,key+' roll',abs(deg(t)),0,tw);note(rep,key+' fold',deg(an),0,sw)
    t=cl(t,-rad(tw),rad(tw));s=Quaternion(ax,min(an,rad(sw)));R[lower]=Fd@Quaternion(e0,t*share).to_matrix()@rest(B,lower);R[end]=Fd@(s@Quaternion(e0,t)).to_matrix()@rest(B,end)
def face(R,B,to=None,w=1.,rep=None):
    """head and neck: turned from the chest, never past what a neck can do; the spine helps first"""
    C=delta(R,B,'Spine2');f=C.inverted()@(delta(R,B,'Head')@FWD)
    if to is not None:
        g=C.inverted()@to.normalized();f=f.normalized().slerp(g,w) if f.angle(g)<3.1 else g
        y=deg(math.atan2(f.x,-f.y));more=cl(y-cl(y,-45,45),-35,35)*w
        if abs(more)>.1:
            for n,k in(('Spine',.3),('Spine1',.65),('Spine2',1.)):
                m=Matrix.Rotation(rad(more*k),3,C@UPV);R[n]=m@R[n]
            m=Matrix.Rotation(rad(more),3,C@UPV)
            for s in('Left','Right'):
                for n in('Shoulder','Arm','ForeArm','Hand'): R[s+n]=m@R[s+n]
            C=delta(R,B,'Spine2');f=Quaternion(UPV,-rad(more))@f
    f=f.normalized();y=deg(math.atan2(f.x,-f.y));p=deg(math.asin(cl(f.z,-1,1)));note(rep,'neck turn',abs(y),0,68);note(rep,'neck nod',p,-45,42)
    y=cl(y,-68,68);p=cl(p,-45,42);q=Quaternion(UPV,rad(y))@Quaternion(Vector((1,0,0)),-rad(p))
    # people keep their head level when the body leans sideways
    g=(C@q.to_matrix())@FWD;u=(C@q.to_matrix())@UPV;lv=UPV-g*UPV.dot(g)
    if lv.length>.25: a=signed(u,lv.normalized(),g);q=Quaternion(C.inverted()@g,cl(a,-rad(30),rad(30))*sm((lv.length-.25)/.4))@q
    R['Neck']=C@Quaternion().slerp(q,.42).to_matrix()@rest(B,'Neck');R['Head']=C@q.to_matrix()@rest(B,'Head')
def shoulder_dir(s):
    def f(u,rep):
        B_=.42;note(rep,'shoulder back',u.y,-9,B_);note(rep,'shoulder across',-u.x*s,-9,.45);u=u.copy()
        if u.y>B_: k=math.sqrt((1-B_**2)/max(1e-6,u.x**2+u.z**2));u=Vector((u.x*k,B_,u.z*k))
        if u.x*s<-.45: k=math.sqrt((1-.45**2)/max(1e-6,u.y**2+u.z**2));u=Vector((-.45*s,u.y*k,u.z*k))
        if u.z<-.35 and u.x*s<.30:                               # hanging arms clear the hips and the shorts
            o=u.x*s+(.30-u.x*s)*sm((-.35-u.z)/.3);k=math.sqrt((1-o*o)/max(1e-6,u.y**2+u.z**2));u=Vector((o*s,u.y*k,u.z*k))
        return u.normalized()
    return f
def human(R,B,to=None,w=1.,rep=None):
    face(R,B,to,w,rep);C=delta(R,B,'Spine2');H=delta(R,B,'Hips')
    for side,s in(('Left',1),('Right',-1)):
        d0=(B[side+'ForeArm'].head_local-B[side+'Arm'].head_local).normalized();u=C.inverted()@(delta(R,B,side+'Arm')@d0)
        R[side+'Shoulder']=C@Matrix.Rotation(-s*rad(26)*sm((u.z+.15)/1.1),3,'Y')@rest(B,side+'Shoulder')
        Fd,e0=hinge(R,B,side+'Arm',side+'ForeArm',side+'Hand',FWD,C,(4,138),(-70,100),-s,rep,'elbow',shoulder_dir(s));tip(R,B,side+'Hand',Fd,e0,80,48,rep,'wrist',side+'ForeArm',.5)
        Fd,e0=hinge(R,B,side+'UpLeg',side+'Leg',side+'Foot',-FWD,H,(3,145),(-42,42),-s,rep,'knee');t=delta(R,B,side+'Foot').inverted()@delta(R,B,side+'ToeBase');tip(R,B,side+'Foot',Fd,e0,28,48,rep,'ankle',side+'Leg',0)
        R[side+'ToeBase']=delta(R,B,side+'Foot')@Quaternion().slerp(t.to_quaternion(),min(1,rad(35)/max(1e-4,t.to_quaternion().angle))).to_matrix()@rest(B,side+'ToeBase')
    return R

def clear_hands(R,B,chain):
    """moves an arm outward when its hand or forearm would sink into a thigh"""
    for _ in range(3):
        P=chain()
        for side in('Left','Right'):
            S=P[side+'Arm']
            for k,g in(('Hand',.17),('HandMiddle1',.15),('ForeArm',.17)):
                p=P[side+k]
                for leg in('Left','Right'):
                    a=P[leg+'UpLeg'];b=P[leg+'Leg'];d=b-a;t=cl((p-a).dot(d)/d.length_squared,0,1);o=p-(a+d*t);m=g-o.length
                    if m>0 and o.length>1e-4:
                        q=(p-S).rotation_difference(p+o.normalized()*m-S).to_matrix()
                        for n in('Arm','ForeArm','Hand'): R[side+n]=q@R[side+n]
