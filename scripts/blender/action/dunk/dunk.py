"""The dunk: motion, ball and timing. Player runs towards -y; the camera sits past the baseline looking back at them."""
from player import *
from kit import uniform
import json
CLIP=D+'/dl/mocap/124_06.bvh'; UP,DOWN=3.07,3.79     # take-off and landing in the clip
STRETCH=1.28; EXTRA=.42; PEAK=3.44; FPS=60; START,END=1.7,4.05
R_BALL=.121; RIM=3.05; R_RIM=.2285

def clock(t):   # clip time -> scene time
    return t if t<UP else UP+(t-UP)*STRETCH if t<DOWN else UP+(DOWN-UP)*STRETCH+(t-DOWN)
def clip(T):
    a=UP+(DOWN-UP)*STRETCH
    return T if T<UP else UP+(T-UP)/STRETCH if T<a else DOWN+T-a
ease=lambda x:(lambda x:x*x*(3-2*x))(max(0,min(1,x)))
lerp=lambda a,b,w:a+(b-a)*w

class Dunk:
    def __init__(s,rig):
        s.rig=rig; s.m=Motion(rig,CLIP); B=s.m.B; s.B=B
        s.len=[(B['RightForeArm'].head_local-B['RightArm'].head_local).length,(B['RightHand'].head_local-B['RightForeArm'].head_local).length]
        s.fwd=1; s.palm={}
        for h in('Left','Right'):
            f=(B[h+'HandMiddle1'].head_local-B[h+'Hand'].head_local).normalized(); a=(B[h+'HandIndex1'].head_local-B[h+'HandPinky1'].head_local)
            n=f.cross(a).normalized()*(1 if h=='Left' else -1)
            # the palm looks down in the rest pose
            if n.z>0: n=-n
            s.palm[h]=(f,n)
        hp=s.at(PEAK)[1]; s.rim=Vector((0,0,0)); R,h=s.base(PEAK); g=s.chain(R,h)
        p=g['RightArm']; s.rim=Vector((p.x-.10,p.y-.56,RIM))
    def base(s,t):
        R,h=s.m.world(t/s.m.dt)
        if UP<t<DOWN:
            u=(t-UP)/(DOWN-UP); h.z+=EXTRA*4*u*(1-u)
            axis=(s.B['RightUpLeg'].head_local-s.B['LeftUpLeg'].head_local).normalized(); axis=(R['Hips']@s.B['Hips'].matrix_local.to_3x3().inverted()@axis).normalized()
            k=ease(u/.42)*(1-ease((u-.62)/.34))
            for side,th,kn in(('Right',46,78),('Left',10,48)):
                a=Matrix.Rotation(math.radians(th*k)*s.fwd,3,axis); c=Matrix.Rotation(math.radians((th-kn)*k)*s.fwd,3,axis)
                R[side+'UpLeg']=a@R[side+'UpLeg']
                for q in('Leg','Foot','ToeBase'): R[side+q]=c@R[side+q]
        return R,h
    def at(s,t): return s.base(t)
    def chain(s,R,hip):
        """joint positions for a set of world rotations"""
        P={};G={}
        for b in order(s.rig):
            t=short(b.name); rest=b.matrix_local.to_3x3()
            if b.parent:
                p=short(b.parent.name); G[t]=R.get(t,G[p]@(b.parent.matrix_local.to_3x3().inverted()@rest)); P[t]=P[p]+G[p]@(b.parent.matrix_local.to_3x3().inverted()@(b.head_local-b.parent.head_local))
            else: G[t]=R[t];P[t]=hip.copy()
        s.G=G; return P
    def reach(s,R,P,wrist,w,pole=None):
        """bends the right arm so the wrist arrives at a point"""
        S=P['RightArm']; a,b=s.len; W=P['RightHand'].lerp(wrist,w); d=W-S; L=min(d.length,(a+b)*.995); d.normalize()
        old=pole or P['RightForeArm']-S; pole=(old-d*old.dot(d)); pole=pole.normalized() if pole.length>.01 else Vector((-1,0,0))
        c=(a*a+L*L-b*b)/(2*a*L); E=S+d*(a*c)+pole*(a*math.sqrt(max(0,1-c*c))); W=S+d*L
        for t,u,v in(('RightArm',P['RightForeArm']-S,E-S),('RightForeArm',P['RightHand']-P['RightForeArm'],W-E)):
            R[t]=u.rotation_difference(v).to_matrix()@R[t]
        return W
    def ball_hand(s,t):
        """where the ball should be while the right hand carries it to the rim, and the way the palm faces"""
        c=s.rim; k=[(3.17,None),(3.30,Vector((-.12,.62,.40))),(PEAK,Vector((-.01,.16,.24))),(3.52,Vector((0,.05,.16))),(3.57,Vector((0,.0,-.01)))]
        if t>=k[-1][0]: return c+k[-1][1]
        for (a,p),(b,q) in zip(k,k[1:]):
            if a<=t<=b:
                if p is None: return c+q
                return c+p.lerp(q,(t-a)/(b-a))
        return c+k[1][1]
    def pose(s,T):
        t=clip(T); R,h=s.base(t); P=s.chain(R,h); fingers={}
        w=ease((t-3.17)/.11)*(1-ease((t-3.60)/.12)); held=None
        if w>0:
            b=s.ball_hand(t); up=Vector((-.12,.50,.86)).normalized(); wrist=b+up*(R_BALL+.045)+Vector((0,.085,.0)); s.reach(R,P,wrist,w)
            P=s.chain(R,h); f,n=s.palm['Right']; N=(b-P['RightHand']); 
            fd=Vector((.05,-.75,-.28)); fd=(fd-up*fd.dot(up)).normalized(); src=Matrix((f,n,f.cross(n))).transposed(); dst=Matrix((fd,-up,fd.cross(-up))).transposed()
            goal=(dst@src.inverted()@s.B['RightHand'].matrix_local.to_3x3()).to_quaternion(); R['RightHand']=R['RightHand'].to_quaternion().slerp(goal,w).to_matrix(); P=s.chain(R,h)
        s.P=P; return R,h
    def grip(s,h):
        """a point just off the palm, where a held ball sits"""
        f,n=s.palm[h]; r=s.G[h+'Hand']@s.B[h+'Hand'].matrix_local.to_3x3().inverted()
        return (s.P[h+'HandMiddle1']+s.P[h+'Hand'])/2+(r@n)*(R_BALL+.02)+(r@f)*.03
    def ball(s,T):
        t=clip(T); s.pose(T); g=s.grip('Right'); 
        def when(x): s.pose(clock(x)); return s.grip('Right')
        both=lambda:(s.P['RightHandMiddle1']+s.P['LeftHandMiddle1'])/2
        if t<2.33: return g
        if t<2.90:
            a=when(2.33); s.pose(clock(2.90)); c=both(); f=2.50; mid=a.lerp(c,.35); mid.z=R_BALL
            if t<f: k=(t-2.33)/(f-2.33); p=a.lerp(mid,k); p.z=a.z+(R_BALL-a.z)*(k*.8+k*k*.2)
            else: k=(t-f)/(2.90-f); p=mid.lerp(c,k); p.z=R_BALL+(c.z-R_BALL)*(1-(1-k)**2)
            return p
        s.pose(T); b=both()
        if t<3.17: return b
        if t<=3.57:
            q=s.ball_hand(t); return b.lerp(q,ease((t-3.17)/.12))
        k=T-clock(3.57); p=s.rim+Vector((0,-.02*k,-.01-3.2*k*(1 if k<.12 else 1)-4.0*k*k)); 
        if p.z<R_BALL: p.z=R_BALL+.0
        return p

def fingers(right):
    e={}
    for h,c in(('Left',.32),('Right',right)):
        for f in('Index','Middle','Ring','Pinky'):
            for k in(1,2,3): e[f'{h}Hand{f}{k}']=Quaternion((1,0,0),c*(.7 if k==1 else 1))
    return e
def bake(rig,d,ball=None,a=START,b=END):
    """keys every pose at 60 frames a second of scene time; returns the last frame"""
    sc=bpy.context.scene; sc.render.fps=FPS; n=int((clock(b)-a)*FPS)
    for f in range(n+1):
        T=a+f/FPS; p=d.ball(T); R,h=d.pose(T); apply(rig,R,h,fingers(.42))
        for pb in rig.pose.bones:
            pb.keyframe_insert('rotation_quaternion',frame=f+1)
            if not pb.parent: pb.keyframe_insert('location',frame=f+1)
        if ball: ball.location=p; ball.rotation_euler=(-T*4,.3,0) if clip(T)<3.1 else (-12.4,.3,0); ball.keyframe_insert('location',frame=f+1); ball.keyframe_insert('rotation_euler',frame=f+1)
    return n+1
frame=lambda t:(clock(t)-START)*FPS+1
