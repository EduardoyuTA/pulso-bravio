import numpy as np
from PIL import Image, ImageDraw
from lib import Sprite, dil, shift, OUT
from pal import *

FACE=[(4,16),(5,26),(9,34),(15,40),(22,44),(28,43),(32,40),(33,37),(34,34),(35,32),(35,29),(37,28),(38,26),(36,21),(35,18),(34,12),(30,4),(20,0),(10,2),(5,8)]
FACE_B=[(3,16),(4,28),(8,37),(15,43),(22,46),(29,45),(33,41),(34,37),(35,34),(36,32),(35,29),(38,28),(39,26),(37,21),(36,17),(35,10),(30,2),(20,-2),(9,0),(4,7)]

class P:
    def __init__(s,sp,ox,oy,k): s.sp,s.ox,s.oy,s.k=sp,ox,oy,k
    def T(s,x,y): return (round(s.ox+x*s.k),round(s.oy+y*s.k))
    def m(s): 
        im=Image.new('L',(s.sp.w,s.sp.h),0); return im,ImageDraw.Draw(im)
    def poly(s,pts):
        im,d=s.m(); d.polygon([s.T(*p) for p in pts],fill=255); return np.array(im)>0
    def ell(s,cx,cy,rx,ry):
        im,d=s.m(); a=s.T(cx-rx,cy-ry); b=s.T(cx+rx,cy+ry); d.ellipse([a,b],fill=255); return np.array(im)>0
    def line(s,pts,w=1):
        im,d=s.m(); d.line([s.T(*p) for p in pts],fill=255,width=w); return np.array(im)>0
    def px(s,x,y,c):
        X,Y=s.T(x,y)
        if 0<=X<s.sp.w and 0<=Y<s.sp.h: s.sp.buf[Y,X,:3]=c; s.sp.buf[Y,X,3]=255
    def fill(s,m,c): s.sp.paint(m,c)

def head(sp,ox,oy,k,who):
    p=P(sp,ox,oy,k)
    SK={'iris':SK_I,'breu':SK_B,'vio':SK_V,'red':SK_R}[who]
    F=FACE_B if who=='breu' else FACE
    face=p.poly(F)
    # ---- back hair layers
    if who=='iris':
        # braid: chain from crown going back & down
        braid=np.zeros_like(face)
        pts=[(6,0),(1,-3),(-4,0),(-7,6),(-9,13),(-10,20),(-11,27),(-11,34),(-10,41),(-9,48)]
        for i,(x,y) in enumerate(pts):
            braid|=p.ell(x,y,4.2-i*0.15,4)
        sp.part(braid,HAIR_I,light=(1,-1),k=2)
        # braid segment lines
        for i,(x,y) in enumerate(pts[1:]):
            sp.paint(p.line([(x-3,y-2),(x+2,y+1)]),HAIR_I[0])
            p.px(x-1,y-2,HAIR_I[3])
    if who=='vio':
        curls=np.zeros_like(face)
        for (x,y,r) in [(2,4,9),(-2,14,9),(-1,26,9),(3,36,8),(10,-2,8),(20,-5,8),(29,-1,7),(34,6,5),(6,42,6),(-4,36,6)]:
            curls|=p.ell(x,y,r,r)
        sp.part(curls,CURL,light=(1,-1),k=2)
        rng=np.random.default_rng(3)
        for i in range(70):
            x=rng.uniform(-10,34); y=rng.uniform(-10,44)
            X,Y=p.T(x,y)
            if 0<=X<sp.w-1 and 0<=Y<sp.h and curls[Y,X] and not face[Y,X]:
                sp.buf[Y,X,:3]=CURL[3] if i%3==0 else CURL[0]
                if X+1<sp.w and curls[Y,X+1]: sp.buf[Y,X+1,:3]=CURL[2] if i%3==0 else CURL[1]
    if who=='red':
        back=p.poly([(2,24),(0,10),(6,-2),(20,-7),(32,-3),(38,6),(36,10),(8,22)])
        sp.part(back,RED,light=(1,-1),k=2)
    # ---- neck
    neck=p.poly([(10,30),(26,36),(27,52),(9,52)]) if who!='breu' else p.poly([(5,30),(29,38),(31,56),(3,56)])
    sp.part(neck,SK,light=(1,-1),k=3,hi=False)
    sp.paint(p.poly([(10,36),(24,44),(26,46),(10,42)]) & neck,SK[0])
    # ---- face base
    sp.part(face,(SK[1],SK[2],SK[3]),light=(1,-1),k=1,hi=False)
    # back-of-head shadow
    sp.paint(p.poly([(3,14),(4,28),(9,35),(16,41),(21,44),(17,37),(15,29),(14,20),(12,12),(6,6)])&face,SK[1])
    sp.paint(p.poly([(3,20),(5,30),(10,37),(15,42),(12,34),(9,26)])&face,SK[0])
    # jaw underside
    sp.paint(p.poly([(16,41),(22,44),(28,43),(32,40),(28,41),(22,42)])&face,SK[1])
    # brow socket shade
    sp.paint(p.poly([(17,19),(28,20),(29,24),(17,23)])&face,SK[1])
    sp.paint(p.poly([(29,21),(35,20),(35,23),(30,23)])&face,SK[1])
    # nose
    sp.paint(p.poly([(30,21),(32,27),(35,29),(31,29),(29,27),(29,23)])&face,SK[1])
    sp.paint(p.line([(31,22),(33,26)])&face,SK[0])
    p.px(34,28,SK[0]); p.px(35,28,SK[0])
    # highlights
    sp.paint(p.poly([(34,22),(37,26),(36,27),(34,24)])&face,SK[3])
    sp.paint(p.poly([(26,6),(32,8),(33,13),(28,11)])&face,SK[3])
    sp.paint(p.poly([(27,25),(32,27),(31,29),(27,28)])&face,SK[3])
    # cheekbone shade line
    sp.paint(p.poly([(18,28),(24,31),(21,32)])&face,SK[1])
    # ---- ear
    ear=p.ell(11,25,3,5) if who!='breu' else p.ell(10,26,3.5,5.5)
    sp.part(ear,SK,light=(1,-1),k=1,hi=False)
    sp.paint(p.line([(11,23),(11,27)]),SK[0])
    # ---- eyes
    if who=='breu':
        sp.paint(p.poly([(17,17),(29,20),(29,22),(17,20)]),WHITE[1] if False else (38,20,20))  # heavy brow
        sp.paint(p.poly([(17,16),(28,19),(28,20),(17,18)]),SK[3])
    lid=(14,8,14)
    sp.paint(p.poly([(18,21),(27,21),(28,22),(26,24),(20,24),(18,23)]),(240,232,220))
    sp.paint(p.poly([(23,21),(27,21),(26,24),(23,24)]),(56,30,24) if who!='red' else (40,110,90))
    sp.paint(p.poly([(25,22),(26,22),(26,23),(25,23)]),(10,6,8))
    p.px(24,22,(255,255,255))
    sp.paint(p.line([(17,21),(28,21)],max(1,round(k))),lid)
    sp.paint(p.line([(26,22),(29,23)]),lid)
    sp.paint(p.line([(20,25),(26,25)]),SK[0])
    # far eye
    sp.paint(p.poly([(31,22),(34,22),(34,24),(31,24)]),(240,232,220))
    sp.paint(p.poly([(33,22),(34,22),(34,24),(33,24)]),(16,10,10))
    sp.paint(p.line([(30,21),(35,21)]),lid)
    # brows (angry slant: inner lower)
    bc={'iris':HAIR_I[0],'breu':(200,200,196),'vio':CURL[0],'red':RED[0]}[who]
    sp.paint(p.poly([(15,16),(22,16),(28,19),(28,20),(21,18),(15,18)]),bc)
    sp.paint(p.poly([(30,20),(33,18),(36,17),(36,18),(33,19),(30,21)]),bc)
    if who=='breu':
        sp.paint(p.line([(22,11),(28,13)]),SK[0]); sp.paint(p.line([(23,8),(29,10)]),SK[0])  # forehead furrows
        sp.paint(p.line([(28,23),(31,24)]),SK[0])
    # mouth
    sp.paint(p.line([(26,34),(33,33)]),(70,24,30) if who!='breu' else (30,12,14))
    sp.paint(p.line([(27,35),(32,35)]),SK[1])
    sp.paint(p.line([(28,36),(31,36)]),SK[3])
    if who in('iris','vio'):
        sp.paint(p.line([(26,34),(32,33)]),(120,48,46)); sp.paint(p.line([(27,33),(31,33)]),(60,20,26))
    # ---- front hair / beard / accessories
    if who=='iris':
        hair=p.poly([(31,2),(26,7),(20,9),(15,12),(13,17),(13,21),(9,24),(5,25),(2,18),(3,8),(9,0),(19,-3)])
        sp.part(hair,HAIR_I,light=(1,-1),k=2)
        for a in [((6,4),(16,0)),((5,10),(20,3)),((8,16),(24,6)),((10,20),(28,4))]:
            sp.paint(p.line(list(a))&hair,HAIR_I[2])
        # curly loose strands by temple
        for (x,y) in [(14,14),(13,18),(14,22),(12,26),(13,30)]:
            sp.paint(p.ell(x,y,1.6,1.6),HAIR_I[1]); p.px(x+0.5,y-0.5,HAIR_I[3])
        # ribbon around ponytail base + flowing tails
        rib=p.poly([(2,-6),(9,-1),(7,3),(0,-2)])
        sp.part(rib,ORG,light=(1,-1),k=1)
        t1=p.poly([(1,-3),(-6,-6),(-14,-4),(-20,-8),(-24,-6),(-18,-2),(-12,0),(-5,0)])
        t2=p.poly([(1,-1),(-6,4),(-12,8),(-18,7),(-22,11),(-16,13),(-9,10),(-3,4)])
        sp.part(t1,ORG,light=(1,-1),k=1); sp.part(t2,ORG,light=(1,-1),k=1)
        # earring
        sp.paint(p.ell(11,32,1.8,2.2)&~p.ell(11,32,0.6,1.0),GOLD[2]); p.px(10,31,GOLD[3])
    if who=='breu':
        # bald shine
        sp.paint(p.poly([(24,0),(31,3),(30,6),(23,3)]),SK[3])
        sp.paint(p.poly([(6,8),(10,3),(12,4),(8,10)]),SK[0])
        must=p.poly([(26,31),(30,30),(35,30),(37,32),(35,33),(30,32),(27,33)])
        sides=p.line([(26,33),(26,38)],max(1,round(k*1.5)))|p.line([(35,33),(35,37)],max(1,round(k*1.2)))
        chin=p.poly([(25,37),(35,36),(34,41),(31,46),(28,47),(26,43)])
        sp.part(must|sides|chin,WHITE,light=(1,-1),k=1)
        sp.paint(p.line([(27,34),(34,34)]),(30,12,14))
        for (x,y) in [(25,40),(28,44),(31,39),(26,46),(29,47)]: p.px(x,y,WHITE[0])
        # earring
        sp.paint(p.ell(10,33,1.6,1.6)&~p.ell(10,33,0.5,0.5),GOLD[2])
    if who=='vio':
        for (x,y,r) in [(22,-1,5),(28,1,4.5),(16,1,5),(11,5,5),(32,5,3.5),(7,11,4)]:
            c=p.ell(x,y,r,r); sp.part(c,CURL,light=(1,-1),k=1)
            p.px(x+1,y-1,CURL[3])
        # flower
        for (x,y) in [(4,4),(7,2),(6,7),(2,1),(2,7)]: sp.paint(p.ell(x,y,1.8,1.8),VIO[2])
        sp.paint(p.ell(4,4,1,1),GOLD[2])
        p.px(26,26,SK[1]); p.px(29,27,SK[1]); p.px(24,27,SK[1])  # freckles
        sp.paint(p.ell(11,32,1.8,2.2)&~p.ell(11,32,0.6,1.0),GOLD[2])
    if who=='red':
        # spiky red hair front
        hair=p.poly([(36,10),(30,5),(26,9),(22,6),(18,11),(14,9),(12,16),(10,22),(6,24),(2,14),(4,2),(14,-6),(24,-9),(34,-6),(40,2)])
        sp.part(hair,RED,light=(1,-1),k=2)
        for a in [((10,0),(24,-4)),((8,8),(30,0)),((26,-6),(38,4))]: sp.paint(p.line(list(a))&hair,RED[3])
        # goggles strap & lenses on forehead
        strap=p.poly([(4,8),(34,6),(36,10),(5,13)])
        sp.part(strap,BLK,light=(1,-1),k=1)
        for cx in (20,30):
            rim=p.ell(cx,8,5,4.5); sp.part(rim,BRASS,light=(1,-1),k=1)
            lens=p.ell(cx,8,3.4,3); sp.paint(lens,CYAN[1]); sp.paint(p.poly([(cx-2,6),(cx+1,6),(cx-2,8)])&lens,CYAN[3])
            sp.paint(p.poly([(cx,10),(cx+3,9),(cx+3,10)])&lens,CYAN[0])
        # stubble + sideburn
        sp.paint(p.poly([(14,26),(18,34),(24,40),(30,42),(33,38),(26,40),(18,33)])&face,SK[1])
        sp.paint(p.poly([(12,20),(15,21),(16,30),(13,30)]),RED[1])
        sp.paint(p.ell(11,32,1.6,1.6)&~p.ell(11,32,0.5,0.5),GOLD[2])
        # smirk
        sp.paint(p.line([(30,33),(34,31)]),(70,24,30))
    return face
