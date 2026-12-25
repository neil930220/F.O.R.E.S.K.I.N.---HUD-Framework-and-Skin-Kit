"""render a finished NIF with its DDS files: python nifview.py kinetic out.png"""
import sys; sys.path.insert(0,'/root/jerk/src')
from nifc import NifFormat as N
import bpy, numpy as np, model
from PIL import Image
from preview import cam_render
from mathutils import Matrix as M
K=sys.argv[1]; model.clear(); e=N.Data(); e.read(open(f'/root/jerk/data/meshes/JERK/{K}.nif','rb')); D=bpy.data; cache={}
def img(p,nc):
    p=p.decode().replace('\\','/'); key=(p,nc)
    if key not in cache:
        a=Image.open('/root/jerk/data/'+p).convert('RGBA'); f='/tmp/v_'+p.split('/')[-1]+'.png'
        if nc: r,g,b,s=a.split(); a=Image.merge('RGB',(r,Image.eval(g,lambda x:255-x),b)); s.save(f+'s.png')
        else: a=a.convert('RGB')
        a.save(f); cache[key]=f
    return cache[key]
def mat(b):
    sh=[p for p in b.properties if isinstance(p,N.BSShaderPPLightingProperty)][0]; mp=[p for p in b.properties if isinstance(p,N.NiMaterialProperty)][0]
    m=D.materials.new('m'); m.use_nodes=True; t=m.node_tree; P=t.nodes['Principled BSDF']; f=img(sh.texture_set.textures[0],0); g=img(sh.texture_set.textures[1],1)
    def T(f,nc):
        i=t.nodes.new('ShaderNodeTexImage'); i.image=D.images.load(f,check_existing=True)
        if nc: i.image.colorspace_settings.name='Non-Color'
        return i.outputs[0]
    c=T(f,0); L=t.links; L.new(c,P.inputs['Base Color']); L.new(c,P.inputs['Emission Color']); ec=mp.emissive_color; P.inputs['Emission Strength'].default_value=(ec.r+ec.g+ec.b)/3
    r=t.nodes.new('ShaderNodeMapRange'); r.inputs[3].default_value=.8; r.inputs[4].default_value=.25; L.new(T(g+'s.png',1),r.inputs[0]); L.new(r.outputs[0],P.inputs['Roughness'])
    k=t.nodes.new('ShaderNodeNormalMap'); L.new(T(g,1),k.inputs[1]); L.new(k.outputs[0],P.inputs['Normal']); return m
OUT=float(sys.argv[3]) if len(sys.argv)>3 else 0   # Kinetic: how far both heads are pushed out
import json, os
SP={q['node']:q for q in json.load(open('/root/jerk/data/kinetic_springs.json'))} if K=='kinetic' and os.path.exists('/root/jerk/data/kinetic_springs.json') else {}
def walk(b,W):
    r=b.rotation; m=M([[getattr(r,f'm_{j+1}{i+1}') for j in range(3)]+[(b.translation.x,b.translation.y,b.translation.z)[i]] for i in range(3)]+[[0,0,0,1]]); nm=b.name.decode(); up=-1 if 'Lower' in nm else 1
    if nm in('##JERKUpperWeight','##JERKLowerWeight'): m=M.Translation((0,0,up*OUT))@m
    if nm in SP: q=SP[nm]; m=M.Translation((0,0,up*OUT*q['slide']))@m@M.Rotation(OUT*q['tip_rad_per_unit'],4,'X')
    W=W@m
    if hasattr(b,'children'):
        for c in b.children: walk(c,W)
    else:
        d=b.data; me=D.meshes.new('x'); T=[(t.v_1,t.v_2,t.v_3) for t in d.triangles]; me.from_pydata([(v.x,v.y,v.z) for v in d.vertices],[],T); u=me.uv_layers.new()
        for l in me.loops: q=d.uv_sets[0][l.vertex_index]; u.data[l.index].uv=(q.u,1-q.v)
        for p in me.polygons: p.use_smooth=True
        me.normals_split_custom_set([(d.normals[l.vertex_index].x,d.normals[l.vertex_index].y,d.normals[l.vertex_index].z) for l in me.loops]); me.materials.append(mat(b)); o=D.objects.new('x',me); o.matrix_world=W; bpy.context.scene.collection.objects.link(o)
walk(e.roots[0],M.Identity(4))
V=[((9,-17,14),(0,0,2),44),((2,-9,14),(0,0,4.6),50)] if K=='battery' else [((8,-28,8),(0,0,0),46),((4,-14,6),(0,0,5.4),34)] if K=='kinetic' else [((8,-20,10),(0,0,-1),46),((-18,16,10),(0,0,-1),46)]
for i,(a,b,l) in enumerate(V): cam_render(f'/tmp/nv{K}{OUT}_{i}.png',a,b,(620,700),l,16)
s=Image.new('RGB',(1240,700)); [s.paste(Image.open(f'/tmp/nv{K}{OUT}_{i}.png').convert('RGB'),(i*620,0)) for i in (0,1)]; s.save(sys.argv[2])
