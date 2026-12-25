import bpy,sys,math
from mathutils import Vector as V
f,tag=sys.argv[1:3]
bpy.ops.wm.open_mainfile(filepath=f,use_scripts=False,load_ui=False); sc=bpy.context.scene; D=bpy.data
for a in D.actions:
    try: fc=a.fcurves
    except AttributeError: fc=[c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
    print(a.name,[(c.data_path,c.array_index,[(round(k.co.x),round(k.co.y,4)) for k in c.keyframe_points][:14]) for c in fc if len({round(k.co.y,4) for k in c.keyframe_points})>1])
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.use_denoising=True; sc.render.resolution_percentage=100; c=sc.camera
def r(n,fr,eye=None,at=(0,0,.02),lens=60,res=(560,640)):
    sc.frame_set(fr); sc.render.resolution_x,sc.render.resolution_y=res
    if eye: c.location=eye; c.rotation_euler=(V(at)-V(eye)).to_track_quat('-Z','Y').to_euler(); c.data.lens=lens
    sc.render.filepath=f'/tmp/g_{tag}_{n}.png'; bpy.ops.render.render(write_still=True)
r(0,1)
bd=D.objects['Backdrop']; bd.hide_render=True
w=sc.world or D.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.4,.42,.45,1); w.node_tree.nodes['Background'].inputs[1].default_value=.6
d=.55 if 'Sq' in f else .62
r(1,1,(0.0,-d,.05)); r(2,1,(d*.8,.25*d,.15)); r(3,1,(-d*.5,d*.8,.1)); 
r(4,20,(0.0,-d,.05)); r(5,35,(d*.5,-.75*d,.2))
from PIL import Image
s=Image.new('RGB',(1680,1280)); [s.paste(Image.open(f'/tmp/g_{tag}_{i}.png').convert('RGB'),((i%3)*560,i//3*640)) for i in range(6)]; s.save(f'/tmp/g_{tag}.png')
