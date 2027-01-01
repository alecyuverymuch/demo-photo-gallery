"""Who is in the picture, where they stand and how each one jumps. No Blender needed here."""
from fig import *
TP=1.2625; CAM=(.12,-5.33)
UP=(.3,.15,1,.12,.12,1); VEE=(.8,.05,.75,.6,.1,1); WIDE=(1,.1,.3,.8,.1,.75); PUNCH=(.35,.2,1,-.15,.2,1); BENT=(.85,.1,.45,-.1,.25,1); HOLD=(.75,.2,.35,.7,.2,.7)
LOWOUT=(.80,-.22,-.45,.92,.05,.10); SIDE=(1,.05,.02,.80,.35,.42); FIST=(.72,.35,.34,.12,.30,1); CHEST=(.55,.35,-.62,.10,.75,.62); CHEER=(.7,.3,.5,.1,.3,1); HIP=(.6,-.2,-.75,-.5,.5,-.4); CLAP=(.35,.75,-.5,-.45,.75,.4); INNER=(.3,.1,-1,.25,.35,-.9); OPEN=(.6,.45,-.5,.7,.6,.2)
F,M=True,False
def at(s,y): d=y-CAM[1]; return CAM[0]+.0175*d+(s-.5)*1.385*d
JUMP=.55                                                              # guests in suits and gowns rise 19 to 26 cm; the first version had 34 to 48
def P_(H,s,y,yaw,to,h,*a,**k): return Person(H,at(s,y),y,yaw,to+np.sqrt(2*h/G)-np.sqrt(2*h*JUMP/G),h*JUMP,*a,**k)      # later take-off, same moment at the top
R_=lambda c=0,a=0,f=0:dict(caucasian=c,asian=a,african=f)
P=[P_(1.84,.090,-.10,8,.915,.46,('star','heels'),((.42,.05,-.88,-.12,.80,.62),PUNCH),(CHEER,HIP),(-.03,-.12),M,4,-7,.12,fists=('Left',),name='navy',mel=(1, 0.2),race=R_(f=1),age=.6,muscle=.72,weight=.5,skin='young_african_male',suit='toigo_male_suit_3',shoes='shoes03',hair='crop',tone=(.012,.010,.009)),
   P_(1.65,.143,.85,4,.97,.34,('back','front'),(UP,CHEST),(CLAP,CLAP),(0,-.08),F,0,4,.08,name='rose',mel=(0.1, 0.15),race=R_(c=1),age=.8,muscle=.45,weight=.58,skin='middleage_caucasian_female',dress='toigo_dress_with_tiered_skirt',hue=(.36,.12,.15),shoes='toigo_ballet_flats',shoecol=(.30,.12,.13),hair='bob',tone=(.42,.38,.33)),
   P_(1.81,.202,-.10,8,.94,.44,('front','back'),((.78,.16,.60,.02,.25,1),HOLD),(CHEER,INNER),(0,-.2),M,-4,-4,.12,name='groom',mel=(0.97, 0.3),race=R_(a=.75,c=.25),age=.58,muscle=.62,weight=.45,skin='young_asian_male',suit='toigo_suit_with_jacket_and_bowtie',shoes='shoes03',hair='swept',tone=(.016,.011,.008),groom=1),
   P_(1.68,.327,-.14,-6,.95,.42,('heels','long'),(HOLD,UP),(INNER,CHEER),(0,-.2),F,-10,4,.08,name='bride',mel=(0.88, 0.25),race=R_(c=.55,a=.3,f=.15),age=.56,muscle=.5,weight=.42,skin='toigo_light_skin_female_bronze',gown=1,shoes='toigo_ballet_flats',shoecol=(.8,.76,.7),hair='long',tone=(.045,.022,.012)),
   P_(1.86,.418,.85,-6,.905,.48,('tuck','long'),(FIST,LOWOUT),(OPEN,CLAP),(0,-.1),M,10,3,.13,fists=('Right',),name='vest1',mel=(0.42, 1.0),race=R_(c=1),age=.64,muscle=.6,weight=.72,skin='middleage_caucasian_male',vest=(.085,.09,.10),shoes='shoes01',hair='swept',beard=1,tone=(.20,.065,.022)),
   P_(1.67,.495,-.05,-12,.99,.37,('kick','heels'),((1,.15,-.12,.95,.2,.12),UP),(CLAP,CLAP),(.05,-.12),F,-4,-5,.08,name='peach',mel=(0.98, 0.3),race=R_(f=1),age=.57,muscle=.5,weight=.55,skin='young_african_female',dress='toigo_camisole_dress_with_full_skirt',hue=(.62,.20,.09),shoes='toigo_ballet_flats',shoecol=(.5,.3,.16),hair='curls',tone=(.014,.010,.008)),
   P_(1.75,.572,.95,-14,.935,.40,('back','star'),((.80,.20,.42,.10,.28,1),SIDE),(INNER,CHEER),(.05,-.1),M,-6,8,.12,name='vest2',mel=(0.9, 0.2),race=R_(a=1),age=.76,muscle=.45,weight=.45,skin='middleage_asian_male',vest=(.02,.03,.065),shoes='shoes03',hair='crop2',tone=(.025,.020,.017)),
   P_(1.72,.668,.25,-14,.965,.38,('easy','kick'),((.72,-.05,-.70,.22,.25,-.62),(.62,.18,.72,.16,.22,1)),(CHEER,INNER),(.05,-.1),F,-8,-6,.08,name='sage',mel=(0.3, 0.5),race=R_(c=1),age=.55,muscle=.5,weight=.4,skin='toigo_light_skin_female_freckles',dress='toigo_halter_dress_knee_length',hue=(.16,.24,.13),shoes='toigo_ballet_flats',shoecol=(.55,.42,.28),hair='pony',tone=(.34,.19,.075))]
GROOM,BRIDE=2,3
P[2].land=((.10,.45,-.85,0,.80,-.1),P[2].land[1]); P[6].land=(P[6].land[0],(.25,.15,-1,.05,.6,-.5))      # landing arms that miss the neighbour; the peak is not affected
for i_,dx in((GROOM,-.07),(BRIDE,.07)): P[i_].drift=P[i_].drift+V(dx,0); P[i_].x-=dx*(P[i_].T/2+TP-P[i_].O)      # the couple drift apart a little on the way down, so their arms do not press together; same places at the peak
assert max(p.O for p in P)<TP<min(p.L for p in P)
def joints(t):
    J=[p.solve(t) for p in P]; link(P[GROOM],P[BRIDE],J[GROOM],J[BRIDE],1,0); m=(J[GROOM]['hand'][1]+J[BRIDE]['hand'][0])/2; J[GROOM]['clasp']=J[BRIDE]['clasp']=m; return J
def segs(p,J):
    H=p.H; s=[(J['W'],J['C'],.07*H,'trunk'),(J['Hd'],J['Hd']+V(0,0,.01),.055*H,'head')]
    for i in(0,1): s+=[(J['sho'][i],J['elb'][i],.03*H,'uparm%d'%i),(J['elb'][i],J['hand'][i]+J['hdir'][i]*.09*H,.018*H,'fore%d'%i),(J['hip'][i],J['knee'][i],.045*H,'thigh%d'%i),(J['knee'][i],J['ank'][i],.026*H,'shank%d'%i)]
    return s
if __name__=='__main__':
    hit={}; q=np.linspace(0,1,12)[:,None]
    for t in np.arange(.2,2.36,.04):
        Js=joints(t); A=[[(a+(b-a)*q,r,n) for a,b,r,n in segs(p,J)] for p,J in zip(P,Js)]
        for i in range(8):
            for j in range(i+1,8):
                for a,r,n in A[i]:
                    for b,s_,m in A[j]:
                        if (i,j)==(GROOM,BRIDE) and n=='fore1' and m=='fore0': continue
                        d=np.linalg.norm(a[:,None]-b[None],axis=-1).min()-r-s_
                        if d<hit.get((i,n,j,m),(0,))[0]: hit[i,n,j,m]=(round(float(d),3),round(float(t),2))
    print('CLASH',hit)
    for p,J in zip(P,joints(TP)): print('AIR',p.name,'rise',round(p.h,2),'ankles',[round(float(x[2]),2) for x in J['ank']],'off',round(p.O,2),'down',round(p.L,2))
    for p,J in zip(P,joints(TP)):
        f=lambda w:(round(.5+((w[0]-CAM[0])/(w[1]-CAM[1])-.0175)/1.385,3),round(.5-(((w[2]-.5)/(w[1]-CAM[1]))-.1086)/.779,3))
        print(p.name,'head',f(J['Hd']),'hands',f(J['hand'][0]),f(J['hand'][1]),'feet',f(J['ank'][0]),f(J['ank'][1]))
