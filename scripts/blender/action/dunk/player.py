"""The player: an MPFB body on a full-finger skeleton, driven by CMU motion capture."""
import bpy, sys, os, math, numpy as np
from mathutils import Matrix, Vector, Quaternion
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D)
_src=open(D+'/clips.py').read().split('for f in sys.argv[1:]:')[0]; exec(_src)
DATA=D+'/blender_profile/extensions/.user/user_default/mpfb/data/'
YUP=np.array([[1,0,0],[0,0,-1],[0,1,0]],float)

def fk_full(J,A):
    """world position and rotation of every source joint, in Blender axes"""
    k=0;P=[];Q=[]
    for j in J:
        off=np.repeat(j['o'][None],len(A),0).copy();R=np.repeat(np.eye(3)[None],len(A),0)
        for c in j['c']:
            v=A[:,k];k+=1
            if 'pos' in c: off[:,'XYZ'.index(c[0])]=v if j['p']<0 else off[:,'XYZ'.index(c[0])]
            else: R=R@rot(c[0],v)
        if j['p']<0: P.append(off);Q.append(R)
        else: P.append(P[j['p']]+np.einsum('nij,nj->ni',Q[j['p']],off));Q.append(Q[j['p']]@R)
    P=np.einsum('ij,anj->ani',YUP,np.array(P)); Q=np.einsum('ij,anjk,kl->anil',YUP,np.array(Q),YUP.T)
    return P,Q

def human(name='Player',macro=None,skin='young_african_male',hair=None,brows='eyebrow001'):
    from bl_ext.user_default.mpfb.services.humanservice import HumanService as H
    m=dict(gender=1.0,age=0.5,muscle=0.88,weight=0.42,proportions=0.85,height=0.86,cupsize=0.5,firmness=0.5,race=dict(asian=0.0,caucasian=0.0,african=1.0))
    m.update(macro or {})
    b=H.create_human(macro_detail_dict=m); b.name=name
    rig=H.add_builtin_rig(b,'mixamo')
    H.set_character_skin(DATA+f'skins/{skin}/{skin}.mhmat',b,skin_type='ENHANCED_SSS')
    parts=[('eyes','high-poly'),('eyebrows',brows),('eyelashes','eyelashes01')]+([('hair',hair)] if hair else [])
    for kind,n in parts:
        try: H.add_mhclo_asset(DATA+f'{kind}/{n}/{n}.mhclo',b,asset_type=kind.capitalize(),subdiv_levels=0,material_type='MAKESKIN')
        except Exception as e: print('PART',kind,n,e)
    b.modifiers.new('Smooth','SUBSURF').render_levels=2
    return b,rig

MAP=dict(Hips='Hips',Spine='LowerBack',Spine1='Spine',Spine2='Spine1',Neck='Neck',Head='Head')
for s in('Left','Right'):
    for t in('Shoulder','Arm','ForeArm','Hand','UpLeg','Leg','Foot','ToeBase'): MAP[s+t]=s+t
AIM={'Shoulder':'Arm','Arm':'ForeArm','ForeArm':'Hand','Hand':'HandIndex1','UpLeg':'Leg','Leg':'Foot','Foot':'ToeBase'}

def order(rig):
    out=[]
    def go(b):
        out.append(b)
        for c in b.children: go(c)
    for b in rig.data.bones:
        if not b.parent: go(b)
    return out

def short(n): return n.split(':')[-1]

class Motion:
    def __init__(self,rig,clip):
        self.rig=rig; J,self.dt,A=load(clip); n=[j['n'] for j in J]; self.n=n
        self.P,self.Q=fk_full(J,A); B={short(b.name):b for b in rig.data.bones}; self.B=B
        leg=np.linalg.norm(J[n.index('LeftLeg')]['o'])+np.linalg.norm(J[n.index('LeftFoot')]['o'])
        self.s=((B['LeftLeg'].head_local-B['LeftUpLeg'].head_local).length+(B['LeftFoot'].head_local-B['LeftLeg'].head_local).length)/leg
        feet=[i for i,x in enumerate(n) if 'Toe' in x]; self.floor=np.percentile(self.P[feet][:,:,2].min(0),5)
        self.C={}
        for t,s in MAP.items():
            q=Quaternion()
            for side in('Left','Right'):
                part=t[len(side):] if t.startswith(side) else None
                if part in AIM and part!='Foot':          # a flat foot stays flat, so the shoe does not crease
                    v=np.zeros(3);k=n.index(side+AIM[part])
                    while J[k]['n']!=s: v=v+J[k]['o'];k=J[k]['p']
                    v=Vector(YUP@v); tip=B[t].tail_local-B[t].head_local
                    child=B.get(side+AIM[part]); 
                    if child: tip=child.head_local-B[t].head_local
                    q=tip.rotation_difference(v)
            self.C[t]=q.to_matrix()
    def world(self,f):
        """target world rotations and hip position at (fractional) source frame f"""
        a=int(math.floor(f));b=min(a+1,self.P.shape[1]-1);w=f-a;R={}
        for t,s in MAP.items():
            i=self.n.index(s); q=Matrix(self.Q[i,a]).to_quaternion().slerp(Matrix(self.Q[i,b]).to_quaternion(),w)
            R[t]=q.to_matrix()@self.C[t]@self.B[t].matrix_local.to_3x3()
        p=(1-w)*self.P[0,a]+w*self.P[0,b]; h=Vector(p)*self.s; h.z-=self.floor*self.s
        return R,h

def apply(rig,R,hip,extra=None):
    """poses the skeleton from world rotations; bones without one follow their parent"""
    G={}
    for b in order(rig):
        t=short(b.name); pb=rig.pose.bones[b.name]; rest=b.matrix_local.to_3x3()
        if b.parent: rel=b.parent.matrix_local.to_3x3().inverted()@rest; base=G[b.parent.name]@rel
        else: base=rest
        g=R.get(t,base)
        if extra and t in extra: g=base@extra[t].to_matrix() if t not in R else R[t]@extra[t].to_matrix()
        pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=(base.inverted()@g).to_quaternion(); G[b.name]=g
        if not b.parent: pb.location=b.matrix_local.to_3x3().inverted()@(hip-b.head_local)
    bpy.context.view_layer.update()
