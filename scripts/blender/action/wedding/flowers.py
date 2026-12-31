import bpy, math, numpy as np
from wmat import cloth_mat
_m={}
def fm(c):
    k=tuple(round(x,2) for x in c)
    if k not in _m: _m[k]=cloth_mat('Petal',None,c,.50,.3,.45,1.,260,attr=None,wr=.25,glow=1.5)
    return _m[k]
def petal(w,h,cup,curl,n=7):
    """a cupped petal with a rolled lip: columns x rows"""
    V=[]
    for j in range(n):
        v=j/(n-1)
        for i in range(n):
            u=2*i/(n-1)-1; ww=w*(math.sin(math.pi*(.12+.70*v))**.7); x=u*ww; z=h*v*(1-.10*u*u*v); y=-cup*(1-u*u)*math.sin(math.pi*min(1,v*.9+.1))+curl*max(0,v-.7)**2*8; V.append((x,y,z))
    return np.array(V),[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)]
def rose(r,c,rng,name='rose',layers=((3,.16,1.0,.02),(4,.34,1.0,.12),(5,.55,.95,.35),(6,.78,.85,.65),(7,.98,.68,1.05))):
    Vs=[];Fs=[];b=0
    for k,(n,rad,h,open_) in enumerate(layers):
        for i in range(n):
            P,F=petal(r*(.42+.55*rad),r*h*1.15,r*.22,r*.12*(k>1)); t=open_+rng.uniform(-.08,.08); ca,sa=math.cos(-t),math.sin(-t); P=P@np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]]).T; P[:,1]=-P[:,1]*-1; P[:,1]+=r*rad*.42
            a=i/n*6.283+k*.7+rng.uniform(-.15,.15); R=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]); Vs.append(P@R.T); Fs+=[tuple(b+q for q in f) for f in F]; b+=len(P)
    me=bpy.data.meshes.new(name); me.from_pydata(np.concatenate(Vs).tolist(),[],Fs); me.materials.append(fm(c)); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
