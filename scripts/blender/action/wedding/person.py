"""person.py <index> [preview]: builds one guest, simulates the clothes up to the top of the jump, saves figs/<name>.blend"""
import sys,os,time,math;D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D)
import bpy, numpy as np
from mathutils import Vector, Matrix
from cast import *; from rigpose import *
from bl_ext.user_default.mpfb.services.humanservice import HumanService as HS
from bl_ext.user_default.mpfb.services.targetservice import TargetService as TS
EXT=os.environ['BLENDER_USER_RESOURCES']+'/extensions/'; DATA=EXT+'.user/user_default/mpfb/data/'; TG=EXT+'user_default/mpfb/data/targets/'
idx=int(sys.argv[sys.argv.index('--')+1]); p=P[idx]; print('==',p.name); T_=time.time(); log=lambda *a:print('%5.1fs'%(time.time()-T_),*a,flush=True)
SEQ=[float(x) for x in os.environ.get('SEQ','').split(',') if x]          # scene times of moving frames; empty means only the frozen peak
FPS=96; TS0=.2 if SEQ else .5; BL,HO=34,44; PEAKF=HO+round((TP-TS0)*FPS); LAST=HO+round((max(SEQ)-TS0)*FPS)+2 if SEQ else PEAKF+2; SUB=1
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(); sc=bpy.context.scene; sc.render.fps=FPS; sc.frame_end=LAST
rng=np.random.default_rng(100+idx)
# ---------------------------------------------------------------- body
def body_top(b):
    g=b.vertex_groups['body'].index; k=b.shape_key_add(name='mix',from_mix=True); co=[v.co.copy() for v in k.data]; b.shape_key_remove(k)
    z=[c.z for c,v in zip(co,b.data.vertices) if any(q.group==g for q in v.groups)]; return max(z)-min(z),co
def make(h):
    race={k:v for k,v in p.race.items()}
    return HS.create_human(macro_detail_dict=dict(gender=0. if p.fem else 1.,age=p.age,muscle=p.muscle,weight=p.weight,proportions=.62,height=h,cupsize=.5,firmness=.6,race=race))
hh=[.35,.75]; zz=[]
for h in hh: b=make(h); zz.append(body_top(b)[0]); bpy.data.objects.remove(b)
h=max(.05,min(.95,.35+(p.H-zz[0])/(zz[1]-zz[0])*.4)); b=make(h); b.name=p.name
# small face differences, then a laugh
def tgt(path,w):
    f=TG+path+'.target.gz'
    if os.path.exists(f): TS.load_target(b,f,weight=w,name=path.split('/')[-1])
    else: print('no target',path)
import glob,json
from faces import *
for part,n in(('nose',3),('chin',2),('cheek',2),('head',2),('eyes',2),('mouth',2),('ears',1)):
    L=sorted(x[len(TG):-10] for x in glob.glob(TG+part+'/*.target.gz')); L=[x for x in L if not any(w in x for w in('angle','trans','move','open','rot','scale-horiz','l-cheek','r-cheek','l-ear','r-ear','l-eye','r-eye','laugh','cupid'))]
    for x in rng.choice(L,min(n,len(L)),replace=False): tgt(x,float(rng.uniform(.15,.5)))
if not p.fem:
    for x,w in(('head/head-square',.35),('chin/chin-width-incr',.4),('chin/chin-prominent-incr',.25),('neck/neck-scale-horiz-incr',.35)): tgt(x,w)
r_=max(p.race,key=p.race.get); U='expression/units/%s/'%r_
EX=json.loads(os.environ['EX']) if 'EX' in os.environ else MIX[idx]
for n in FACE:
    if EX.get(n): 
        for x in ([n] if '*' not in n else [n.replace('*','left'),n.replace('*','right')]): tgt(U+x,EX[n])
for n,w in EX.items():                                                      # plain face shapes, written as folder/name; * for both sides
    if '/' in n:
        for x in ([n] if '*' not in n else [n.replace('*','l'),n.replace('*','r')]): tgt(x,w)
if EX.get('cheeks'):
    for sd in 'lr': tgt('cheek/%s-cheek-trans-up'%sd,EX['cheeks']); tgt('cheek/%s-cheek-volume-incr'%sd,EX['cheeks']*.7)
rig=HS.add_builtin_rig(b,'mixamo'); H_,co=body_top(b); log('height',round(H_,3),'macro',round(h,2))
def skinpng(n):
    d=DATA+'skins/'+n+'/'
    for l in open(d+n+'.mhmat'):
        if l.startswith('diffuseTexture'): return d+l.split()[1]
HS.set_character_skin(DATA+f'skins/{p.skin}/{p.skin}.mhmat',b,skin_type='ENHANCED_SSS')
eyecol=dict(navy='brown',groom='brown',bride='brown',peach='brown',vest2='brown').get(p.name,'grey'); PART={}
for kind,n in(('eyes','high-poly'),('eyebrows','eyebrow%03d'%([1,2,1,6,8,10,7,2][idx])),('eyelashes','eyelashes0%d'%(2 if p.fem else 1)),('teeth','teeth_base'),('tongue','tongue01')):
    o=HS.add_mhclo_asset(DATA+f'{kind}/{n}/{n}.mhclo',b,asset_type=kind.capitalize(),subdiv_levels=0,material_type='MAKESKIN'); o.name=p.name+'_'+kind; PART[kind]=o
for v in PART['teeth'].data.vertices: v.co.y+=float(os.environ.get('TY','.001')); v.co.z-=float(os.environ.get('TZ','.002')); v.co.x*=.97
for v in PART['tongue'].data.vertices: v.co.y+=.016; v.co.z-=.004            # the tongue rests behind the lower teeth
from wmat import *
sk=skin(skinpng(p.skin),p); 
for k in range(len(b.data.materials)): b.data.materials[k]=sk
if not b.data.materials: b.data.materials.append(sk)
eyes(PART['eyes'],DATA+'eyes/materials/',eyecol); tint(PART['eyebrows'],tuple(max(.008,c*.7) for c in p.tone)); mouthmats(PART['teeth'],PART['tongue'])
for q in b.modifiers:
    if q.type=='SUBSURF': b.modifiers.remove(q)
# ---------------------------------------------------------------- clothes
R=Rig(rig,idx); hz=lambda n:R.h(n)[2]; cloths=[]
from garments import *
wear(p,b,rig,co,R,DATA,cloths,rng); log('dressed',[o.name for o in cloths])
for o in [x for x in sc.objects if x.type=='MESH']:                       # where each point sat on the resting body, in metres: textures stick to it
    a_=o.data.attributes.new('rest','FLOAT_VECTOR','POINT'); q_=co if o is b else [v.co for v in o.data.vertices]; a_.data.foreach_set('vector',np.array([tuple(v) for v in q_],'f4').ravel())
b.modifiers.new('Smooth','SUBSURF').render_levels=1; b.modifiers['Smooth'].levels=0
# ---------------------------------------------------------------- motion
R.csign=-1
MOT={}
def setpose(t,w):
    J=joints(t)[idx]; c=clasp_of(idx,J); hold=(('Left',) if idx==GROOM else ('Right',)) if c else ()
    A,hip=R.pose(p,J,c); hip=np.array(hip); rest=R.h('Hips'); R.apply(A,rest+(hip-rest)*w,w,1.,hold,getattr(p,'fists',())); return J
Jk=None; import functools
for f in range(1,LAST+1):
    if f<=BL: k=(f-1)/(BL-1); w=k*k*(3-2*k); t=TS0
    else: w=1.; t=TS0+max(0,f-HO)/FPS
    J=setpose(t,w); R.key(f); MOT[f]=J
log('posed')
bpy.ops.object.effector_add(type='WIND',location=(p.x-3,p.y-3,1)); w_=bpy.context.object; w_.rotation_euler=(1.35,0,-.95); w_.field.strength=(60 if p.name=='bride' else 25); w_.field.noise=2.5; w_.field.flow=.4
for o in cloths:
    m=o.modifiers.get('cloth')
    if m: m.point_cache.frame_start=1; m.point_cache.frame_end=LAST
if any(o.modifiers.get('cloth') for o in cloths) and 'FACEONLY' not in os.environ:
    with bpy.context.temp_override(scene=sc): bpy.ops.ptcache.bake_all(bake=True)
    log('cloth baked')
FULL={}
for kq,tq in enumerate(SEQ or [TP]):
    PEAKF=HO+round((tq-TS0)*FPS)
    if SEQ:
        from fig import ss
        k_=.45+.55*ss(p.O-.42,p.O+.06,tq)-.22*ss(p.L+.10,p.L+.75,tq)
        for kb in(b.data.shape_keys.key_blocks if b.data.shape_keys else ()):
            if any(kb.name.endswith(n) or n in kb.name for n in('mouth-open','mouth-corner-puller','mouth-part-later','mouth-retraction','mouth-elevation','cheek-trans-up')):
                FULL.setdefault(kb.name,kb.value); kb.value=FULL[kb.name]*k_
    sc.frame_set(PEAKF)
    if 'nohair' not in sys.argv:
        from hair import grow
        grow(p,b,rig,co,R,sc,PEAKF,HO,LAST,np.random.default_rng(900+idx) if SEQ else rng,cloths); log('hair')
    sc.frame_set(PEAKF); bpy.context.view_layer.update()
    # ---------------------------------------------------------------- freeze the peak into plain meshes
    for o in sc.objects:
        pass
    dg=bpy.context.evaluated_depsgraph_get()
    for o in sc.objects:
        for m in o.modifiers:
            if m.type=='SUBSURF' and m.name!='fine': m.levels=m.render_levels
    dg.update(); keep=[]
    for o in list(sc.objects):
        if o.type=='MESH' and not o.hide_render:
            e=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg); x=bpy.data.objects.new('F_'+o.name,me); x.matrix_world=o.matrix_world.copy(); keep.append(x)
            for q in me.polygons: q.use_smooth=True
            if o.name.endswith(('_suit','_shirt')): from tailor import shoulders; shoulders(me,R,rig,1. if o.name.endswith('_suit') else .35,idx*7.)
        elif o.type=='CURVES': keep.append(o)
    for x in keep:
        if x.name not in sc.objects: sc.collection.objects.link(x)
    col=bpy.data.collections.new('fig_'+p.name)
    for x in keep:
        for c in list(x.users_collection): c.objects.unlink(x)
        if x.parent: w=x.matrix_world.copy(); x.parent=None; x.matrix_world=w
        col.objects.link(x)
    bpy.data.libraries.write(D+(os.environ['OUTFIG'] if 'OUTFIG' in os.environ else '/figs/seq/%s_%d.blend'%(p.name,kq) if SEQ else '/figs/%s.blend'%p.name),{col},compress=True,path_remap='ABSOLUTE'); log('saved',[(x.name,len(x.data.vertices) if x.type=='MESH' else len(x.data.curves)) for x in keep])

    if SEQ:
        for x in keep: bpy.data.objects.remove(x)
        bpy.data.collections.remove(col)

