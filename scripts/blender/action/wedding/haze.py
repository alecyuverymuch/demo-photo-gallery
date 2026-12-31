"""haze.py: golden ground haze laid over the linear render from its depth, stronger toward the sun, with soft shafts behind the figures"""
import bpy,math,numpy as np
def blur(a,r):
    for _ in range(3):
        for ax in(0,1):
            p=[(0,0),(0,0)]; p[ax]=(r+1,r); c=np.cumsum(np.pad(a,p,'edge'),ax); n=a.shape[ax]; a=(np.take(c,np.arange(2*r+1,2*r+1+n),ax)-np.take(c,np.arange(n),ax))/(2*r+1)
    return a
def haze(src,dst,cam,crop,sc,dens=.0075,shaft=.13):
    import OpenImageIO as oiio
    i=oiio.ImageInput.open(src); Q={}; k=0
    while i.seek_subimage(k,0):                                  # Blender writes each pass as its own part
        n=i.spec().channelnames; A=i.read_image(k,0,0,len(n),oiio.FLOAT); Q.update({c:A[...,j] for j,c in enumerate(n)}); k+=1
    i.close(); pick=lambda e:next(v for c,v in Q.items() if c.endswith(e)); rgb=np.stack([pick('Combined.'+c) for c in 'RGB'],-1); d=np.clip(pick('Mist.Z'),0,1); h,w=d.shape; x0,y0,x1,y1=crop or (0,0,1,1)
    X,Y=np.meshgrid(x0+(np.arange(w)+.5)/w*(x1-x0),y0+(np.arange(h)+.5)/h*(y1-y0)); r=np.stack([(X-.5)*36/26,(.5-Y)*36/26*9/16,-np.ones_like(X)],-1); r/=np.linalg.norm(r,axis=-1,keepdims=True); r=r@np.array(cam.matrix_world.to_3x3()).T
    az,el=math.radians(-17),math.radians(8); s=np.array([math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)]); mu=np.clip(r@s,-1,1); dist=d*90
    up=np.clip(r[...,2],0,1); reach=np.minimum(dist,np.where(up>1e-3,5.5/np.maximum(up,1e-3),90)); f=1-np.exp(-dens*reach)            # the haze lies in the lowest metres, so high rays leave it early
    g=.76; ph=(1-g*g)/(1+g*g-2*g*mu)**1.5; ph=ph/(1+ph*.10); col=np.array([1.,.70,.36])*(.32+.30*ph)[...,None]
    out=rgb*(1-f[...,None])+col*f[...,None]
    # shafts: sky seen past people and trees, smeared away from the sun
    q=np.array(cam.matrix_world.to_3x3()).T@s; sx=(.5-q[0]/q[2]*26/36-x0)/(x1-x0)*w; sy=(.5+q[1]/q[2]*26/36*16/9-y0)/(y1-y0)*h
    if not crop:
        m=np.clip((d-.9)/.1,0,1)*np.exp(-((X*w-sx)**2+(Y*h-sy)**2)/(.30*w)**2); m=blur(m,int(w*.010)); acc=np.zeros_like(m); yy,xx=np.mgrid[0:h,0:w]; n=48
        for k in range(n): t=1-.55*k/n; acc+=m[np.clip(sy+(yy-sy)*t,0,h-1).astype(int),np.clip(sx+(xx-sx)*t,0,w-1).astype(int)]*(1-k/n)
        out+=(blur(acc/n*2,int(w*.016))*shaft*np.clip(dist/14,0,1))[...,None]*np.array([1.,.72,.38])
    im=bpy.data.images.new('hz',w,h,float_buffer=True,alpha=False); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(np.concatenate([out,np.ones((h,w,1))],-1)[::-1].astype('f4').ravel()); im.update()
    st=sc.render.image_settings; st.media_type='IMAGE'; st.file_format='PNG'; im.save_render(dst,scene=sc)
if __name__=='__main__':
    """haze.py <name> [dens shaft]: lays the haze again over a saved render, no new render needed"""
    import sys,os; D=os.path.dirname(os.path.abspath(__file__)); a=sys.argv[sys.argv.index('--')+1:]
    sc=bpy.context.scene; c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(c); c.rotation_euler=(math.radians(96.2),0,math.radians(-1)); bpy.context.view_layer.update()
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=float(os.environ.get('EXPO','-.05')); k=dict(zip(('dens','shaft'),map(float,a[1:3])))
    haze(D+'/still/%s.exr'%a[0],D+'/still/%s.png'%a[0],c,None,sc,**k); print('haze saved')
