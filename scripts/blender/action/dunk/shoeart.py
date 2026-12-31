"""our own shoe design on the CC0 shoes02 layout: neutral stitched leather recoloured, plus a relief map"""
from PIL import Image,ImageFilter,ImageOps
import numpy as np
P='blender_profile/extensions/.user/user_default/mpfb/data/clothes/shoes02/shoes02_diffuse.png'
im=Image.open(P).convert('RGB').resize((2048,2048),Image.LANCZOS);g=np.asarray(ImageOps.grayscale(im)).astype('f4')/255
lo=np.asarray(ImageOps.grayscale(im).filter(ImageFilter.GaussianBlur(60))).astype('f4')/255
d=np.clip((g-lo)*1.9+.5,0,1)                                   # panels, seams and laces without the old colours
yy,xx=np.mgrid[0:2048,0:2048]/2048.
from scipy import ndimage as nd
isl=nd.binary_opening(nd.binary_fill_holes(np.asarray(im).max(-1)>14),iterations=3)&~((yy>.835)&(xx>.755))
cut=np.interp(xx,[0,.25,.36,.45,.62,.70,1],[.25,.262,.283,.27,.232,.224,.224])
sole2=(yy<cut)&(xx>.25);sock=(yy>.84)&(xx>.76);up=isl&~sole2
D=nd.distance_transform_edt(np.pad(up,1))[1:-1,1:-1]/2048
S=lambda x,a,b:np.clip((x-a)/(b-a),0,1)
edge=(yy>.5+.0*xx)|(np.abs(xx-.5)>.34)
mid=(1-S(D,.030,.034))*edge                                        # white midsole band round the foot
tongue=S(yy,.283,.287)*(1-S(yy,.487,.492))*S(xx,.288,.292)*(1-S(xx,.708,.712))
lace=S(xx,.425,.435)*(1-S(xx,.572,.582))*S(yy,.505,.515)*(1-S(yy,.715,.725))*S(d,.40,.56)
quarter=S(np.abs(xx-.5)+.25*(yy-.55),.262,.270)*S(yy,.30,.36)
line=np.maximum(0,1-np.abs(np.abs(xx-.5)+.25*(yy-.55)-.262)/.007)
def make(name,upper,accent,soleC,sockC,laceC,trim):
    sh=(.58+.84*d)[...,None];o=np.ones((2048,2048,3))*np.array(upper)
    for m,c in((quarter,accent),(line,trim),(tongue,accent),(mid,(.90,.89,.86)),(lace,laceC),(sole2*1.,soleC),(sock*1.,sockC)): o=o*(1-m[...,None])+np.array(c)*m[...,None]
    Image.fromarray((np.clip(o*sh,0,1)*255).astype('u1')).save(f'tex/shoe_{name}.png')
make('hero',(.40,.20,.66),(.13,.10,.32),(.72,.47,.26),(.90,.89,.87),(.95,.94,.92),(.92,.62,.20))
make('team',(.86,.86,.84),(.05,.33,.27),(.62,.60,.56),(.90,.89,.87),(.95,.95,.94),(.05,.20,.17))
Image.fromarray((np.clip((d-.5)*1.2+.5,0,1)*255).astype('u1')).filter(ImageFilter.GaussianBlur(1)).save('tex/shoe_h.png')
S=Image.new('RGB',(1600,800));S.paste(Image.open('tex/shoe_hero.png').resize((800,800)),(0,0));S.paste(Image.open('tex/shoe_team.png').resize((800,800)),(800,0));S.save('out/shoes.jpg')
