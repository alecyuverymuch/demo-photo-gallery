"""Athletic arms and calves: the generator's own muscle shapes, added to a finished player. The clothes cover none of these parts, so they still fit."""
import bpy,os
D=os.path.dirname(os.path.abspath(__file__));T=D+'/blender_profile/extensions/user_default/mpfb/data/targets/'
SET={'arms/{}-upperarm-muscle-incr':.55,'arms/{}-upperarm-shoulder-muscle-incr':.45,'arms/{}-lowerarm-muscle-incr':.5,'legs/{}-lowerleg-muscle-incr':.5}
def build(name,k=1.):
    from bl_ext.user_default.mpfb.services.targetservice import TargetService as TS
    b=bpy.data.objects[name]
    for n,w in SET.items():
        for s in 'lr':
            f=T+n.format(s)+'.target.gz';key=n.format(s).split('/')[-1]
            if key not in b.data.shape_keys.key_blocks: TS.load_target(b,f,weight=w*k,name=key)
    print('muscle',name,[x.name for x in b.data.shape_keys.key_blocks if 'muscle' in x.name])
