"""Expression mixes. Names are MPFB expression units; * stands for left and right."""
FACE=['mouth-open','mouth-corner-puller','mouth-part-later','mouth-retraction','mouth-upward-retraction','mouth-elevation','mouth-depression','mouth-parling','eye-*-slit','eye-*-closure','eyebrows-*-up','eyebrows-*-extern-up','eyebrows-*-inner-up','nose-compression']
def mix(open_,smile,wide,sq,brow,**k): return {'mouth-open':open_,'mouth-corner-puller':smile,'mouth-retraction':wide,'eye-*-slit':sq,'eyebrows-*-up':brow*.8,'eyebrows-*-inner-up':brow*.7,**k}
k=dict
MIX=[mix(.45,1.25,.1,.3,.3,**{'mouth-part-later':.35,'mouth-elevation':.15}),mix(.22,1.2,.0,.45,.2,**{'mouth-part-later':.45}),{'mouth-open':.42,'mouth-corner-puller':1.5,'eye-*-slit':.72,'cheeks':1.2,'eyebrows-*-up':.32,'eyebrows-*-inner-up':.18},mix(.50,1.25,.0,.3,.4,**{'mouth-part-later':.35}),
 mix(.38,1.3,.0,.40,.3,**{'mouth-part-later':.35}),mix(.55,1.2,.0,.35,.45,**{'mouth-elevation':.25,'mouth-part-later':.25}),mix(.28,1.25,.1,.5,.15,**{'mouth-part-later':.35}),mix(.42,1.3,.0,.3,.4,**{'mouth-part-later':.4})]
