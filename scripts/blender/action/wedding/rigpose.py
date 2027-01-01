"""Turns the jump solver's joints into bone rotations for the MPFB skeleton."""
import bpy, os, numpy as np
from mathutils import Matrix, Vector, Quaternion
from fig import V, nz, rx, ry, rz, ik
from body import human,LIFT
short=lambda n:n.split(':')[-1]
M=lambda a:Matrix(np.asarray(a).tolist())
def fr(d,h):            # frame from a direction and a hinge axis
    d=nz(d); h=nz(h-d*(d@h)); return np.stack([h,d,np.cross(h,d)],1)
def order(rig):
    out=[]
    def go(b):
        out.append(b)
        for c in b.children: go(c)
    for b in rig.data.bones:
        if not b.parent: go(b)
    return out
class Rig:
    def __init__(s,rig,seed=0):
        s.rig=rig; s.B={short(b.name):b for b in rig.data.bones}; s.ord=order(rig); s.rng=np.random.default_rng(seed)
        h=lambda n:np.array(s.B[n].head_local); s.h=h; X=V(1,0,0); s.rest={b.name:np.array(b.matrix_local.to_3x3()) for b in rig.data.bones}
        s.F={}
        for S_,sg in(('Left',1),('Right',-1)):
            u=h(S_+'ForeArm')-h(S_+'Arm'); f=h(S_+'Hand')-h(S_+'ForeArm'); hg=nz(np.cross(u,f)); s.F[S_+'Arm']=fr(u,hg); s.F[S_+'ForeArm']=fr(f,hg)
            k=h(S_+'HandMiddle1')-h(S_+'Hand'); a=h(S_+'HandIndex1')-h(S_+'HandPinky1'); pn=nz(np.cross(k,a))*sg      # palm normal
            th=h(S_+'HandThumb1')-h(S_+'Hand'); s.F[S_+'Hand']=fr(k,np.cross(pn,k)); s.pn0=pn
            s.F[S_+'UpLeg']=fr(h(S_+'Leg')-h(S_+'UpLeg'),X); s.F[S_+'Leg']=fr(h(S_+'Foot')-h(S_+'Leg'),X)
        s.fing={}
        for S_ in('Left','Right'):
            for n,f in enumerate(('Thumb','Index','Middle','Ring','Pinky')): s.fing[S_+f]=(s.rng.uniform(.05,.32)+.05*n,s.rng.uniform(-.06,.06))
        s.rep={}; s.look=s.rng.uniform(-1,1,3); s.ease=dict(Left=.14+.10*abs(s.look[1]),Right=.14+.10*abs(s.look[2]))
    def pose(s,p,J,clasp=None,grip=None):
        """returns world rotations per bone and the hip position"""
        R={}; Y=rz(p.yaw); Rr=lambda n:s.rest[s.B[n].name]
        R0,R1,Rh=J['R0'],J['R1'],J['Rh']; mid=M(R0).to_quaternion().slerp(M(R1).to_quaternion(),.5).to_matrix(); mid=np.array(mid)
        R['Hips']=R0@Rr('Hips'); R['Spine']=(R0*.5+mid*.5)@Rr('Spine') if 0 else mid@Rr('Spine'); R['Spine1']=R1@Rr('Spine1'); R['Spine2']=R1@Rr('Spine2')
        hd=Rh@ry(.10*s.look[0])@rx(.05*s.look[1]-.03)@rz(.22*s.look[2]); nk=np.array(M(R1).to_quaternion().slerp(M(hd).to_quaternion(),.5).to_matrix()); R['Neck']=nk@Rr('Neck'); R['Head']=hd@Rr('Head')
        h=s.h; midhip=(h('LeftUpLeg')+h('RightUpLeg'))/2; hips=J['P']+R0@(h('Hips')-midhip)
        # chest position on this skeleton, needed for joined hands
        pos=hips.copy()
        for a,b,r in(('Hips','Spine',R0),('Spine','Spine1',mid),('Spine1','Spine2',R1)): pos=pos+r@(h(b)-h(a))
        for i,(S_,sg) in enumerate((('Right',-1),('Left',1))):
            u=nz(J['elb'][i]-J['sho'][i]); f=nz(J['hand'][i]-J['elb'][i]); up=float((R1.T@u)[2]); k_=min(1,max(0,(up+.35)/1.25)); lift=np.radians(LIFT)*k_*k_*(3-2*k_)
            Rc=R1@ry(-sg*lift); R[S_+'Shoulder']=Rc@Rr(S_+'Shoulder'); sh=pos+R1@(h(S_+'Shoulder')-h('Spine2'))+Rc@(h(S_+'Arm')-h(S_+'Shoulder'))
            l1=np.linalg.norm(h(S_+'ForeArm')-h(S_+'Arm')); l2=np.linalg.norm(h(S_+'Hand')-h(S_+'ForeArm'))
            hg=np.cross(u,f)
            if clasp is not None and i==clasp[0]:
                e,w=ik(sh,clasp[1],l1,l2,u*0+J['elb'][i]-(J['sho'][i]+J['hand'][i])/2+V(0,0,-.12)); u=nz(e-sh); f=nz(w-e); hg=np.cross(u,f)
            R[S_+'Arm']=fr(u,hg)@s.F[S_+'Arm'].T@Rr(S_+'Arm')
            hd_=nz(f+ .22*(R1@V(-sg*.2,-.25,.1))+(.40*(R1@V(0,-1,0)) if S_ in getattr(p,'fists',()) else 0)) ; 
            if clasp is not None and i==clasp[0]: hd_=nz(clasp[2]); pn=clasp[3]
            else: pn=R1@V(-sg*(.55 if up>.2 else .8),-1 if up>.2 else -.25,0)
            Hf=fr(hd_,np.cross(pn,hd_)); Fr0=fr(f,hg)                        # untwisted forearm frame
            rel=s.F[S_+'ForeArm'].T@s.F[S_+'Hand']; a=(Fr0@rel)              # hand as it would hang untwisted
            swing=np.array(Vector(a[:,1]).rotation_difference(Vector(hd_)).to_matrix())@a; tw=np.arctan2(Hf[:,0]@swing[:,2],Hf[:,0]@swing[:,0]); m_=1.7 if f[2]>-.3 or clasp is not None else .35; print('twist',S_,round(float(tw),2)) if os.environ.get('TW') else 0; tw=np.clip(tw,-m_,m_)     # a hanging hand keeps its natural turn
            rot=lambda ax,an:np.array(Quaternion(Vector(ax),an).to_matrix()); sgn=-1
            R[S_+'ForeArm']=rot(f,sgn*tw*.6)@Fr0@s.F[S_+'ForeArm'].T@Rr(S_+'ForeArm'); Hn=rot(hd_,sgn*tw)@swing; R[S_+'Hand']=Hn@s.F[S_+'Hand'].T@Rr(S_+'Hand')
            tl=J['knee'][i]-J['hip'][i]; sl=J['ank'][i]-J['knee'][i]; fwd=J['knee'][i]-(J['hip'][i]+J['ank'][i])/2; n=np.linalg.norm(fwd)
            pole=nz(fwd) if n>.02 else -R0[:,1]; hg=np.cross(pole,nz(tl)); hg=hg if hg@R0[:,0]>0 else hg     # hinge = body side axis when the knee points ahead
            R[S_+'UpLeg']=fr(tl,hg)@s.F[S_+'UpLeg'].T@Rr(S_+'UpLeg'); R[S_+'Leg']=fr(sl,hg)@s.F[S_+'Leg'].T@Rr(S_+'Leg'); R[S_+'Foot']=J['foot'][i]@Rr(S_+'Foot'); R[S_+'ToeBase']=J['foot'][i]@rx(-.12)@Rr(S_+'ToeBase')
        Q={k:M(v) for k,v in R.items()}; human(Q,s.B,rep=s.rep); return {k:np.array(v) for k,v in Q.items()},hips
    def apply(s,R,hip,w=1.,curl=1.,holds=(),fists=()):
        """w blends from the rest pose; fingers relax by their own amounts"""
        G={}
        for b in s.ord:
            t=short(b.name); rest=b.matrix_local.to_3x3(); base=(G[b.parent.name]@(b.parent.matrix_local.to_3x3().inverted()@rest)) if b.parent else rest
            g=base
            if t in R:
                q=M(R[t]).to_quaternion(); g=(rest.to_quaternion().slerp(q,w) if w<1 else q).to_matrix()
            else:
                for k,(c,sp) in s.fing.items():
                    if t.startswith(k.replace('Left','LeftHand').replace('Right','RightHand')) and t[-1] in '123':
                        side='Left' if t.startswith('Left') else 'Right'; hold=side in holds; fist=side in fists; th='Thumb' in t
                        Dh=np.array(G[s.B[side+'Hand'].name]@s.B[side+'Hand'].matrix_local.to_3x3().inverted()); kn=Dh@(s.h(side+'HandIndex1')-s.h(side+'HandPinky1')); q_=side+'Hand'+k[len(side):]
                        if not th: fd=nz(Dh@(s.h(q_+'2')-s.h(q_+'1'))); kn=kn-fd*(kn@fd)          # every finger hinges square to its own length
                        ax=nz(kn)*(1 if side=='Left' else -1)
                        j=int(t[-1])-1; n=('Thumb','Index','Middle','Ring','Pinky').index(k[len(side):])
                        if hold: c=(.35*.55 if th else .75)*w
                        elif fist: c=0. if th else s.FF[j]*w                      # knuckle, middle joint, fingertip; the thumb is laid over them afterwards
                        else: c=((.05,.10,.08)[j] if th else s.ease[side]*(.45,.85,.40)[j]*(1+.16*(n-1))+(.03*np.sin(n*2.1+s.look[0]*3)))*w     # open hand: fingers bend a little more toward the little finger
                        g=Quaternion(Vector(ax),c*s.csign).to_matrix()@base
            pb=s.rig.pose.bones[b.name]; pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=(base.inverted()@g).to_quaternion(); G[b.name]=g
            if b.parent is None: pb.location=rest.inverted()@(Vector(hip)-b.head_local)*1.
        for side in fists: s.thumb(side,G,w)
    def thumb(s,side,G,w):
        """lays the thumb across the closed index and middle fingers"""
        n=lambda k:s.B[side+'Hand'+k]; D={}; X={}
        dl=lambda b:np.array(G[b.name]@b.matrix_local.to_3x3().inverted()); hd=lambda b:np.array(b.head_local)
        def pos(b): return np.zeros(3) if b.name==s.B[side+'Hand'].name else pos(b.parent)+dl(b.parent)@(hd(b)-hd(b.parent))
        kn=s.h(side+'HandIndex1')-s.h(side+'HandPinky1'); ax=nz(kn)*(1 if side=='Left' else -1)*s.csign; fd=nz(s.h(side+'HandMiddle2')-s.h(side+'HandMiddle1')); back=-nz(np.cross(ax,fd))
        a_,b_,o_=s.TT; ph=lambda f:pos(n(f+'2'))*(1-b_)+pos(n(f+'3'))*b_; tgt=(1-a_)*ph('Index')+a_*ph('Middle')+dl(n('Middle2'))@back*o_
        T=[n('Thumb1'),n('Thumb2'),n('Thumb3')]; tip=lambda:pos(T[2])+dl(T[2])@(np.array(T[2].tail_local)-hd(T[2])); base={b.name:G[b.name].copy() for b in T}; lim=s.TL; own=[Quaternion() for _ in T]; loc=[(b.parent.matrix_local.to_3x3().inverted()@b.matrix_local.to_3x3()) for b in T]
        def fk():
            for b,q,l in zip(T,own,loc): G[b.name]=G[b.parent.name]@l@q.to_matrix()
        fk()
        for _ in range(40):
            for i in(2,1,0):
                o=pos(T[i]); a,b_=nz(tip()-o),nz(tgt-o); q=Vector(a).rotation_difference(Vector(b_)); q=Quaternion().slerp(q,.5); L=G[T[i].name].to_quaternion(); own[i]=(own[i]@(L.inverted()@q@L)).normalized()
                if own[i].w<0: own[i].negate()
                if own[i].angle>lim[i]: own[i]=Quaternion(own[i].axis,lim[i])
                fk()
        s.gap=float(np.linalg.norm(tip()-tgt))
        for b,q in zip(T,own): s.rig.pose.bones[b.name].rotation_quaternion=Quaternion().slerp(q,w)
    csign=1; FF=(1.5,1.8,.8); TL=(1.6,.5,.3); TT=(1.,.6,.013)      # fist: finger bends, thumb limits, where the thumb tip lands
    def key(s,f):
        for pb in s.rig.pose.bones: pb.keyframe_insert('rotation_quaternion',frame=f)
        s.rig.pose.bones[s.ord[0].name].keyframe_insert('location',frame=f)

def clasp_of(idx,J):
    """where a joined hand goes: arm index, wrist point, hand direction, palm normal"""
    if 'clasp' not in J: return None
    from cast import GROOM
    sd=1 if idx==GROOM else 0; sg=1 if sd else -1; m=J['clasp']; d=nz(J['hdir'][sd]*.5+V(0,0,.9)); pn=V(sg*1,0,0)
    if J['hdir'][sd][2]<.1: d=nz(V(sg*.35,-.1,-1))
    return (sd,m-V(sg*.022,0,0)-d*.05,d,pn)
