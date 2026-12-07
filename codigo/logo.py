import numpy as np
from PIL import Image, ImageDraw
from lib import *
GL={
'P':([[(0,0),(4,0),(5,1),(5,3.5),(4,4.5),(2,4.5),(2,7),(0,7)]],[[(2,1.5),(3.2,1.5),(3.2,3),(2,3)]],5),
'U':([[(0,0),(2,0),(2,5.3),(3,5.3),(3,0),(5,0),(5,6),(4,7),(1,7),(0,6)]],[],5),
'L':([[(0,0),(2,0),(2,5.3),(4.6,5.3),(4.6,7),(0,7)]],[],4.6),
'S':([[(1,0),(5,0),(5,1.6),(2,1.6),(2,2.7),(4,2.7),(5,3.7),(5,6),(4,7),(0,7),(0,5.4),(3,5.4),(3,4.3),(1,4.3),(0,3.3),(0,1)]],[],5),
'O':([[(1,0),(4,0),(5,1),(5,6),(4,7),(1,7),(0,6),(0,1)]],[[(2,1.6),(3,1.6),(3,5.4),(2,5.4)]],5),
'B':([[(0,0),(4,0),(5,1),(5,2.8),(4.4,3.5),(5,4.2),(5,6),(4,7),(0,7)]],[[(2,1.5),(3.1,1.5),(3.1,2.8),(2,2.8)],[(2,4.2),(3.1,4.2),(3.1,5.5),(2,5.5)]],5),
'R':([[(0,0),(4,0),(5,1),(5,3.3),(4.2,4),(5,7),(3,7),(2.4,4.6),(2,4.6),(2,7),(0,7)]],[[(2,1.5),(3.1,1.5),(3.1,3.1),(2,3.1)]],5),
'A':([[(1.4,0),(3.6,0),(5,7),(3,7),(2.8,5.7),(2.2,5.7),(2,7),(0,7)]],[[(2.15,4.3),(2.85,4.3),(2.5,2.2)]],5),
'V':([[(0,0),(2,0),(2.5,4.4),(3,0),(5,0),(3.7,7),(1.3,7)]],[],5),
'I':([[(0,0),(2,0),(2,7),(0,7)]],[],2),
}
GRAD=[(255,246,170),(255,226,100),(255,200,56),(255,172,40),(250,140,36),(236,108,30),(214,78,28),(180,52,26)]
def word_mask(s,u,gap=0.9,slant=0.28):
    W=int(sum(GL[c][2]+gap for c in s)*u+8*u*slant+4); H=int(7*u)+2
    m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m); x=1
    for c in s:
        outs,cnt,w=GL[c]
        tr=lambda pts:[(x+(px+(7-py)*slant)*u, py*u) for px,py in pts]
        for p in outs: d.polygon(tr(p),fill=255)
        for p in cnt: d.polygon(tr(p),fill=0)
        x+=(w+gap)*u
    return np.array(m)>0
def logo(u=5):
    a=word_mask('PULSO',u); b=word_mask('BRAVIO',u)
    W=max(a.shape[1],b.shape[1]+3*u)+16; H=a.shape[0]+b.shape[0]+u+16
    m=np.zeros((H,W),bool); rowsrc=np.zeros((H,W),int)
    ax=(W-a.shape[1])//2-2*u; bx=(W-b.shape[1])//2+2*u
    m[6:6+a.shape[0],ax:ax+a.shape[1]]|=a
    y2=6+a.shape[0]+u-2
    m[y2:y2+b.shape[0],bx:bx+b.shape[1]]|=b
    buf=np.zeros((H,W,4),np.uint8)
    # extrusion
    ext=np.zeros_like(m)
    for i in range(1,4): ext|=shift(m,-i,-i)
    ext&=~m
    allm=m|ext
    o1=dil(allm,True)&~allm; o2=dil(allm|o1,True)&~(allm|o1)
    buf[o2]=(250,200,80,255); buf[o1]=(26,10,18,255)
    buf[ext]=(120,30,26,255)
    # face gradient per line
    for (y0,hh) in ((6,a.shape[0]),(y2,b.shape[0])):
        for y in range(y0,y0+hh):
            t=(y-y0)/hh; i=min(len(GRAD)-1,int(t*len(GRAD)))
            # chrome split line
            if abs(t-0.47)<0.04: c=(255,240,170)
            else: c=GRAD[i]
            row=m[y]; buf[y,row]=c+(255,)
    # inner top highlight / bottom-left shade
    top=m&~shift(m,0,-1); buf[top]=(255,255,220,255)
    sh=m&~shift(m,-1,0); buf[sh&~top]=(150,40,20,255)
    return Image.fromarray(buf,'RGBA')
if __name__=='__main__':
    L=logo(); c=Image.new('RGBA',(L.width+10,L.height+10),(60,50,80,255)); c.alpha_composite(L,(5,5)); print(L.size); up(c,4).save('/tmp/logo.png')
