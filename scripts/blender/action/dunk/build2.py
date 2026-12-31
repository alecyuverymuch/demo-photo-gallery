"""Side-on dunk with a contested rim. build2.py fast: poses only; build2.py full: cloth, crowd, saved scene."""
import sys,os,time,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from flight import *;from arena import *;from kit import *;import wear
SOLO='solo' in sys.argv;CHECK='check' in sys.argv;FAST='fast' in sys.argv or CHECK;t0=time.time();log=lambda *a:print(f'{time.time()-t0:5.1f}s',*a,flush=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete();sc=bpy.context.scene
from bl_ext.user_default.mpfb.services.humanservice import HumanService as H
from bl_ext.user_default.mpfb.services.targetservice import TargetService as TS
NAVY,WHITE,GREEN=(.014,.032,.13),(.80,.78,.73),(.010,.115,.095)
U=D+'/blender_profile/extensions/user_default/mpfb/data/targets/expression/units/'
def person(name,macro,skn,race,shirt,base,trim,shoe,hair='buzz',face=None,fit=1):
    m=dict(height=.62);m.update(macro);m['race']={**dict(asian=0.,caucasian=0.,african=0.),race:1.}
    b,rig=human(name,m,skn);co=None
    for k,w in (face or {}).items():
        p=f'{U}{race}/{k}.target.gz'
        if os.path.exists(p):
            try: TS.load_target(b,p,weight=w)
            except Exception as e: print('FACE',k,e)
    co=body_coords(b);sh=H.add_mhclo_asset(DATA+f'clothes/{shoe[0]}/{shoe[0]}.mhclo',b,asset_type='Clothes',subdiv_levels=1)
    # our own shoe artwork, with relief from its seams, laces and tread
    sm=mat(name+'Shoe',(1,1,1),.5,tex=T+'shoe_'+('hero' if name=='Player' else 'team')+'.png');N=sm.node_tree.nodes;L=sm.node_tree.links;q=N['Principled BSDF'];i=N.new('ShaderNodeTexImage');i.image=bpy.data.images.load(T+'shoe_h.png',check_existing=True);i.image.colorspace_settings.name='Non-Color'
    n=N.new('ShaderNodeBump');n.inputs['Strength'].default_value=.8;n.inputs['Distance'].default_value=.0025;L.new(i.outputs[0],n.inputs['Height']);L.new(n.outputs[0],q.inputs['Normal'])
    r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=.3;r.inputs[2].default_value=.7;r.inputs[3].default_value=.68;r.inputs[4].default_value=.36;L.new(i.outputs[0],r.inputs[0]);L.new(r.outputs[0],q.inputs['Roughness'])
    put(sh,sm);J,S,z=uniform(b,rig);J.name=name+'Jersey';S.name=name+'Shorts';ul=[x for x in rig.data.bones if short(x.name)=='LeftUpLeg'][0].head_local
    wear.finish(J,T+shirt+'.png',z['hip'],z['hip']+.62,.46,base,trim,.42);wear.finish(S,None,z['knee'],z['waist'],.5,base,trim,.50,legs=lambda c:(ul.x*1.05,ul.y),hems=.026)
    cover(b,co,z)
    f=DATA+f'skins/{skn}/';png=sorted(x for x in os.listdir(f) if x.endswith('.png'))[0];k=skin(f+png)
    for q in range(len(b.data.materials)): b.data.materials[q]=k
    if hair=='buzz': buzz(b,rig,co,None)
    else:
        o=H.add_mhclo_asset(DATA+f'hair/{hair[0]}/{hair[0]}.mhclo',b,asset_type='Hair',subdiv_levels=1);im=[n for n in o.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE'];hm=mat(name+'Hair',(.05,.03,.02),.42,tex=bpy.path.abspath(im[0].image.filepath));N=hm.node_tree.nodes;L=hm.node_tree.links;i=[n for n in N if n.type=='TEX_IMAGE'][0];q=N['Principled BSDF'];L.new(i.outputs[1],q.inputs['Alpha']);h=N.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=.6;h.inputs['Value'].default_value=hair[1];L.new(i.outputs[0],h.inputs['Color']);L.new(h.outputs[0],q.inputs['Base Color']);put(o,hm)
    return b,rig,J,S
FACE={'mouth-open':.45,'mouth-corner-puller':.35,'eyebrows-left-up':.4,'eyebrows-right-up':.4}
hero=person('Player',{},'young_african_male','african','h7',NAVY,WHITE,('shoes02',(.33,.10,.55)),face={'mouth-open':.35,'mouth-retraction':.3,'eyebrows-left-down':.4,'eyebrows-right-down':.4})
s=Scorer(hero[1]);c=s.rim
fans=None if FAST or SOLO else crowd_kit(hero[0],hero[1])
bpy.ops.mesh.primitive_uv_sphere_add(radius=R_BALL,segments=64,ring_count=32);ball=bpy.context.object;ball.name='Ball';put(ball,ball_mat())
for p in ball.data.polygons:p.use_smooth=True
seams(R_BALL).parent=ball
CAST=[('Block',dict(height=.70,muscle=.95),'middleage_african_male','african','n16',GREEN,(c.x+.95,c.y+.42),dict(clipname='124_06',when=3.40,face=(-.65,.75),arms=('13_10',2.0,-.38,.26),limits=(2.0,5.5),up_=.10)),
 ('Reach',dict(height=.60,muscle=.8),'young_caucasian_male','caucasian','n25',GREEN,(c.x+2.4,c.y+1.6),dict(clipname='102_26',when=1.95,face=(-.55,-.85),limits=(.3,3.6))),
 ('Near',dict(height=.64,muscle=.85),'young_african_male','african','n4',GREEN,(c.x-.55,c.y-1.05),dict(clipname='102_23',when=2.12,face=(-.25,1),limits=(.3,3.0))),
 ('Chase',dict(height=.58,muscle=.8),'young_asian_male','asian','n12',GREEN,(c.x+1.35,c.y+5.0),dict(clipname='124_06',when=1.95,face=(.10,-1),limits=(.3,3.0))),
 ('Mate',dict(height=.66,muscle=.85),'middleage_caucasian_male','caucasian','h21',WHITE,(c.x+4.8,c.y+4.9),dict(clipname='102_29',when=3.6,face=(-.5,-.86),limits=(.4,6.5)))]
HAIR=dict(Chase=('short02',.10));cast=[]
for n,m,sk,race,shirt,trim,at,kw in CAST:
    base=NAVY if shirt[0]=='h' else WHITE;g=person(n,m,sk,race,shirt,base,trim,('shoes02',(.8,.8,.78)),hair=HAIR.get(n,'buzz'),face=FACE);cast.append((g,Other(g[1],at=(*at,0),**kw)))
for g in[hero]+[g for g,_ in cast]:
    for m in g[0].modifiers:
        if m.type=='PARTICLE_SYSTEM': m.particle_system.settings.hair_length=.0035
log('people',len(cast)+1);N=int((clock(END)-START)*FPS)+1;sc.frame_end=N
def key(rig,R,h,f,fg):
    apply(rig,R,h,fg)
    for pb in rig.pose.bones:
        pb.keyframe_insert('rotation_quaternion',frame=f)
        if not pb.parent: pb.keyframe_insert('location',frame=f)
_seen={}
def aim_ball(T):
    """where eyes follow the ball: a little late and smooth"""
    def b(f):
        if f not in _seen: _seen[f]=s.ball(START+f/FPS)
        return _seen[f]
    f=round((T-START)*FPS);r=[max(0,f+i) for i in range(-10,5)];return sum((b(i) for i in r),Vector())/len(r)
LIST=[clock(t) for t in(2.2,2.75,3.1,3.2,FREEZE,3.45,SLAM,3.60,3.79,4.0)]
def set_all(T,f=None):
    p=s.ball(T);R,h=s.pose(T);fg=fingers(.42)
    (key(hero[1],R,h,f,fg) if f else apply(hero[1],R,h,fg));ball.location=p;ball.rotation_euler=(-T*4,.3,0) if clip(T)<3.1 else (-12.4,.3,.6)
    for g,o in cast:
        o.target=aim_ball(T);R,h=o.pose(T);fg=fingers(.18);(key(g[1],R,h,f,fg) if f else apply(g[1],R,h,fg))
    if f: ball.keyframe_insert('location',frame=f);ball.keyframe_insert('rotation_euler',frame=f)
    return p
cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam'));sc.collection.objects.link(cam);sc.camera=cam
court(c);hoop(c)
def view():
    import importlib,look2;importlib.reload(look2);look2.camera(c)
if FAST:
    view()
    for g in [hero]+[g for g,_ in cast]:
        for o in g[2:]:
            for m in list(o.modifiers):
                if m.type=='CLOTH':o.modifiers.remove(m)
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.4,.5,1)
    l=bpy.data.lights.new('k','SUN');l.energy=3;l.angle=.1;lo=bpy.data.objects.new('k',l);lo.rotation_euler=(.7,-.5,.2);sc.collection.objects.link(lo)
    sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=640;sc.render.resolution_y=360;sc.eevee.taa_render_samples=8
    for g,o,n in [(hero,s,'Player')]+[(g,o,g[0].name) for g,o in cast]:
        o.rep={};last=None;jump=0;miss=0
        for f in range(N):
            T_=START+f/FPS;o.target=aim_ball(T_) if o is not s else None;R,h=o.pose(T_);miss=max(miss,getattr(o,'miss',0))
            if last:
                for k in R: 
                    a_=math.degrees((R[k]@last[k].inverted()).to_quaternion().angle);a_=min(a_,360-a_)
                    if a_>jump: jump,wh=a_,(k,round(clip(T_),2))
            last=R
        print('LIMITS',n,{k:round(v,2) for k,v in o.rep.items() if v>.02},'fastest',round(jump),wh,'miss',round(miss,3));o.rep=None
    A=[('Player',s)]+[(g[0].name,o) for g,o in cast];near={};bp=None;bs=(0,0)
    for f in range(0,N,2):
        T_=START+f/FPS;b_=s.ball(T_)
        if bp and (b_-bp).length>bs[0]: bs=((b_-bp).length,round(clip(T_),2))
        bp=b_
        for n,o in A:
            if o is not s:o.target=aim_ball(T_)
            o.pose(T_)
        for i,(n,o) in enumerate(A):
            for m,q in A[i+1:]:
                d=min((o.P[x]-q.P[y]).length for x in('Hips','Spine2','Head','LeftHand','RightHand','LeftFoot','RightFoot','LeftLeg','RightLeg','LeftForeArm','RightForeArm') for y in('Hips','Spine2','Head','LeftLeg','RightLeg'))
                if d<near.get(n+'/'+m,(9,))[0]: near[n+'/'+m]=(round(d,2),round(clip(T_),2))
    print('LIMITS close',{k:v for k,v in near.items() if v[0]<.45},'ball step',bs)
    for t in(1.8,2.08,2.4,2.75,3.0):
        T_=clock(t);print('LIMITS at',t,'hero',[round(x,2) for x in(s.pose(T_)[1]-c)][:2],{n:[round(x,2) for x in(o.pose(T_)[1]-c)][:2] for n,o in A if o is not s})
    # the falling ball against every body after the slam: distance to each bone's line, less the ball
    BN=(('Hips','Spine2'),('Spine2','Head'),('LeftArm','LeftForeArm'),('LeftForeArm','LeftHand'),('RightArm','RightForeArm'),('RightForeArm','RightHand'),('LeftUpLeg','LeftLeg'),('LeftLeg','LeftFoot'),('RightUpLeg','RightLeg'),('RightLeg','RightFoot'))
    RD=dict(Hips=.15,Spine2=.14);snap=[]
    for f in range(int((clock(THRU)-START)*FPS)+2,N):
        T_=START+f/FPS
        for n,o in A:
            if o is not s:o.target=aim_ball(T_)
            o.pose(T_);snap.append((f,n,{k:v.copy() for k,v in o.P.items()}))
    def clear(d):
        s.drift=d;r=(9,);bp={}
        for f,n,P in snap:
            if f not in bp: bp[f]=s.ball(START+f/FPS)
            for a,b in BN:
                v=P[b]-P[a];q=bp[f]-P[a];g=(q-v*max(0,min(1,q.dot(v)/v.length_squared))).length-R_BALL-RD.get(a,.055)
                if g<r[0]:r=(round(g,3),n,a,round(clip(START+f/FPS),2))
        return r
    keep=s.drift,s.push;ko=s.off;rest_=[x for x in snap if x[1]!='Player'];print('LIMITS ball',keep,clear(keep[0]))
    if 'drift' in sys.argv:
        for pu,of in((.12,3.70),(.12,3.80),(0,3.68),(0,3.76),(0,3.84),(-.12,3.68),(-.12,3.76),(-.12,3.84)):
            s.push=pu;s.off=of;own=[]
            for f in range(int((clock(THRU)-START)*FPS)+2,N): s.pose(START+f/FPS);own.append((f,'Player',{k:v.copy() for k,v in s.P.items()}))
            snap[:]=rest_+own;L_=[]
            for d in[(x,y) for x in(-.6,0,.6) for y in(-3,-2.4,-1.6,-.8)]: L_.append((clear(d),d))
            snap[:]=own;print('LIMITS push',pu,of,sorted(L_,key=lambda q:-q[0][0])[:3],'alone',max((clear(d)[0],d) for _,d in L_))
    s.drift,s.push=keep;s.off=ko
    if CHECK: sys.exit()
    L0=cam.location.copy();R0=cam.rotation_euler.copy();le=cam.data.lens;cam.data.dof.use_dof=False
    log('checked')
    if 'arm' in sys.argv:                                       # the scorer's arm from the shot camera, the side, the front and behind
        sc.render.resolution_x=480;sc.render.resolution_y=400
        hid=[o for g,_ in cast for o in bpy.data.objects if o.name.startswith(g[0].name) or o.parent==g[1] or o==g[0]]
        for o in hid:o.hide_render=True
        for m in hero[0].modifiers:
            if m.type=='PARTICLE_SYSTEM':m.show_render=False
        for i,t in enumerate((3.05,3.08,3.10,3.12,3.14,3.16,3.18,3.21,3.25,3.29,FREEZE,3.40)):
            set_all(clock(t));p=s.P['RightArm']+Vector((0,.05,.12))
            for v,o_ in enumerate(((-2.6,0,.1),(-1.5,-2.1,.2))+(((-.6,2.5,.3),) if t==FREEZE else ())):
                cam.location=p+Vector(o_);cam.rotation_euler=(p-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=50;sc.render.filepath=D+f'/out/a_{i:02d}_{v}.png';bpy.ops.render.render(write_still=True)
        for o in hid:o.hide_render=False
        set_all(clock(FREEZE));cam.location=L0;cam.rotation_euler=R0;cam.data.lens=le;sc.render.resolution_x=960;sc.render.resolution_y=540;sc.render.filepath=D+'/out/a_shot.png';bpy.ops.render.render(write_still=True);sys.exit()
    for i,T_ in enumerate(LIST):
        set_all(T_);cam.location=L0;cam.rotation_euler=R0;cam.data.lens=le;sc.render.filepath=D+f'/out/s_{i:02d}.png';bpy.ops.render.render(write_still=True)
        p=s.P['Spine1'];cam.location=p+Vector((-3.2,.6,.3));cam.rotation_euler=(p-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=50;sc.render.filepath=D+f'/out/z_{i:02d}.png';bpy.ops.render.render(write_still=True)
    log('rendered');sys.exit()
B_=[];VIS=[(m,m.show_viewport) for o in bpy.data.objects for m in o.modifiers if o.type=='MESH']
for m,_ in VIS:m.show_viewport=False
for f in range(N): B_.append(list(set_all(START+f/FPS,f+1)))
for m,v in VIS:m.show_viewport=v
log('keyed')
if SOLO:
    for g,_ in cast:
        for o in g[2:]:
            for m in list(o.modifiers):
                if m.type=='CLOTH':o.modifiers.remove(m)
else: __import__('hall').stands2(c,fans)
log('arena',len(bpy.data.objects))
json.dump(dict(rim=list(c),ball=B_,peak=frame(FREEZE),through=frame(THRU),slam=frame(SLAM)),open(D+'/motion.json','w'))
for g in [hero]+[g for g,_ in cast]:
    for o in g[2:]:
        if 'cloth' in o.modifiers: o.modifiers['cloth'].point_cache.frame_end=N
with bpy.context.temp_override(scene=sc): bpy.ops.ptcache.bake_all(bake=True)
log('cloth');bpy.ops.wm.save_as_mainfile(filepath=D+('/solo.blend' if SOLO else '/dunk2.blend'));log('saved')
