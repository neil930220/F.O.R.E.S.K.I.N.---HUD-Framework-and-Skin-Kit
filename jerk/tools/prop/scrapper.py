"""ChatGPT's Scrapper_*.blend -> game NIF + DDS.  python scrapper.py kinetic|squeeze"""
import sys, os, glob, math, json; sys.path.insert(0,'/root/jerk/src')
import bpy, bmesh, numpy as np
from PIL import Image
from mathutils import Vector as V, Matrix as M
import export as X; N=X.N
KIND=sys.argv[1]; S=70.0
CFG=dict(
 kinetic=dict(file='*Kinetic.blend',pre='Scrapper_Kinetic',springs={'UpperSpring':(2,'JERKUpperSpring'),'LowerSpring':(2,'JERKLowerSpring')},
   tree={'Frame':('JERKBody',None),'UpperWeight':('##JERKUpperWeight','Frame'),'LowerWeight':('##JERKLowerWeight','Frame'),'MeterNeedle':('##JERKNeedle','UpperWeight'),'WarningLight':('JERKLampRed','UpperWeight')},dial='UpperWeight'),
 squeeze=dict(file='*Squeeze.blend',pre='Scrapper_Squeeze',springs={'ReturnSpring':(0,'JERKSpring')},
   tree={'Frame':('JERKBody',None),'PumpHandle':('##JERKLever','Frame'),'MeterNeedle':('##JERKNeedle','Frame'),'WarningLight':('JERKLampRed','Frame')},dial='Frame'))[KIND]
def load():
    bpy.ops.wm.open_mainfile(filepath=glob.glob('/root/jerk/gpt/'+CFG['file'])[0],use_scripts=False,load_ui=False); D=bpy.data
    os.makedirs(f'/root/jerk/{KIND}',exist_ok=True)
    for i in D.images:
        if i.packed_file: open(f'/root/jerk/{KIND}/'+i.name.replace(CFG['pre']+'_',''),'wb').write(i.packed_file.data)
    return D
def rest(D):
    """rest pose: springs and lamp at scale 1, needle upright, lever open"""
    bpy.context.scene.frame_set(1)
    for o in D.objects:
        if o.animation_data: o.animation_data_clear()
        if o.name in('MeterNeedle',): o.rotation_euler=(0,0,0)
        if o.name in('WarningLight','ReturnSpring','UpperSpring','LowerSpring'): o.scale=(1,1,1)
    bpy.context.view_layer.update()
def cut_cord(D):
    """Squeeze: take the loose cord and its plug off, the battery cable goes there now"""
    o=D.objects['Frame']; bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); kill=[]
    for v in bm.verts:
        if v in seen: continue
        isl=[v]; seen.add(v)
        for q in isl:
            for e in q.link_edges:
                w=e.other_vert(q)
                if w not in seen: seen.add(w); isl.append(w)
        z=max(q.co.z for q in isl)*S; y=min(q.co.y for q in isl)*S
        if z<-5.6 and y<-1.5: kill+=isl
    n=len(kill); bmesh.ops.delete(bm,geom=kill,context='VERTS'); bm.to_mesh(o.data); bm.free(); print('cord verts removed',n)
def longer_rod(D,to=8.6):
    """Kinetic: the rod runs deeper into both heads so they can bounce further out"""
    o=D.objects['Frame']; k=0
    for q in o.data.vertices:
        z=(o.matrix_world@q.co).z*S
        if abs(z)>7: q.co.z*=to/abs(z); k+=1
    print('rod end verts',k)
def ev(o):
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); return me
def sub(me,keep):
    """copy of a mesh with only the wanted faces, corner normals kept, scaled to game units"""
    me.calc_loop_triangles(); cn=me.corner_normals; uv=me.uv_layers[0].data; co=[];nm=[];uu=[];fc=[]
    for p in me.polygons:
        if keep[p.index]:
            b=len(co)
            for li in p.loop_indices: co.append(me.vertices[me.loops[li].vertex_index].co*S); nm.append(cn[li].vector.copy()); uu.append(uv[li].uv.copy())
            fc.append(list(range(b,len(co))))
    m=bpy.data.meshes.new('t'); m.from_pydata(co,[],fc); u=m.uv_layers.new(name='UVMap')
    for i,q in enumerate(uu): u.data[i].uv=q
    for p in m.polygons: p.use_smooth=True
    m.normals_split_custom_set(nm); return bpy.data.objects.new('t',m)
def ao(D):
    """ambient occlusion in the model's own UVs, moving parts at rest"""
    R=1024; img=D.images.new('ao',R,R,float_buffer=True); img.colorspace_settings.name='Non-Color'; m=[m for m in D.materials if CFG['pre'] in m.name][0]
    n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=img; m.node_tree.nodes.active=n; sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=48
    if not sc.world: sc.world=D.worlds.new('w')
    sc.world.light_settings.distance=.02
    for o in D.objects:
        if o.type=='MESH' and CFG['pre'] not in (o.material_slots[0].material.name if o.material_slots else ''): o.hide_render=True
    first=True
    for o in D.objects:
        if o.type=='MESH' and not o.hide_render and o.name!='WarningLight' and o.name!='MeterNeedle':
            D.objects['WarningLight'].hide_render=D.objects['MeterNeedle'].hide_render=True
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
            bpy.ops.object.bake(type='AO',use_clear=first,margin=3); first=False
    a=np.empty(R*R*4,np.float32); img.pixels.foreach_get(a); return a.reshape(R,R,4)[::-1,:,0]
def textures(a):
    P=f'/root/jerk/{KIND}/'; d=np.asarray(Image.open(P+'BaseColor.png').convert('RGB')).astype(np.float32)/255; s=np.asarray(Image.open(P+'SRM.png').convert('RGB')).astype(np.float32)/255; n=np.asarray(Image.open(P+'NormalGL.png').convert('RGB')).copy()
    g=np.asarray(Image.open(P+'Glow.png').convert('RGB')).max(2)>12
    A=np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).resize(d.shape[1::-1],Image.BICUBIC)).astype(np.float32)/255
    A=np.where(A<.02,1,A); k=.40+.60*A; k[g]=1
    d=d**2.2; metal=s[...,2:3]; d=d*k[...,None]*(1-.22*metal); d=np.clip(d,0,1)**(1/2.2)
    n[...,1]=255-n[...,1]; n[n.max(2)<9]=(128,128,255)
    sp=np.clip((1-s[...,1])*(.30+.95*s[...,2])*(.5+.5*A),0,1); q=np.dstack([n,(sp*255).astype(np.uint8)])
    X.dds(X.T+KIND+'.dds',Image.fromarray((d*255+.5).astype(np.uint8)),'DXT1'); X.dds(X.T+KIND+'_n.dds',Image.fromarray(q,'RGBA'),'DXT5')
    Image.fromarray((d*255+.5).astype(np.uint8)).save(P+'d_game.png')
def thirds(D,frame,shp,setpos):
    """spring as three pieces that only slide"""
    for src,(ax,name) in CFG['springs'].items():
        o=D.objects[src]; me=ev(o); C=np.array([p.center for p in me.polygons]); order=np.array([min(p.vertices) for p in me.polygons]); lim=np.quantile(order,[0,1/3,2/3,1]); 
        for i in range(3):
            k=(order>=lim[i])&((order<lim[i+1]) if i<2 else True); n=N.NiNode(); n.name=f'##{name}{i+1}'.encode(); n.flags=14; setpos(n,D.objects['Frame'].matrix_world.inverted()@o.matrix_world); frame.add_child(n); n.add_child(shp(sub(me,k),f'{name}{i+1}Mesh'))
            print(n.name.decode(),'axis',ax,'covers',C[k][:,ax].min()*S,C[k][:,ax].max()*S)
def coils(D,frame,shp,H=9,SEG=7,W=6):
    """spring as nine half turns: each slides and tips about its own X, so the joints stay closed at any length"""
    out=[]
    for src,(ax,name) in CFG['springs'].items():
        o=D.objects[src]; me=ev(o); z0=o.matrix_world.translation.z*S; v=np.array([q.co for q in me.vertices])*S; c=v.reshape(-1,W,3).mean(1); th=np.unwrap(np.arctan2(c[:,1],c[:,0])); r=float(np.hypot(c[:,0],c[:,1]).mean()); ring=np.array([[q//W for q in p.vertices] for p in me.polygons])
        print(name,'rings',len(c),'turns',(th[-1]-th[0])/2/math.pi,'r',r,'len',c[-1,2]-c[0,2]); up=np.sign((th[-1]-th[0])*(c[-1,2]-c[0,2]))
        for i in range(H):
            a,b=i*SEG,(i+1)*SEG; lo=ring.min(1); hi=ring.max(1); k=(lo>=a)&(hi<=b)&~((lo==hi)&(lo>0)&(lo<len(c)-1)); m=float((th[a]+th[b])/2); z=float((c[a,2]+c[b,2])/2)
            n=N.NiNode(); n.name=f'##{name}{i+1}'.encode(); n.flags=14; n.translation.z=z0+z; R=M.Rotation(m,3,'Z')
            for x in range(3):
                for y in range(3): setattr(n.rotation,f'm_{x+1}{y+1}',R[y][x])
            t=me.copy(); t.transform(M.Rotation(-m,4,'Z')@M.Translation((0,0,-z/S))); n.add_child(shp(sub(t,k),f'{name}{i+1}Mesh')); frame.add_child(n)
            out.append(dict(node=f'##{name}{i+1}',rest_z=round(z0+z,4),turn_deg=round(math.degrees(m)%360,3),slide=round((i+.5)/H,5),tip_rad_per_unit=round(float(up/(H*2*r)),6),faces=int(k.sum())))
        print('faces kept',sum(q['faces'] for q in out if name in q['node']),'of',len(me.polygons))
    json.dump(out,open('/root/jerk/data/kinetic_springs.json','w'),indent=1)
def main():
    D=load(); rest(D)
    if KIND=='squeeze': cut_cord(D)
    H2=[D.objects[n] for n in('UpperWeight','LowerWeight')] if KIND=='kinetic' else []
    if H2: longer_rod(D)
    for o,q in zip(H2,(1,-1)): o.location.z+=q*1.4/S      # light the rod as it is seen with the heads out
    bpy.context.view_layer.update(); a=ao(D); textures(a)
    for o,q in zip(H2,(1,-1)): o.location.z-=q*1.4/S
    bpy.context.view_layer.update(); g=np.asarray(Image.open(f'/root/jerk/{KIND}/Glow.png').convert('RGB')).max(2)>12; H,W=g.shape
    kw=dict(tex=KIND+'.dds',nrm=KIND+'_n.dds',gloss=30.,spec=(.8,.78,.74)); nodes={}; stat=[]
    root=N.BSFadeNode(); root.name=('JERK'+KIND.capitalize()).encode(); root.flags=14
    def shp(ob,name,**e): s,v,f=X.shape(ob,name,**{**kw,**e}); stat.append((name,v,f)); return s
    def setpos(n,m): 
        n.translation.x,n.translation.y,n.translation.z=m.translation*S; r=m.to_3x3().normalized()
        for i in range(3):
            for j in range(3): setattr(n.rotation,f'm_{i+1}{j+1}',r[j][i])
    for src,(name,par) in CFG['tree'].items():
        o=D.objects[src]; me=ev(o); n=N.NiNode(); n.name=name.encode(); n.flags=14; nodes[src]=n
        setpos(n, (D.objects[par].matrix_world.inverted()@o.matrix_world) if par else o.matrix_world); (nodes[par] if par else root).add_child(n)
        uv=me.uv_layers[0].data; glow=np.zeros(len(me.polygons),bool)
        if src==CFG['dial']:
            for p in me.polygons:
                u=np.mean([uv[l].uv for l in p.loop_indices],0); glow[p.index]=g[min(H-1,int((1-u[1])*H)),min(W-1,int(u[0]*W))]
        short=name.replace('#','')
        n.add_child(shp(sub(me,~glow),short+'Mesh',**(dict(emit=(.9,.9,.9)) if src=='WarningLight' else {})))
        if glow.any(): n.add_child(shp(sub(me,glow),'JERKDial',emit=(.42,.30,.15),spec=(.25,.25,.25)))
    if KIND=='kinetic': coils(D,nodes['Frame'],shp)
    else: thirds(D,nodes['Frame'],shp,setpos)
    d=N.Data(version=0x14020007,user_version=11,user_version_2=34); d.header.endian_type=1; d.roots=[root]; p=X.ME+KIND+'.nif'
    with open(p,'wb') as f: d.write(f)
    print(stat,'total tris',sum(s[2] for s in stat),'bytes',os.path.getsize(p))
    e=N.Data(); e.read(open(p,'rb'))
    def walk(b,R,t,l):
        r=np.array([[getattr(b.rotation,f'm_{j+1}{i+1}') for j in range(3)] for i in range(3)]); q=np.array([b.translation.x,b.translation.y,b.translation.z]); R2=R@r; t2=R@q+t
        if hasattr(b,'children'):
            print('  '*l+b.name.decode(),q.round(3))
            for c in b.children: walk(c,R2,t2,l+1)
        else: v=np.array([(v.x,v.y,v.z) for v in b.data.vertices])@R2.T+t2; print('  '*l+b.name.decode(),'box',v.min(0).round(2),v.max(0).round(2))
    walk(e.roots[0],np.eye(3),np.zeros(3),0)
if __name__=='__main__': main()
