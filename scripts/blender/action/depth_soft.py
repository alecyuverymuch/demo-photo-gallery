"""Widen near things past their outline, then soften, so parallax stretches the blurred background and never splits an edge."""
import numpy as np, sys
from PIL import Image, ImageFilter
for n in sys.argv[1:]:
    d=Image.open(f'depth/{n}_ok.png').convert('L').resize((960,540)).filter(ImageFilter.MaxFilter(25))
    v=(np.asarray(d.filter(ImageFilter.GaussianBlur(2))).astype('f4')/255)**2
    b=Image.fromarray(v,'F') if False else Image.fromarray((v*65535).astype('i4')).convert('F')
    b=np.asarray(b); k=np.exp(-.5*(np.arange(-36,37)/13.)**2); k/=k.sum()
    p=np.pad(b,36,mode='edge'); p=np.apply_along_axis(lambda r:np.convolve(r,k,'valid'),0,p); p=np.apply_along_axis(lambda r:np.convolve(r,k,'valid'),1,p)
    o=np.sqrt(np.clip(p/65535,0,1)); g=np.gradient(o*o); print(n,o.shape,'steepest change per pixel',round(float(np.hypot(*g).max()),4))
    Image.fromarray((o*255+.5).astype('u1')).save(f'depth/{n}_soft.png')
