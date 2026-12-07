import numpy as np
from PIL import Image, ImageDraw
from lib import *
from pal import *
from heads_small import iris_head, breu_head
LT=(1,-1)
def mk(sp):
    def C(p,q,r0,r1=None):
        m,d=M(sp.w,sp.h); capsule(d,p,q,r0,r1); return arr(m)
    def Pg(pts):
        m,d=M(sp.w,sp.h); poly(d,pts); return arr(m)
    def E(cx,cy,rx,ry):
        m,d=M(sp.w,sp.h); ell(d,cx,cy,rx,ry); return arr(m)
    def L(pts,w=1):
        m,d=M(sp.w,sp.h); d.line([(round(x),round(y)) for x,y in pts],fill=255,width=w); return arr(m)
    return C,Pg,E,L

def iris_sprite():
    sp=Sprite(96,108); C,Pg,E,L=mk(sp)
    hx,hy=45,5
    # braid + ribbon tails
    braid=np.zeros((sp.h,sp.w),bool)
    pts=[(49,3),(44,1),(39,3),(35,8),(32,14),(30,20),(29,26),(28,32)]
    for i,(x,y) in enumerate(pts): braid|=E(x,y,3.2-i*0.15,3)
    sp.part(braid,HAIR_I,LT,k=1)
    for (x,y) in pts[1:]: sp.paint(L([(x-2,y-1),(x+1,y+1)]),HAIR_I[0])
    t1=Pg([(47,2),(41,-1),(33,0),(27,-3),(23,0),(30,3),(38,4)])
    t2=Pg([(46,4),(39,7),(32,11),(25,10),(22,14),(30,15),(38,10)])
    sp.part(t1,ORG,LT,k=1); sp.part(t2,ORG,LT,k=1)
    # far leg
    sp.part(C((39,61),(29,80),7.5,6),BLK,LT,k=2)
    sp.part(C((29,80),(20,96),6,4.5),BLK,LT,k=2)
    sp.paint(L([(33,70),(28,76)]),BLK[0])
    sp.part(Pg([(16,94),(25,95),(26,99),(15,99)]),ORG,LT,k=1)
    sp.part(Pg([(11,99),(26,98),(29,104),(10,104)]),TEAL,LT,k=1)
    sp.paint(L([(10,104),(29,104)]),(230,226,214))
    # torso (leaning forward)
    torso=Pg([(44,27),(58,27),(60,34),(55,44),(51,54),(39,55),(38,44),(40,33)])
    sp.part(torso,SK_I,LT,k=2)
    sp.paint(Pg([(46,43),(52,43),(50,52),(45,52)])&torso,SK_I[2]); sp.paint(L([(48,45),(47,51)]),SK_I[0])
    top=Pg([(43,27),(59,28),(59,35),(54,40),(41,41),(41,32)])
    sp.part(top,BLK,LT,k=1)
    vest=Pg([(41,25),(52,25),(49,32),(49,42),(40,42),(38,33)])
    sp.part(vest,TEAL,LT,k=2)
    sp.paint(L([(50,26),(48,41)]),TEAL[3]); sp.paint(L([(43,30),(45,30)]),TEAL[3])
    sp.part(Pg([(54,26),(59,27),(57,31)]),TEAL,LT,k=1)
    # sash
    sp.part(Pg([(38,52),(52,51),(53,57),(38,58)]),ORG,LT,k=1)
    sp.part(Pg([(39,56),(43,57),(38,68),(33,66)]),ORG,LT,k=1)
    # near leg (front)
    sp.part(C((47,61),(63,75),8.5,6.5),BLK,LT,k=2)
    sp.part(C((63,75),(66,96),6.5,4.5),BLK,LT,k=2)
    sp.paint(L([(51,66),(60,74)]),BLK[0]); sp.paint(L([(62,82),(64,91)]),BLK[0])
    sp.paint(L([(54,58),(65,68)]),BLK[2])
    sp.part(Pg([(61,94),(70,94),(71,98),(61,99)]),ORG,LT,k=1)
    sp.part(Pg([(59,98),(73,97),(80,101),(80,104),(59,104)]),TEAL,LT,k=1)
    sp.paint(L([(59,104),(80,104)]),(230,226,214)); sp.paint(L([(65,99),(69,99)]),(230,226,214))
    # rear arm (guard at chin, in front of chest)
    sp.part(C((50,30),(56,44),3.5,3),SK_I,LT,k=1)
    sp.part(C((56,44),(63,31),3,3),SK_I,LT,k=1)
    sp.part(C((59,40),(61,36),3.3,3.3),ORG,LT,k=1)
    sp.part(E(64,27,4.5,4.5),ORG,LT,k=2); sp.paint(L([(66,24),(66,30)]),ORG[0])
    # lead arm
    sp.part(C((56,30),(67,40),4,3.5),SK_I,LT,k=1)
    sp.part(C((67,40),(76,31),3.5,3.5),SK_I,LT,k=1)
    sp.part(C((70,37),(73,34),3.6,3.6),ORG,LT,k=1)
    sp.part(E(79,29,5.5,5),ORG,LT,k=2)
    sp.paint(L([(81,26),(81,32)]),ORG[0]); sp.paint(L([(77,25),(82,25)]),ORG[3])
    sp.paint(L([(59,32),(63,36)]),SK_I[3])
    # head
    h=np.array(iris_head()); a=h[...,3]>0
    sub=sp.buf[hy:hy+a.shape[0],hx:hx+a.shape[1]]; sub[a]=h[a]
    rib=Pg([(46,4),(50,1),(51,5),(48,7)]); sp.part(rib,ORG,LT,k=1,hi=False)
    sp.outline()
    return sp.img()

def breu_sprite():
    sp=Sprite(112,126); C,Pg,E,L=mk(sp)
    # far leg
    sp.part(C((50,80),(34,98),9,8),BEIGE,LT,k=2)
    sp.part(C((34,98),(27,114),8,6),BEIGE,LT,k=2)
    sp.paint(Pg([(36,86),(44,84),(44,92),(37,93)]),BEIGE[0])
    sp.part(Pg([(16,111),(34,110),(35,123),(13,123),(14,117)]),BOOT,LT,k=1)
    sp.part(Pg([(56,15),(66,15),(78,30),(40,30)]),SK_B,LT,k=2,hi=False)
    # torso
    torso=Pg([(40,27),(72,27),(78,36),(74,54),(69,70),(45,71),(40,56),(37,38)])
    sp.part(torso,SK_B,LT,k=3)
    # pecs/abs
    sp.paint(L([(50,42),(60,45),(70,42)]),SK_B[0]); sp.paint(L([(60,34),(60,66)]),SK_B[0])
    for y in (50,56,62): sp.paint(L([(54,y),(66,y)]),SK_B[0])
    sp.paint(Pg([(62,36),(70,36),(70,41),(62,43)]),SK_B[2]); sp.paint(Pg([(62,47),(66,47),(66,50),(62,50)]),SK_B[2])
    sp.paint(Pg([(62,53),(66,53),(66,56),(62,56)]),SK_B[2])
    # open vest panels
    vb=Pg([(38,27),(52,27),(52,40),(48,58),(49,70),(42,70),(39,56),(36,38)])
    sp.part(vb,WINE,LT,k=2)
    vf=Pg([(68,27),(76,30),(79,38),(75,55),(71,70),(68,70),(71,52),(70,38)])
    sp.part(vf,WINE,LT,k=1)
    sp.paint(L([(51,28),(48,56)]),WINE[3]); sp.paint(L([(44,46),(48,46)]),WINE[0])
    # far arm (guard, crossing in front of chest)
    sp.part(C((47,34),(58,56),6,5),SK_B,LT,k=2)
    sp.part(C((58,56),(70,33),5,5),SK_B,LT,k=2)
    sp.part(C((61,50),(67,40),6.5,6.5),BRASS,LT,k=1)
    sp.paint(L([(56,44),(68,50)]),BRASS[0]); sp.paint(L([(59,39),(71,44)]),BRASS[0])
    sp.paint(E(63,46,0.6,0.6),BRASS[3])
    sp.part(E(71,28,6,5.5),SK_B,LT,k=2); sp.paint(L([(73,25),(73,32)]),SK_B[0])
    # belt
    sp.part(Pg([(43,68),(71,67),(72,73),(43,74)]),BOOT,LT,k=1)
    sp.part(Pg([(57,67),(63,67),(63,73),(57,73)]),BRASS,LT,k=1)
    # near leg
    sp.part(C((62,80),(80,96),9.5,8),BEIGE,LT,k=2)
    sp.part(C((80,96),(86,113),8,6.5),BEIGE,LT,k=2)
    sp.part(Pg([(70,86),(78,90),(76,96),(68,93)]),BEIGE,LT,k=1)  # cargo pocket
    sp.paint(L([(66,78),(78,92)]),BEIGE[0])
    sp.part(Pg([(78,110),(94,110),(101,116),(101,123),(77,123)]),BOOT,LT,k=1)
    sp.paint(L([(78,123),(101,123)]),(30,18,14))
    # near arm
    sp.part(C((70,33),(84,52),7,6),SK_B,LT,k=2)
    sp.part(C((84,52),(92,31),6,5.5),SK_B,LT,k=2)
    sp.paint(L([(74,36),(80,44)]),SK_B[2])
    sp.part(C((87,47),(90,37),7,7),BRASS,LT,k=1)
    sp.paint(L([(80,43),(93,43)]),BRASS[0]); sp.paint(L([(80,48),(93,48)]),BRASS[3])
    for (x,y) in [(84,40),(90,40),(84,51),(91,51)]: sp.paint(E(x,y,0.6,0.6),BRASS[3])
    sp.part(E(93,27,6.5,6),SK_B,LT,k=2)
    sp.paint(L([(90,24),(97,24)]),SK_B[0]); sp.paint(L([(95,22),(95,31)]),SK_B[0]);sp.paint(L([(91,23),(94,23)]),SK_B[3])
    # neck + head
    h=np.array(breu_head()); a=h[...,3]>0; ox,oy=51,1
    sp.buf[oy:oy+a.shape[0],ox:ox+a.shape[1]][a]=h[a]
    sp.outline()
    return sp.img()

if __name__=='__main__':
    c=Image.new('RGBA',(220,130),(60,50,80,255))
    c.alpha_composite(iris_sprite(),(4,20)); c.alpha_composite(breu_sprite().transpose(Image.FLIP_LEFT_RIGHT),(104,2))
    up(c,5).save('/tmp/spr.png')
