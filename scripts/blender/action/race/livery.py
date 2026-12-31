"""Paints the invented liveries (side view, 600 px per metre), kerb, rubber and carbon tiles. Run with the PIL venv."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np, json
R=np.random.default_rng(3); P=600; W,H=int(5.8*P),int(1.1*P); SS=2
F='/System/Library/Fonts/Supplemental/'
def font(s,n='Arial Black.ttf'): return ImageFont.truetype(F+n,int(s*P*SS))
px=lambda x,z:((2.9-x)*P*SS,(1.1-z)*P*SS)
# name, number, base, second, accent, helmet, tyre band
L=[('HALDEN',47,(74,14,58),(244,164,18),(238,228,208),(240,240,235),(245,180,20)),
   ('OSTRO',12,(8,92,96),(240,92,66),(236,240,232),(240,92,66),(240,240,240)),
   ('NORTHLINE',8,(232,230,222),(120,196,30),(22,24,28),(120,196,30),(245,180,20)),
   ('VESPER',63,(26,26,34),(236,44,130),(200,205,215),(236,44,130),(220,30,30)),
   ('LOW TIDE',31,(120,196,214),(24,38,84),(250,214,120),(250,214,120),(240,240,240)),
   ('CALDERA',5,(236,220,188),(176,62,24),(30,96,98),(176,62,24),(220,30,30))]
SP=['PLAYER ONE','FERNWICK FREIGHT','MOTTLE','SIDELONG','GOODTHREAD']
def label(im,s,x,z,size,col,shear=.18,fnt='Arial Black.ttf',ang=0):
    f=font(size,fnt); b=f.getbbox(s); t=Image.new('L',(b[2]+int(size*P*SS)+20,b[3]+20),0); ImageDraw.Draw(t).text((int(size*P*SS*.4),0),s,255,font=f)
    t=t.transform(t.size,Image.AFFINE,(1,shear,-shear*t.size[1]/2,0,1,0),Image.BICUBIC)
    if ang: t=t.rotate(ang,Image.BICUBIC,expand=True)
    X,Y=px(x,z); im.paste(Image.new('RGB',t.size,col),(int(X-t.size[0]/2),int(Y-t.size[1]/2)),t)
for i,(n,num,a,b,c,_,_) in enumerate(L):
    im=Image.new('RGB',(W*SS,H*SS),a); d=ImageDraw.Draw(im); pg=lambda pts,col:d.polygon([px(*p) for p in pts],fill=col)
    if i%3==0:
        pg([(2.9,0),(2.9,.6),(1.75,.6),(1.0,.36),(.2,.27),(-1.0,.2),(-2.2,.2),(-2.2,0)],b); pg([(1.75,.6),(1.69,.6),(.95,.36),(.2,.27),(-1,.2),(-2.2,.2),(-2.2,.18),(-1,.175),(.25,.245),(1.0,.335)],c)
        pg([(-.0,1.1),(-.75,1.1),(-1.25,.7),(-2.2,.52),(-2.2,.47),(-1.2,.62),(-.55,.86),(-.0,.86)],b)
    elif i%3==1:
        pg([(.9,1.1),(.35,.0),(-.15,0),(.4,1.1)],b); pg([(.3,1.1),(-.25,0),(-.33,0),(.22,1.1)],c); pg([(2.9,.0),(2.9,.8),(2.35,.8),(2.1,0)],b); pg([(-1.35,1.1),(-1.8,0),(-2.9,0),(-2.9,1.1)],b); pg([(-1.25,1.1),(-1.7,0),(-1.78,0),(-1.33,1.1)],c)
    else:
        pg([(2.9,0),(2.9,.27),(1.6,.34),(.4,.29),(-.9,.25),(-2.9,.62),(-2.9,0)],b); pg([(2.9,.27),(1.6,.34),(.4,.29),(-.9,.25),(-2.9,.62),(-2.9,.68),(-.9,.285),(.4,.325),(1.6,.38),(2.9,.31)],c)
        pg([(0,1.1),(0,.9),(-.9,.8),(-1.6,.66),(-2.9,.9),(-2.9,1.1)],c)
    lum=lambda q:sum(q)/3; on=c if abs(lum(c)-lum(a))>70 else b
    label(im,n,-.42,.41,.125 if len(n)<8 else .1,on); label(im,str(num),-1.62,.755,.15,c if i%3!=2 else a); label(im,str(num),2.05,.37,.1,c if i%3 else a)
    label(im,SP[i%5],-.62,.735,.05,on if i%3 else c,.1); label(im,SP[(i+1)%5],1.2,.5,.046,on,.1,'Arial Bold.ttf'); label(im,SP[(i+2)%5],-.35,.285,.036,on,.1,'Arial Bold.ttf')
    dk=tuple(int(v*.35) for v in a)
    for l in ([(.98,.1),(1.0,.7)],[(1.95,.1),(1.95,.6)],[(-.2,.62),(-1.15,.55),(-1.9,.36)],[(-.95,.12),(-.98,.52)],[(-.62,.62),(-.6,.95)]): d.line([px(*p) for p in l],fill=dk,width=5)
    for x in np.arange(-1.8,2.3,.21): d.ellipse([*px(x-.004+.004,.585+.004),*[v+8 for v in px(x,.585)]],fill=dk)
    im=im.resize((W,H),Image.LANCZOS); im.save(f'tex/car{i}.png')
json.dump([dict(name=n,num=k,a=a,b=b,c=c,helmet=h,band=t) for n,k,a,b,c,h,t in L],open('tex/liveries.json','w'))
def fbm(w,h,sx,sy,o=5):
    s=np.zeros((h,w)); amp=1
    for k in range(o): g=R.random((max(2,int(sy*2**k)),max(2,int(sx*2**k)))); g=np.concatenate([g,g[:,:1]],1); s+=amp*np.asarray(Image.fromarray((g*255).astype('uint8')).resize((w,h),Image.BICUBIC))/255; amp*=.55
    return (s-s.min())/(s.max()-s.min())
# kerb: 8 blocks of 1 m, 1.2 m wide, scuffed by tyres
w,h=2048,308; k=np.zeros((h,w,3)); xx=np.arange(w)*8/w
k[:]=np.where((xx.astype(int)%2==0)[None,:,None],np.array([176,20,18]),np.array([214,210,200])); n=fbm(w,h,20,12); st=fbm(w,h,3,60,4); 
k=k*(1-.35*(n[...,None]>.62)*n[...,None]); worn=np.clip((st-.55)*3,0,1)[...,None]*np.linspace(.35,.95,h)[:,None,None]; k=k*(1-worn)+np.array([38,36,38])*worn; k*=(.86+.2*fbm(w,h,60,20,3))[...,None]; Image.fromarray(np.clip(k,0,255).astype('uint8')).save('tex/kerb.png')
# rubber: multiplies the asphalt; 64 m along, 13.3 m across (row 0 = far edge)
w,h=2048,1024; y=np.linspace(13.3,0,h)[:,None]; line=np.exp(-((y-7.4)/2.1)**2)*.42; [line.__iadd__(np.exp(-((y-c)/.17)**2)*a) for c,a in ((6.5,.26),(8.2,.3),(7.1,.18),(9.3,.14),(5.6,.12),(8.9,.1))]
s=fbm(w,h,2,90,4); m=1-np.clip(line*(.55+.8*s),0,.75)+.08*(fbm(w,h,10,8)-.5)
for _ in range(16):                                                     # skid pairs
    y0,x0,l,a=R.uniform(3,11),R.integers(0,w),R.integers(150,700),R.uniform(.15,.4)
    for o in (0,1.6): r=int((13.3-y0-o)/13.3*h); c=np.arange(x0,x0+l)%w; m[max(r-9,0):r+9,c]*=1-a*np.sin(np.linspace(0,np.pi,l))**.5
Image.fromarray((np.clip(m,0,1)*255).astype('uint8')).save('tex/rubber.png')
t=np.zeros((256,256)); u,v=np.meshgrid(np.arange(256)//32,np.arange(256)//32); t[((u+v)%4<2)]=1; t=t*.55+.3+.12*np.sin(np.arange(256)*np.pi/4)[None,:]; Image.fromarray((np.clip(t,0,1)*255).astype('uint8')).save('tex/twill.png')
B=[('HALDEN',0),('PLAYER ONE',1),('NORTHLINE',2),('OSTRO',1),('FERNWICK FREIGHT',5),('LOW TIDE',4),('SIDELONG',3),('GOODTHREAD',0),('VESPER',3),('MOTTLE',5)]
at=Image.new('RGB',(1536,10*160))
for i,(s,j) in enumerate(B):                                             # 12 m x 1.05 m boards
    a,b,c=L[j][2:5]; q=Image.new('RGB',(1536,160),a if i%3 else b); d=ImageDraw.Draw(q); d.polygon([(0,0),(150,0),(70,160),(0,160)],fill=b if i%3 else a); d.polygon([(1536,160),(1400,160),(1480,0),(1536,0)],fill=b if i%3 else a); bg=a if i%3 else b
    f=ImageFont.truetype(F+'Arial Black.ttf',104); co=(248,244,236) if sum(bg)<420 else (22,22,30); bb=f.getbbox(s); sc=(1536-bb[2])/2; d.text((sc,6),s,co,font=f); at.paste(q,(0,i*160))
at.point(lambda v: int(v*.8)).save('tex/boards.png')
FN=lambda n,z: ImageFont.truetype(next(p for p in (F+n,'/System/Library/Fonts/'+n,F+'Arial Black.ttf') if __import__('os').path.exists(p)),z)
BN=[('GO 47!',0,'Chalkduster.ttf',0),('OSTRO ULTRAS',1,'Impact.ttf',1),('HI MUM',2,'Bradley Hand Bold.ttf',2),('VESPER 63',3,'Arial Black.ttf',3),('FASTER, MILO',4,'Chalkduster.ttf',4),('WE CAME BY TRAIN',5,'Impact.ttf',1),('HALDEN FAN CLUB',0,'Arial Black.ttf',5),('LOW TIDE  HIGH SPEED',4,'Impact.ttf',3),('CALDERA CORNER',5,'Arial Black.ttf',0),('NORTH STAND 8',2,'Impact.ttf',5)]
bn=Image.new('RGB',(1024,10*304))                                                          # hand-made looking stand banners, 3.4 x 1 m
for i,(s,j,fn,k) in enumerate(BN):
    a,b,c=L[j][2:5]; bg=(232,226,212) if i%3==0 else a; q=Image.new('RGB',(1024,304),bg); d=ImageDraw.Draw(q)
    if k==1: [d.rectangle((x,0,x+63,30),fill=b) or d.rectangle((x+64,274,x+127,304),fill=b) for x in range(0,1024,128)]
    if k==3: d.polygon([(0,304),(0,190),(1024,20),(1024,130)],fill=b)
    if k==5: [d.rectangle((x,y,x+37,y+37),fill=c if (x//38+y//38)%2 else b) for x in list(range(0,114,38))+list(range(912,1024,38)) for y in range(0,304,38)]
    if k==4: [d.ellipse((x-60,152-60,x+60,152+60),fill=b) for x in (70,954)]
    if k==0: d.rectangle((12,12,1012,292),outline=b,width=12)
    if k==2: [d.polygon([(x,90),(x+45,50),(x+90,90),(x+45,170)],fill=b) for x in (40,890)]
    z=190; f=FN(fn,z)
    while f.getbbox(s)[2]>760: z-=6; f=FN(fn,z)
    bb=f.getbbox(s); under=b if k==3 else bg; co=(24,24,32) if sum(under)>400 else (244,240,230); d.text(((1024-bb[2])/2+R.integers(-14,14),152-(bb[1]+bb[3])/2),s,co,font=f)
    n=np.asarray(q).astype(float)*(.8+.2*fbm(1024,304,9,3,4))[...,None]*(.94+.12*fbm(1024,304,3,60,3))[...,None]; bn.paste(Image.fromarray(np.clip(n,0,255).astype('uint8')),(0,i*304))
bn.save('tex/banners.png')
sh=Image.new('RGB',(W,H*3)); [sh.paste(Image.open(f'tex/car{i}.png').resize((W//2,H)).copy(),((i%2)*W//2,(i//2)*H)) for i in range(6)]; sh.resize((1740,990)).save('fr/liv.jpg')
