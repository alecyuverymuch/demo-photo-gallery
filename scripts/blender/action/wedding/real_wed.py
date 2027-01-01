import bpy,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..'); import real, eyes
def chin(o):
    import numpy as np
    if 'rest' not in o.data.attributes: return None
    v=np.empty(len(o.data.vertices)*3,'f4'); o.data.attributes['rest'].data.foreach_get('vector',v); return float(v[2::3].max())-.25
EYE=dict(rose=('blue',(.55,.60,.62)),vest1=('green',(.62,.55,.50)),sage=('brownlight',(.52,.46,.40))); DARK=('brownlight',(.27,.17,.115)); FEM=('rose','bride','peach','sage')
BROW=dict(rose=(.24,.15,.085),sage=(.27,.165,.09),vest1=(.17,.075,.03),navy=(.010,.008,.007),peach=(.012,.008,.006))
LOOK=(.12,-5.33,1.25)                                                      # everybody plays to the camera
who=lambda n:n.replace('F_','').split('_')[0]
def see(objs):
    """turns and paints the eyes of one figure"""
    for o in objs:
        n=o.name.split('.')[0]
        if not n.endswith('_eyes') or o.type!='MESH' or 'lid' in o.data.attributes: continue
        w=who(n); body=next(x for x in objs if x.name.split('.')[0]=='F_'+w); r=eyes.turn(o,body,LOOK); print('gaze',w,r,flush=True); m=o.data.materials[0]
        img=next(x.image for x in m.node_tree.nodes if x.type=='TEX_IMAGE'); k,tone=EYE.get(w,DARK); f=os.path.join(os.path.dirname(bpy.path.abspath(img.filepath)),k+'_eye.png'); eyes.paint(m,bpy.data.images.load(f,check_existing=True),tone)
def dress(objs):
    objs=list(objs); bpy.context.view_layer.update(); see(objs); done=set()
    for o in objs:
        if o.type not in('MESH','CURVES'): continue
        n=o.name.split('.')[0]; suit=n.endswith(('_suit','_shirt','_waistcoat'))
        if suit and 'rest' in o.data.attributes: real.squeeze(o); real.fold(o,.015 if n.endswith('_suit') else .009,.07 if n.endswith('_suit') else .14)
        for m in o.data.materials:
            if not m or not m.node_tree or m.get('real'): continue
            k=m.name.split('.')[0]
            if k.startswith('Skin_'): real.skin(m,sweat=0.,gain=1.,sat=1.,head=chin(o),veins=.08,relief=.45)
            elif suit: real.cloth(m,sheen=.22); real.shade_valleys(m)
            elif n.endswith('_dress'): real.cloth(m,sheen=.2)
            elif n.endswith('_eyebrows'): eyes.matt(m,dict(sage=.42,rose=.5,vest1=.75).get(who(n),.85),BROW.get(who(n)))
            elif n.endswith('_eyelashes'): eyes.matt(m,.75 if who(n) in FEM else .4)
            elif n.endswith('_teeth'):
                q=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); t=real.T(m); l=q.inputs['Base Color'].links
                if l: t.set(q.inputs['Base Color'],t.mix(1.,l[0].from_socket,(.80,.76,.70,1),'MULTIPLY'))
            elif o.type=='CURVES':
                q=next((x for x in m.node_tree.nodes if x.type=='BSDF_HAIR_PRINCIPLED'),None)
                if q: q.inputs['Roughness'].default_value=max(.45,q.inputs['Roughness'].default_value); q.inputs['Radial Roughness'].default_value=.6
            else: continue
            m['real']=1; done.add(m.name)
    return done
