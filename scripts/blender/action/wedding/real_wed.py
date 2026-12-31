import bpy,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..'); import real
def chin(o):
    import numpy as np
    if 'rest' not in o.data.attributes: return None
    v=np.empty(len(o.data.vertices)*3,'f4'); o.data.attributes['rest'].data.foreach_get('vector',v); return float(v[2::3].max())-.25
def dress(objs):
    done=set(); 
    for o in objs:
        if o.type not in('MESH','CURVES'): continue
        n=o.name.split('.')[0]; suit=n.endswith(('_suit','_shirt','_waistcoat'))
        if suit and 'rest' in o.data.attributes: real.squeeze(o); real.fold(o,.015 if n.endswith('_suit') else .009)
        for m in o.data.materials:
            if not m or not m.node_tree or m.get('real'): continue
            k=m.name.split('.')[0]
            if k.startswith('Skin_'): real.skin(m,sweat=0.,gain=1.,sat=1.,head=chin(o))
            elif suit: real.cloth(m,sheen=.22); real.shade_valleys(m)
            elif n.endswith('_dress'): real.cloth(m,sheen=.2)
            elif o.type=='CURVES':
                q=next((x for x in m.node_tree.nodes if x.type=='BSDF_HAIR_PRINCIPLED'),None)
                if q: q.inputs['Roughness'].default_value=max(.45,q.inputs['Roughness'].default_value); q.inputs['Radial Roughness'].default_value=.6
            else: continue
            m['real']=1; done.add(m.name)
    return done
