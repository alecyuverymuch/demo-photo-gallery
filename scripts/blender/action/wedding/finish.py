"""finish.py in.png out.jpg: warm lens glow, light vignette, fine grain"""
import sys,numpy as np
from PIL import Image,ImageFilter
im=Image.open(sys.argv[1]).convert('RGB'); a=(np.asarray(im).astype('f4')/255)**2.2; w=im.width; l=a.max(-1,keepdims=True); hi=a*np.clip((l-.55)/.45,0,1); g=0
for r,k in((.003,.20),(.014,.16),(.055,.24)): g=g+k*(np.asarray(Image.fromarray((np.clip(hi,0,1)**.4545*255).astype('u1')).filter(ImageFilter.GaussianBlur(w*r))).astype('f4')/255)**2.2
a=1-(1-np.clip(a,0,1))*(1-np.clip(g*np.array([1.12,.86,.55]),0,1)); a*=np.array([1.035,1.0,.93]); y,x=np.mgrid[-1:1:a.shape[0]*1j,-1:1:a.shape[1]*1j]; a*=(1-.20*np.clip(x*x*.55+y*y*.5,0,1))[...,None]; a=np.clip(a,0,1)**(1/2.2); a+=np.random.default_rng(1).normal(0,.007,a.shape[:2])[...,None]
Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(sys.argv[2],quality=94)
