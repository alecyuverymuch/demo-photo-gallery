"""Strand hair. Guides are combed on the still head, swung through the jump, then multiplied into fine strands."""
import bpy, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from rigpose import short
G=9.81
HOLD={}                                                    # head path and swung hair, kept between picture frames
N3=lambda a:a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-9)
STY=dict( # guides, children, length, points
 crop=(9000,6,.0075,3),crop2=(5200,9,.034,6),swept=(5600,10,.080,9),bob=(2200,16,.25,14),long=(2300,18,.50,22),pony=(4200,9,.0,14),curls=(5200,4,.10,26))
def material(c,rough=.32):
    mel,red=c
    m=bpy.data.materials.new('Hair'); m.use_nodes=True; N=m.node_tree.nodes; h=N.new('ShaderNodeBsdfHairPrincipled'); h.parametrization='MELANIN'; h.inputs['Melanin'].default_value=mel; h.inputs['Melanin Redness'].default_value=red; h.inputs['Random Color'].default_value=.18; h.inputs['Random Roughness'].default_value=.2; L=m.node_tree.links; h.inputs['Roughness'].default_value=rough; h.inputs['Radial Roughness'].default_value=.45
    L.new(h.outputs[0],N['Material Output'].inputs[0]); return m
def curves(name,S,rad,m,tip=.35):
    """S: strands x points x 3"""
    n,k,_=S.shape; c=bpy.data.hair_curves.new(name); c.add_curves([k]*n); c.points.foreach_set('position',S.astype('f4').ravel()); r=np.tile(rad*(1-(1-tip)*np.linspace(0,1,k)**2),n); c.points.foreach_set('radius',r.astype('f4')); c.materials.append(m)
    o=bpy.data.objects.new(name,c); bpy.context.scene.collection.objects.link(o); return o
def grow(p,b,rig,co,R,sc,PEAK,HO,LAST,rng,cloths):
    me=b.data; gb=b.vertex_groups['body'].index; body={v.index for v in me.vertices if any(q.group==gb for q in v.groups)}; C=np.array([tuple(c) for c in co]); hb=R.h('Head')
    F=[list(f.vertices) for f in me.polygons if all(i in body and C[i][2]>hb[2]-.09 for i in f.vertices)]; T=np.array([t for f in F for t in((f[0],f[1],f[2]),(f[0],f[2],f[3])[:3] if len(f)==4 else (f[0],f[1],f[2]))])
    tree=BVHTree.FromPolygons([Vector(c) for c in C],F); V_=C[sorted({i for f in F for i in f})]; top=V_[:,2].max(); skull=V_[V_[:,2]>hb[2]+.02]; y0,y1=skull[:,1].min(),skull[:,1].max(); Lz=top-hb[2]
    up=V_[V_[:,2]>hb[2]+.58*Lz]; cen=np.array([0,(up[:,1].min()+up[:,1].max())/2,hb[2]+.53*Lz]); rad=np.array([np.abs(up[:,0]).max(),(up[:,1].max()-up[:,1].min())/2,top-cen[2]])
    A,B_,D_=C[T[:,0]],C[T[:,1]],C[T[:,2]]; nr=np.cross(B_-A,D_-A); ar=np.linalg.norm(nr,axis=1)/2
    def sample(n,mask):
        c=(A+B_+D_)/3; w=ar*np.array([mask(q) for q in c]); k=rng.choice(len(T),n,p=w/w.sum()); u=rng.random((n,2)); f=u.sum(1)>1; u[f]=1-u[f]; P=A[k]+(B_[k]-A[k])*u[:,:1]+(D_[k]-A[k])*u[:,1:]; Nn=N3(nr[k]); ok=np.array([mask(q)>0 for q in P]); return P[ok],Nn[ok]
    fem=p.fem
    def scalp(q):
        k=(q[1]-y0)/(y1-y0); z=(q[2]-hb[2])/Lz; ax=abs(q[0])/rad[0]
        front=.80+.02*np.cos(ax*3)-(.05 if fem else 0)+(.045*(1-ax) if p.name=='vest2' else 0)-(.055 if p.name=='groom' else 0); line=np.interp(k,[0,.14,.34,.47,.56,.72,1],[1.2,front,front-.10,.60,.44,.22,.10])
        if not fem:                                                       # nobody's hairline is a clean curve: it wanders, dips at the temples and thins out
            from mathutils import noise; line+=(.030*noise.noise((q[0]*38,q[2]*30,p.H*9))+.018*noise.noise((q[0]*110,q[2]*90,p.H*5)))+.012*np.exp(-((ax-.62)/.16)**2)*(k<.4)-.085
        return float(np.clip((z-line)/((.085 if fem else .11) if p.hair!='crop' else .06),0,1)**(1.3 if fem else 1.6))
    n,ch,L,K=STY[p.hair]; P,Nn=sample(n,scalp); n=len(P); side=np.where(P[:,0]>-.018,1.,-1.); ds=1/(K-1)
    # ---- combing
    q=(P-cen)/rad; hgt=np.clip((P[:,2]-cen[2])/rad[2],0,1); lens=np.full(n,L); X=np.zeros((n,K,3)); X[:,0]=P; lift=np.zeros((n,K)); s=np.linspace(0,1,K)
    down=np.array([0,0,-1.]); back=np.array([0,1.,0]); sd=np.array([1.,0,0])
    if p.hair in('crop','curls'): lens*=rng.uniform(.8,1.15,n)
    if p.hair=='crop2': lens=np.interp(hgt,[0,.4,1],[.006,.014,L])*rng.uniform(.75,1.1,n)
    if p.hair=='swept': lens=np.interp(hgt,[0,.35,.8,1],[.006,.018,L*.8,L])*rng.uniform(.8,1.1,n)
    if p.hair in('bob','long'): lens=lens*rng.uniform(.82,1.04,n)
    if p.hair=='pony':
        tie=np.array([0,y1+.012,hb[2]+.80*Lz])
    grain=N3(rng.normal(size=(n,3)))
    if p.hair=='pony':
        K=14; X=np.zeros((n,K,3)); 
        for j,u in enumerate(np.linspace(0,1,K)):
            Q=P*(1-u)+tie*u
            for i in range(n):
                h=tree.find_nearest(Vector(Q[i])); X[i,j]=np.array(h[0])+np.array(h[1])*(.004+.012*np.sin(np.pi*min(1,u*1.05))*(.5+.5*hgt[i])) if u<.97 else tie+grain[i]*.009
    else:
        for j in range(1,K):
            u=s[j]; Q=X[:,j-1]
            if p.hair=='crop': d=N3(Nn+.35*grain+.3*back)
            elif p.hair=='curls': d=N3(Nn*1.+.28*grain+np.array([0,0,.05]))
            elif p.hair=='crop2': d=N3(Nn*(.55-.4*u)+sd*side[:,None]*.55+back*.35+down*(.2+.5*u)*(1-hgt[:,None])+.12*grain)
            elif p.hair=='swept': d=N3(Nn*(1.05-1.0*u)*(.5+.6*hgt[:,None])+back*(.45+.7*u)*(hgt[:,None]*.8+.35)+sd*(.30*(P[:,:1]+.035)/.07)+down*(.1+.5*u**2+(1-hgt[:,None])*.8)+.10*grain)
            else: d=N3(Nn*np.maximum(0,.5-2.2*u)+sd*side[:,None]*(.75-.5*u)+back*(.42 if p.hair=='long' else .16)*(1-.7*u)+down*(.35+2.2*u)+.05*grain)
            Q=Q+d*(lens*ds)[:,None]
            if p.hair not in('crop','curls'):
                clear=.002+.006*min(1,j/3)+(.010 if fem else .003)*rng.random(n)
                for i in range(n):
                    h=tree.find_nearest(Vector(Q[i])); a=np.array(h[0]); m_=np.array(h[1]); e=(Q[i]-a)@m_
                    if e<clear[i] and np.linalg.norm(Q[i]-a)<.05: Q[i]=a+m_*clear[i]
            X[:,j]=Q
    edge=np.array([scalp(q) for q in P]); baby=(edge<.55)&(rng.random(n)<(.5 if fem else 1.)); shr=np.where(baby,.30+.7*edge,1.)[:,None,None]
    if p.hair not in('pony',): X=X[:,:1]+(X-X[:,:1])*shr
    # ---- dynamics: head and body path
    f0=HO-4; pb=rig.pose.bones; key={short(x.name):x for x in pb}; mod=[(m,m.show_viewport) for o in sc.objects for m in o.modifiers if m.type in('CLOTH','SUBSURF','SOLIDIFY')]
    for m,_ in mod: m.show_viewport=False
    HM,CAP=HOLD.setdefault('path',({},{})); HOLD['n']=0
    for f in range(f0,LAST+1) if not HM else ():
        sc.frame_set(f); HM[f]=np.array(rig.matrix_world@key['Head'].matrix@key['Head'].bone.matrix_local.inverted()); g=lambda n:np.array(key[n].head); CAP[f]=[(g('Spine2'),g('Neck')+(g('Neck')-g('Spine2'))*.1,.085 if fem else .1),(g('LeftArm'),g('RightArm'),.055),(g('Neck'),g('Head'),.052)]+[(g(a+'Arm'),g(a+'ForeArm'),.045) for a in('Left','Right')]
    for m,v in mod: m.show_viewport=v
    tf=lambda M,x:x@M[:3,:3].T+M[:3,3]
    def swing(X,stiff,drag,shape,pins=2):
        sub=4; dt=1/96/sub; rest=X.copy(); M=HM[f0]; x=tf(M,rest); v0=x.copy(); seg=np.linalg.norm(np.diff(rest,axis=1),axis=-1,keepdims=True); kk=np.linspace(0,1,X.shape[1]); w=(shape*(1-kk)**1.5)[None,:,None]; prev=x.copy(); cor=np.zeros_like(x); wind=np.array([.5,.35,0.])
        HOLD['n']+=1; k_=HOLD['n']
        if k_ in HOLD: return HOLD[k_][PEAK].copy()
        seq=[f0]*50+list(range(f0,LAST+1)); keep=HOLD[k_]={}
        for a,f in enumerate(seq):
            M0=HM[max(f0,seq[a-1] if a else f0)]; M1=HM[f]
            for q in range(sub):
                u=(q+1)/sub; M=M0*(1-u)+M1*u; tgt=tf(M,rest); vel=(x-prev)/dt; vel[:,:-1]-=.92*cor[:,1:]/dt; sp=np.linalg.norm(vel,axis=-1,keepdims=True); vel*=np.minimum(1,7/(sp+1e-9)); vel-=drag*(vel-wind)*dt*(.35+.65*kk[None,:,None]); prev=x.copy(); x=x+vel*dt; x[...,2]-=G*dt*dt; x+=(tgt-x)*w; x[:,:pins]=tgt[:,:pins]; free=x.copy()
                for it in range(stiff):
                    for j in range(pins-1,X.shape[1]-1):
                        d=x[:,j+1]-x[:,j]; l=np.linalg.norm(d,axis=-1,keepdims=True)+1e-9; x[:,j+1]=x[:,j]+d/l*(seg[:,j]*.6+.4*np.minimum(l,seg[:,j]) if 0 else seg[:,j])
                    Mi=np.linalg.inv(M); y=tf(Mi,x); 
                    for c_,r_ in((cen,rad*1.045),(cen+np.array([0,-.004,-.075]),rad*np.array([.80,.82,.95]))):
                        q_=(y-c_)/r_; l=np.linalg.norm(q_,axis=-1,keepdims=True); y=np.where(l<1,c_+q_/(l+1e-9)*r_,y)
                    x=tf(M,y); x[:,:pins]=tgt[:,:pins]
                    for a_,b_,r_ in CAP[f]:
                        ab=b_-a_; d=x-a_; t=np.clip((d@ab)/(ab@ab),0,1)[...,None]; d=d-t*ab; l=np.linalg.norm(d,axis=-1,keepdims=True)+1e-9; x=x+d/l*np.maximum(0,r_-l)*(np.arange(X.shape[1])>=pins)[None,:,None]
                cor=x-free; cor[:,:pins]=0
            keep[f]=x.copy()
        return keep[PEAK].copy()
    M=HM[PEAK]; out=[]; hm=material(p.mel,.28 if fem else .34)
    if p.hair in('bob','long'): W=swing(X,2,1.6,.05 if p.hair=='bob' else .012)
    else: W=tf(M,X)
    def children(W,ch,spread,tip,wave=0,freq=0,frizz=.0,jit=.0):
        n,K,_=W.shape; S=np.repeat(W,ch,0); m=len(S); s=np.linspace(0,1,K)[None,:,None]; t=N3(np.gradient(S,axis=1)); a=N3(np.cross(t,np.array([.3,.9,.2]))); c=np.cross(t,a); ang=rng.uniform(0,6.28,(m,1,1)); r=np.sqrt(rng.random((m,1,1)))
        S=S+(a*np.cos(ang)+c*np.sin(ang))*r*spread*(1+(tip-1)*s)
        if wave: ph=np.repeat(rng.uniform(0,1.2,(n,1,1)),ch,0)+rng.normal(0,.25,(m,1,1)); S=S+(a*np.sin(6.283*freq*s+ph)+c*np.cos(6.283*freq*s+ph))*wave*np.clip(s*3,0,1)
        if frizz: e=rng.normal(size=(m,4,3)); u=np.linspace(0,3,K); i=np.minimum(u.astype(int),2); f=(u-i)[None,:,None]; S=S+(e[:,i]*(1-f)+e[:,i+1]*f)*frizz*s
        if jit: cutk=rng.uniform(1-jit,1,(m,1)); u=np.linspace(0,1,K)[None]*cutk*(K-1); i=np.minimum(u.astype(int),K-2); f=(u-i)[...,None]; ii=np.arange(m)[:,None]; S=S[ii,i]*(1-f)+S[ii,i+1]*f
        return S
    if p.hair=='crop': S=children(W,ch,.0022,1.3,frizz=.0012); out.append(curves(p.name+'_hair',S,.00008,hm))
    elif p.hair in('crop2','swept'): S=children(W,ch,.0032,1.1,frizz=.0045 if p.hair=='swept' else .002,jit=.35); out.append(curves(p.name+'_hair',S,.000075,hm))
    elif p.hair=='bob': S=children(W,ch,.0050,.8,.002,1.0,.0035,.15); out.append(curves(p.name+'_hair',S,.00007,hm))
    elif p.hair=='long': S=children(W,ch,.0050,1.0,.007,2.2,.0045,.3); out.append(curves(p.name+'_hair',S,.00007,hm))
    elif p.hair=='curls':
        S=children(W,ch,.004,1.4,.0045,6.5,.010,.35); out.append(curves(p.name+'_hair',S,.000075,hm))
    elif p.hair=='pony':
        S=children(W,ch,.0032,.6,frizz=.001); out.append(curves(p.name+'_hair',S,.00007,hm))
        fl=X[rng.integers(0,n,380)][:,:3]; e=N3(rng.normal(size=(380,3)))                     # loose fly-aways
        m=1100; Kt=18; Lt=.36; u=np.linspace(0,1,Kt)[None,:,None]; o0=tie+rng.normal(0,.0055,(m,3)); d0=N3(np.array([0,1.,.25])+rng.normal(0,.12,(m,3))); Tt=o0[:,None]+d0[:,None]*np.minimum(u,.12)*Lt+np.array([0,.12,-1.])*np.maximum(0,u-.12)*Lt*rng.uniform(.85,1.05,(m,1,1))
        Wt=swing(Tt,2,1.5,.03,3); S=children(Wt,12,.004,1.5,.005,1.3,.005,.3); out.append(curves(p.name+'_tail',S,.00007,hm))
        t=np.linspace(0,6.283,18); ring=tie+np.stack([np.cos(t)*.012,0*t,np.sin(t)*.012],1); out.append(curves(p.name+'_band',np.stack([tf(M,ring+np.array([0,.004*i,0])) for i in range(3)]),.003,bpy.data.materials.new('Band'),1.))
    # stray strands that leave the mass and catch the light
    if p.hair not in('crop','curls'):
        src=W if p.hair!='pony' else W; m_=dict(bob=420,long=750,pony=420,swept=260,crop2=160)[p.hair]; S=src[rng.integers(0,len(src),m_)].copy(); k_=S.shape[1]; u=np.linspace(0,1,k_)[None,:,None]; c0=tf(M,cen[None])[0]; o_=N3(S-c0); amp=(np.minimum(lens.mean() if p.hair!='pony' else .10,.3)*rng.uniform(.05,.22,(m_,1,1)))
        S+=o_*amp*u**1.4+N3(rng.normal(size=(m_,1,3)))*amp*.5*np.sin(u*rng.uniform(2,6,(m_,1,1))); out.append(curves(p.name+'_stray',S,.000045,hm,.2))
    if getattr(p,'beard',0):
        mg={b.vertex_groups[g].index for g in('helper-upper-teeth','helper-lower-teeth')}; mo=C[[v.index for v in me.vertices if any(q.group in mg for q in v.groups)]].mean(0); print('mouth',mo.round(3),'face',y0.round(3),hb.round(3))
        def jaw(q):
            x=abs(q[0]); z=q[2]-mo[2]; k=(q[1]-y0)/(y1-y0)
            if k>.56 or q[2]<mo[2]-.062: return 0.
            if z>(.021 if x<.030 else np.interp(k,[.10,.30,.46,.56],[.000,.004,.020,.048])): return 0.
            if (x/.031)**2+((z+.006)/.0205)**2<1: return 0.
            if x<.014 and z>.02: return 0.
            return 1.
        P,Nn=sample(9000,jaw); d=N3(Nn*.55+np.array([0,-.1,-.8])+.25*N3(rng.normal(size=P.shape))); ln=(rng.uniform(.006,.013,len(P))*np.where(P[:,2]>mo[2]+.008,.45,1))[:,None]; Bd=np.stack([P+d*ln*u+down*ln*.25*u*u for u in np.linspace(0,1,4)],1); out.append(curves(p.name+'_beard',children(tf(M,Bd),3,.002,1.2,frizz=.0015),.00008,hm))
    return out
