"""J.E.R.K. hand dynamo: geometry. Units = game units (1 = 1.43 cm). +Z thumb side, +Y away from the player, +X right."""
import bpy, bmesh, math
from mathutils import Vector as V, Matrix as M

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

MATS = ['paint','steel','rubber','copper','cloth','brass','bakelite','cap','wire','dark']

class Part:
    """one mesh object with several materials"""
    def __init__(s, name, pivot=(0,0,0)):
        s.name=name; s.bm=bmesh.new(); s.pivot=V(pivot); s.mats=[]; s.dz=0.0
    def _m(s, mat):
        if mat not in s.mats: s.mats.append(mat)
        return s.mats.index(mat)
    def loft(s, rings, mat, cap0=True, cap1=True, closed=False, smooth=True):
        mi=s._m(mat); R=[[s.bm.verts.new(V(p)+V((0,0,s.dz))) for p in r] for r in rings]; n=len(R[0])
        pairs=list(zip(R,R[1:]))+([(R[-1],R[0])] if closed else [])
        for a,b in pairs:
            for i in range(n):
                f=s.bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i])); f.material_index=mi; f.smooth=smooth
        if not closed:
            for r,c,rev in ((R[0],cap0,True),(R[-1],cap1,False)):
                if c:
                    f=s.bm.faces.new(list(reversed(r)) if rev else r); f.material_index=mi; f.smooth=smooth
        return R
    def lathe(s, prof, mat, origin, axis, n=20, cap0=True, cap1=True, start=0.0):
        """prof = [(radius, height)], turned about axis at origin"""
        ax=V(axis).normalized(); q=V((0,0,1)).rotation_difference(ax).to_matrix(); o=V(origin); rings=[]
        for r,h in prof:
            rings.append([o+q@V((r*math.cos(start+2*math.pi*i/n), r*math.sin(start+2*math.pi*i/n), h)) for i in range(n)])
        return s.loft(rings, mat, cap0, cap1)
    def tube(s, pts, rad, mat, n=8, caps=True, res=None):
        pts=[V(p) for p in pts]; rings=[]; up=None
        rads=rad if isinstance(rad,(list,tuple)) else [rad]*len(pts)
        for i,p in enumerate(pts):
            t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            if up is None: up=t.orthogonal().normalized()
            up=(up-t*up.dot(t)).normalized(); b=t.cross(up)
            rings.append([p+rads[i]*(math.cos(2*math.pi*k/n)*up+math.sin(2*math.pi*k/n)*b) for k in range(n)])
        return s.loft(rings, mat, caps, caps)
    def box(s, c, d, mat, bevel=0.06, rot=None, seg=1):
        """chamfered box"""
        c=V(c); mi=s._m(mat); b=bmesh.new(); bmesh.ops.create_cube(b,size=1)
        for v in b.verts: v.co=V((v.co.x*d[0],v.co.y*d[1],v.co.z*d[2]))
        if bevel: bmesh.ops.bevel(b,geom=b.edges[:],offset=bevel,segments=seg,affect='EDGES',profile=0.5)
        mp={}
        for v in b.verts:
            p=v.co.copy()
            if rot is not None: p=rot@p
            mp[v]=s.bm.verts.new(p+c+V((0,0,s.dz)))
        for f in b.faces:
            nf=s.bm.faces.new([mp[v] for v in f.verts]); nf.material_index=mi; nf.smooth=True
        b.free()
    def screw(s, p, axis, r=0.13, mat='steel', n=8, h=0.07):
        s.lathe([(r,-0.02),(r,h*0.6),(r*0.72,h)], mat, p, axis, n, cap0=False)
    def finish(s, sharp=38):
        bmesh.ops.recalc_face_normals(s.bm, faces=s.bm.faces[:])
        a=math.radians(sharp)
        for e in s.bm.edges:
            e.smooth = not (len(e.link_faces)!=2 or e.calc_face_angle(0)>a)
        for v in s.bm.verts: v.co-=s.pivot
        me=bpy.data.meshes.new(s.name); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        ob=bpy.data.objects.new(s.name,me); ob.location=s.pivot; bpy.context.scene.collection.objects.link(ob)
        return ob

def rrect(w,d,r,z,cx=0,cy=0,k=4):
    """rounded rectangle ring in XY at height z; k points per corner"""
    r=min(r,w/2-1e-3,d/2-1e-3); out=[]
    for sx,sy,a0 in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for i in range(k):
            a=math.radians(a0+90*i/(k-1)); out.append((cx+sx*(w/2-r)+r*math.cos(a), cy+sy*(d/2-r)+r*math.sin(a), z))
    return out

# ---- places other files need ----
METER_C=V((0.0,-1.78,4.78)); METER_AX=V((0.0,-0.80,0.60)).normalized()   # dial faces back and up, to the player
METER_R=1.12
LAMP_C=V((0.92,0.35,5.62)); LAMPG_C=V((0.92,1.15,5.62))
LEVER_P=V((0,1.05,-2.95)); FLY_C=V((-1.62,0.55,4.25)); DZ=.90   # the head sits this much higher than its own numbers: room for the index finger and thumb web

def build():
    # ---------------- body ----------------
    b=Part('JERKBody')
    # grip shell, back rests in the palm
    def g(z,w,front,back=-1.0): return (z,w,front-back,(front+back)/2)
    # the front is cut back towards the top so that the lever can close
    prof=[g(-3.90,1.35,.78,-.93),g(-3.75,1.62,.95,-1.06),g(-3.1,1.66,.96,-1.03),g(-2.0,1.62,.95),g(-.6,1.60,.92),g(.6,1.60,.78),g(1.8,1.64,.50),g(2.9,1.74,.24,-1.02),g(3.4,1.86,.22,-1.10),g(3.85,2.1,.30,-1.25)]
    b.loft([rrect(w,d,.62,z,0,cy) for z,w,d,cy in prof],'paint')
    # rubber back strap with ridges
    for i in range(12):
        z=-3.25+i*0.55
        b.box((0,-1.02 if 0<i<11 else -1.05,z),(1.18,.22,.36),'rubber',.07)
    # seam rib down both sides, side rivets
    for sx in (-1,1):
        for z in (-3.35,2.55): b.screw((sx*(.80 if z<0 else .83),-.45,z),(sx,0,0),.13)
    # cloth tape wraps, low on the grip
    for i,(z,t) in enumerate(((-2.30,.05),(-1.97,-.06),(-1.67,.03))):
        q=M.Rotation(t,3,'Y')@M.Rotation(t*.8,3,'X')
        rr=[]
        for off,h in ((0.03,-.19),(.075,-.12),(.085,.1),(.03,.19)):
            rr.append([q@V((x,y,0))+V((0,0,z+h)) for x,y,_ in rrect(1.62+2*off,1.90+2*off,.66,0,0,-.04)])
        b.loft(rr,'cloth',False,False)
    b.box((.86,-.55,-2.25),(.05,.42,.9),'cloth',.02,M.Rotation(.35,3,'X'))
    b.dz=DZ
    # head housing: stamped steel, sloped back for the meter
    pr=[(2.80,2.55,3.05,.12),(2.95,2.90,3.45,.12),(3.35,3.05,3.62,.12),(4.4,3.05,3.62,.12)]
    head=[rrect(w,d,.55,z,0,cy) for z,w,d,cy in pr]
    # upper rings: back face leans forward
    for z,sh in ((4.75,.10),(5.35,.52),(5.52,.72)):
        w=3.05 if z<5.4 else 2.75; d=3.62-sh-(0 if z<5.4 else .15)
        head.append(rrect(w,d,.55 if z<5.4 else .45,z,0,.12+sh/2))
    b.loft(head,'paint')
    # pressed belt round the head
    b.loft([rrect(3.05+2*o,3.62+2*o,.58,z,0,.12) for z,o in ((3.42,0),(3.46,.07),(3.60,.07),(3.64,0))],'paint',False,False)
    # front screw cap (output socket) + knurl ring
    b.lathe([(.78,0),(.78,.16),(.66,.2),(.66,.5),(.58,.58)],'bakelite',(0,1.90,4.45),(0,1,0),16,cap0=False)
    b.lathe([(.24,.5),(.24,.72),(.17,.78)],'brass',(0,1.90,4.45),(0,1,0),8,cap0=False)
    # meter bezel: rim, inner wall
    A=METER_AX; C=METER_C
    b.lathe([(METER_R+.10,-1.15),(METER_R+.17,.04)],'paint',C,A,28,False,False)
    b.lathe([(METER_R+.17,.04),(METER_R+.27,.08),(METER_R+.27,.24),(METER_R+.16,.33),(METER_R+.03,.33),(METER_R,.27),(METER_R,-.10)],'steel',C,A,28,False,False)
    b.lathe([(METER_R+.01,-.12),(.02,-.12)],'dark',C,A,28,False,True)
    side=A.cross(V((1,0,0))).normalized()
    for a in (45,135,225,315):
        d=math.cos(math.radians(a))*V((1,0,0))+math.sin(math.radians(a))*side
        b.screw(C+d*(METER_R+.21)+A*.23,A,.085,'brass',6,.08)
    # lamp sockets
    for c,r in ((LAMP_C,.36),(LAMPG_C,.24)):
        b.lathe([(r+.10,-.16),(r+.10,.05),(r+.03,.12),(r-.03,.12),(r-.03,-.02)],'steel',c,(0,0,1),14,False,False)
    # wire guard over the red lamp
    for ang in (0,math.pi/2):
        dx,dy=math.cos(ang),math.sin(ang)
        b.tube([LAMP_C+V((dx*.44*math.cos(t),dy*.44*math.cos(t),.05+.58*math.sin(t))) for t in [math.pi*i/8 for i in range(9)]],.032,'steel',5,False)
    # carry handle stub / vent block on top left
    for i in range(4): b.box((-.62,.02+i*.42,5.54),(1.15,.17,.12),'dark',.03)
    b.screw((-1.02,1.72,5.50),(0,0,1),.12); b.screw((-1.02,-.36,5.50),(0,0,1),.12)
    # flywheel seat on the left
    b.lathe([(1.18,0),(1.18,.12),(1.08,.18),(.9,.18)],'paint',(-1.50,.55,4.25),(-1,0,0),24,False,True)
    # right side: two capacitors in a strap, coil, wires
    for y,z0,r,h in ((.98,3.63,.40,1.55),(.10,3.73,.33,1.28)):
        x=1.52+r*.78
        b.lathe([(r*.86,0),(r,.06),(r,h-.10),(r*.93,h),(r*.80,h-.03)],'cap',(x,y,z0),(0,0,1),16)
        b.lathe([(r*.80,h-.05),(r*.8,h+.03)],'bakelite',(x,y,z0),(0,0,1),12,False)
        for dy in (-.13,.13): b.lathe([(.05,h),(.05,h+.17)],'brass',(x,y+dy,z0),(0,0,1),6,False)
    st=[(1.50,1.58,4.28),(1.62,1.52,4.28),(2.10,1.36,4.28),(2.29,1.00,4.28),(2.13,.62,4.28),(1.98,.50,4.28),(2.12,.32,4.28),(2.13,.08,4.28),(1.98,-.20,4.28),(1.66,-.33,4.28),(1.50,-.40,4.28)]
    b.loft([[(x+ox,y+oy,z+h) for h,o in ((-.14,0),(.14,0),(.14,.05),(-.14,.05)) for ox,oy in ((o*(1 if x>1.55 else 0),o*(1 if y>.5 else -1)*.6),)] for x,y,z in st],'steel')
    # copper coil on an iron core, below the capacitors
    cc=V((1.62,-.72,4.30))
    b.lathe([(.16,-.62),(.16,.62)],'dark',cc,(0,0,1),8)
    for h in (-.56,.56): b.lathe([(.36,h-.05),(.36,h+.05)],'bakelite',cc,(0,0,1),12)
    prof=[]; 
    for i in range(9):
        z=-.48+i*.12; prof+= [(.25,z-.055),(.31,z),(.25,z+.055)]
    b.lathe(prof,'copper',cc,(0,0,1),12,False,False)
    # wires
    def bez(p,n=10):
        p=[V(q) for q in p]
        return [((1-t)**3)*p[0]+3*((1-t)**2)*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3] for t in [i/(n-1) for i in range(n)]]
    b.tube(bez([(1.84,1.11,5.33),(1.95,1.2,5.9),(1.6,.9,5.95),(1.12,.72,5.50)]),.062,'wire',6)
    b.tube(bez([(1.84,.85,5.33),(2.15,.6,5.75),(2.1,.3,5.6),(1.78,.23,5.16)]),.055,'copper',6)
    b.tube(bez([(1.78,-.03,5.16),(2.0,-.4,5.62),(1.95,-.8,5.4),(1.70,-.75,4.90)]),.062,'wire',6)
    b.tube(bez([(1.66,-.85,3.74),(1.68,-1.0,3.56),(1.55,-1.05,3.58),(1.36,-1.0,3.72)]),.062,'copper',6)
    # tape on a wire joint
    b.lathe([(.05,-.2),(.10,-.16),(.11,.14),(.06,.2)],'cloth',(1.86,1.08,5.55),(.05,.1,1),7)
    b.dz=0
    # pivot fork at the bottom
    for sx in (-1,1): b.box((sx*.62,.78,-2.95),(.20,1.15,.80),'steel',.08)
    b.lathe([(.17,-.86),(.24,-.82),(.24,-.74),(.13,-.74),(.13,.74),(.24,.74),(.24,.82),(.17,.86)],'steel',LEVER_P,(1,0,0),10)
    # lanyard ring
    b.tube([(0+.42*math.cos(t),-.35,-4.17+.42*math.sin(t)) for t in [2*math.pi*i/14 for i in range(15)]],.06,'steel',6,False)
    b.box((0,-.35,-3.91),(.3,.34,.18),'steel',.05)
    body=b.finish()

    # ---------------- lever (turns about X at LEVER_P) ----------------
    l=Part('JERKLever',LEVER_P)
    P=[(-2.95,1.05,.80,.42),(-2.68,1.26,.90,.42),(-2.2,1.74,1.00,.38),(-1.2,1.98,1.02,.36),(0,2.06,1.02,.36),(1.4,2.06,1.02,.36),(2.6,1.98,.98,.36),(3.1,1.90,.80,.36),(3.45,1.80,.56,.34)]
    l.loft([rrect(w,d,.16,z,0,y,3) for z,y,w,d in P],'steel')
    # rubber finger sleeve with three waves (index, middle, ring finger)
    def ly(z):
        for (z0,y0,_,_),(z1,y1,_,_) in zip(P,P[1:]):
            if z<=z1: return y0+(y1-y0)*(z-z0)/(z1-z0)
    rr=[]
    for i in range(22):
        z=-2.25+i*(5.10/21); w=.08*abs(math.sin(math.pi*3*i/21)); e=0 if 0<i<21 else -.05
        rr.append(rrect(1.20+w+e,.52+w*1.3+e,.24,z,0,ly(z)+.01,3))
    l.loft(rr,'rubber')
    # toothed sector running into the housing
    r0=(V((0,1.95,3.42))-LEVER_P); R=math.hypot(r0.y,r0.z); a0=math.atan2(r0.z,r0.y)
    n=6; ring=[]
    for i in range(n+1):
        a=a0+.02+ i*(.12/n); tooth=.11 if i%2 else 0
        ring.append((a,R+.25+tooth))
    for k in range(n):
        a,ra=ring[k]; a2,rb=ring[k+1]
        q=[]
        for x in (-.11,.11):
            q.append([LEVER_P+V((x,math.cos(t)*r,math.sin(t)*r)) for t,r in ((a,R-.28),(a2,R-.28),(a2,rb),(a,ra))])
        l.loft(q,'steel',smooth=False)
    lever=l.finish()

    # ---------------- flywheel ----------------
    f=Part('JERKFlywheel',FLY_C)
    f.lathe([(.88,0),(.95,.05),(.95,.20),(.86,.25),(.70,.25),(.64,.17),(.34,.17),(.30,.27),(.20,.31)],'steel',FLY_C,(-1,0,0),24,False)
    for i in range(6):
        a=math.pi*2*i/6; d=V((0,math.cos(a),math.sin(a)))
        f.box(FLY_C+d*.49+V((-.19,0,0)),(.07,.26,.13),'dark',.02,M.Rotation(a,3,'X'))
    fly=f.finish()

    # ---------------- meter: dial, needle, glass ----------------
    q=V((0,0,1)).rotation_difference(METER_AX).to_matrix()
    # local frame: x right, y up on the dial as the player sees it, z to the player
    X=V((1,0,0)); Z=METER_AX; Y=Z.cross(X).normalized(); F=M((X,Y,Z)).transposed()
    def disc(name,r,h,n,dome=0):
        me=bpy.data.meshes.new(name); bm=bmesh.new(); uv=bm.loops.layers.uv.new('UVMap')
        rows=[(r,0)] if not dome else [(r,0),(r*.72,dome*.55),(r*.38,dome*.9)]
        rings=[[bm.verts.new((rr*math.cos(2*math.pi*i/n),rr*math.sin(2*math.pi*i/n),h+hh)) for i in range(n)] for rr,hh in rows]
        c=bm.verts.new((0,0,h+dome))
        for a,b_ in zip(rings,rings[1:]):
            for i in range(n): bm.faces.new((a[i],a[(i+1)%n],b_[(i+1)%n],b_[i]))
        for i in range(n): bm.faces.new((rings[-1][i],rings[-1][(i+1)%n],c))
        for fc in bm.faces:
            fc.smooth=True
            for lp in fc.loops: lp[uv].uv=(lp.vert.co.x/(2*r)+.5, lp.vert.co.y/(2*r)+.5)
        bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials.new(name))
        o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
        o.matrix_world=M.Translation(METER_C)@F.to_4x4(); return o
    dial=disc('JERKDial',METER_R-.005,-.10,28)
    glass=disc('JERKGlass',METER_R,.20,24,.10)
    me=bpy.data.meshes.new('JERKNeedle'); bm=bmesh.new()
    def add(pts,h0,h1):
        lo=[bm.verts.new((x,y,h0)) for x,y in pts]; hi=[bm.verts.new((x,y,h1)) for x,y in pts]
        bm.faces.new(hi); bm.faces.new(lo[::-1])
        for i in range(len(pts)): j=(i+1)%len(pts); bm.faces.new((lo[i],lo[j],hi[j],hi[i]))
    add([(-.045,-.24),(.045,-.24),(.034,.70),(0,1.12),(-.034,.70)],0,.03)
    add([(.11*math.cos(2*math.pi*i/10),.11*math.sin(2*math.pi*i/10)) for i in range(10)],-.02,.07)
    uv=bm.loops.layers.uv.new('UVMap')
    for fc in bm.faces:
        for lp in fc.loops: lp[uv].uv=(.5+lp.vert.co.x*.4,.5+lp.vert.co.y*.4)
    bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials.new('JERKNeedle'))
    needle=bpy.data.objects.new('JERKNeedle',me); bpy.context.scene.collection.objects.link(needle)
    # pivot sits low on the dial so the scale can be a wide arc
    needle.matrix_world=M.Translation(METER_C+Y*NEEDLE_DY)@F.to_4x4()
    # ---------------- lamps ----------------
    def lamp(name,c,r):
        p=Part(name,c); p.lathe([(r-.03,-.02),(r,.10),(r*.93,.24),(r*.66,.36),(r*.3,.42)],name,c,(0,0,1),14,False); return p.finish(60)
    red=lamp('JERKLampRed',LAMP_C,.33); green=lamp('JERKLampGreen',LAMPG_C,.21)
    for q in (fly,dial,glass,needle,red,green): q.location.z+=DZ
    return dict(body=body,lever=lever,fly=fly,dial=dial,glass=glass,needle=needle,red=red,green=green)
NEEDLE_DY=-.42
