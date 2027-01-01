"""Re-keys the scorer's arms, fingers and the ball in the finished scene; the clothes were simulated without hands or forearms, so they stay as they are."""
from flight import *
def regrip(s,ball,frames):
    s.hands(START);keep=('RightHand','RightForeArm','LeftFoot','RightFoot')
    for f in frames:
        T=START+(f-1)/FPS;p=s.ball(T);R,h=s.pose(T);ex=s.hands(T);G={}
        for b in order(s.rig):
            t=short(b.name);rest=b.matrix_local.to_3x3();base=G[b.parent.name]@(b.parent.matrix_local.to_3x3().inverted()@rest) if b.parent else rest;g=R.get(t,base)
            if t in ex and t not in R: g=base@ex[t].to_matrix()
            G[b.name]=g
            if t in keep or t in ex: pb=s.rig.pose.bones[b.name];pb.rotation_quaternion=(base.inverted()@g).to_quaternion();pb.keyframe_insert('rotation_quaternion',frame=f)
        ball.location=p;ball.keyframe_insert('location',frame=f)
