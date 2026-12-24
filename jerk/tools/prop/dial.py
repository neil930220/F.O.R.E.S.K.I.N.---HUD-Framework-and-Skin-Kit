"""dial face, 1024 px, painted at 2x"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np, math, glob, sys
S=2048; R=S/2
# needle pivot is .42 below centre; dial radius 1.115
U=S/(2*1.115); PX,PY=S/2, S/2+.42*U
SWEEP=(-46,46)   # degrees from straight up, empty..full
def ang(p): return math.radians(SWEEP[0]+(SWEEP[1]-SWEEP[0])*p/100)
def pt(p,r): a=ang(p); return (PX+math.sin(a)*r*U, PY-math.cos(a)*r*U)
def font(sz,b=True):
    c=[f for f in glob.glob('/usr/share/fonts/**/*.ttf',recursive=True) if ('Bold' in f)==b and ('LiberationSansNarrow' in f or 'DejaVuSansCondensed' in f)]
    c+=glob.glob('/usr/share/fonts/**/*Sans*Bold.ttf',recursive=True)+glob.glob('/usr/share/fonts/**/*.ttf',recursive=True)
    return ImageFont.truetype(c[0],sz)
def draw():
    im=Image.new('RGB',(S,S),(222,203,152)); d=ImageDraw.Draw(im); INK=(34,28,22); RED=(164,28,18); GRN=(52,84,44)
    def arc(p0,p1,r0,r1,c):
        n=60; P=[pt(p0+(p1-p0)*i/n,r1) for i in range(n+1)]+[pt(p1-(p1-p0)*i/n,r0) for i in range(n+1)]; d.polygon(P,fill=c)
    arc(0,20,1.06,1.25,RED); arc(80,100,1.06,1.25,GRN); arc(0,100,1.25,1.28,INK)
    for p in range(0,101,5):
        major=p%20==0; r=1.0 if major else 1.12
        d.line([pt(p,r),pt(p,1.27)],fill=INK,width=24 if major else 11)
    f=font(176)
    for p in range(0,101,20):
        x,y=pt(p,.865); d.text((x,y),str(p),font=f,fill=RED if p<20 else INK,anchor='mm')
    d.text((S/2,S*.555),'CHARGE',font=font(140),fill=INK,anchor='mm'); d.text((S/2,S*.612),'PER CENT',font=font(70),fill=INK,anchor='mm')
    d.text((S*.5,S*.835),'J.E.R.K.  MK II',font=font(86),fill=INK,anchor='mm')
    d.text((S*.5,S*.885),'EMERGENCY RECHARGE KIT',font=font(46),fill=INK,anchor='mm')
    a=np.asarray(im).astype(np.float32); rng=np.random.default_rng(4)
    def noise(n):
        q=Image.fromarray((rng.random((n,n))*255).astype(np.uint8)).resize((S,S),Image.BICUBIC); return np.asarray(q).astype(np.float32)/255
    y,x=np.mgrid[0:S,0:S]; rr=np.hypot(x-R,y-R)/R
    m=1-.16*(noise(6)-.5)-.12*(noise(28)-.5)-.07*(noise(300)-.5); m*=1-.38*np.clip((rr-.72)/.28,0,1)**1.6
    st=np.clip((noise(9)*.6+noise(40)*.4-.60)*5,0,1)[...,None]
    a=a*m[...,None]; a=a*(1-.35*st)+np.array([112,74,34])*.35*st
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8)).resize((1024,1024),Image.LANCZOS)
if __name__=='__main__': draw().save('/root/jerk/tex_dial.png')
