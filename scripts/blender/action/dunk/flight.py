"""Everyone's motion, for the side view. The scorer flies towards -y; the camera stands on the -x side."""
from dunk import *
from body import human,face,delta,clear_hands
FREEZE=3.33; SLAM=3.52; THRU=3.56; CARRY=1.85        # clip times; extra metres covered in the air
fw=Vector((0,-1,0)); rt=Vector((-1,0,0)); up=Vector((0,0,1))
dr=lambda f,r,u:(fw*f+rt*r+up*u).normalized()
def turn(R,B,seg,to,w):
    """swings a limb segment towards a direction, whatever the capture was doing"""
    R0=R[seg]; b=B[seg]; tip={'Arm':'ForeArm','ForeArm':'Hand','UpLeg':'Leg','Leg':'Foot'}; side='Left' if seg.startswith('Left') else 'Right'; c=B[side+tip[seg[len(side):]]]
    now=R0@(b.matrix_local.to_3x3().inverted()@(c.head_local-b.head_local)); q=now.rotation_difference(to); R[seg]=(Quaternion().slerp(q,w)).to_matrix()@R0
def yaw(R,names,a):
    m=Matrix.Rotation(a,3,'Z')
    for n in names:
        if n in R: R[n]=m@R[n]
TRUNK=('Spine','Spine1','Spine2','Neck','LeftShoulder','LeftArm','LeftForeArm','LeftHand','RightShoulder','RightArm','RightForeArm','RightHand')
def look_at(R,B,to,w):
    """turns the face (which looks along -y at rest) towards a direction"""
    r=B['Head'].matrix_local.to_3x3(); f=to.normalized(); s=f.cross(up).normalized(); u=s.cross(f); m=Matrix((-s,-f,u)).transposed()
    R['Head']=R['Head'].to_quaternion().slerp((m@r).to_quaternion(),w).to_matrix()

class Scorer(Dunk):
    """legs, hips and run-up from the capture; the arms carry the ball back and then over the rim"""
    off=3.76                                                    # when the hand leaves the rim
    cock=34                                                     # degrees
    push=-.12                                                    # how much of his speed is left after the rim
    drift=(.6,-.8)                                                 # metres a second, once the ball leaves the net
    WR=Vector((-.10,.72,.68)).normalized()                      # from the ball to the palm at the slam
    def __init__(s,rig):
        super().__init__(rig);s.rim=Vector((0,0,-9));s.rep=None;R,h=s.pose(clock(SLAM));s.hs=h.y;p=s.P['RightArm'];z=RIM+.14+s.WR.z*(R_BALL+.03)-.06-p.z;L=sum(s.len)*.93;y=math.sqrt(max(.04,L*L-z*z));s.rim=Vector((p.x-.04,p.y-y+s.WR.y*(R_BALL+.03)+.05,RIM));print('SLAM shoulder',round(p.z,2),'up',round(z,2),'out',round(y,2),'arm',round(sum(s.len),2))
    def base(s,t):
        R,h=s.m.world(t/s.m.dt)
        if t>UP:
            u=min(1,(t-UP)/(DOWN-UP)); h.z+=EXTRA*4*u*(1-u); h.y-=CARRY*(u-.06*(1-math.exp(-u/.06)))
            if t>SLAM and s.rim.z>0: h.y=s.hs+(h.y-s.hs)*s.push         # the rim takes the speed out of him
        w=ease((t-3.08)/.20)*(1-ease((t-3.42)/.24))
        if w>0:
            for n,k in(('Spine',.3),('Spine1',.65),('Spine2',1)): yaw(R,(n,),math.radians(-32)*w*k)
            yaw(R,TRUNK[3:],math.radians(-32)*w)
            for seg,d in dict(RightUpLeg=dr(-.34,.12,-.93),RightLeg=dr(-.90,.06,-.42),LeftUpLeg=dr(.96,-.12,-.22),LeftLeg=dr(-.12,-.02,-.99)).items(): turn(R,s.B,seg,d,w)
            for side,f in(('Right',dr(-.28,.0,-.96)),('Left',dr(.86,-.05,-.50))):
                for q in('Foot','ToeBase'):
                    b=s.B[side+q]; c=s.B[side+'ToeBase']; now=R[side+q]@(b.matrix_local.to_3x3().inverted()@((c.head_local-s.B[side+'Foot'].head_local) if q=='Foot' else b.tail_local-b.head_local)); R[side+q]=Quaternion().slerp(now.rotation_difference(f),w).to_matrix()@R[side+q]
        l=ease((t-3.10)/.18)*(1-ease((t-3.66)/.25))             # the free arm balances in front, then swings down
        if l>0:
            k=ease((t-3.38)/.2);r=delta(R,s.B,'LeftForeArm').inverted()@delta(R,s.B,'LeftHand');turn(R,s.B,'LeftArm',dr(.62,-.42,-.66).lerp(dr(.10,-.55,-.83),k).normalized(),l);turn(R,s.B,'LeftForeArm',dr(.90,-.05,-.05).lerp(dr(.72,-.30,-.62),k).normalized(),l);R['LeftHand']=delta(R,s.B,'LeftForeArm')@r@s.B['LeftHand'].matrix_local.to_3x3()
        a=ease((t-3.04)/.13); k=ease((t-3.36)/.13); g=1-ease((t-3.44)/.09)
        if a*g>0:
            # up past the ear with the elbow bent, ball above and behind the head; then the elbow leads it forward
            c=ease((t-3.10)/.19);way=lambda A,B_,C_,E_:A.lerp(B_,min(1,2*c)).lerp(C_,max(0,2*c-1)).lerp(E_,k).normalized()
            U=way(dr(.72,.62,.05),dr(.48,.66,.58),dr(.16,.58,.80),dr(.22,.38,.90));F=way(dr(.55,-.35,.70),dr(.15,-.12,.98),dr(-.90,.12,.42),dr(-.12,.08,.99))
            turn(R,s.B,'RightArm',U,a*g); turn(R,s.B,'RightForeArm',F,a*g); fd,pn=F.lerp(up,.05).normalized(),way(dr(-.55,-.83,.05),dr(.10,-.98,.15),dr(.42,.05,.90),dr(.95,0,.1));pn=(pn-fd*pn.dot(fd)).normalized();q=math.radians(s.cock)*c*(1-k)      # the wrist folds over the ball and holds it against the forearm
            s.aim(R,'Right',fd*math.cos(q)+pn*math.sin(q),pn*math.cos(q)-fd*math.sin(q),a*g)
        return R,h
    def aim(s,R,side,fd,pn,w):
        """points the fingers and the palm"""
        f,n=s.palm[side];fd=fd.normalized();pn=(pn-fd*pn.dot(fd)).normalized();src=Matrix((f,n,f.cross(n))).transposed();dst=Matrix((fd,pn,fd.cross(pn))).transposed()
        R[side+'Hand']=R[side+'Hand'].to_quaternion().slerp((dst@src.inverted()@s.B[side+'Hand'].matrix_local.to_3x3()).to_quaternion(),w).to_matrix()
    def ball_hand(s,t):
        k=[(3.43,Vector((-.05,.50,.46))),(3.48,Vector((-.03,.27,.33))),(SLAM,Vector((-.01,.10,.14))),(THRU,Vector((0,.0,-.01)))]
        if t<=k[0][0]: return s.rim+k[0][1]
        for (a,p),(b,q) in zip(k,k[1:]):
            if t<=b: return s.rim+p.lerp(q,(t-a)/(b-a))
        return s.rim+k[-1][1]+Vector((0,.02,-.55*(t-THRU)))
    def pose(s,T):
        t=clip(T); R,h=s.base(t); w=ease((t-3.41)/.08)*(1-ease((t-s.off)/.20)) if s.rim.z>0 else 0
        look=dr(1,.10,.22).lerp(dr(.8,0,-.35),ease((t-3.55)/.2));lw=ease((t-2.85)/.3)*(1-ease((t-3.75)/.25))*.9
        human(R,s.B,look,lw,None if w>0 else s.rep)
        P=s.chain(R,h)
        if w>0:
            fd=Vector((.04,-.68,.60));fd=(fd-s.WR*fd.dot(s.WR)).normalized();goal=s.ball_hand(t)+s.WR*(R_BALL+.03)-fd*.09
            s.reach(R,P,goal,w,pole=Vector((-.75,-.45,-.1)));s.aim(R,'Right',fd,-s.WR,w);human(R,s.B,look,0,s.rep);P=s.chain(R,h);s.miss=(P['RightHand']-goal).length if 3.50<t<THRU else 0
        s.P=P; return R,h
    def hands(s,T):
        """finger rotations: relaxed while he runs, shut on the ball while he holds it, open once it is through"""
        from grip import Hand,loose,mix
        if not hasattr(s,'fg'):
            H=Hand(s.B,'Right');c=(H.h('Middle1')+H.w)/2+H.n*(R_BALL+.02)+H.f*.03;s.gap=H.wrap(c,R_BALL);s.fg=(loose(s.B,'Right',.42),H.ex,loose(s.B,'Right',.55,.7),loose(s.B,'Left',.45,.8,1),loose(s.B,'Left',.26,1.1,2))
        t=clip(T);a,b,c,l,m=s.fg;r=mix(a,b,ease((t-3.04)/.12));r=mix(r,c,ease((t-THRU)/.08));return {**r,**mix(l,m,ease((t-3.05)/.2))}
    def ball(s,T):
        t=clip(T)
        if t<2.90: return super().ball(T)
        s.pose(T); b=(s.P['RightHandMiddle1']+s.P['LeftHandMiddle1'])/2; g=s.grip('Right')
        if t<3.43: return b.lerp(g,ease((t-3.08)/.12))
        if t<=THRU: return g.lerp(s.ball_hand(t),ease((t-3.43)/.08))
        k=T-clock(THRU); j=max(0,k-.10);p=s.rim+Vector((s.drift[0]*j,-.02*k+s.drift[1]*j,-.01-3.2*k-4.0*k*k)); p.z=max(p.z,R_BALL); return p

ARMS=[p+q for p in('Left','Right') for q in('Shoulder','Arm','ForeArm','Hand')]
class Other(Dunk):
    """a player whose whole body comes from a capture; arms can come from a second capture, moved with the chest"""
    def __init__(s,rig,clipname,when,at,face,arms=None,rate=1,limits=(0,99),gaze=(2.2,.5),up_=None):
        s.rig=rig;s.m=Motion(rig,D+f'/dl/mocap/{clipname}.bvh');s.B=s.m.B;s.at0=Vector(at);s.when=when;s.rate=rate;s.limits=limits;s.gaze=gaze;s.up_=up_;s.rep=None;s.target=Vector((0,0,3))
        R,s.h0=s.m.world(when/s.m.dt);f=(R['Spine1']@s.B['Spine1'].matrix_local.to_3x3().inverted())@Vector((0,-1,0));s.face=math.atan2(face[1],face[0])-math.atan2(f.y,f.x)
        s.arms=None
        if arms: s.arms=(Motion(rig,D+f'/dl/mocap/{arms[0]}.bvh'),*arms[1:])
    def pose(s,T):
        x=T-clock(FREEZE);t=cl_(s.when+x*s.rate,*s.limits);R,h=s.m.world(t/s.m.dt);d=h-s.h0;d.z=0
        if s.arms:                                              # (clip, time at the freeze, raise start, raise length)
            m,ta,r0,r1=s.arms;w=ease((x-r0)/r1)*(1-ease((x-.42)/.45));A,_=m.world(max(.3,ta+x*.6)/m.dt);C=R['Spine2']@A['Spine2'].inverted()
            for n in ARMS: R[n]=R[n].to_quaternion().slerp((C@A[n]).to_quaternion(),w).to_matrix()
        m=Matrix.Rotation(s.face,3,'Z')
        for k in R: R[k]=m@R[k]
        p=s.at0+m@d;p.z=h.z
        if s.up_ and UP<t<DOWN: u=(t-UP)/(DOWN-UP);p.z+=s.up_*4*u*(1-u)
        human(R,s.B,s.target-(p+Vector((0,0,.62))),.9*ease((T-s.gaze[0])/s.gaze[1]),s.rep);clear_hands(R,s.B,lambda:s.chain(R,p));s.P=s.chain(R,p)
        if not(s.up_ and UP-.02<t<DOWN+.02):                    # the lower foot stands on the floor
            low=min(s.P[q+k].z-s.B[q+k].head_local.z for q in('Left','Right') for k in('Foot','ToeBase'));p.z-=low
        return R,p
cl_=lambda x,a,b:max(a,min(b,x))
