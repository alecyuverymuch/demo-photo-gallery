"""See-through veil, confetti, sparks and dust come out of the depth pass too near; hold them to their surroundings."""
import numpy as np
from PIL import Image, ImageFilter
def load(n): return (np.asarray(Image.open(f'depth/{n}.png').convert('L')).astype('f4')/255)**2
def save(v,n): Image.fromarray((np.sqrt(np.clip(v,0,1))*255+.5).astype('u1')).filter(ImageFilter.GaussianBlur(1)).save(f'depth/{n}_ok.png')
v=load('race'); m=np.median(v,1,keepdims=True); m=np.maximum.accumulate(np.concatenate([m[:200],m[200:]]),0); save(np.where(np.arange(540)[:,None]<330,np.minimum(v,m*1.25),v),'race')
im=Image.fromarray((np.sqrt(load('wedding'))*255).astype('u1')).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(9)); v=(np.asarray(im).astype('f4')/255)**2
ground=np.median(v[:,820:950],1,keepdims=True); save(np.minimum(v,np.maximum(.62,ground*1.05)),'wedding')
save(load('dunk'),'dunk')
S=Image.new('L',(1920,360))
for i,n in enumerate(('dunk','wedding','race')): S.paste(Image.open(f'depth/{n}_ok.png').resize((640,360)),(i*640,0))
S.save('depth/all.jpg')
