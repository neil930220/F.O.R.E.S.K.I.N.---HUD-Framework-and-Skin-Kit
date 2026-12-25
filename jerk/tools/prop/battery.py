"""J.E.R.K. battery pack, cable piece and plug, in the look of ChatGPT's Scrapper props"""
import sys, math, os; sys.path.insert(0,'/root/jerk/src'); RES=int(sys.argv[1]) if len(sys.argv)>1 else 512; SMP=int(sys.argv[2]) if len(sys.argv)>2 else 3
sys.argv=sys.argv[:1]
import bpy, bmesh, numpy as np, model, bake, dial
from model import Part, rrect, V, M
from PIL import Image, ImageDraw
OUT='/root/jerk/battery/'; os.makedirs(OUT,exist_ok=True)
B=bake.BASE; B['black']=((.040,.041,.042),(.024,.024,.025),.35,.25); B['ochre']=((.40,.235,.050),(.27,.150,.035),.22,.12); B['olive']=((.115,.125,.050),(.075,.082,.034),.20,.12); B['cord']=((.36,.30,.20),(.20,.155,.09),.03,.02); B['leather']=((.125,.060,.026),(.070,.034,.016),.14,.08)
bake.PAINTS.update({'black','ochre','olive'}); bake.DECALS.clear(); bake.INK['ochre']=(.018,.015,.012)
def label():
    im=Image.new('L',(1000,440),0); d=ImageDraw.Draw(im); f=dial.font
    d.text((500,120),'J.E.R.K. CELL',font=f(128),fill=255,anchor='mm'); d.text((500,265),'6V — DC',font=f(150),fill=255,anchor='mm'); d.rectangle((40,20,960,420),outline=255,width=9)
    for i in range(12): d.polygon([(60+i*78,350),(100+i*78,350),(80+i*78,405),(40+i*78,405)],fill=255)
    im.save(OUT+'label.png'); return OUT+'label.png'
bake.DECALS['ochre']=(label(),1,0,4.88,2.35,1.03,(-1,))
def build():
    b=Part('JERKBatteryBody')
    # two big cells
    for sx in (-1,1):
        x=sx*.80
        b.lathe([(.70,-4.0),(.76,-3.92),(.76,3.95)],'olive',(x,0,0),(0,0,1),18,False,False)
        b.lathe([(.775,-3.05),(.785,-3.0),(.785,-2.86),(.775,-2.81)],'brass',(x,0,0),(0,0,1),18,False,False)
    # back plate and bottom tray
    b.loft([rrect(3.10,.30,.12,z,0,.86,3) for z in (-3.95,3.95)],'black')
    b.loft([rrect(w,d,.42,z,0,.08) for z,w,d in ((-4.2,2.95,2.05),(-4.08,3.2,2.3),(-3.30,3.2,2.3),(-3.24,3.08,2.18))],'black')
    # leather wrap where the hand holds it, laces
    rr=[]
    for i in range(12):
        z=-2.35+i*.45; w=.05*(i%2); rr.append(rrect(3.24+w,2.02+w,.86,z,0,.10,5))
    b.loft(rr,'leather')
    for z in (-2.45,2.68): b.loft([rrect(3.32+o,2.10+o,.88,z+h,0,.10,5) for h,o in ((-.13,-.08),(-.10,.03),(.10,.03),(.13,-.08))],'cloth')
    # top box
    b.loft([rrect(w,d,.36,z,0,.05) for z,w,d in ((3.55,2.9,2.0),(3.66,3.24,2.36),(5.55,3.24,2.36),(5.72,3.02,2.14))],'black')
    b.loft([rrect(3.24+o,2.36+o,.38,z,0,.05) for z,o in ((3.72,0),(3.75,.09),(3.93,.09),(3.96,0))],'steel',False,False)
    # yellow plate on the front with screws, a bit crooked
    q=M.Rotation(math.radians(1.6),3,'Y'); b.box((0,-1.16,4.80),(2.62,.09,1.36),'ochre',.03,q)
    for sx in (-1,1):
        for z in (4.27,5.33): b.screw(q@V((sx*1.19,0,z-4.8))+V((0,-1.20,4.8)),(0,-1,0),.095,'steel',6,.07)
    # top plate, terminals, link, fuse
    b.loft([rrect(2.62,1.74,.2,z,0,.05,3) for z in (5.68,5.90)],'bakelite')
    for x,y in ((-1.0,-.42),(-1.0,.50)):
        b.lathe([(.27,5.88),(.27,5.98),(.15,5.98),(.15,6.28),(.25,6.28),(.25,6.42),(.13,6.46),(.13,6.55)],'brass',(x,y,0),(0,0,1),8,False)
    b.box((-1.0,.04,6.16),(.24,1.10,.07),'copper',.02)
    b.lathe([(.19,-.5),(.19,-.32),(.15,-.32),(.15,.32),(.19,.32),(.19,.5)],'brass',(-.28,.05,6.08),(0,1,0),8)
    b.lathe([(.155,-.31),(.155,.31)],'paper',(-.28,.05,6.08),(0,1,0),8,False,False)
    # socket with a rubber boot: the cable leaves at (.7,0,6.6)
    b.lathe([(.56,5.86),(.56,6.02),(.46,6.08),(.46,6.20)],'steel',(.7,0,0),(0,0,1),14,False,False)
    b.lathe([(.44,6.05),(.44,6.24),(.36,6.28),(.38,6.34),(.30,6.38),(.32,6.44),(.28,6.49),(.30,6.54),(.23,6.60)],'rubber',(.7,0,0),(0,0,1),12,False)
    # red lead from the link into the socket collar, tape tail, side buckles
    P=[V(p) for p in ((-1.0,.50,6.40),(-.8,.95,6.95),(.35,.85,6.75),(.66,.44,6.12))]
    b.tube([((1-t)**3)*P[0]+3*((1-t)**2)*t*P[1]+3*(1-t)*t*t*P[2]+t**3*P[3] for t in [i/10 for i in range(11)]],.075,'wire',6)
    for sx in (-1,1): b.box((sx*1.66,.1,3.10),(.10,.62,1.15),'steel',.03); b.screw((sx*1.70,.1,3.45),(sx,0,0),.12); b.screw((sx*1.70,.1,2.78),(sx,0,0),.12)
    b.box((-1.42,-.98,2.60),(.36,.06,.70),'cloth',.02,M.Rotation(.3,3,'Y'))
    body=b.finish()
    c=Part('JERKCable'); r=.22; L=1.125/2
    c.lathe([(r*.42,-L-.20),(r*.80,-L-.13),(r,-L),(r*1.03,0),(r,L),(r*.80,L+.13),(r*.42,L+.20)],'cord',(0,0,0),(0,0,1),8); cab=c.finish(75)
    p=Part('JERKPlug')
    p.lathe([(.30,.10),(.38,.06),(.38,-.12),(.46,-.14),(.46,-.62),(.38,-.68),(.30,-.70)],'brass',(0,0,0),(0,0,1),14,True,False)
    for i in range(14):
        a=2*math.pi*i/14; p.box((.455*math.cos(a),.455*math.sin(a),-.38),(.06,.10,.44),'dark',.02,M.Rotation(a,3,'Z'))
    p.lathe([(.31,-.66),(.31,-.86),(.24,-.90),(.26,-.98),(.25,-1.03),(.27,-1.12),(.23,-1.40)],'rubber',(0,0,0),(0,0,1),12,False); plug=p.finish()
    return body,cab,plug
B['paper']=((.42,.36,.24),(.30,.24,.15),.1,.05)
if __name__=='__main__':
    model.clear(); obs=list(build())
    for x in obs:
        bm=bmesh.new(); bm.from_mesh(x.data); bmesh.ops.triangulate(bm,faces=bm.faces[:]); bm.to_mesh(x.data); bm.free(); print(x.name,len(x.data.polygons))
    bake.unwrap(obs); obs[1].location=(6,0,0); obs[2].location=(9,0,0)
    img=bpy.data.images.new('atlas',RES,RES,float_buffer=True); img.colorspace_settings.name='Non-Color'; mats=[m for m in bpy.data.materials if m.name in B and m.users]
    sets=[bake.setup(m,img,None) for m in mats]; sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=SMP; sc.world=bpy.data.worlds.new('w'); mg=max(3,RES//128)
    for key,typ in (('d','EMIT'),('s','EMIT'),('n','NORMAL')):
        for tr,e,ou in sets:
            for l in list(ou.inputs[0].links): tr.links.remove(l)
            tr.links.new(e[key],ou.inputs[0])
        for i,x in enumerate(obs):
            bpy.ops.object.select_all(action='DESELECT'); x.select_set(True); bpy.context.view_layer.objects.active=x; bpy.ops.object.bake(type=typ,use_clear=i==0,margin=mg)
        a=np.empty(RES*RES*4,np.float32); img.pixels.foreach_get(a); a=a.reshape(RES,RES,4)[::-1,:,:3]
        if key=='d': a=np.where(a<=.0031308,a*12.92,1.055*np.clip(a,1e-6,1)**(1/2.4)-.055)
        Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(OUT+key+'.png'); print('baked',key,flush=True)
    for x in obs: x.data.materials.clear(); x.location=(0,0,0)
    bpy.ops.wm.save_as_mainfile(filepath=OUT+'battery.blend')
    # ---- game files ----
    import export as X; N=X.N; n=np.asarray(Image.open(OUT+'n.png')).copy(); s=np.asarray(Image.open(OUT+'s.png'))[...,0]; n[...,1]=255-n[...,1]; n[n[...,2]<8]=(128,128,255)
    X.dds(X.T+'battery.dds',Image.open(OUT+'d.png'),'DXT1'); X.dds(X.T+'battery_n.dds',Image.fromarray(np.dstack([n,s]),'RGBA'),'DXT5')
    kw=dict(tex='battery.dds',nrm='battery_n.dds',gloss=30.,spec=(.8,.78,.74)); root=N.BSFadeNode(); root.name=b'JERKBattery'; root.flags=14
    def add(name,ob,z=None):
        sh,v,f=X.shape(ob,name.replace('#','')+'Mesh',**kw); q=X.node(name); q.add_child(sh); root.add_child(q)
        if z: q.translation.x,q.translation.y,q.translation.z=z
        return f
    t=add('JERKBatteryBody',obs[0])
    for i in range(40): t+=add(f'##JERKCable{i+1:02d}',obs[1],(.7,0,6.6+1.125*(i+.5)))
    t+=add('##JERKPlug',obs[2],(.7,0,6.6+45+1.4))
    d=N.Data(version=0x14020007,user_version=11,user_version_2=34); d.header.endian_type=1; d.roots=[root]; d.write(open(X.ME+'battery.nif','wb')); print('tris',t,os.path.getsize(X.ME+'battery.nif'))
