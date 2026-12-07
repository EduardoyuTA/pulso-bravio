import numpy as np
from PIL import Image, ImageDraw
from lib import *
from pal import *
from face import head
from sprites import mk
from heads_small import iris_head, breu_head
LT=(1,-1)
OUTFIT={'iris':(TEAL,BLK,SK_I),'breu':(WINE,SK_B,SK_B),'vio':(VIO,VIO,SK_V),'red':(OLIVE,BLK,SK_R)}
def portrait(who,size=56):
    sp=Sprite(size,size); C,Pg,E,L=mk(sp)
    k=1.0 if who!='breu' else 0.95
    ox={'iris':12,'breu':8,'vio':11,'red':10}[who]; oy={'iris':4,'breu':3,'vio':5,'red':7}[who]
    head(sp,ox,oy,k,who)
    a,b,sk=OUTFIT[who]
    S=size
    sh=Pg([(0,S),(2,S-6),(12,S-9),(22,S-8),(36,S-9),(48,S-6),(S,S-4),(S,S)])
    if who=='breu': sh=Pg([(0,S),(0,S-8),(10,S-11),(24,S-10),(42,S-11),(S,S-7),(S,S)])
    sp.part(sh,a,LT,k=2)
    if who=='iris': sp.part(Pg([(22,S-8),(38,S-8),(40,S),(24,S)]),BLK,LT,k=1)
    if who=='breu':
        sp.part(Pg([(22,S-10),(38,S-10),(36,S),(24,S)]),SK_B,LT,k=1); sp.paint(L([(30,S-6),(30,S)]),SK_B[0])
    if who=='vio': sp.part(Pg([(20,S-8),(38,S-8),(32,S-3),(26,S-3)]),sk,LT,k=1)
    if who=='red':
        sp.part(Pg([(16,S-10),(24,S-9),(28,S-2),(20,S)]),OLIVE,LT,k=1); sp.part(Pg([(32,S-9),(42,S-10),(38,S),(32,S-2)]),OLIVE,LT,k=1)
    sp.outline()
    return sp.img()

def small_portrait(who):
    """HUD portrait 22x22, built from the same sprite head"""
    sp=Sprite(22,22); C,Pg,E,L=mk(sp)
    h=np.array(iris_head() if who=='iris' else breu_head())
    a=h[...,3]>0
    if who=='iris':
        sp.part(Pg([(0,22),(2,18),(9,16),(16,18),(22,20),(22,22)]),TEAL,LT,k=1)
        ox,oy=4,3
        # ribbon + braid stub
        sp.part(Pg([(2,4),(5,2),(7,5),(3,7)]),ORG,LT,k=1)
    else:
        sp.part(Pg([(0,22),(0,18),(8,16),(16,17),(22,19),(22,22)]),WINE,LT,k=1)
        sp.part(Pg([(8,17),(14,17),(13,22),(9,22)]),SK_B,LT,k=1)
        ox,oy=2,1
    sub=sp.buf[oy:oy+a.shape[0],ox:ox+a.shape[1]]
    hh,ww=sub.shape[:2]; sub[a[:hh,:ww]]=h[:hh,:ww][a[:hh,:ww]]
    return sp.img()

def frame(img,x,y,w,h,col,thick=2,bg=None):
    d=ImageDraw.Draw(img)
    if bg: d.rectangle([x,y,x+w-1,y+h-1],fill=bg)
    d.rectangle([x-1,y-1,x+w,y+h],outline=OUT)
    for t in range(thick): d.rectangle([x+t,y+t,x+w-1-t,y+h-1-t],outline=col)
    d.rectangle([x+thick,y+thick,x+w-1-thick,y+h-1-thick],outline=OUT)
    # corner notches
    lc=lerp(col,(255,255,255),.5)
    d.line([x,y,x+3,y],fill=lc); d.line([x,y,x,y+3],fill=lc)
