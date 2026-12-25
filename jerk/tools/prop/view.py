import sys; sys.path.insert(0,'/root/jerk/src')
import bpy, os, math; from preview import cam_render
from mathutils import Vector as V
O='/root/jerk/out/'
def load(charge=62, red=0.0, green=0.0, light=.08, squeeze=0):
    bpy.ops.wm.open_mainfile(filepath=O+'jerk.blend'); D=bpy.data
    def mat(name,d,s=None,n=None,glow=0,alpha=1,col=None,em=None):
        m=D.materials.new('v_'+name); m.use_nodes=True; t=m.node_tree; p=t.nodes['Principled BSDF']; L=t.links
        def im(f,nc):
            i=t.nodes.new('ShaderNodeTexImage'); i.image=D.images.load(f,check_existing=True)
            if nc: i.image.colorspace_settings.name='Non-Color'
            return i
        if d: 
            q=im(d,False); L.new(q.outputs[0],p.inputs['Base Color'])
            if glow: L.new(q.outputs[0],p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value=glow
        if col: p.inputs['Base Color'].default_value=(*col,1)
        if em: p.inputs['Emission Color'].default_value=(*em[0],1); p.inputs['Emission Strength'].default_value=em[1]
        if s:
            q=im(s,True); r=t.nodes.new('ShaderNodeMapRange'); r.inputs[3].default_value=.85; r.inputs[4].default_value=.28; L.new(q.outputs[0],r.inputs[0]); L.new(r.outputs[0],p.inputs['Roughness'])
        else: p.inputs['Roughness'].default_value=.25
        if n: q=im(n,True); k=t.nodes.new('ShaderNodeNormalMap'); L.new(q.outputs[0],k.inputs[1]); L.new(k.outputs[0],p.inputs['Normal'])
        p.inputs['Alpha'].default_value=alpha; return m
    b=mat('b',O+'d.png',O+'s.png',O+'n.png')
    for k in ('JERKBody','JERKLever','JERKFlywheel'): D.objects[k].data.materials.append(b)
    for k,m in (('JERKDial',mat('di','/root/jerk/tex_dial.png',glow=light)),('JERKNeedle',mat('ne',None,col=(.012,.01,.01))),('JERKGlass',mat('gl',None,col=(1,1,1),alpha=.07)),
        ('JERKLampRed',mat('r',None,col=(.45,.01,.005),em=((1,.05,.02),red))),('JERKLampGreen',mat('g',None,col=(.01,.25,.04),em=((.05,1,.15),green)))):
        D.objects[k].data.materials.clear(); D.objects[k].data.materials.append(m)
    n=D.objects['JERKNeedle']; from mathutils import Matrix as M
    n.matrix_world=n.matrix_world@M.Rotation(-math.radians(-46+.92*charge),4,'Z')
    D.objects['JERKLever'].rotation_euler=(math.radians(squeeze),0,0)
if __name__=='__main__':
    load(squeeze=float(sys.argv[2]) if len(sys.argv)>2 else 0); sm=int(sys.argv[1]) if len(sys.argv)>1 else 16
    for i,(e,a,l) in enumerate((((2.5,-13,11),(0,.2,1.8),50),((13,-5,6),(0,.3,1.3),46),((-12,5,7),(0,.3,1.3),46),((1.2,-7.5,10.4),(.1,-.6,5.4),60))): cam_render(f'/tmp/p{i}.png',e,a,(620,700),l,sm)
    from PIL import Image
    s=Image.new('RGB',(1240,1400)); [s.paste(Image.open(f'/tmp/p{i}.png').convert('RGB'),((i%2)*620,i//2*700)) for i in range(4)]; s.save('/tmp/sheet.png')
