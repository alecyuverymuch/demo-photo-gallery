"""Shoulders of sleeved clothes: an armhole seam, a padded top, and the pulls and bunching a raised arm makes. Works on the frozen mesh, measured on the resting body."""
import numpy as np
from mathutils import noise
from fig import nz,V
sm=lambda x:(lambda x:x*x*(3-2*x))(np.clip(x,0,1))
def arr(me,name,k,f):
    v=np.empty(len(me.vertices)*k,'f4'); (me.vertices if name is None else me.attributes[name].data).foreach_get(f,v); return v.reshape(-1,k).astype(float)
def raised(rig,side):
    """how high the upper arm points, measured from the chest: 0 hanging, 1 straight up"""
    pb={b.name.split(':')[-1]:b for b in rig.pose.bones}; u=nz(np.array(pb[side+'ForeArm'].head-pb[side+'Arm'].head)); c=nz(np.array(pb['Neck'].head-pb['Spine2'].head)); return float(np.clip((u@c+.2)/1.1,0,1))
def shoulders(me,R,rig,pad=1.,seed=0):
    """pad: 1 for a jacket, about .4 for a shirt"""
    r=arr(me,'rest',3,'vector'); P=arr(me,None,3,'co'); n=len(r); seam=np.zeros(n); N=np.empty(n*3,'f4'); me.vertex_normals.foreach_get('vector',N); N=N.reshape(-1,3); d=np.zeros(n)
    for side,s in(('Left',1),('Right',-1)):
        A=R.h(side+'Arm'); ax=nz(R.h(side+'ForeArm')-A); k=raised(rig,side); m=nz(ax*.7+V(s,0,0)); q=r-A; g=q@m; on=(r[:,0]*s>.03)&(np.abs(g)<.16)&(r[:,2]>A[2]-.26)
        top=sm((q[:,2]+.055)/.09); e=lambda c,w:np.exp(-((g-c)/w)**2)
        d+=on*pad*(top*(.015*e(.022,.015)+.013*e(-.020,.026)))
        w=np.array([noise.noise(tuple(x*9+seed+s)) for x in q])*.5
        d+=on*k*(.35+.65*pad)*top*sm((g+.075)/.03)*sm((.012-g)/.02)*.011*np.sin((g/.030+w*1.1)*2*np.pi)             # cloth pushed up between seam and collar
        seam=np.maximum(seam,on*pad*e(0,.0055)*sm((q[:,2]+.13)/.05)); pit=A+V(-s*.015,0,-.105); z=r-pit; dist=np.linalg.norm(z,axis=1); th=np.arctan2(z[:,2],z[:,0]*s); f=1-2*np.abs(np.modf(np.abs(th*2.3+w*.9+(z[:,1]>0)*.4))[0]-.5)
        d+=on*k*(.5+.5*pad)*np.exp(-(dist/.115)**2)*sm(dist/.03)*.021*(f-.45)                                          # pulls fanning out from the armpit
    # loose layers such as a lapel lie almost on top of the jacket: every point moves by the average of its surroundings, so they stay together
    from mathutils.kdtree import KDTree; K=KDTree(n); [K.insert(tuple(x),i) for i,x in enumerate(r)]; K.balance(); I=np.nonzero(np.abs(d)>1e-4)[0]; D=N*d[:,None]; D2=D.copy()
    for i in I: J=[j for _,j,_ in K.find_range(tuple(r[i]),.012)][:40]; D2[i]=D[J].mean(0)
    me.vertices.foreach_set('co',(P+D2-N*(.006*seam)[:,None]).astype('f4').ravel()); me.attributes.new('seam','FLOAT','POINT').data.foreach_set('value',seam.astype('f4')); me.update()
