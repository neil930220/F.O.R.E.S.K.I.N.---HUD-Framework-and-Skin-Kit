"""out/jerk.blend + bakes -> data/meshes/JERK/dynamo.nif + data/textures/JERK/*.dds"""
import sys, os, io, struct, math; sys.path.insert(0,'/root/jerk/src')
from nifc import NifFormat as N
import bpy, numpy as np
from PIL import Image, ImageFilter
O='/root/jerk/out/'; D='/root/jerk/data/'; T=D+'textures/JERK/'; ME=D+'meshes/JERK/'
os.makedirs(T,exist_ok=True); os.makedirs(ME,exist_ok=True)
def dds(path, im, fmt):
    """DXT1 / DXT5 with a full mip chain"""
    w,h=im.size; mips=[]; a=im
    while True:
        b=io.BytesIO(); c=a if fmt=='DXT5' else a.convert('RGB'); W,H=c.size
        if W<4 or H<4: c=c.resize((max(4,W),max(4,H)))
        c.save(b,'DDS',pixel_format=fmt); q=b.getvalue(); n=((c.size[0]+3)//4)*((c.size[1]+3)//4)*(16 if fmt=='DXT5' else 8); mips.append(q[-n:])
        if a.size==(1,1): break
        a=a.resize((max(1,W//2),max(1,H//2)),Image.BOX)
    hd=struct.pack('<4s7I44x',b'DDS ',124,0x1|0x2|0x4|0x1000|0x20000|0x80000,h,w,len(mips[0]),0,len(mips))+struct.pack('<2I4s5I',32,4,fmt.encode(),0,0,0,0,0)+struct.pack('<5I',0x401008,0,0,0,0)
    assert len(hd)==128; open(path,'wb').write(hd+b''.join(mips))
def textures():
    n=np.asarray(Image.open(O+'n.png')).copy(); s=np.asarray(Image.open(O+'s.png'))[...,0]
    n[...,1]=255-n[...,1]                      # game wants green down
    nn=np.dstack([n,s]); nn[(n[...,2]<8)]=(128,128,255,0)
    dds(T+'dynamo.dds',Image.open(O+'d.png'),'DXT1'); dds(T+'dynamo_n.dds',Image.fromarray(nn,'RGBA'),'DXT5')
    dds(T+'dial.dds',Image.open('/root/jerk/tex_dial.png').resize((512,512),Image.LANCZOS),'DXT1')
    flat=np.full((16,16,4),(128,128,255,40),np.uint8); dds(T+'dial_n.dds',Image.fromarray(flat,'RGBA'),'DXT5')
    flat[...,3]=230; dds(T+'gloss_n.dds',Image.fromarray(flat,'RGBA'),'DXT5')
    dds(T+'needle.dds',Image.new('RGB',(16,16),(22,18,16)),'DXT1')
    y,x=np.mgrid[0:64,0:64]/31.5-1; r=np.clip(np.hypot(x,y),0,1)[...,None]
    for k,a,b in (('lampred',(214,34,22),(92,8,6)),('lampgreen',(46,176,70),(8,66,22))):
        c=np.array(a)*(1-r**2)+np.array(b)*r**2; dds(T+k+'.dds',Image.fromarray(c.astype(np.uint8)),'DXT1')
    rng=np.random.default_rng(2); S=256; y,x=np.mgrid[0:S,0:S]/(S/2-.5)-1
    q=np.asarray(Image.fromarray((rng.random((10,10))*255).astype(np.uint8)).resize((S,S),Image.BICUBIC))/255.
    al=14+30*np.clip(q-.45,0,1)+60*np.clip((np.hypot(x,y)-.82)/.18,0,1)**2+26*np.exp(-((x+y*.6+.55)/.13)**2)*(np.hypot(x,y)<.9)
    g=np.dstack([np.full((S,S),v) for v in (214,220,210)]+[al]); dds(T+'glass.dds',Image.fromarray(np.clip(g,0,255).astype(np.uint8),'RGBA'),'DXT5')
def shape(ob,name,tex,nrm,gloss=25.,spec=(.6,.6,.6),emit=(0,0,0),alpha=False,local=True):
    me=ob.data; me.calc_loop_triangles(); uv=me.uv_layers[0].data; cn=me.corner_normals
    key={}; V_=[];N_=[];U=[];F=[]
    for t in me.loop_triangles:
        f=[]
        for li,vi in zip(t.loops,t.vertices):
            co=me.vertices[vi].co; no=cn[li].vector; u=uv[li].uv
            k=(round(co.x,4),round(co.y,4),round(co.z,4),round(no.x,3),round(no.y,3),round(no.z,3),round(u.x,5),round(u.y,5))
            if k not in key: key[k]=len(V_); V_.append(tuple(co)); N_.append(tuple(no)); U.append((u.x,1-u.y))
            f.append(key[k])
        if len(set(f))==3: F.append(f)
    s=N.NiTriShape(); s.name=name.encode(); s.flags=14; d=N.NiTriShapeData(); s.data=d
    d.num_vertices=len(V_); d.has_vertices=True; d.vertices.update_size(); d.has_normals=True; d.normals.update_size()
    for a,b in ((d.vertices,V_),(d.normals,N_)):
        for q,v in zip(a,b): q.x,q.y,q.z=v
    d.num_uv_sets=1; d.extra_vectors_flags=16; d.has_uv=True; d.uv_sets.update_size()
    for q,v in zip(d.uv_sets[0],U): q.u,q.v=v
    d.set_triangles(F); d.consistency_flags=N.ConsistencyType.CTSTATIC; d.update_center_radius()
    sh=N.BSShaderPPLightingProperty(); sh.smooth=1; sh.shader_type=N.BSShaderType.SHADERDEFAULT
    f=sh.shader_flags; 
    f.sf_specular=1; f.sf_remappable_textures=1; f.sf_z_buffer_test=1; sh.shader_flags_2.sf_2_z_buffer_write=0 if alpha else 1
    sh.environment_map_scale=1.; sh.texture_clamp_mode=3; sh.refraction_strength=0.; sh.refraction_fire_period=0
    ts=N.BSShaderTextureSet(); ts.num_textures=6; ts.textures.update_size(); ts.textures[0]=('textures\\JERK\\'+tex).encode(); ts.textures[1]=('textures\\JERK\\'+nrm).encode(); sh.texture_set=ts
    m=N.NiMaterialProperty(); m.name=(name+'Mat').encode(); m.glossiness=gloss; m.alpha=1.; m.emit_multi=1.
    for c,v in ((m.specular_color,spec),(m.emissive_color,emit)): c.r,c.g,c.b=v
    s.add_property(sh); s.add_property(m)
    if alpha: ap=N.NiAlphaProperty(); ap.flags=4845; ap.threshold=0; s.add_property(ap)
    s.update_tangent_space(as_extra=False)
    return s,len(V_),len(F)
def place(o,ob):
    t,q,_=ob.matrix_world.decompose(); r=q.to_matrix()
    o.translation.x,o.translation.y,o.translation.z=t
    # NIF rows: v' = v * R (row vectors), so the stored matrix is the transpose of Blender's
    for i in range(3):
        for j in range(3): setattr(o.rotation,f'm_{i+1}{j+1}',r[j][i])
def node(name):
    n=N.NiNode(); n.name=name.encode(); n.flags=14; return n
def main():
    bpy.ops.wm.open_mainfile(filepath=O+'jerk.blend'); ob=bpy.data.objects
    root=N.BSFadeNode(); root.name=b'JERKDynamo'; root.flags=14
    tot=[0,0]; at=dict(tex='dynamo.dds',nrm='dynamo_n.dds')
    L=[('JERKBody',at),('JERKLever',at),('JERKFlywheel',at),('JERKDial',dict(tex='dial.dds',nrm='dial_n.dds',spec=(.2,.2,.2),emit=(.25,.22,.14))),('JERKNeedle',dict(tex='needle.dds',nrm='dial_n.dds',spec=(.3,.3,.3))),
       ('JERKLampRed',dict(tex='lampred.dds',nrm='gloss_n.dds',gloss=60.,spec=(1,1,1))),('JERKLampGreen',dict(tex='lampgreen.dds',nrm='gloss_n.dds',gloss=60.,spec=(1,1,1))),('JERKGlass',dict(tex='glass.dds',nrm='gloss_n.dds',gloss=80.,spec=(1,1,1),alpha=True))]
    for k,a in L:
        moving=k in('JERKLever','JERKFlywheel','JERKNeedle','JERKBody'); me=ob[k]
        if k.startswith('JERKLamp') and not me.data.uv_layers:
            u=me.data.uv_layers.new(name='UVMap'); r=max(v.co.xy.length for v in me.data.vertices)*2.05
            for lp in me.data.loops: c=me.data.vertices[lp.vertex_index].co; u.data[lp.index].uv=(c.x/r+.5,c.y/r+.5)
        s,v,f=shape(me,k+('Mesh' if moving else ''),**a); tot[0]+=v; tot[1]+=f
        if moving: n=node(k if k=='JERKBody' else '##'+k); place(n,me); n.add_child(s); root.add_child(n)
        else: place(s,me); root.add_child(s)
    d=N.Data(version=0x14020007,user_version=11,user_version_2=34); d.header.endian_type=1; d.roots=[root]
    p=ME+'dynamo.nif'
    with open(p,'wb') as fh: d.write(fh)
    print('verts',tot[0],'tris',tot[1],'nif',os.path.getsize(p))
    e=N.Data()
    with open(p,'rb') as fh: e.read(fh)
    for b in e.roots[0].tree():
        if isinstance(b,N.NiAVObject): print(type(b).__name__,b.name.decode(),tuple(round(x,3) for x in (b.translation.x,b.translation.y,b.translation.z)), (b.data.num_vertices,b.data.num_uv_sets,b.data.extra_vectors_flags,len(b.data.tangents),round(b.data.radius,2)) if hasattr(b,'data') else '')
if __name__=='__main__': main(); textures(); os.system('ls -l '+T)
