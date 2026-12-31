import bpy,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..'); import real
def dress():
    done=set()
    for o in bpy.data.objects:
        if o.type!='MESH' or o.name.startswith('Fan'): continue
        for m in o.data.materials:
            if not m or not m.node_tree: continue
            n=m.name.split('.')[0]
            k='skin' if n=='Skin' else 'cloth' if n.endswith(('Jersey','Shorts')) else 'hair' if n.endswith('Hair') and n!='CHair' else None
            if not k: continue
            real.rest_of(o)
            if m.name in done: continue
            done.add(m.name)
            if k=='skin': real.skin(m,sweat=1.,gain=.86,sat=.9)
            elif k=='cloth': real.pin(m); real.cloth(m,sheen=.05 if n.startswith(('Player','Mate')) else .25); real.drape(m,.010 if n.endswith('Jersey') else .004)
            elif any(q.type=='TEX_IMAGE' for q in m.node_tree.nodes)==False: real.crop_hair(m)
    print('dressed',sorted(done))
