import sys,os,json;D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D)
import bpy
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=D+'/'+os.environ.get('SCENE','dunk3')+'.blend')
from arena import set_net; from mathutils import Vector
sc=bpy.context.scene;M=json.load(open(D+'/motion.json'));c=Vector(M['rim']);N=bpy.data.objects['Net']
def go(f):
    f=max(1,min(sc.frame_end,f));i=int(f);sc.frame_set(i,subframe=f-i);b=M['ball'][min(i-1,len(M['ball'])-1)];z=b[2]-c.z;aft=max(0,(f-M['through'])/60-.12);set_net(N,c,(z if -.6<z<.13 and f>M['slam'] else 9,aft));bpy.context.view_layer.update();__import__('air').blur(sc,f,M['peak'])
def cycles(s):
    sc.render.engine='CYCLES';p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices()
    for d in p.devices:d.use=d.type!='CPU'
    sc.cycles.device='GPU';sc.cycles.samples=s;sc.cycles.use_denoising=True;sc.cycles.adaptive_threshold=.03;sc.cycles.max_bounces=6
from look2 import camera
camera(c)
if os.environ.get('REAL','1')=='1': from real_dunk import dress;dress()
if os.environ.get('BORDER'):
    x0,x1,y0,y1=map(float,os.environ['BORDER'].split(','));r=sc.render;r.use_border=r.use_crop_to_border=True;r.border_min_x=x0;r.border_max_x=x1;r.border_min_y=y0;r.border_max_y=y1
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
if A[0]=='still': cycles(int(A[2]));w=int(A[1]);sc.render.resolution_x=w;sc.render.resolution_y=w*9//16;go(float(A[3]) if len(A)>3 else M['peak']);sc.render.filepath=D+'/still/side_%s.png'%(A[4] if len(A)>4 else w);bpy.ops.render.render(write_still=True)

if A[0]=='seq':
    from mathutils import Matrix
    cycles(int(A[2]));sc.render.use_persistent_data=True;w=int(A[1]);sc.render.resolution_x=w;sc.render.resolution_y=w*9//16;n=48;pk=30;pf=M['peak'];a,b=12,sc.frame_end-14
    F=[pf-(pf-a)*((pk-i)/pk)**1.55 if i<pk else pf+(b-pf)*((i-pk)/(n-1-pk))**1.55 for i in range(n)]
    json.dump(dict(times=[round((f-pf)/60,4) for f in F],peak=pk),open(D+'/timing2.json','w'))
    L0=sc.camera.location.copy();side=sc.camera.matrix_world.to_3x3().col[0].copy()
    left=int(A[3])
    for i,f in enumerate(F):
        p=D+'/'+os.environ.get('SEQOUT','previs2')+f'/r_{i:03d}.png'
        if os.path.exists(p): continue
        if not left: break
        left-=1
        go(f);sc.camera.location=L0+side*(.22*(i-pk)/n);sc.render.filepath=p;bpy.ops.render.render(write_still=True)
if A[0]=='depth':
    sys.path.insert(0,D+'/..');import depth_pass;cycles(4);go(M['peak']);depth_pass.shoot(D+'/../depth/dunk.exr',sc,60)
