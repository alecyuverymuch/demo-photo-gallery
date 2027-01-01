"""dunk2.blend to dunk3.blend: new hands and athletic arms for everyone; no cloth is simulated again."""
import sys,os,time;D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);t0=time.time()
import bpy
bpy.ops.wm.open_mainfile(filepath=D+'/dunk2.blend')
from flight import *;from regrip import regrip;from muscle import build;from grip import loose
sc=bpy.context.scene;O=bpy.data.objects;ball=O['Ball'];s=Scorer(O['Player.rig'])
def curves(o): a=o.animation_data;return a.action.layers[0].strips[0].channelbags[0].fcurves
def path(o,p): return {(c.data_path,c.array_index):c for c in curves(o) if c.data_path==p}
old=[Vector([path(ball,'location')[('location',i)].evaluate(f) for i in range(3)]) for f in range(1,sc.frame_end+1)]
regrip(s,ball,range(1,sc.frame_end+1));print('gaps',s.gap,'%.0fs'%(time.time()-t0))
new=[Vector([path(ball,'location')[('location',i)].evaluate(f) for i in range(3)]) for f in range(1,sc.frame_end+1)]
mv=[(round((a-b).length,3),f+1) for f,(a,b) in enumerate(zip(old,new))];ch=[f for d,f in mv if d>.002];st=[(b-a).length for a,b in zip(new,new[1:])];so=[(b-a).length for a,b in zip(old,old[1:])]
print('ball moved most',max(mv),'in frames',(min(ch),max(ch)) if ch else None,'largest step new/old',round(max(st),3),round(max(so),3))
for k,(n,c,sp) in enumerate((('Block',.16,1.25),('Reach',.34,1.),('Near',.42,.9),('Chase',.5,.6),('Mate',.45,.8))):
    r=O[n+'.rig'];B={short(b.name):b for b in r.data.bones};C={}
    for cv in curves(r): C[cv.data_path,cv.array_index]=cv
    for side in('Left','Right'):
        for t,q in loose(B,side,c,sp,k*2+(side=='Left')).items():
            for i in range(4):
                cv=C[f'pose.bones["{B[t].name}"].rotation_quaternion',i];m=len(cv.keyframe_points);co=[0.]*(2*m);cv.keyframe_points.foreach_get('co',co);co[1::2]=[q[i]]*m;cv.keyframe_points.foreach_set('co',co);cv.update()
import feet3
for n in('Player','Block','Reach','Near','Chase','Mate'): feet3.firm(O[n+'.rig'],O[n+'.shoes02'],sc.frame_end)
for n,k in(('Player',1.),('Block',1.),('Near',1.),('Reach',.7),('Mate',.7),('Chase',.7)): build(n,k)
sc.frame_set(103);bpy.ops.wm.save_as_mainfile(filepath=D+'/dunk3.blend');print('saved %.0fs'%(time.time()-t0))
