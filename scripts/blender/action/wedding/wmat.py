import bpy,os
def mat(name,c=(.5,.5,.5),r=.6,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; q=m.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value=(*c,1); q.inputs['Roughness'].default_value=r
    for a,v in k.items(): q.inputs[a.replace('_',' ')].default_value=v
    return m
def skin(tex,p):
    m=bpy.data.materials.new('Skin_'+p.name);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;q=N['Principled BSDF']
    i=N.new('ShaderNodeTexImage');i.image=bpy.data.images.load(tex,check_existing=True)
    h=N.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=.92;h.inputs['Value'].default_value=.95;L.new(i.outputs[0],h.inputs['Color']);L.new(h.outputs[0],q.inputs['Base Color'])
    q.inputs['Subsurface Weight'].default_value=.18;q.inputs['Subsurface Radius'].default_value=(1,.35,.2);q.inputs['Subsurface Scale'].default_value=.008
    # oil sits unevenly: broad patches, fine mottling, and tighter highlights where the skin is reddest (nose, cheeks, lips)
    big=nd(N,'ShaderNodeTexNoise',Scale=1.,Detail=4.); L.new(coords(N,L,14.),big.inputs[0]); fine=nd(N,'ShaderNodeTexNoise',Scale=1.,Detail=3.); L.new(coords(N,L,110.),fine.inputs[0]); r=mathn(N,L,'ADD',rng_(N,L,big.outputs[0],.36,.64,.32,.68),rng_(N,L,fine.outputs[0],-.07,.07,.3,.7)); L.new(r,q.inputs['Roughness']); q.inputs['Specular IOR Level'].default_value=.42
    q.inputs['Coat Weight'].default_value=.10; L.new(rng_(N,L,big.outputs[0],.22,.5,.3,.7),q.inputs['Coat Roughness'])
    v=nd(N,'ShaderNodeTexVoronoi',Scale=1.); L.new(coords(N,L,620.),v.inputs[0]); b=nd(N,'ShaderNodeBump',Strength=.30,Distance=.0005); L.new(v.outputs[0],b.inputs['Height']); bw=nd(N,'ShaderNodeRGBToBW'); L.new(i.outputs[0],bw.inputs[0]); b2=nd(N,'ShaderNodeBump',Strength=.35,Distance=.0015); L.new(bw.outputs[0],b2.inputs['Height']); L.new(b2.outputs[0],b.inputs['Normal']); L.new(b.outputs[0],q.inputs['Normal'])
    return m
def images(m): return [n for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
def diffuse(o):
    """file and alpha-ness of an asset's colour texture"""
    for m in o.data.materials:
        for n in images(m):
            f=bpy.path.abspath(n.image.filepath)
            if not any(w in os.path.basename(f).lower() for w in('norm','nrm','bump','spec','_n.')): return f
def tint(o,c,r=.6):
    """a flat colour that keeps the asset's transparency"""
    f=diffuse(o); m=mat(o.name,c,r); N=m.node_tree.nodes; L=m.node_tree.links
    if f: i=N.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(f,check_existing=True); L.new(i.outputs[1],N['Principled BSDF'].inputs['Alpha'])
    o.data.materials.clear(); o.data.materials.append(m); return m
FAB=os.path.dirname(os.path.abspath(__file__))+'/dl/fab/'
def nd(N,t,**k):
    n=N.new(t)
    for a,v in k.items():
        if hasattr(n,a): setattr(n,a,v)
        else: n.inputs[a.replace('_',' ')].default_value=v
    return n
def coords(N,L,scale,attr='rest'):
    """metres on the resting garment, so the weave keeps its true size and never slides"""
    a=nd(N,'ShaderNodeAttribute',attribute_name=attr) if attr else nd(N,'ShaderNodeTexCoord'); m=nd(N,'ShaderNodeMapping'); m.inputs['Scale'].default_value=(scale,)*3; L.new(a.outputs['Vector'] if attr else a.outputs['Object'],m.inputs[0]); return m.outputs[0]
def fab_image(N,L,name,kind,size,attr='rest'):
    i=nd(N,'ShaderNodeTexImage',projection='BOX',projection_blend=.3); i.image=bpy.data.images.load(FAB+f'{name}_{kind}.jpg',check_existing=True)
    if kind!='d': i.image.colorspace_settings.name='Non-Color'
    L.new(coords(N,L,1/size,attr),i.inputs[0]); return i.outputs[0]
def rng_(N,L,src,a,b,c=0.,d=1.): r=nd(N,'ShaderNodeMapRange'); r.inputs[1].default_value,r.inputs[2].default_value,r.inputs[3].default_value,r.inputs[4].default_value=c,d,a,b; L.new(src,r.inputs[0]); return r.outputs[0]
def mathn(N,L,op,a,b): m=nd(N,'ShaderNodeMath',operation=op); [L.new(v,m.inputs[k]) if hasattr(v,'node') else setattr(m.inputs[k],'default_value',v) for k,v in((0,a),(1,b))]; return m.outputs[0]
def cloth_mat(name,tex=None,col=None,rough=.8,sheen=.3,trans=0.,gain=1.,weave=900,mixc=.0,nor=None,wr=0.,fab=None,size=.27,depth=.0012,attr='rest',aniso=0.,glow=1.):
    """fabric: asset colour or a flat tone, a scanned weave at true size, soft folds, uneven wear, light passing through"""
    m=mat(name,col or (.5,.5,.5),rough,Sheen_Weight=sheen,Sheen_Roughness=.45); N=m.node_tree.nodes; L=m.node_tree.links; q=N['Principled BSDF']; out=N['Material Output']; csrc=None
    if attr and fab is None and not wr and not weave: attr=None
    if tex:
        i=nd(N,'ShaderNodeTexImage'); i.image=bpy.data.images.load(tex,check_existing=True); csrc=i.outputs[0]
        if col: bw=nd(N,'ShaderNodeRGBToBW'); L.new(csrc,bw.inputs[0]); x=nd(N,'ShaderNodeVectorMath',operation='SCALE'); x.inputs[0].default_value=col; L.new(rng_(N,L,bw.outputs[0],.55,1.35*gain,0,.55),x.inputs['Scale']); csrc=x.outputs[0]
        elif gain!=1: x=nd(N,'ShaderNodeVectorMath',operation='SCALE'); L.new(csrc,x.inputs[0]); x.inputs['Scale'].default_value=gain; csrc=x.outputs[0]
    big=nd(N,'ShaderNodeTexNoise',Scale=1.,Detail=3.,Distortion=.6); L.new(coords(N,L,7.,attr),big.inputs[0]); var=rng_(N,L,big.outputs[0],-.09,.09,.3,.7)
    if fab:
        h=fab_image(N,L,fab,'h',size,attr); r=mathn(N,L,'ADD',rng_(N,L,fab_image(N,L,fab,'r',size,attr),rough-.14,rough+.12,.25,.9),var); k=rng_(N,L,h,.72,1.18,.2,.8)
        if csrc is None: rgb=nd(N,'ShaderNodeRGB'); rgb.outputs[0].default_value=(*(col or (.5,.5,.5)),1); csrc=rgb.outputs[0]
        x=nd(N,'ShaderNodeVectorMath',operation='SCALE'); L.new(csrc,x.inputs[0]); L.new(k,x.inputs['Scale']); csrc=x.outputs[0]             # thread shadow in the colour
    else:
        v=nd(N,'ShaderNodeTexNoise',Scale=1.,Detail=4.); L.new(coords(N,L,weave or 420.,attr),v.inputs[0]); h=v.outputs[0]; r=mathn(N,L,'ADD',var,rough); depth=.0006
    if csrc is not None: L.new(csrc,q.inputs['Base Color'])
    L.new(r,q.inputs['Roughness']); b=nd(N,'ShaderNodeBump',Strength=.7 if fab else .3,Distance=depth); L.new(h,b.inputs['Height']); last=b
    if wr:
        w1=nd(N,'ShaderNodeTexNoise',Scale=1.,Detail=3.,Distortion=1.8); mp=nd(N,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,.45); L.new(coords(N,L,10.,attr),mp.inputs[0]); L.new(mp.outputs[0],w1.inputs[0]); b0=nd(N,'ShaderNodeBump',Strength=wr,Distance=.03); L.new(w1.outputs[0],b0.inputs['Height']); L.new(b0.outputs[0],last.inputs['Normal']); last=b0
    if nor: i=nd(N,'ShaderNodeTexImage'); i.image=bpy.data.images.load(nor,check_existing=True); i.image.colorspace_settings.name='Non-Color'; nm=nd(N,'ShaderNodeNormalMap'); nm.inputs[0].default_value=.9; L.new(i.outputs[0],nm.inputs[1]); L.new(nm.outputs[0],last.inputs['Normal'])
    L.new(b.outputs[0],q.inputs['Normal'])
    if aniso: q.inputs['Anisotropic'].default_value=aniso; q.inputs['Sheen Roughness'].default_value=.3
    if trans:
        tr=nd(N,'ShaderNodeBsdfTranslucent'); mx=nd(N,'ShaderNodeMixShader'); mx.inputs[0].default_value=trans; L.new(q.outputs[0],mx.inputs[1]); L.new(tr.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],out.inputs[0]); L.new(b.outputs[0],tr.inputs['Normal'])
        if csrc is not None: x=nd(N,'ShaderNodeVectorMath',operation='SCALE'); L.new(csrc,x.inputs[0]); x.inputs['Scale'].default_value=glow; L.new(x.outputs[0],tr.inputs[0])
        else: tr.inputs[0].default_value=(*[min(1,c*glow) for c in(col or (.5,.5,.5))],1)
    return m
def tulle(name,c,opac=.35,cell=.0045,dots=.045,border=.05,lace=.85):
    """net drawn from its threads: hexagonal cells, embroidered dots and a lace edge. cuv holds metres across, metres down, metres to the edge"""
    m=mat(name,c,.62,Sheen_Weight=.6); N=m.node_tree.nodes; L=m.node_tree.links; q=N['Principled BSDF']; a=nd(N,'ShaderNodeAttribute',attribute_name='cuv'); s=nd(N,'ShaderNodeSeparateXYZ'); L.new(a.outputs['Vector'],s.inputs[0]); c2=nd(N,'ShaderNodeCombineXYZ'); L.new(s.outputs[0],c2.inputs[0]); L.new(s.outputs[1],c2.inputs[1])
    def vor(sc,feat,rnd): v=nd(N,'ShaderNodeTexVoronoi',feature=feat,Scale=sc,Randomness=rnd); L.new(c2.outputs[0],v.inputs[0]); return v.outputs[0]
    thr=mathn(N,L,'MULTIPLY',rng_(N,L,vor(1/cell,'DISTANCE_TO_EDGE',.25),1,0,.06,.20),opac*2.0); base=mathn(N,L,'MAXIMUM',thr,opac*.55); h=thr
    if dots: d=rng_(N,L,vor(1/dots,'F1',.55),.9,0,.085,.12); base=mathn(N,L,'MAXIMUM',base,d); h=mathn(N,L,'MAXIMUM',h,d)
    if border:
        i=nd(N,'ShaderNodeTexImage',projection='FLAT'); i.image=bpy.data.images.load(FAB+'floral_jacquard_h.jpg',check_existing=True); i.image.colorspace_settings.name='Non-Color'; mp=nd(N,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(4.5,)*3; L.new(c2.outputs[0],mp.inputs[0]); L.new(mp.outputs[0],i.inputs[0])
        f=rng_(N,L,i.outputs[0],.25,lace,.42,.56); e=rng_(N,L,s.outputs[2],1,0,border*.8,border); f=mathn(N,L,'MAXIMUM',f,rng_(N,L,s.outputs[2],.95,0,.005,.008)); base=mathn(N,L,'MAXIMUM',base,mathn(N,L,'MULTIPLY',f,e)); h=mathn(N,L,'MAXIMUM',h,mathn(N,L,'MULTIPLY',f,e))
    lw=nd(N,'ShaderNodeLayerWeight'); lw.inputs[0].default_value=.4; al=nd(N,'ShaderNodeMath',operation='MULTIPLY',use_clamp=True); L.new(base,al.inputs[0]); L.new(rng_(N,L,lw.outputs['Facing'],1,2.4),al.inputs[1])
    b=nd(N,'ShaderNodeBump',Strength=.8,Distance=.0012); L.new(h,b.inputs['Height']); L.new(b.outputs[0],q.inputs['Normal']); L.new(rng_(N,L,h,.7,.42),q.inputs['Roughness'])
    tr=nd(N,'ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value=(*c,1); x=nd(N,'ShaderNodeMixShader'); x.inputs[0].default_value=.62; L.new(q.outputs[0],x.inputs[1]); L.new(tr.outputs[0],x.inputs[2]); y=nd(N,'ShaderNodeMixShader'); L.new(al.outputs[0],y.inputs[0]); L.new(nd(N,'ShaderNodeBsdfTransparent').outputs[0],y.inputs[1]); L.new(x.outputs[0],y.inputs[2]); L.new(y.outputs[0],N['Material Output'].inputs[0]); return m
def surface(m,scale=60.,depth=.0008,var=.12,coord='Object',tone=.12):
    """gives a plain material uneven roughness, fine relief and a little colour drift"""
    N=m.node_tree.nodes; L=m.node_tree.links; q=N.get('Principled BSDF')
    if not q or q.inputs['Roughness'].is_linked: return m
    t=nd(N,'ShaderNodeTexCoord'); n=nd(N,'ShaderNodeTexNoise',Scale=scale,Detail=5.); L.new(t.outputs[coord],n.inputs[0]); g=nd(N,'ShaderNodeTexNoise',Scale=scale*.12,Detail=3.); L.new(t.outputs[coord],g.inputs[0]); r=q.inputs['Roughness'].default_value
    L.new(rng_(N,L,g.outputs[0],max(.05,r-var),min(1,r+var),.3,.7),q.inputs['Roughness'])
    if not q.inputs['Normal'].is_linked: b=nd(N,'ShaderNodeBump',Strength=.5,Distance=depth); L.new(n.outputs[0],b.inputs['Height']); L.new(b.outputs[0],q.inputs['Normal'])
    if tone and not q.inputs['Base Color'].is_linked: x=nd(N,'ShaderNodeVectorMath',operation='SCALE'); x.inputs[0].default_value=q.inputs['Base Color'].default_value[:3]; L.new(rng_(N,L,g.outputs[0],1-tone,1+tone,.3,.7),x.inputs['Scale']); L.new(x.outputs[0],q.inputs['Base Color'])
    return m
def eyes(o,d,col):
    f=None
    for l in open(d+col+'.mhmat'):
        if l.startswith('diffuseTexture'): f=d+l.split()[1]
    m=mat(o.name,(.8,.8,.8),.12,Coat_Weight=1.,Coat_Roughness=.03); N=m.node_tree.nodes; i=N.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(f,check_existing=True); m.node_tree.links.new(i.outputs[0],N['Principled BSDF'].inputs['Base Color']); m.node_tree.links.new(i.outputs[1],N['Principled BSDF'].inputs['Alpha']); o.data.materials.clear(); o.data.materials.append(m)
def mouthmats(t,g):
    for o,c,r in((t,(.78,.74,.66),.25),(g,(.42,.13,.12),.35)):
        f=diffuse(o); m=cloth_mat(o.name,f,None,r,0,0,1.7 if o is t else 1.,0) if f else mat(o.name,c,r); o.data.materials.clear(); o.data.materials.append(m)
