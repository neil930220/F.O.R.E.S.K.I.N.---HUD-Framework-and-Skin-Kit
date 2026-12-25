import sys, math, time; sys.path.insert(0,'/root/jerk/src')
import bpy, model, numpy as np
from mathutils import Vector as V
from PIL import Image, ImageDraw
RES=int(sys.argv[1]) if len(sys.argv)>1 else 1024; SMP=int(sys.argv[2]) if len(sys.argv)>2 else 8
import os; OUT=os.environ.get('JERK_PROP','/root/jerk/out')+'/'; os.makedirs(OUT,exist_ok=True)   # JERK_PROP: the work folder on another machine
import dial
def decal():
    # grip side, 512 px = 1 unit; y across, z up
    W,H=900,2200; im=Image.new('L',(W,H),0); t=Image.new('L',(H,W),0); d=ImageDraw.Draw(t)
    d.text((H/2,W*.36),'J.E.R.K.',font=dial.font(400),fill=255,anchor='mm'); d.text((H/2,W*.74),'HAND DYNAMO  MK II',font=dial.font(140),fill=255,anchor='mm')
    for x in (520,880,1150,1420): d.line([(x,0),(x+4,W)],fill=0,width=16)   # stencil bridges
    p=OUT+'decal.png'; t.rotate(90,expand=True).save(p); return p
class G:
    def __init__(s,mat):
        s.t=mat.node_tree; s.n=s.t.nodes; s.n.clear()
    def a(s,typ,ins=None,**kw):
        n=s.n.new(typ)
        for k,v in kw.items(): setattr(n,k,v)
        for k,v in (ins or {}).items():
            if hasattr(v,'node'): s.t.links.new(v,n.inputs[k])
            else: n.inputs[k].default_value=v
        return n
    def math(s,op,a,b=0.0,clamp=False): return s.a('ShaderNodeMath',{0:a,1:b},operation=op,use_clamp=clamp).outputs[0]
    def mix(s,f,a,b): 
        n=s.a('ShaderNodeMix',{0:f},data_type='RGBA')
        for i,v in ((6,a),(7,b)):
            if hasattr(v,'node'): s.t.links.new(v,n.inputs[i])
            else: n.inputs[i].default_value=(*v,1)
        return n.outputs[2]
    def fmix(s,f,a,b): # a+(b-a)f
        return s.math('ADD', s.math('MULTIPLY',a,s.math('SUBTRACT',1.0,f)), s.math('MULTIPLY',b,f))
    def ramp(s,x,lo,hi): return s.a('ShaderNodeMapRange',{0:x,1:lo,2:hi,3:0.0,4:1.0},clamp=True).outputs[0]
    def noise(s,scale,detail=6,rough=.6,vec=None,seed=0):
        c=s.a('ShaderNodeTexCoord').outputs['Object']; m=s.a('ShaderNodeMapping',{0:vec or c,1:(seed*3.1,seed*1.7,seed*.9)}).outputs[0]
        return s.a('ShaderNodeTexNoise',{'Vector':m,'Scale':scale,'Detail':detail,'Roughness':rough}).outputs[0]
BASE=dict( # base, second, spec, spec2 , bump
 paint=((.105,.125,.060),(.066,.084,.038),.22,.30), steel=((.185,.18,.172),(.095,.092,.09),.75,.45), rubber=((.022,.022,.023),(.04,.038,.035),.10,.18),
 copper=((.50,.20,.085),(.24,.10,.05),.8,.4), cloth=((.36,.295,.19),(.22,.17,.10),.02,.02), brass=((.46,.33,.12),(.24,.16,.06),.8,.4),
 bakelite=((.060,.026,.016),(.03,.014,.01),.5,.3), cap=((.20,.225,.25),(.12,.13,.145),.65,.4), wire=((.27,.030,.018),(.13,.018,.012),.3,.2), dark=((.018,.018,.018),(.035,.03,.025),.15,.1))
METAL=dict(steel=((.17,.070,.028),.80),brass=((.10,.12,.07),.55),copper=((.09,.17,.13),.45),cap=((.13,.075,.04),.55))   # what grows on it, how much
PAINTS={'paint'}; DECALS={'paint':(None,0,-.30,.40,1.30,2.6,(1,-1))}; INK={}
def setup(m,img,decalp):
    m.use_nodes=True; g=G(m); k=m.name; b1,b2,s1,s2=BASE[k]
    geo=g.a('ShaderNodeNewGeometry'); bev=g.a('ShaderNodeBevel',{'Radius':.055},samples=6)
    dot=g.a('ShaderNodeVectorMath',{0:bev.outputs[0],1:geo.outputs['Normal']},operation='DOT_PRODUCT').outputs['Value']
    edge=g.ramp(g.math('SUBTRACT',1.0,dot),.004,.10)
    ao=g.a('ShaderNodeAmbientOcclusion',{'Distance':.9},samples=8).outputs['AO']
    aos=g.a('ShaderNodeAmbientOcclusion',{'Distance':.22},samples=8).outputs['AO']
    big=g.noise(.8,4,.55,seed=1); mid=g.noise(3.5,8,.62,seed=2); fine=g.noise(16,6,.65,seed=3); vf=g.noise(60,3,.6,seed=4)
    col=g.mix(g.ramp(g.math('ADD',g.math('MULTIPLY',big,.6),g.math('MULTIPLY',mid,.4)),.38,.64),b1,b2); sp=g.fmix(g.ramp(mid,.4,.65),s1,s2)
    # fine value variation
    col=g.mix(g.math('MULTIPLY',g.ramp(vf,.35,.7),.16),col,(.0,.0,.0))
    hgt=g.math('MULTIPLY',vf,.10)
    if k in PAINTS:
      if k in DECALS:
        img_,ax,cu,cv,wu,hv,sgns=DECALS[k]
        nx=g.a('ShaderNodeSeparateXYZ',{0:geo.outputs['Normal']}); c=g.a('ShaderNodeSeparateXYZ',{0:g.a('ShaderNodeTexCoord').outputs['Object']})
        for sgn in sgns:
            u=g.math('ADD',g.math('MULTIPLY',g.math('SUBTRACT',c.outputs[1-ax],cu),(sgn if ax==0 else -sgn)/wu),.5); v=g.math('ADD',g.math('DIVIDE',g.math('SUBTRACT',c.outputs[2],cv),hv),.5)
            im=g.a('ShaderNodeTexImage',{0:g.a('ShaderNodeCombineXYZ',{0:u,1:v}).outputs[0]},extension='CLIP'); im.image=bpy.data.images.load(img_ or decalp,check_existing=True); im.image.colorspace_settings.name='Non-Color'
            mk=g.math('MULTIPLY',im.outputs[0],g.math('GREATER_THAN',g.math('MULTIPLY',nx.outputs[ax],sgn),.85))
            mk=g.math('MULTIPLY',mk,g.ramp(fine,.30,.42)); col=g.mix(g.math('MULTIPLY',mk,.85),col,INK.get(k,(.52,.48,.36)))
      if 1:
        # chips: primer, then bare steel; more on edges
        chip=g.math('ADD',g.math('MULTIPLY',edge,.40),g.math('ADD',g.math('MULTIPLY',mid,.62),g.math('MULTIPLY',fine,.30)))
        chip=g.math('SUBTRACT',chip,.05 if k=='ochre' else 0.0); prim=g.ramp(chip,.528,.546); bare=g.ramp(chip,.556,.578)
        col=g.mix(g.math('MULTIPLY',prim,.85),col,(.17,.155,.10)); steel=g.mix(g.ramp(fine,.4,.6),(.31,.295,.27),(.15,.10,.065)); col=g.mix(bare,col,steel)
        sp=g.fmix(bare,sp,.75); hgt=g.math('SUBTRACT',hgt,g.math('MULTIPLY',g.math('ADD',prim,bare),.5))
        # scratches: stretched noise
        tc=g.a('ShaderNodeMapping',{0:g.a('ShaderNodeTexCoord').outputs['Object'],2:(.5,.3,.7),3:(26,1.3,26)}).outputs[0]
        scr=g.ramp(g.a('ShaderNodeTexNoise',{'Vector':tc,'Scale':1.0,'Detail':2}).outputs[0],.70,.73); col=g.mix(g.math('MULTIPLY',scr,.55),col,(.24,.235,.19)); hgt=g.math('SUBTRACT',hgt,g.math('MULTIPLY',scr,.3))
    elif k in METAL:
        col=g.mix(g.math('MULTIPLY',edge,.55),col,tuple(min(1,x*1.75) for x in b1)); sp=g.math('ADD',sp,g.math('MULTIPLY',edge,.2),True)
        rust=g.ramp(g.math('ADD',g.math('MULTIPLY',mid,.75),g.math('MULTIPLY',g.math('SUBTRACT',1.0,aos),.40)),.44,.60)
        rc,amt=METAL[k]
        col=g.mix(g.math('MULTIPLY',rust,amt),col,rc); sp=g.fmix(g.math('MULTIPLY',rust,amt),sp,.06); hgt=g.math('ADD',hgt,g.math('MULTIPLY',g.math('MULTIPLY',rust,fine),.5))
        if k=='lam':                               # a pack of thin iron sheets, seen on its edges
            ln=g.a('ShaderNodeTexWave',{0:g.a('ShaderNodeTexCoord').outputs['Object'],'Scale':5.2},bands_direction='Y').outputs[1]; side=g.math('SUBTRACT',1.0,g.math('ABSOLUTE',g.a('ShaderNodeSeparateXYZ',{0:geo.outputs['Normal']}).outputs[1]))
            ln=g.math('MULTIPLY',g.math('SUBTRACT',1.0,ln),side); col=g.mix(g.math('MULTIPLY',ln,.6),col,(.02,.018,.016)); hgt=g.math('SUBTRACT',hgt,g.math('MULTIPLY',ln,.7))
    elif k=='rubber':
        col=g.mix(g.math('MULTIPLY',edge,.55),col,(.085,.08,.072)); 
    elif k=='cloth':
        z=g.a('ShaderNodeTexCoord').outputs['Object']; w1=g.a('ShaderNodeTexWave',{0:z,'Scale':9.0},bands_direction='Z').outputs[1]; w2=g.a('ShaderNodeTexWave',{0:z,'Scale':9.0},bands_direction='DIAGONAL').outputs[1]
        wv=g.math('MULTIPLY',g.math('ADD',w1,w2),.5); col=g.mix(g.math('MULTIPLY',g.math('SUBTRACT',1.0,wv),.45),col,(.10,.075,.04)); hgt=g.math('MULTIPLY',wv,.8)
        col=g.mix(g.ramp(mid,.52,.66),col,(.085,.060,.035))
    elif k=='cord':
        q=g.a('ShaderNodeSeparateXYZ',{0:g.a('ShaderNodeTexCoord').outputs['Object']}); an=g.math('ARCTAN2',q.outputs[1],q.outputs[0])
        # spiral tracer thread, two turns per 1.125 long piece; the braid under it
        ph=g.math('FRACT',g.math('ADD',g.math('MULTIPLY',q.outputs[2],2/1.125),g.math('DIVIDE',an,2*math.pi))); st=g.math('LESS_THAN',ph,.24); col=g.mix(g.math('MULTIPLY',st,.85),col,(.050,.034,.022))
        br=g.math('MULTIPLY',g.math('SINE',g.math('ADD',g.math('MULTIPLY',q.outputs[2],58.0),g.math('MULTIPLY',an,6.0))),g.math('SINE',g.math('SUBTRACT',g.math('MULTIPLY',q.outputs[2],58.0),g.math('MULTIPLY',an,6.0)))); hgt=g.math('MULTIPLY',br,.35); col=g.mix(g.math('MULTIPLY',g.ramp(br,-.2,.6),.25),col,(.08,.06,.035))
    elif k=='leather':
        col=g.mix(g.math('MULTIPLY',edge,.6),col,(.24,.14,.07)); col=g.mix(g.math('MULTIPLY',g.ramp(fine,.5,.7),.4),col,(.045,.022,.012)); hgt=g.math('MULTIPLY',g.math('ADD',fine,vf),.25)
    # grime in corners, dust on top, AO
    grime=g.math('MULTIPLY',g.ramp(g.math('ADD',g.math('SUBTRACT',1.0,aos),g.math('MULTIPLY',mid,.5)),.42,.85),.75); col=g.mix(grime,col,(.030,.022,.014)); sp=g.fmix(grime,sp,.03)
    up=g.a('ShaderNodeSeparateXYZ',{0:geo.outputs['Normal']}).outputs[2]; dust=g.math('MULTIPLY',g.math('MULTIPLY',g.ramp(up,.4,1.0),g.ramp(big,.35,.65)),.12); col=g.mix(dust,col,(.24,.20,.14)); sp=g.fmix(dust,sp,.05)
    aoc=g.a('ShaderNodeMapRange',{0:ao,1:0.0,2:1.0,3:.42,4:1.0}).outputs[0]
    colf=g.a('ShaderNodeVectorMath',{0:col,1:g.a('ShaderNodeCombineXYZ',{0:aoc,1:aoc,2:aoc}).outputs[0]},operation='MULTIPLY').outputs[0]
    em1=g.a('ShaderNodeEmission',{0:colf}); em2=g.a('ShaderNodeEmission',{0:g.a('ShaderNodeCombineXYZ',{0:sp,1:sp,2:sp}).outputs[0]})
    bump=g.a('ShaderNodeBump',{'Height':hgt,'Distance':.05,'Strength':.55,'Normal':bev.outputs[0]}); pb=g.a('ShaderNodeBsdfDiffuse',{'Normal':bump.outputs[0]})
    out=g.a('ShaderNodeOutputMaterial'); it=g.a('ShaderNodeTexImage'); it.image=img; g.n.active=it; it.select=True
    return m.node_tree,dict(d=em1.outputs[0],s=em2.outputs[0],n=pb.outputs[0]),out
def unwrap(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
    bpy.context.view_layer.objects.active=obs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(62),island_margin=.003,area_weight=.3)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.003,rotate=True)
    bpy.ops.object.mode_set(mode='OBJECT')
if __name__=='__main__':
    t0=time.time(); model.clear(); o=model.build(); obs=[o['body'],o['lever'],o['fly']]
    for x in obs:   # triangulate now so that normals / tangents match the game mesh
        import bmesh; bm=bmesh.new(); bm.from_mesh(x.data); bmesh.ops.triangulate(bm,faces=bm.faces[:]); bm.to_mesh(x.data); bm.free()
    unwrap(obs); dp=decal(); img=bpy.data.images.new('atlas',RES,RES,float_buffer=True); img.colorspace_settings.name='Non-Color'
    sets=[setup(bpy.data.materials[k],img,dp) for k in model.MATS if k in bpy.data.materials]
    for q in ('dial','glass','needle','red','green'): o[q].hide_render=True
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=SMP; sc.render.bake.margin=int(RES/128); sc.render.bake.use_selected_to_active=False; w=bpy.data.worlds.new('w'); sc.world=w
    bpy.ops.wm.save_as_mainfile(filepath=OUT+'jerk.blend') if False else None
    for key,typ in (('d','EMIT'),('s','EMIT'),('n','NORMAL')):
        for tr,e,ou in sets:
            for l in list(ou.inputs[0].links): tr.links.remove(l)
            tr.links.new(e[key],ou.inputs[0])
        first=True
        for x in obs:
            bpy.ops.object.select_all(action='DESELECT'); x.select_set(True); bpy.context.view_layer.objects.active=x
            sc.render.bake.use_clear=first; first=False
            bpy.ops.object.bake(type=typ, normal_space='TANGENT', use_clear=sc.render.bake.use_clear, margin=sc.render.bake.margin)
        a=np.empty(RES*RES*4,np.float32); img.pixels.foreach_get(a); a=a.reshape(RES,RES,4)[::-1,:,:3]
        np.save(OUT+f'bake_{key}.npy',a.astype(np.float16)); print(key,round(time.time()-t0,1),a.min(),a.max(),flush=True)
    for q in ('dial','glass','needle','red','green'): o[q].hide_render=False
    for x in obs: x.data.materials.clear()
    bpy.ops.wm.save_as_mainfile(filepath=OUT+'jerk.blend')
    def srgb(x): x=np.clip(x,0,1); return np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)
    d=np.load(OUT+'bake_d.npy').astype(np.float32); Image.fromarray((srgb(d)*255+.5).astype(np.uint8)).save(OUT+'d.png')
    for k in 'sn': Image.fromarray((np.clip(np.load(OUT+f'bake_{k}.npy').astype(np.float32),0,1)*255+.5).astype(np.uint8)).save(OUT+k+'.png')
