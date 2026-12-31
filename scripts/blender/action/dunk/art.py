from PIL import Image,ImageDraw,ImageFont
import glob,os
D=os.path.dirname(os.path.abspath(__file__))
def F(s,names=('Impact.ttf','Arial Black.ttf')):
    for n in names:
        for p in glob.glob('/System/Library/Fonts/Supplemental/'+n): return ImageFont.truetype(p,s)
im=Image.new('RGB',(2048,2048),(236,233,224)); d=ImageDraw.Draw(im); C=(22,58,120)
for cx in(512,1536):
    f=F(150); w=d.textlength('HARBOUR',font=f); d.text((cx-w/2,620),'HARBOUR',font=f,fill=C)
    f=F(560); w=d.textlength('7',font=f); d.text((cx-w/2,760),'7',font=f,fill=C)
im.save(D+'/tex/jersey.png')
b=Image.new('RGB',(4096,128),(6,14,34)); d=ImageDraw.Draw(b); f=F(84); x=40
while x<4096:
    for t,c in(('HARBOUR ARENA',(120,180,255)),('MAKE SOME NOISE',(255,190,90)),('FOURTH QUARTER',(235,235,235))): d.text((x,10),t,font=f,fill=c); x+=int(d.textlength(t,font=f))+150
b.save(D+'/tex/ribbon.png')
