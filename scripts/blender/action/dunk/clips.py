# hip and hand heights over time, to find the airborne part of each clip (forward kinematics, no Blender)
import sys, numpy as np
def load(f):
    L=open(f).read().split('\n'); J=[];st=[];i=0
    while not L[i].startswith('MOTION'):
        w=L[i].split()
        if w and w[0] in('ROOT','JOINT'): J.append(dict(n=w[1],p=st[-1] if st else -1,c=[])); st.append(len(J)-1)
        elif w and w[0]=='End': J.append(dict(n='End',p=st[-1],c=[])); st.append(len(J)-1)
        elif w and w[0]=='OFFSET': J[st[-1]]['o']=np.array(list(map(float,w[1:])))
        elif w and w[0]=='CHANNELS': J[st[-1]]['c']=w[2:]
        elif w and w[0]=='}' : st.pop()
        i+=1
    dt=float(L[i+2].split()[-1]); return J,dt,np.array([list(map(float,l.split())) for l in L[i+3:] if l.strip()])
def rot(a,t):
    t=np.radians(t);c,s=np.cos(t),np.sin(t); o,z=np.ones_like(c),np.zeros_like(c)
    M={'X':[o,z,z,z,c,-s,z,s,c],'Y':[c,z,s,z,o,z,-s,z,c],'Z':[c,-s,z,s,c,z,z,z,o]}[a]
    return np.stack(M,-1).reshape(-1,3,3)
def fk(J,D):
    k=0;P=[];Q=[]
    for j in J:
        off=np.repeat(j['o'][None],len(D),0).copy();R=np.repeat(np.eye(3)[None],len(D),0)
        for c in j['c']:
            v=D[:,k];k+=1
            if 'pos' in c: off[:,'XYZ'.index(c[0])]=v if j['p']<0 else off[:,'XYZ'.index(c[0])]+v
            else: R=R@rot(c[0],v)
        if j['p']<0: P.append(off);Q.append(R)
        else: P.append(P[j['p']]+np.einsum('nij,nj->ni',Q[j['p']],off));Q.append(Q[j['p']]@R)
    return np.array(P)
for f in sys.argv[1:]:
    J,dt,D=load(f);P=fk(J,D);n=[j['n'] for j in J];s=0.056444/1.0 if False else 1
    leg=np.linalg.norm(J[n.index('LeftLeg')]['o'])+np.linalg.norm(J[n.index('LeftFoot')]['o']); s=0.86/leg
    y=P[:,:,1].T*s; feet=[k for k,x in enumerate(n) if 'Foot' in x or 'Toe' in x]; lo=y[:,feet].min(1);fl=np.percentile(lo,5);lo=lo-fl
    air=lo>0.06; runs=[];a=None
    for t,v in enumerate(list(air)+[False]):
        if v and a is None:a=t
        if not v and a is not None:
            if (t-a)*dt>.22: runs.append((round(a*dt,2),round(t*dt,2),round(float(lo[a:t].max()),2),round(float(max(y[a:t,n.index('RightHand')].max(),y[a:t,n.index('LeftHand')].max())-fl),2)))
            a=None
    print(f.split('/')[-1],'len',round(len(D)*dt,1),'dt',round(dt,4),'air (start,end,foot height,hand height):',runs[:14])
