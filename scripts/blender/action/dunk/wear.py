"""Uniform finish: smooth hems, and trims drawn from distances kept on the mesh instead of from whole faces."""
import bpy,math,numpy as np
from mathutils import Vector
from arena import mat,T as T_
def edges(me):
    c={}
    for p in me.polygons:
        for e in p.edge_keys: c[e]=c.get(e,0)+1
    return [e for e,n in c.items() if n==1]
def hem(o,times=60):
    E=edges(o.data); N={}
    for a,b in E: N.setdefault(a,[]).append(b);N.setdefault(b,[]).append(a)
    V=o.data.vertices
    for _ in range(times):
        q={i:(V[i].co*2+V[n[0]].co+V[n[1]].co)/4 for i,n in N.items() if len(n)==2}
        for i,c in q.items(): V[i].co=c
    # the cloth next to the edge follows it, so no fold or tooth is left behind
    A={}
    for e in o.data.edges:
        a,b=e.vertices;A.setdefault(a,[]).append(b);A.setdefault(b,[]).append(a)
    ring=set(N);inner=set()
    for _ in range(3): ring|={j for i in ring for j in A[i]}
    inner=ring-set(N)
    for _ in range(12):
        q={i:(V[i].co+sum((V[j].co for j in A[i]),Vector())/len(A[i]))/2 for i in inner}
        for i,c in q.items(): V[i].co=c
    return E
def level(o,top):
    """straight hems: the lower edge, and the waistband when there is one"""
    V=o.data.vertices;I={i for e in edges(o.data) for i in e};lo=min(V[i].co.z for i in I);hi=max(V[i].co.z for i in I)
    for test in [lambda z:z<lo+.05]+([lambda z:z>hi-.05] if top else []):
        q=[i for i in I if test(V[i].co.z)];m=sum(V[i].co.z for i in q)/len(q)
        for i in q: V[i].co.z=m
def finish(o,img,z0,z1,w,base,trim,side,legs=None,hems=.02):
    with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o]): bpy.ops.object.modifier_apply(modifier='fine')
    level(o,bool(legs));E=hem(o);level(o,bool(legs));me=o.data;P=[(me.vertices[a].co.copy(),me.vertices[b].co.copy()) for a,b in E]
    a_=np.array([p[0] for p in P]);d_=np.array([p[1] for p in P])-a_;l_=np.maximum(1e-12,(d_*d_).sum(1))
    def dist(c):
        c=np.array(c);t=np.clip(((c-a_)*d_).sum(1)/l_,0,1);return float(np.sqrt((((a_+d_*t[:,None])-c)**2).sum(1).min()))
    A=me.attributes.new('hem','FLOAT','POINT');S=me.attributes.new('flank','FLOAT','POINT')
    for i,v in enumerate(me.vertices):
        A.data[i].value=dist(v.co);c=v.co
        if legs: cx,cy=legs(c);S.data[i].value=abs(math.atan2(c.y-cy,abs(c.x)-cx))
        else: S.data[i].value=abs(math.atan2(c.y+.01,abs(c.x)))
    l=me.uv_layers.new()
    for p in me.polygons:
        back=p.normal.y>0
        for i in p.loop_indices:
            c=me.vertices[me.loops[i].vertex_index].co;u=(c.x/w+.5);u=1-u if back else u;l.data[i].uv=((u*.5)+(.5 if back else 0),(c.z-z0)/(z1-z0))
    m=mat(o.name,base,.8);N=m.node_tree.nodes;L=m.node_tree.links;q=N['Principled BSDF'];q.inputs['Sheen Weight'].default_value=.2
    def attr(n,at,soft,flip):
        a=N.new('ShaderNodeAttribute');a.attribute_name=n;r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=at-soft;r.inputs[2].default_value=at+soft;r.inputs[3].default_value=1;r.inputs[4].default_value=0;L.new(a.outputs['Fac'],r.inputs[0]);return r.outputs[0]
    col=None
    def mix(f,a,b):
        x=N.new('ShaderNodeMix');x.data_type='RGBA';L.new(f,x.inputs[0])
        for k,v in((6,a),(7,b)):
            if isinstance(v,tuple): x.inputs[k].default_value=(*v,1)
            else: L.new(v,x.inputs[k])
        return x.outputs[2]
    if img:
        i=N.new('ShaderNodeTexImage');i.image=bpy.data.images.load(img,check_existing=True);col=i.outputs[0]
    col=mix(attr('flank',side,.02,0),col or base,trim);col=mix(attr('hem',hems,.002,0),col,trim);L.new(col,q.inputs['Base Color'])
    t=N.new('ShaderNodeTexCoord')
    def im(f,sc):
        mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(w*2/sc,(z1-z0)/sc,1);L.new(t.outputs['UV'],mp.inputs[0]);i=N.new('ShaderNodeTexImage');i.image=bpy.data.images.load(T_+f,check_existing=True);i.image.colorspace_settings.name='Non-Color';L.new(mp.outputs[0],i.inputs[0]);return i.outputs[0]
    n=N.new('ShaderNodeNormalMap');n.inputs[0].default_value=1.;L.new(im('cotton_nor_gl.jpg',.22),n.inputs[1])
    fo=N.new('ShaderNodeTexNoise');fo.inputs['Scale'].default_value=1;fo.inputs['Detail'].default_value=3;fo.inputs['Distortion'].default_value=.8;fm=N.new('ShaderNodeMapping');fm.inputs['Scale'].default_value=(16,5.5,16);fm.inputs['Rotation'].default_value=(0,0,.35);L.new(t.outputs['Object'],fm.inputs[0]);L.new(fm.outputs[0],fo.inputs[0])
    b=N.new('ShaderNodeBump');b.inputs['Strength'].default_value=.55;b.inputs['Distance'].default_value=.012;L.new(fo.outputs[0],b.inputs['Height']);L.new(n.outputs[0],b.inputs['Normal'])
    st=N.new('ShaderNodeAttribute');st.attribute_name='hem';sr=N.new('ShaderNodeValToRGB');e=sr.color_ramp.elements;e[0].position=.0;e[0].color=(1,1,1,1);e[1].position=hems*1.02;e[1].color=(1,1,1,1)
    for p_,v_ in((hems*.88,1),(hems*.95,0)): x=sr.color_ramp.elements.new(p_);x.color=(v_,)*3+(1,)
    b2=N.new('ShaderNodeBump');b2.inputs['Strength'].default_value=.6;b2.inputs['Distance'].default_value=.002;L.new(st.outputs['Fac'],sr.inputs[0]);L.new(sr.outputs[0],b2.inputs['Height']);L.new(b.outputs[0],b2.inputs['Normal']);L.new(b2.outputs[0],q.inputs['Normal'])
    # sweat: darker and a little shinier in uneven patches, mostly high on the chest and back
    sw=N.new('ShaderNodeTexNoise');sw.inputs['Scale'].default_value=7;sw.inputs['Detail'].default_value=4;L.new(t.outputs['Object'],sw.inputs[0]);uv=N.new('ShaderNodeSeparateXYZ');L.new(t.outputs['UV'],uv.inputs[0]);hi=N.new('ShaderNodeMapRange');hi.inputs[1].default_value=.35;hi.inputs[2].default_value=.95;hi.inputs[3].default_value=-.25;hi.inputs[4].default_value=.10;L.new(uv.outputs[1],hi.inputs[0]);ad=N.new('ShaderNodeMath');L.new(sw.outputs[0],ad.inputs[0]);L.new(hi.outputs[0],ad.inputs[1]);wm=N.new('ShaderNodeMapRange');wm.inputs[1].default_value=.50;wm.inputs[2].default_value=.60;L.new(ad.outputs[0],wm.inputs[0])
    dk=N.new('ShaderNodeHueSaturation');dk.inputs['Value'].default_value=.70 if max(base)<.3 else .86;L.new(col,dk.inputs['Color']);L.new(mix(wm.outputs[0],col,dk.outputs[0]),q.inputs['Base Color'])
    rr=N.new('ShaderNodeMapRange');rr.inputs[3].default_value=.70;rr.inputs[4].default_value=.95;L.new(im('cotton_rough.jpg',.22),rr.inputs[0]);ms=N.new('ShaderNodeMath');ms.operation='MULTIPLY_ADD';ms.inputs[1].default_value=-.26;L.new(wm.outputs[0],ms.inputs[0]);L.new(rr.outputs[0],ms.inputs[2]);L.new(ms.outputs[0],q.inputs['Roughness'])
    me.materials.clear();me.materials.append(m)
