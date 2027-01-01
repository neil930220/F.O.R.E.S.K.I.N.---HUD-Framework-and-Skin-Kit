#!/usr/bin/env python3
"""O.V.U.M. 0.56 art, all drawn here (Bald 12-29 21:33 / 21:43 "B"): the level badges and the effect icons' frame.
usage: python3 make_badge.py   -> textures/FORESKIN/Addons/OVUM/level/1.dds .. 50.dds, art/fx_corners fx_gear_0/1 fx_perk_0/1 .png

Badge (Bald 12-29 21:48 "C", sleeve stripes, no plate): every 10 levels a new rank (iron dot, steel star, white star,
brass wings, gold crown), inside a rank five stripes from below, one level = half a stripe (left half first). 50 is lit from inside; above 50 the game keeps 50.
fx_corners = corner marks like the map's, white, tinted with the row's kind colour; fx_gear / fx_perk = the pictures for
effects from gear (_cat 5) and abilities (_cat 6) that have none of their own (0 good, 1 bad)."""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
import lookenv  # noqa: E402
TEX=os.path.join(HERE,'..','..','..','ovum','textures','FORESKIN','Addons','OVUM')
G,SS=128,12
METAL={1:((164,160,151),(104,102,97)),2:((198,206,210),(128,140,146)),3:((244,241,228),(178,188,184)),
       4:((238,206,146),(166,122,66)),5:((255,222,120),(214,140,36))}
WEAR={1:.955,2:.975,3:.985,4:.99,5:2}
def poly(d,p,v=255): d.polygon([(x*SS,y*SS) for x,y in p],fill=v)
def star(cx,cy,r,k=.42): return [(cx+(r if i%2==0 else r*k)*math.sin(i*math.pi/5),cy-(r if i%2==0 else r*k)*math.cos(i*math.pi/5)) for i in range(10)]
mir=lambda p:[(128-x,y) for x,y in p]
def wings(d,n,x0,y0,l0,dy):
    for i in range(n):
        y=y0+i*dy; x=x0+i*1.8; l=l0-i*2.4; w=[(x,y),(x-l,y-7),(x-l+2.5,y+.2),(x+1,y+6.4)]; poly(d,w); poly(d,mir(w))
def emblem(d,rank):
    if rank==1: d.ellipse([v*SS for v in (56.5,18.5,71.5,33.5)],fill=255)
    elif rank==2: poly(d,star(64,28,14.5))
    elif rank==3: poly(d,star(64,28,20))
    elif rank==4:
        wings(d,3,43,18,28,8.6); poly(d,star(53.5,28,10)); poly(d,star(74.5,28,10))
    else:
        wings(d,4,40,19,31,8.2)
        for w in ([(64,0),(70,11),(58,11)],[(50,4.5),(56.4,13),(45.5,14)]): poly(d,w); poly(d,mir(w))
        poly(d,star(64,23.5,9.4)); poly(d,star(53.5,37,8.8)); poly(d,star(74.5,37,8.8))
def masks(rank,step):
    m,dim=(Image.new('L',(G*SS,G*SS),0) for _ in range(2)); d,e=ImageDraw.Draw(m),ImageDraw.Draw(dim); emblem(d,rank)
    for i in range(5):            # the lowest stripe first, its left half first
        y=103-i*12.2; half=[(64,y-3),(26,y+12),(26,y+20.2),(64,y+5.2)]
        poly(d if step>=2*i+1 else e,half); poly(d if step>=2*i+2 else e,mir(half))
    return m,dim
def badge(level,size=128):
    level=max(1,min(50,level)); rank=(level-1)//10+1; m,dim=masks(rank,level-(rank-1)*10); N=512
    f=lambda i: np.asarray(i.resize((N,N),Image.LANCZOS),np.float32)/255
    a,b=f(m),f(dim); hi,lo=(np.array(v,np.float32) for v in METAL[rank])
    y=np.linspace(0,1,N)[:,None,None]; rng=np.random.default_rng(7)      # the same wear on every badge
    z=lambda s: np.asarray(Image.fromarray(rng.random((s,s)).astype(np.float32)).resize((N,N),Image.BICUBIC))
    n,n2=z(64),z(150); col=(hi*(1-y)+lo*y)*(.94+.12*n[...,None])
    # a soft dark edge: there is no plate, and OVERALL shows the badge over the player's picture
    al=np.clip(f(ImageChops.lighter(m,dim).resize((N,N)).filter(ImageFilter.GaussianBlur(9)))*1.25,0,.62)
    rgb=np.ones((N,N,3),np.float32)*np.array([8,10,11],np.float32)
    if level==50:                 # 50: lit from inside
        g=f(m.resize((N,N)).filter(ImageFilter.GaussianBlur(14))); rgb=rgb+np.array([214,128,24],np.float32)*g[...,None]*.8; al=np.maximum(al,g*.8)
    b3=b[...,None]*.86; rgb=rgb*(1-b3)+np.array([58,63,64],np.float32)*b3; al=np.maximum(al,b*.86)
    a=a*(1-np.clip((n*.45+n2*.62-WEAR[rank]*.93)*14,0,.85)); rgb=rgb*(1-a[...,None])+col*a[...,None]
    im=np.dstack([np.clip(rgb,0,255),np.clip(np.maximum(al,a),0,1)*255])
    return Image.fromarray((im+.5).astype(np.uint8),'RGBA').resize((size,size),Image.LANCZOS)

SAGE,RED=(190,206,145),(246,88,73)
def corners():
    """48 x 48 units (the frame is 4..44) -> 192 px, white"""
    u,n=4*4,48*4*4; m=Image.new('L',(n,n),0); d=ImageDraw.Draw(m); L,t=9,2
    for sx in (0,1):
        for sy in (0,1):
            d.polygon([(((48-x) if sx else x)*u,((48-y) if sy else y)*u) for x,y in
                       ((4,4),(4+L,4),(4+L,4+t),(4+t,4+t),(4+t,4+L),(4,4+L))],fill=255)
    h=Image.new('L',(n,n),0); e=ImageDraw.Draw(h)
    e.rectangle((5.5*u,5.5*u,42.5*u,42.5*u),fill=255); e.rectangle((6.2*u,6.2*u,41.8*u,41.8*u),fill=0)
    f=lambda i,k: np.asarray(i.resize((192,192),Image.LANCZOS),np.float32)*k
    a=np.maximum(np.maximum(f(m,1),f(m.filter(ImageFilter.GaussianBlur(1.2*u)),.4)),f(h,.45))
    return Image.fromarray(np.dstack([np.full((192,192,3),255,np.uint8),np.clip(a+.5,0,255).astype(np.uint8)]),'RGBA')
def picture(cat,col):
    n=128; c=np.array(col,np.float32); yy,xx=np.mgrid[0:n,0:n]/n-.5; r=np.clip(1-(xx**2+yy**2)*2.6,0,1)[...,None]
    b=Image.fromarray(np.dstack([np.clip(c*.10+c*.22*r+np.array([6,9,9]),0,255),np.full((n,n),255)]).astype(np.uint8),'RGBA')
    m=Image.new('L',(n*4,n*4),0); d=ImageDraw.Draw(m); q=lambda p,v=255: d.polygon([(x*4,y*4) for x,y in p],fill=v)
    if cat=='gear':
        q([(38,22),(50,22),(54,36),(64,41),(74,36),(78,22),(90,22),(94,48),(100,56),(100,104),(28,104),(28,56),(34,48)])
        for x in (34,55,76):
            q([(x,74),(x+18,74),(x+18,96),(x,96)],0); q([(x+2.5,81),(x+15.5,81),(x+15.5,93.5),(x+2.5,93.5)])
        q([(36,60),(92,60),(92,64),(36,64)],0)
    else:
        d.ellipse([v*4 for v in (46,18,82,58)],fill=255); q([(22,108),(26,80),(46,66),(82,66),(102,80),(106,108)]); q(star(64,87,15),0)
    for mk,a in ((m.filter(ImageFilter.GaussianBlur(16)),.45),(m,1)):
        al=np.asarray(mk.resize((n,n),Image.LANCZOS),np.float32)*a
        b.alpha_composite(Image.fromarray(np.dstack([np.ones((n,n,1))*np.clip(c*1.08,0,255),al]).astype(np.uint8),'RGBA'))
    return b
if __name__=='__main__':
    for lv in range(1,51): lookenv.write_dds(os.path.join(TEX,'level','%d.dds'%lv),np.asarray(badge(lv),np.uint8))
    art=os.path.join(HERE,'art'); corners().save(os.path.join(art,'fx_corners.png'))
    for cat in ('gear','perk'):
        for i,col in enumerate((SAGE,RED)): picture(cat,col).save(os.path.join(art,'fx_%s_%d.png'%(cat,i)))
