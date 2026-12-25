import sys, math; sys.path.insert(0,'/root/jerk/src')
import bpy, model; from mathutils import Vector as V
def cam_render(path, eye, at, res=(700,700), lens=60, samples=24, engine='CYCLES'):
    sc=bpy.context.scene; c=sc.camera
    if c is None:
        c=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(c); sc.camera=c
        for p,e,s in (((-6,-9,12),2200,4),((9,-3,7),1100,5),((2,10,9),1600,3)):
            l=bpy.data.lights.new('l','AREA'); l.energy=e; l.size=s; o=bpy.data.objects.new('l',l); o.location=p
            o.rotation_euler=(V((0,0,2))-V(p)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
        w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.38,.42,1); w.node_tree.nodes['Background'].inputs[1].default_value=.5; sc.world=w
    c.data.lens=lens; c.data.clip_start=.01; c.location=eye; c.rotation_euler=(V(at)-V(eye)).to_track_quat('-Z','Y').to_euler()
    sc.render.engine=engine; sc.cycles.samples=samples; sc.cycles.use_denoising=True; sc.view_settings.view_transform='AgX'
    sc.render.resolution_x,sc.render.resolution_y=res; sc.render.filepath=path; bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    model.clear(); o=model.build()
    col=dict(paint=(.10,.12,.05),steel=(.35,.35,.36),rubber=(.02,.02,.02),copper=(.6,.25,.1),cloth=(.4,.33,.22),brass=(.55,.4,.15),bakelite=(.05,.025,.015),cap=(.35,.38,.42),wire=(.3,.03,.02),dark=(.02,.02,.02),JERKDial=(.8,.72,.5),JERKNeedle=(.02,.02,.02),JERKLampRed=(.8,.02,.01),JERKLampGreen=(.02,.5,.08),JERKGlass=(1,1,1))
    for m in bpy.data.materials:
        m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*col[m.name],1); p.inputs['Roughness'].default_value=.45
        if m.name in('steel','copper','brass','cap'): p.inputs['Metallic'].default_value=.8
        if m.name=='JERKGlass': p.inputs['Alpha'].default_value=.12
    n=0
    for k,x in o.items():
        t=sum(len(p.vertices)-2 for p in x.data.polygons); n+=t; print(k,t)
    print('tris',n)
    for i,e in enumerate(((3,-13,9),(13,-3,6),(-12,4,7),(-5,-11,5))): cam_render(f'/tmp/p{i}.png',e,(0,.3,1.4),(560,640),50,12)
