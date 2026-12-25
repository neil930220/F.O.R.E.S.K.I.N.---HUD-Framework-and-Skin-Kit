"""J.E.R.K. Squeeze MK II: hand-squeeze generator. Units = game units (1 = 1.43 cm). x right, -y to the player, z up.
lever -> curved rack -> pinion + ratchet -> gear A -> gear B -> magnet rotor (also the flywheel) between the poles of a wound U core"""
import sys, math; sys.path.insert(0,'/root/jerk/src')
import numpy as np, model
from model import Part, rrect, V, M
PV=V((3.003,0,4.417)); STROKE=math.radians(10.4)          # lever pivot and swing of the first Squeeze, kept
MOD=.052; NA1,NA,NB1,NB,NC=11,44,10,47,10                # teeth: pinion, gear A, its pinion, gear B, rotor pinion
RK=5.275; PA,RA,PB,RB,PC=(n*MOD/2 for n in(NA1,NA,NB1,NB,NC)); C=V((0,0,-2.55))
_a=math.atan2(-4.757,-2.28); A=PV+(RK+PA)*V((math.cos(_a),0,math.sin(_a)))
def _b(t): return A+(RA+PB)*V((math.cos(t),0,math.sin(t)))
_t=min((math.radians(190+i*.002) for i in range(20000)),key=lambda t:abs((C-_b(t)).length-RB-PC)); B=_b(_t)
RATIO=(RA/PB)*(RB/PC); PINION=RK*STROKE/PA                # rotor turns per pinion turn; pinion angle per squeeze
def nt(r): return int(round(2*r/MOD))
def ang(p,q): d=q-p; return math.atan2(d.z,d.x)
def ring(c,rs,y): return [V((c.x+r*math.cos(a),y,c.z+r*math.sin(a))) for r,a in rs]
def gear(p,c,r,y0,y1,mat,toward,tooth=True,bore=.1,web=None,k=1.):
    """spur gear about the y axis; a tooth (or a gap) points along `toward`"""
    n=nt(r); st=2*math.pi/n; o=toward+(0 if tooth else st/2); m=MOD*k; prof=[]
    for i in range(n):
        for da,rr in ((-.30,r-1.15*m),(-.13,r+m),(.13,r+m),(.30,r-1.15*m)): prof.append((rr,o+(i+da)*st))
    inn=[(web[0] if web else bore,a) for _,a in prof]
    # rim (or whole disc)
    p.loft([ring(c,inn,y0),ring(c,prof,y0),ring(c,prof,y1),ring(c,inn,y1)],mat,closed=True)
    if web:
        rw,rh,ns,w=web; h=[(rh,2*math.pi*i/14) for i in range(14)]; b=[(bore,2*math.pi*i/14) for i in range(14)]
        p.loft([ring(c,b,y0-.04),ring(c,h,y0-.04),ring(c,h,y1+.04),ring(c,b,y1+.04)],mat,closed=True)
        for i in range(ns):
            a=2*math.pi*i/ns+.3; L=rw-rh+.10; q=(rw+rh)/2
            p.box(c+V((q*math.cos(a),(y0+y1)/2,q*math.sin(a))),(L,(y1-y0)*.8,w),mat,.015,M.Rotation(-a,3,'Y'))
def shaft(p,c,r,y0,y1,mat='steel',n=10): p.lathe([(r*.8,y0),(r,y0+.03),(r,y1-.03),(r*.8,y1)],mat,(c.x,0,c.z),(0,1,0),n)
def plate(p,pts,y0,y1,mat): return p.loft([[V((x,y0,z)) for x,z in pts],[V((x,y1,z)) for x,z in pts]],mat,smooth=False)
def bolt(p,c,axis,r=.15,mat='steel'):
    p.lathe([(r*1.45,-.02),(r*1.45,.03)],mat,c,axis,10,cap0=False); p.lathe([(r,.02),(r,.11),(r*.8,.13)],mat,c,axis,6,cap0=False)
def bez(p,n=12):
    p=[V(q) for q in p]; return [((1-t)**3)*p[0]+3*((1-t)**2)*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3] for t in [i/(n-1) for i in range(n)]]
def wrap(p,c,w,d,z0,z1,mat,pitch,bulge):
    """round-wire winding on a square leg"""
    n=max(2,round((z1-z0)/pitch)); R=[]
    for i in range(n):
        z=z0+(i+.5)*(z1-z0)/n; h=(z1-z0)/n/2
        for dz,o in ((-h*.98,-.05),(-h*.35,0),(h*.35,0)): R.append(rrect(w+2*(bulge+o),d+2*(bulge+o),.30,z+dz,c[0],c[1],4))
    R.append(rrect(w+2*(bulge-.05),d+2*(bulge-.05),.30,z1,c[0],c[1],4)); p.loft(R,mat)
def strip(p,pts,w,y,t,mat):
    """flat bar through points in the xz plane, front face at y"""
    for a,b in zip(pts,pts[1:]):
        a=V((a[0],0,a[1])); b=V((b[0],0,b[1])); d=b-a; an=math.atan2(d.z,d.x); m=(a+b)/2
        p.box((m.x,y+t/2,m.z),(d.length+w*.7,t,w),mat,.03,M.Rotation(-an,3,'Y'))

def build(lever_mesh=None):
    yR,yL,yB=(-1.40,-1.18),(-1.02,-.88),(.36,.50)      # layers: rack + pinion | gear A | gear B
    f=Part('JERKBody')
    # ---- frame: back plate, base, top, left wall, right rail and hinge ears ----
    plate(f,[(-2.31,-5.80),(2.31,-5.80),(2.31,5.12),(-1.50,5.12),(-2.31,4.31)],1.135,1.265,'black')
    f.box((0,-.17,-5.72),(4.78,2.95,.32),'black',.05); f.box((.40,-.17,5.06),(3.98,2.95,.30),'black',.05); f.box((-1.94,-.17,4.72),(1.24,2.95,.14),'black',.03,M.Rotation(math.radians(-45),3,'Y'))
    f.box((-2.31,-.17,-.72),(.15,2.9,10.0),'black',.04)
    for x,y,h in ((-2.22,-1.55,9.9),(2.22,-1.55,10.5),(2.22,1.12,10.5)): f.box((x,y,-5.58+h/2),(.30,.26,h),'scrap' if x<0 else 'steel',.04)     # angle iron
    f.box((2.30,-.17,2.72),(.13,2.6,4.6),'black',.04)                                                   # right wall, upper half only: the rack goes in below
    f.box((0,-1.66,-5.72),(4.95,.12,.44),'scrap',.04,M.Rotation(.008,3,'Y')); strip(f,[(-2.26,4.22),(-1.50,5.04),(2.28,5.08)],.42,-1.72,.12,'steel')
    for x,z in ((-2.2,-5.72),(2.2,-5.72),(-2.22,4.24),(-1.46,5.03),(2.2,5.07)): bolt(f,(x,-1.71,z),(0,-1,0),.13)
    for s in (-1,1):                                                                                    # hinge ears
        f.box((2.72,s*.69,4.42),(1.05,.12,.86),'steel',.07); bolt(f,(3.003,s*.74,4.417),(0,s,0),.17)
    f.lathe([(.14,-.80),(.14,.80)],'brass',PV,(0,1,0),10)
    f.box((2.40,0,1.63),(.10,.86,.86),'steel',.03)                                                      # spring seat
    for z in (-1.0,-3.9): 
        w=M.Rotation(.05 if z>-2 else -.07,3,'Y'); f.box((-2.23,-.21,z),(.40,3.08,.40),'cloth',.05,w); f.box((-2.22,-.21,z-.24),(.38,3.06,.26),'cloth',.05,w.inverted())   # tape where the fingers sit
        f.box((-2.10,-1.755,z-.42),(.13,.03,.55),'cloth',.01,M.Rotation(.25,3,'Y')); f.box((-2.28,-1.755,z-.38),(.11,.03,.42),'cloth',.01,M.Rotation(-.3,3,'Y'))
    # ---- wound U core: laminated legs and pole shoes round the rotor ----
    RR=1.25; g=RR+.07
    def arc(r,a,b,n): return [(C.x+r*math.cos(math.radians(a+(b-a)*i/n)),C.z+r*math.sin(math.radians(a+(b-a)*i/n))) for i in range(n+1)]
    U=[(-1.93,-2.05),(-1.93,-3.62),(-1.62,-3.80),(-1.62,-5.50),(1.62,-5.50),(1.62,-3.80),(1.93,-3.62),(1.93,-2.05)]+arc(g,22,-57,9)+[(.72,-3.80),(.72,-4.98),(-.72,-4.98),(-.72,-3.80)]+arc(g,237,158,9)
    n=9; y0,y1=-.82,.20
    for i in range(n):
        a=y0+(y1-y0)*i/n; o=.012*(i%2); plate(f,[(x*(1-o*.6),z) for x,z in U],a+.012,a+(y1-y0)/n-.004,'lam')
    for s in (-1,1):
        cx=s*1.17
        for z in (-4.95,-3.94): f.loft([rrect(1.62,1.86,.24,z+h,cx-s*.0,-.31) for h in (-.05,.05)],'paper')
        wrap(f,(cx,-.31),.90,1.02,-4.89,-4.00,'copper',.10,.30)
        f.loft([rrect(1.56,1.68,.32,-4.45+h,cx,-.31,4) for h in (-.10,.10)],'cloth',True,True)            # tie band
        for x in (s*1.75,): bolt(f,(x,-.83,-2.35),(0,-1,0),.09); 
    for x in (-1.3,0,1.3): bolt(f,(x,-.83,-5.24),(0,-1,0),.10)
    # ---- bearing straps ----
    strip(f,[(-2.2,-2.55),(2.2,-2.55)],.24,-1.62,.09,'steel'); f.lathe([(.25,-1.70),(.25,-1.50),(.17,-1.46)],'brass',(C.x,0,C.z),(0,1,0),14)
    strip(f,[(-2.2,-1.30),(B.x,B.z),(A.x,A.z),(2.2,-1.02)],.22,-1.62,.09,'steel')
    for q in (A,B): f.lathe([(.20,-1.70),(.20,-1.50),(.14,-1.46)],'brass',(q.x,0,q.z),(0,1,0),12)
    for x,z in ((-2.2,-2.55),(2.2,-2.55),(-2.2,-1.30),(2.2,-1.02)): bolt(f,(x,-1.63,z),(0,-1,0),.10)
    # ---- meter plate ----
    q=M.Rotation(math.radians(1.2),3,'Y'); DC=V((-.259,-1.78,2.407))
    plate(f,[(-2.05,.84),(1.27,.78),(1.32,4.86),(-1.42,4.86),(-2.04,4.18)],-1.71,-1.60,'ochre')
    for x,z in ((-1.86,1.02),(-1.86,3.98),(1.13,4.05),(1.13,4.66),(-1.30,4.66)): f.screw((x,-1.71,z),(0,-1,0),.11)
    f.lathe([(1.56,.0),(1.60,.14),(1.48,.24),(1.32,.24),(1.29,.10)],'dark',DC+V((0,.10,0)),(0,-1,0),30,False,False)
    f.lathe([(1.50,.20),(1.46,.29),(1.33,.29),(1.285,.12)],'brass',DC+V((0,.10,0)),(0,-1,0),30,False,False)
    f.lathe([(.30,.0),(.30,.10),(.22,.13)],'steel',(1.02,-1.60,1.05),(0,-1,0),14,False,False)
    # ---- selenium rectifier: fins on a rod, right of the meter ----
    rx,ry=1.76,-1.20
    f.lathe([(.07,.95),(.07,4.35)],'brass',(rx,ry,0),(0,0,1),8)
    for i in range(9): f.box((rx,ry,1.25+i*.345),(.72,.86,.055),'fin' if i%2 else 'steel',.01)
    for i in range(8): f.lathe([(.16,1.30+i*.345),(.16,1.54+i*.345)],'bakelite',(rx,ry,0),(0,0,1),8,False,False)
    for z in (1.02,4.25): f.box((rx+.12,ry,z),(.70,.34,.08),'steel',.02)
    # ---- terminal strip and output socket ----
    f.box((-1.72,-1.02,.10),(.62,.34,.95),'bakelite',.05)
    for i in range(3): bolt(f,(-1.72,-1.20,-.22+i*.32),(0,-1,0),.075,'brass')
    f.lathe([(.62,-5.86),(.62,-6.0),(.50,-6.05),(.50,-6.18)],'steel',(.085,0,0),(0,0,1),14)
    # ---- wires ----
    t=lambda i:(-1.72,-1.26,-.22+i*.32)
    f.tube(bez([(1.85,.35,-3.92),(2.1,.55,-3.3),(2.05,.55,-1.6),(2.0,.50,.4)])+bez([(2.0,.50,.4),(2.0,.4,.9),(1.95,-.6,.9),(1.80,-1.2,1.0)],5)[1:],.065,'wire',6)
    f.tube(bez([(-1.80,-1.05,-3.95),(-2.10,-1.3,-3.2),(-2.02,-1.25,-1.4),t(0)]),.065,'wire',6)
    f.tube(bez([t(1),(-1.5,-1.5,.35),(-1.2,-1.1,.75),(.2,-1.0,.80)])+bez([(.2,-1.0,.80),(1.0,-.95,.82),(1.5,-1.0,.85),(1.72,-1.15,1.02)],7)[1:],.055,'black',6)
    f.tube(bez([(-.55,-1.0,-4.08),(-.3,-1.25,-4.42),(.3,-1.25,-4.42),(.55,-1.0,-4.08)]),.055,'copper',6)
    f.tube(bez([t(2),(-2.1,-1.4,.6),(-2.1,-.6,.2),(-2.08,-.5,-1.4)])+[V((-2.08,-.5,-4.9)),V((-1.9,-.6,-5.45))],.05,'wire',6)
    body=f.finish()
    # ---- lever with the toothed rack ----
    l=Part('JERKLever',PV)
    if lever_mesh:
        mi=l._m('steel'); vs=[l.bm.verts.new(v) for v in lever_mesh[0]]
        for t_ in lever_mesh[1]:
            try: fc=l.bm.faces.new([vs[i] for i in t_]); fc.material_index=mi; fc.smooth=True
            except ValueError: pass
    a0,a1=_a-.050,_a+STROKE+.05; m=MOD; st=2*m*math.pi/2/RK*1.0; k=int((a1-a0)/st); i0=round((a0-_a)/st)
    P=lambda r,a:(PV.x+r*math.cos(a),PV.z+r*math.sin(a)); out=[]
    for i in range(i0,i0+k):
        for da,r in ((-.30,RK-1.15*m),(-.13,RK+m),(.13,RK+m),(.30,RK-1.15*m)): out.append(P(r,_a+(i+da)*st))
    a2=math.radians(-88.5) if _a<0 else math.radians(271.5)
    out+=[P(RK-.02,a1+(a2-a1)*i/5) for i in range(1,6)]; inn=[P(RK-.36,a2+(a0-.01-a2)*i/14) for i in range(15)]
    plate(l,out+inn,yR[0],yR[1],'steel')
    ex,ez=P(RK-.18,a2)
    l.box((ex+.02,-.845,ez+.05),(.34,.67,.62),'steel',.05); l.box((ex+.34,-.58,ez+.05),(.95,.12,.62),'steel',.05)       # bracket on the lever
    l.lathe([(.10,0),(.09,.03),(.04,.045)],'brass',(ex-.02,yR[0],ez+.03),(0,-1,0),8,False)
    for x in (.18,.62): bolt(l,(ex+x,-.63,ez+.05),(0,-1,0),.10)
    lever=l.finish()
    # ---- pinion with ratchet wheel (swings with the rack) ----
    p=Part('JERKPinion',A); up=ang(A,PV)
    gear(p,A,PA,yR[0]-.02,yR[1]+.02,'brass',up,False,.09); 
    n=16; rt=[]; 
    for i in range(n): a=2*math.pi*i/n; rt+=[(.40,a),(.52,a+.02)]
    p.loft([ring(A,rt,-1.15),ring(A,rt,-1.07)],'steel',smooth=False); shaft(p,A,.09,-1.56,.9); pin=p.finish()
    # ---- gear A with the pawl and its spring, and gear B, and the rotor ----
    g1=Part('JERKGearA',A); gear(g1,A,RA,yL[0],yL[1],'brass',ang(A,B),True,.10,(.86,.30,5,.17))
    pa=2.2; u=lambda r,a:A+V((r*math.cos(a),0,r*math.sin(a)))
    c0,c1=u(.80,pa+.55),u(.51,pa); d=c1-c0; g1.box((c0+c1)/2+V((0,-1.11,0)),(d.length+.10,.09,.13),'dark',.02,M.Rotation(-math.atan2(d.z,d.x),3,'Y')); bolt(g1,c0+V((0,-1.06,0)),(0,-1,0),.06,'steel')
    g1.tube([u(.70+.06*math.sin(i*1.9),pa+.62+i*.07)+V((0,-1.10,0)) for i in range(12)],.018,'steel',4); ga=g1.finish()
    g2=Part('JERKGearB',B); gear(g2,B,PB,yL[0]-.03,yL[1]+.05,'steel',ang(B,A),False,.08); gear(g2,B,RB,yB[0],yB[1],'brass',ang(B,C),True,.10,(.92,.28,5,.17)); shaft(g2,B,.08,-1.56,.9); gb=g2.finish()
    r=Part('JERKRotor',C); gear(r,C,PC,yB[0]-.04,yB[1]+.04,'steel',ang(C,B),False,.08); shaft(r,C,.10,-1.56,.9)
    nn=36; cir=lambda R:[(R,2*math.pi*i/nn) for i in range(nn)]
    r.loft([ring(C,cir(q),y) for q,y in ((1.06,-.80),(1.21,-.80),(RR,-.76),(RR,.14),(1.21,.18),(1.06,.18))],'steel',closed=True)
    r.loft([ring(C,cir(q),y) for q,y in ((.40,-.66),(1.08,-.66),(1.08,.10),(.40,.10))],'dark',closed=True)
    r.lathe([(.44,-.74),(.44,.14)],'brass',(C.x,0,C.z),(0,1,0),18); r.lathe([(.22,-.84),(.22,-.74)],'steel',(C.x,0,C.z),(0,1,0),6,False)
    for i in range(6):
        a=2*math.pi*i/6+.26; c=C+V((.755*math.cos(a),-.70,.755*math.sin(a))); R=M.Rotation(-a,3,'Y')
        r.box(c,(.50,.14,.46),'magnet',.04,R); r.box(c+R@V((.13,-.075,0)),(.15,.02,.40),'red' if i%2 else 'white',.0,R)
        r.screw(C+V((.50*math.cos(a+.52),-.66,.50*math.sin(a+.52))),(0,-1,0),.06)
    rot=r.finish()
    return dict(body=body,lever=lever,pin=pin,ga=ga,gb=gb,rot=rot)
