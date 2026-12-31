import bpy
from mathutils import Vector
def camera(c):
    cam=bpy.context.scene.camera;cam.data.lens=29.8;cam.location=c+Vector((-5.9,.95,-3.05+.95));at=c+Vector((0,.37,-1.42));cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
    d=cam.data.dof;d.use_dof=True;d.focus_distance=6.0;d.aperture_fstop=.38;d.aperture_blades=9
    if 'Shirt' in bpy.data.materials and 'Ribbon' in bpy.data.materials: grade(c);__import__('air').finish(c)
def grade(c):
    bpy.context.scene.view_settings.exposure=.12
    """a dark house with the light kept on the players"""
    O=bpy.data.objects;M=bpy.data.materials
    E=dict(Crowd=70,CrowdB=34,Court=430,RimL=1500,RimR=1300,Key=760,Fill=48)
    for o in O:
        if o.type=='LIGHT':
            n=o.name.split('.')[0]
            if n in E:o.data.energy=E[n]
    r=[n for n in M['Shirt'].node_tree.nodes if n.type=='VALTORGB'][0].color_ramp
    for e,k in zip(r.elements,((.30,.29,.27),(.015,.03,.09),(.10,.10,.10),(.012,.012,.016),(.02,.04,.10),(.16,.03,.02),(.42,.40,.36),(.07,.075,.085),(.34,.17,.03))): e.color=(*k,1)
    M['Ribbon'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.55
    M['Spot'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=90
    q=M['Paint'].node_tree.nodes['Principled BSDF'];q.inputs['Base Color'].default_value=(.012,.03,.085,1);q.inputs['Roughness'].default_value=.16
    # the lane stays wood; only the run-off is painted
    for o in O:
        if o.type=='MESH' and o.name.startswith('quad') and o.data.materials and o.data.materials[0]==M['Paint'] and abs(o.data.vertices[0].co.z-.001)<1e-5:o.hide_render=True
    w=M['Court'].node_tree.nodes;[setattr(n.inputs['Value'],'default_value',.9) for n in w if n.type=='HUE_SAT'];w['Principled BSDF'].inputs['Roughness'].default_value=.24
    # light haze between the players and the far stands
    m=bpy.data.materials.new('Haze');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();o=N.new('ShaderNodeOutputMaterial');e=N.new('ShaderNodeEmission');t=N.new('ShaderNodeBsdfTransparent');a=N.new('ShaderNodeAddShader');u=N.new('ShaderNodeTexCoord');s=N.new('ShaderNodeSeparateXYZ');p=N.new('ShaderNodeValToRGB');p.color_ramp.elements[0].color=(.004,.006,.010,1);p.color_ramp.elements[1].color=(.004,.005,.010,1);x=p.color_ramp.elements.new(.55);x.color=(.017,.021,.031,1)
    L.new(u.outputs['UV'],s.inputs[0]);L.new(s.outputs[1],p.inputs[0]);L.new(p.outputs[0],e.inputs[0]);L.new(e.outputs[0],a.inputs[0]);L.new(t.outputs[0],a.inputs[1]);L.new(a.outputs[0],o.inputs[0])
    from arena import quad
    h=quad([(c.x+9.2,c.y+40,0),(c.x+9.2,c.y-30,0),(c.x+9.2,c.y-30,16),(c.x+9.2,c.y+40,16)],m,name='Haze');h.visible_shadow=False;h.visible_glossy=False
    for m in M:
        if m.name.startswith('Skin') and m.node_tree:
            q=m.node_tree.nodes['Principled BSDF'];q.inputs['Coat Weight'].default_value=.07
            for n in m.node_tree.nodes:
                if n.type=='MAP_RANGE' and abs(n.inputs[3].default_value-.27)<.01:n.inputs[3].default_value=.36;n.inputs[4].default_value=.58
