"""Hands with a purpose: fingers that close on the ball until they touch it, and loose or spread fingers for everyone else."""
import math
from mathutils import Matrix,Vector,Quaternion
from player import short,order
FN=('Index','Middle','Ring','Pinky')
class Hand:
    """one hand on the resting skeleton. ex: finger rotations in each bone's own frame, as apply() wants them"""
    def __init__(s,B,side):
        s.B,s.side=B,side;h=lambda n:B[side+'Hand'+n].head_local.copy();s.h=h;s.w=h('')
        s.f=(h('Middle1')-s.w).normalized();a=h('Index1')-h('Pinky1');n=s.f.cross(a).normalized()*(1 if side=='Left' else -1);s.n=-n if n.z>0 else n
        s.a=(a-s.f*a.dot(s.f)).normalized();s.ex={}                                 # f along the fingers, n out of the palm, a towards the thumb
    def fk(s,k):
        """joints of a finger, and its tip, with the current rotations"""
        G=s.B[s.side+'Hand'].matrix_local.to_3x3();P=[];p=None;prev=s.B[s.side+'Hand']
        for i in(1,2,3):
            n=f'{s.side}Hand{k}{i}';b=s.B[n];rel=prev.matrix_local.to_3x3().inverted();p=(b.head_local.copy() if i==1 else p+G@(rel@(b.head_local-prev.head_local)));base=G@(rel@b.matrix_local.to_3x3());G=base@s.ex.get(n,Quaternion()).to_matrix();P.append((n,p.copy(),base.copy(),G.copy()));prev=b
        end=P[2][1]+P[2][3]@(prev.matrix_local.to_3x3().inverted()@(prev.tail_local-prev.head_local));return P,end
    def turn(s,n,base,q):
        """adds a rotation given in resting-body axes"""
        b=base.to_quaternion();s.ex[n]=(b.inverted()@q@b)@s.ex.get(n,Quaternion())
    def finger(s,k,spread,bends):
        """spread sideways, then fold at the three joints; angles in radians"""
        for i in(1,2,3): s.ex.pop(f'{s.side}Hand{k}{i}',None)
        P,e=s.fk(k)
        if spread: s.turn(P[0][0],P[0][2],Quaternion(s.n,spread*(1 if s.n.dot(s.f.cross(s.a))>0 else -1)))
        for i,c in enumerate(bends):
            P,e=s.fk(k);nx=(P[i+1][1] if i<2 else e);d=(nx-P[i][1]).normalized();ax=d.cross(s.n).normalized();s.turn(P[i][0],P[i][2],Quaternion(ax,c))
    def wrap(s,c,R,pad=.009,spread=(.27,.06,-.18,-.44)):
        """each joint folds until the next one rests on the ball; returns how far every joint ends from its surface"""
        gap={};lim=(1.35,1.5,1.0)
        for k,sp in zip(FN,spread):
            b=[0.,0.,0.]
            for i in range(3):
                best=None
                for q in range(-12,41):
                    x=q/40*lim[i]*(1 if q>0 or not i else 1.4)
                    pass
                    b[i]=x;s.finger(k,sp,b);P,e=s.fk(k);t=(P[i+1][1] if i<2 else e);m=(P[i][1]+t)/2;g=min((t-c).length,(m-c).length+.001)-R-pad
                    if best is None or abs(g)<best[0]: best=(abs(g),x,g)
                b[i]=best[1]
            s.finger(k,sp,b);P,e=s.fk(k);gap[k]=[round((p-c).length-R-pad,3) for p in(P[1][1],P[2][1],e)]+[round(math.degrees(x)) for x in b]
        best=None
        for a in(.55,.65,.75,.85):                                                   # the widest place on the ball the thumb can reach
            for f in(.25,.0,-.25,-.45): 
                g=s.thumb(c+(s.a*a-s.n*math.sqrt(max(.05,1-a*a-f*f))+s.f*f).normalized()*(R+.011),(1.25,.6,.5));q=g-a*.012
                if best is None or q<best[0]: best=(q,g,a,f,{k:v.copy() for k,v in s.ex.items()})
        s.ex=best[4];gap['Thumb']=best[1:4];return gap
    def thumb(s,goal,lim):
        for i in(1,2,3): s.ex.pop(f'{s.side}HandThumb{i}',None)
        for _ in range(60):
            for i in(2,1,0):
                P,e=s.fk('Thumb');n,o,base,G=P[i];q=(e-o).rotation_difference(goal-o);q=Quaternion().slerp(q,.4);
                own=s.ex.get(n,Quaternion());g=G.to_quaternion();own=(own@(g.inverted()@q@g)).normalized()
                if own.w<0: own.negate()
                if own.angle>lim[i]: own=Quaternion(own.axis,lim[i])
                s.ex[n]=own
        return round((s.fk('Thumb')[1]-goal).length,3)
def mix(A,B,w): return {k:A.get(k,Quaternion()).slerp(B.get(k,Quaternion()),w) for k in{*A,*B}}
def loose(B,side,curl=.30,spread=1.,seed=0):
    """an open hand in play: fingers fan out, the little finger bends more than the first, the thumb stands away"""
    H=Hand(B,side)
    for j,(k,sp) in enumerate(zip(FN,(.16,.03,-.10,-.26))):
        c=curl*(1+.22*(j-1.2))+.05*math.sin(seed*2.3+j*1.9);H.finger(k,sp*spread,(c*.55,c*1.15,c*.6))
    P,e=H.fk('Thumb');H.thumb(P[0][1]+(H.a*.75*spread+H.f*.55+H.n*.30).normalized()*(e-P[0][1]).length,(.7,.35,.3));return H.ex
