"""sole.py: lowest point of every guest's shoes at each moment; standing gap goes to figs/seq/sole.json"""
import bpy,json,os,numpy as np
from mathutils import Matrix
D=os.path.dirname(os.path.abspath(__file__)); N=['groom','bride','navy','peach','rose','sage','vest1','vest2']; K=range(48); out={}
for n in N:
    row=[]
    for k in K:
        with bpy.data.libraries.load(D+'/figs/seq/%s_%d.blend'%(n,k)) as (x,t): t.objects=[o for o in x.objects if 'shoe' in o] or x.objects
        z=9; names=[]
        for o in t.objects:
            if o and o.type=='MESH' and len(o.data.vertices):
                a=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',a); m=np.array(o.matrix_basis); q=a.reshape(-1,3)@m[:3,:3].T+m[:3,3]; z=min(z,q[:,2].min()); names.append(o.name)
        row.append(round(float(z),3)); [bpy.data.objects.remove(o) for o in t.objects if o]; bpy.data.orphans_purge(do_recursive=True)
    print(n,row,names[:3]); out[n]=row
json.dump(out,open(D+'/figs/seq/sole.json','w'))
