"""Jump kinematics: each figure's centre of mass is ballistic in flight, feet are planted by IK on the ground."""
import numpy as np
G=9.81; HZ=240; T0=-.6; T1=2.5
V=lambda *a: np.array(a,float)
def nz(v): return v/(np.linalg.norm(v)+1e-9)
def ss(a,b,x):
    x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)
def rx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def ik(a,b,l1,l2,pole):
    d=b-a; L=np.linalg.norm(d); u=d/(L+1e-9); L=min(L,(l1+l2)*.998); b=a+u*L
    x=(l1*l1-l2*l2+L*L)/(2*L); h=np.sqrt(max(0,l1*l1-x*x)); p=pole-u*(pole@u)
    return a+u*x+nz(p)*h,b
def curve(keys,t):
    ts=[k[0] for k in keys]; P=[np.asarray(k[1],float) for k in keys]
    if t<=ts[0]: return P[0]
    if t>=ts[-1]: return P[-1]
    i=max(j for j in range(len(ts)) if ts[j]<=t)
    def m(j): return 0*P[0] if j in(0,len(ts)-1) else (P[j+1]-P[j-1])/(ts[j+1]-ts[j-1])
    h=ts[i+1]-ts[i]; s=(t-ts[i])/h
    return P[i]*(2*s**3-3*s*s+1)+m(i)*h*(s**3-2*s*s+s)+P[i+1]*(3*s*s-2*s**3)+m(i+1)*h*(s**3-s*s)
# arm keys in (out, forward, up): upper arm then forearm
REST=(.16,.04,-1,.1,.3,-1); BACK=(.16,-.8,-.6,.06,-.45,-.85); FRONT=(.25,1,-.05,.12,1,.5); LANDA=(.42,.55,-.65,.25,1,.35)
# leg poses: hip->ankle in leg lengths (out, forward, up), knee pole (out, forward, up), foot pitch in degrees
LEG=dict(easy=(.16,-.34,-.76,.25,1,-.1,75),heels=(.05,-.5,-.56,.12,1,-.3,95),star=(.5,.05,-.82,.3,1,.2,40),front=(.08,.42,-.76,.1,1,.5,15),back=(.06,-.58,-.6,.1,1,-.3,95),tuck=(.16,.1,-.5,.5,1,.5,35),long=(.1,-.12,-.94,.1,1,0,60),kick=(.32,-.42,-.58,.4,1,-.2,85))
class Person:
    def __init__(s,H,x,y,yaw,to,h,legs,arms,end,drift=(0,0),fem=False,lean=0,roll=0,stance=.1,**kw):
        q=np.random.default_rng(int(H*1000)); s.rest=[np.array(REST)+q.uniform((-.06,-.1,0,-.35,0,0),(.12,.15,.05,.15,.55,.25)) for _ in(0,1)]; s.land=[np.array(LANDA)+q.uniform((-.12,-.35,-.2,-.35,-.3,-.5),(.12,.2,.25,.1,0,.4)) for _ in(0,1)]; s.__dict__.update(kw); s.H,s.x,s.y,s.yaw,s.O,s.h=H,x,y,np.radians(yaw),to,h
        s.legs,s.arms,s.end,s.fem,s.lean,s.roll,s.stance=legs,arms,end,fem,lean,roll,stance
        s.l1,s.l2,s.ah,s.fb=.245*H,.246*H,.04*H,.085*H; s.drift=V(*drift)
        s.v=np.sqrt(2*G*h); s.T=.3; s.A=s.B=0; s.L=to+2*s.v/G; s.M=s.L+.2; s.E=s.M+.55
        LL=s.l1+s.l2; s.vec=None
        for _ in range(4):                      # key heights depend on key times and vice versa
            s.B=s.O-s.T; s.A=s.B-.46
            s.zs=s.key(s.A-.01,LL*.985); s.zc=s.key(s.B,LL*.66); s.zo=s.key(s.O,LL*.985); s.zl=s.key(s.L,LL*.95); s.zm=s.key(s.M,LL*.74)
            s.T=2*(s.zo-s.zc)/s.v
            fall=np.sqrt(2*G*(s.zo+s.h-s.zl)); s.vl=fall; s.L=s.O+(s.v+fall)/G; s.T2=2*(s.zl-s.zm)/fall; s.M=s.L+s.T2; s.E=s.M+.55
        s.vec=[None,None]
        a=s.solve(s.O-1e-5); b=s.solve(s.L+1e-5)
        s.vec=[[a['ank'][i]-a['hip'][i] for i in(0,1)],[b['ank'][i]-b['hip'][i] for i in(0,1)]]
    def pitch(s,t):
        if t<=s.O: return np.radians(52)*ss(s.O-.5*s.T,s.O,t)**1.3
        return np.radians(24)*(1-ss(s.L,s.L+.1,t))
    def base(s,t):   # horizontal path of the body
        d=s.drift; T2=s.T2 if hasattr(s,'T2') else .2
        if t<s.B: k=0
        elif t<s.O: k=(t-s.B)**2/(2*s.T)
        elif t<s.L: k=s.T/2+t-s.O
        else: u=min(t-s.L,T2); k=s.T/2+s.L-s.O+u-u*u/(2*T2)
        return V(s.x,s.y)+d*k
    def feet(s,t):
        Y=rz(s.yaw); ph=s.pitch(t); air=s.O<t<s.L; out=[]
        c=s.base(s.O-1e-6)-s.drift*s.T/2 if t<=s.O else s.base(9)
        for sd in(-1,1):
            ball=V(c[0],c[1],0)+Y@V(sd*(s.stance+(.05 if t>s.O else 0)),-.05,0)
            r=rx(ph)                            # heel lifts about the ball of the foot
            ank=ball+Y@(rx(ph)@V(0,s.fb,s.ah)); out.append((ball,ank))
        return out
    def armdirs(s,t,i):
        k=s.O+.1; a=s.arms[i]
        K=[(s.A,s.rest[i]),(s.B,BACK),(s.B+.62*s.T,FRONT),(k,a),(s.O+.68*(s.L-s.O),a),(s.L+.07,s.land[i]),(s.M+.38,s.end[i])]
        d=curve(K,t); w=.025*np.sin(9*t+s.O*40+i)*ss(s.M,s.E,t); return nz(d[:3]+V(w,0,w)),nz(d[3:]+V(0,w,2*w))
    def pose(s,P,t):
        """Joints for pelvis position P at time t."""
        H=s.H; Y=rz(s.yaw); air=s.O<t<s.L
        cr=ss(s.A,s.B,t)*(1-ss(s.B,s.O,t)); la=ss(s.L-.04,s.M,t)*(1-ss(s.M,s.E,t)); fl=ss(s.O-.05,s.O+.2,t)*(1-ss(s.L-.2,s.L,t))
        lg=.07*np.sin(12*(t-s.M)+s.O*30)*ss(s.M,s.E,t)
        ln=np.radians(2+36*cr+20*la+s.lean*fl)+lg; ro=np.radians(s.roll)*fl
        R0=Y@ry(ro)@rx(ln); R1=Y@ry(ro*1.3)@rx(ln*.72-.12*fl); Rh=Y@ry(ro*.6)@rx(ln*.12-.16*fl-.1*cr*0+lg)
        W=P+R0@V(0,0,.115*H); C=W+R1@V(0,0,.168*H); N=C+R1@V(0,.004*H,.045*H); Hd=N+Rh@V(0,-.012*H,.072*H)
        J=dict(P=P,W=W,C=C,N=N,Hd=Hd,R0=R0,R1=R1,Rh=Rh,hip=[],knee=[],ank=[],foot=[],sho=[],elb=[],hand=[],hdir=[])
        LL=s.l1+s.l2
        for i,sd in enumerate((-1,1)):
            hip=P+R0@V(sd*.052*H,0,-.004*H); g=s.feet(t)[i]; pole=Y@nz(V(sd*.22,-1,0))
            if air and s.vec and s.vec[0] is not None:
                q=LEG[s.legs[i]]; pv=Y@ry(ro)@V(sd*q[0],-q[1],q[2])*LL; f=(t-s.O)/(s.L-s.O)
                w0=ss(0,.44,f); w1=ss(.52,1,f); v=s.vec[0][i]*(1-w0)+pv*w0; v=v*(1-w1)+s.vec[1][i]*w1; ww=w0*(1-w1)
                pole=nz(pole*(1-ww)+Y@nz(V(sd*q[3],-q[4],q[5]))*ww); kn,an=ik(hip,hip+v,s.l1,s.l2,pole)
                ph=(1-w0)*np.radians(52)+w0*np.radians(q[6]); ph=ph*(1-w1)+np.radians(24)*w1
            else: kn,an=ik(hip,g[1],s.l1,s.l2,pole); ph=s.pitch(t)
            J['hip'].append(hip);J['knee'].append(kn);J['ank'].append(an);J['foot'].append(Y@rz(sd*.18)@rx(ph))
            u,f=s.armdirs(t,i); R=R1; up=max(0,u[2]); sh=C+R@V(sd*(.112 if not s.fem else .1)*H,0,(-.012+.022*up)*H)
            loc=lambda d:R@V(sd*d[0],-d[1],d[2])
            e=sh+loc(u)*.178*H; w=e+loc(f)*.15*H; J['sho'].append(sh);J['elb'].append(e);J['hand'].append(w);J['hdir'].append(loc(f))
        return J
    def com(s,J):
        m=.0; c=np.zeros(3)
        def ad(w,p):
            nonlocal m,c; m+=w; c=c+w*p
        ad(.142,J['P']+J['R0']@V(0,0,.03*s.H)); ad(.139,(J['W']*.6+J['C']*.4)); ad(.216,J['C']-J['R1']@V(0,0,.045*s.H)); ad(.081,J['Hd'])
        for i in(0,1):
            ad(.1,J['hip'][i]*.567+J['knee'][i]*.433); ad(.0465,J['knee'][i]*.567+J['ank'][i]*.433); ad(.0145,J['ank'][i])
            ad(.028,J['sho'][i]*.564+J['elb'][i]*.436); ad(.022,(J['elb'][i]+J['hand'][i])/2)
        return c/m
    def key(s,t,ext):   # COM height with the hip a given distance above the ankle
        b=s.base(t); a=s.feet(t)[0][1]; P=V(b[0],b[1],a[2]+ext); return s.com(s.pose(P,t))[2]
    def zcom(s,t):
        if t<s.A: return s.zs
        if t<s.B: return s.zs+(s.zc-s.zs)*ss(s.A,s.B,t)
        if t<s.O: return s.zc+s.v/s.T*(t-s.B)**2/2
        if t<s.L: u=t-s.O; return s.zo+s.v*u-G*u*u/2
        if t<s.M: u=t-s.L; return s.zl-s.vl*u+s.vl/s.T2*u*u/2
        return s.zm+(s.zs-.004-s.zm)*ss(s.M,s.E,t)
    def solve(s,t):
        b=s.base(t); tg=V(b[0],b[1],s.zcom(t)); P=tg.copy()
        for _ in range(9): J=s.pose(P,t); P=P+tg-s.com(J)
        return s.pose(P,t)
def link(a,b,JA,JB,ia,ib):
    """Joined hands for the couple: both arms reach the same point."""
    m=(JA['hand'][ia]+JB['hand'][ib])/2
    for p,J,i in((a,JA,ia),(b,JB,ib)):
        e,h=ik(J['sho'][i],m,.178*p.H,.15*p.H,J['elb'][i]-(J['sho'][i]+m)/2+V(0,0,-.05)); J['elb'][i]=e; J['hdir'][i]=nz(h-e); J['hand'][i]=h
class Cloth:
    """Small position-based cloth; row 0 is pinned to the body each step."""
    def __init__(s,rest,ring,drag,stiff=14):
        s.x=rest.copy(); s.p=rest.copy(); s.ring,s.drag,s.n=ring,drag,stiff; m,n,_=rest.shape
        D=lambda a,b:np.linalg.norm(rest[a]-rest[b],axis=-1); s.sets=[]
        S=slice
        for k in(0,1): a=(S(k,m-1,2),S(None)); b=(S(k+1,m,2),S(None)); s.sets.append((a,b,D(a,b),1.))
        cols=[(k,range(k,n if ring else n-1,2)) for k in(0,1)]
        for k,r in cols:
            i=np.array(list(r)); j=(i+1)%n; a=(S(1,None),i); b=(S(1,None),j); s.sets.append((a,b,D(a,b),.8))
        for k in(0,1):
            for o in(1,-1):
                i=np.arange(n) if ring else np.arange(max(0,-o),n-max(0,o)); j=(i+o)%n
                a=(S(k,m-1,2),i); b=(S(k+1,m,2),j); s.sets.append((a,b,D(a,b),.25))
    def step(s,pin,caps,dt):
        x=s.x; v=(x-s.p)*np.exp(-s.drag*dt); s.p=x.copy(); x=x+v; x[1:,:,2]-=G*dt*dt; x[0]=pin
        for it in range(s.n):
            for a,b,L,k in s.sets:
                d=x[b]-x[a]; l=np.linalg.norm(d,axis=-1,keepdims=True)+1e-9; c=d*((l-L[...,None])/l)*.5*k
                x[a]+=c; x[b]-=c
            x[0]=pin
            if it%4==3 or it==s.n-1:
                for A,B,r in caps:
                    ab=B-A; q=x[1:]-A; u=np.clip((q@ab)/(ab@ab+1e-9),0,1)[...,None]; q=q-u*ab; l=np.linalg.norm(q,axis=-1,keepdims=True)+1e-9
                    x[1:]+=q/l*np.maximum(0,r-l)
                x[1:,:,2]=np.maximum(x[1:,:,2],.012)
        s.x=x
