import numpy as np
from PIL import Image
from lib import *
from pal import *
from face import head
from sprites import mk
LT=(1,-1)
def iris_bust():
    sp=Sprite(150,200); C,Pg,E,L=mk(sp)
    head(sp,58,14,1.25,'iris')
    torso=Pg([(36,80),(66,76),(78,70),(94,72),(100,74),(122,84),(126,100),(118,130),(108,160),(112,200),(46,200),(50,160),(40,130),(30,100)])
    sp.part(torso,SK_I,LT,k=3)
    # abs
    for y in (150,162): sp.paint(L([(62,y),(96,y-2)]),SK_I[0])
    sp.paint(L([(80,142),(80,176)]),SK_I[0]); sp.paint(Pg([(84,146),(96,145),(95,158),(84,159)]),SK_I[2])
    sp.paint(Pg([(84,163),(95,162),(94,172),(84,173)]),SK_I[2])
    top=Pg([(46,86),(112,86),(120,104),(112,138),(54,141),(44,112)])
    sp.part(top,BLK,LT,k=2)
    sp.paint(L([(70,92),(76,126),(106,96)]),BLK[0]); sp.paint(L([(58,96),(66,120)]),BLK[2])
    vn=Pg([(24,86),(66,74),(66,96),(60,140),(42,147),(33,122),(25,102)])
    sp.part(vn,TEAL,LT,k=3)
    sp.paint(L([(65,76),(61,98),(58,140)],2),TEAL[3])
    vf=Pg([(100,74),(122,82),(129,100),(123,130),(113,145),(106,140),(108,100)])
    sp.part(vf,TEAL,LT,k=2)
    sp.paint(L([(102,76),(108,100),(106,140)]),TEAL[0])
    # emblem: pulse zigzag on near panel
    sp.paint(L([(36,112),(42,112),(45,104),(49,120),(52,110),(57,110)],2),ORG[2])
    # sash + pants
    sp.part(Pg([(46,176),(112,174),(114,186),(46,188)]),ORG,LT,k=2)
    sp.part(Pg([(44,186),(114,184),(118,200),(40,200)]),BLK,LT,k=2)
    sp.part(Pg([(52,184),(60,186),(52,200),(44,200)]),ORG,LT,k=1)
    # far arm guard (right)
    sp.part(C((118,92),(132,138),10,9),SK_I,LT,k=3)
    sp.paint(L([(124,100),(130,124)]),SK_I[3])
    sp.part(C((132,138),(118,112),8,8),SK_I,LT,k=2)
    sp.part(C((124,124),(120,116),9,9),ORG,LT,k=2)
    fist=E(114,100,13,12); sp.part(fist,ORG,LT,k=3)
    for y in (94,100,106): sp.paint(L([(104,y),(110,y)]),ORG[0])
    sp.paint(L([(106,90),(120,90)]),ORG[3])
    sp.part(Pg([(116,108),(128,104),(130,116),(118,118)]),BLK,LT,k=1)  # wrist strap
    # near arm
    sp.part(C((32,96),(26,150),12,10),SK_I,LT,k=3)
    sp.paint(L([(26,104),(22,130)]),SK_I[3]); sp.paint(L([(36,110),(36,132)]),SK_I[0])
    sp.part(C((26,150),(60,138),9,8),SK_I,LT,k=3)
    sp.paint(L([(30,142),(54,132)]),SK_I[3])
    sp.part(C((54,140),(60,137),10,10),ORG,LT,k=2)
    fist=E(76,134,16,14); sp.part(fist,ORG,LT,k=3)
    for y in (126,133,140): sp.paint(L([(82,y),(90,y)]),ORG[0])
    sp.paint(L([(66,123),(84,121)]),ORG[3])
    sp.part(Pg([(58,130),(68,128),(69,146),(59,148)]),BLK,LT,k=1)
    sp.outline()
    return sp.img()

def breu_bust():
    sp=Sprite(176,200); C,Pg,E,L=mk(sp)
    head(sp,62,2,1.5,'breu')
    torso=Pg([(14,96),(30,74),(64,68),(78,60),(112,64),(150,76),(164,100),(160,140),(152,200),(22,200),(16,140)])
    sp.part(torso,SK_B,LT,k=3)
    # pecs
    sp.paint(L([(66,104),(92,112),(124,102)],2),SK_B[0]); sp.paint(L([(92,90),(92,190)]),SK_B[0])
    sp.paint(Pg([(96,80),(120,78),(124,98),(98,106)]),SK_B[2]); sp.paint(L([(98,80),(118,79)]),SK_B[3])
    for y in (120,138,156,174): sp.paint(L([(74,y),(112,y-2)]),SK_B[0])
    for y in (124,142,160): sp.paint(Pg([(96,y),(110,y-1),(110,y+10),(96,y+11)]),SK_B[2])
    # chest hair hint
    for (x,y) in [(86,96),(90,100),(94,98),(98,96),(92,104),(88,92)]: sp.paint(E(x,y,0.5,0.5),SK_B[0])
    vn=Pg([(8,98),(26,72),(64,64),(70,110),(64,200),(20,200),(12,140)])
    sp.part(vn,WINE,LT,k=3)
    sp.part(Pg([(48,66),(66,64),(72,108),(62,96)]),WINE,LT,k=1)  # lapel
    sp.paint(L([(64,66),(70,110),(64,200)],2),WINE[3])
    vf=Pg([(118,64),(150,76),(166,100),(162,140),(156,200),(130,200),(126,120)])
    sp.part(vf,WINE,LT,k=2)
    sp.paint(L([(120,66),(126,120),(130,200)]),WINE[0])
    # emblem: brass anchor-ish badge on near panel
    sp.part(E(38,116,6,6),BRASS,LT,k=1); sp.paint(E(38,116,2,2),WINE[0])
    # crossed arms: far forearm (under)
    sp.part(C((156,98),(160,160),17,14),SK_B,LT,k=4)
    sp.paint(L([(164,108),(168,140)]),SK_B[2])
    sp.part(C((158,168),(60,166),12,10),SK_B,LT,k=3)
    sp.part(E(52,164,12,11),SK_B,LT,k=3); sp.paint(L([(46,158),(46,172)]),SK_B[0])
    br=Pg([(82,152),(122,154),(122,182),(82,180)]); sp.part(br,BRASS,LT,k=2)
    sp.paint(L([(82,158),(122,160)]),BRASS[0]); sp.paint(L([(82,175),(122,176)]),BRASS[3])
    for x in (88,104,118): sp.paint(E(x,167,1.5,1.5),BRASS[3]); sp.paint(E(x+1,168,0.6,0.6),BRASS[0])
    # near upper arm + forearm (top)
    sp.part(C((26,96),(18,148),19,15),SK_B,LT,k=4)
    sp.paint(E(20,92,10,6)&C((26,96),(18,148),19,15),SK_B[2])
    sp.paint(L([(16,104),(10,132)]),SK_B[2]); sp.paint(L([(34,106),(32,140)]),SK_B[0])
    sp.part(C((20,150),(132,138),14,12),SK_B,LT,k=4)
    sp.part(E(138,136,13,12),SK_B,LT,k=3)
    for x in (134,140): sp.paint(L([(x,128),(x,144)]),SK_B[0])
    br=Pg([(50,128),(100,124),(102,158),(52,162)]); sp.part(br,BRASS,LT,k=3)
    sp.paint(L([(50,135),(101,131)]),BRASS[0]); sp.paint(L([(51,154),(101,150)]),BRASS[0])
    sp.paint(L([(52,130),(99,126)]),BRASS[3])
    for x in (58,76,94): sp.paint(E(x,143,2,2),BRASS[3]); sp.paint(E(x+1,144,0.8,0.8),BRASS[0])
    sp.outline()
    return sp.img()
if __name__=='__main__':
    c=Image.new('RGBA',(340,210),(60,50,80,255))
    c.alpha_composite(iris_bust(),(4,6)); c.alpha_composite(breu_bust().transpose(Image.FLIP_LEFT_RIGHT),(160,6))
    up(c,3).save('/tmp/bust.png')
