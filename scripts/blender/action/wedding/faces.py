"""Expression mixes. Names are MPFB expression units; * stands for left and right. Names with a slash are plain face shapes."""
FACE=['mouth-open','mouth-corner-puller','mouth-part-later','mouth-retraction','mouth-upward-retraction','mouth-elevation','mouth-depression','mouth-parling','eye-*-slit','eye-*-closure','eye-left-slit','eye-right-slit','eyebrows-*-up','eyebrows-left-up','eyebrows-right-up','eyebrows-*-extern-up','eyebrows-*-inner-up','nose-compression']
K_=float(__import__('os').environ.get('SMILE','1.25'))
def smile(open_,pull,cheek,sq,brow=.12,tilt=0.,lip=.0):
    """an easy smile: the corners lift, the cheeks and lids follow a little. open_ parts the lips; lip shows the edge of the upper teeth; tilt makes one side stronger"""
    return {'mouth-open':open_,'mouth-corner-puller':pull*K_,'mouth-upward-retraction':lip*K_,'mouth-retraction':.12*K_,'eye-left-slit':sq+tilt*.08,'eye-right-slit':sq-tilt*.08,'eyebrows-left-up':brow+tilt*.08,'eyebrows-right-up':brow-tilt*.08,'cheeks':cheek*K_}
# navy laughs, rose smiles with closed lips, the couple beam, the others are each somewhere in between
MIX=[smile(.26,.70,.55,.24,.20,.5,.20),smile(.0,.62,.45,.22,.10,-.4),smile(.12,.62,.50,.20,.12,.4,.18),smile(.20,.68,.50,.20,.22,-.3,.20),smile(.16,.60,.45,.25,.15,.5,.10),smile(.30,.66,.45,.18,.28,.3,.15),smile(.0,.66,.50,.24,.08,-.5),{**smile(.14,.62,.45,.18,.22,.4,.12),'eyebrows-*-inner-up':.45}]
