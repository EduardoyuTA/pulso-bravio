import numpy as np
from PIL import Image, ImageDraw

OUT=(26,14,24)
def new(w,h): return Image.new('RGBA',(w,h),(0,0,0,0))
def mask(w,h): return Image.new('L',(w,h),0)

def arr(m): return np.array(m)>0

def shift(a,dx,dy):
    # result[y,x]=a[y+dy,x+dx]
    h,w=a.shape; r=np.zeros_like(a)
    ys=slice(max(0,-dy),min(h,h-dy)); yd=slice(max(0,dy),min(h,h+dy))
    xs=slice(max(0,-dx),min(w,w-dx)); xd=slice(max(0,dx),min(w,w+dx))
    r[ys,xs]=a[yd,xd]; return r

def dil(a,diag=False):
    r=a|shift(a,1,0)|shift(a,-1,0)|shift(a,0,1)|shift(a,0,-1)
    if diag: r=r|shift(a,1,1)|shift(a,-1,-1)|shift(a,1,-1)|shift(a,-1,1)
    return r

class Sprite:
    """paint parts in order onto RGBA numpy buffer with cel shading"""
    def __init__(s,w,h):
        s.w,s.h=w,h; s.buf=np.zeros((h,w,4),np.uint8)
    def solid(s): return s.buf[...,3]>0
    def part(s,m,ramp,light=(-1,-1),k=2,hi=True,inner=True,outc=OUT,clip=None,flat=False):
        """ramp=(shadow,base,light[,hi]) ; m bool array"""
        if isinstance(m,Image.Image): m=arr(m)
        if clip is not None: m=m&clip
        lx,ly=light
        col=np.zeros((s.h,s.w,3),np.uint8); col[:]=ramp[1]
        if not flat:
            # shadow: pixels whose neighbour k steps away from light is outside
            sh=m & ~shift(m,-lx*k,-ly*k)
            col[sh]=ramp[0]
            if hi and len(ramp)>2:
                h1=m & ~shift(m,lx,ly) & ~sh
                col[h1]=ramp[2]
        if inner:
            ring=dil(m)&~m&s.solid()
            s.buf[ring,:3]=outc; s.buf[ring,3]=255
        s.buf[m,:3]=col[m]; s.buf[m,3]=255
        return m
    def paint(s,m,c):
        if isinstance(m,Image.Image): m=arr(m)
        s.buf[m,:3]=c; s.buf[m,3]=255
    def outline(s,c=OUT):
        a=s.solid(); ring=dil(a)&~a
        s.buf[ring,:3]=c; s.buf[ring,3]=255
    def img(s): return Image.fromarray(s.buf,'RGBA')

def M(w,h): 
    m=Image.new('L',(w,h),0); return m,ImageDraw.Draw(m)

def capsule(d,p,q,r0,r1=None):
    r1=r0 if r1 is None else r1
    p=np.array(p,float); q=np.array(q,float); v=q-p; L=np.hypot(*v) or 1; n=np.array([-v[1],v[0]])/L
    pts=[tuple(p+n*r0),tuple(q+n*r1),tuple(q-n*r1),tuple(p-n*r0)]
    d.polygon([(round(x),round(y)) for x,y in pts],fill=255)
    for c,r in ((p,r0),(q,r1)):
        d.ellipse([round(c[0]-r),round(c[1]-r),round(c[0]+r),round(c[1]+r)],fill=255)

def ell(d,cx,cy,rx,ry,f=255): d.ellipse([round(cx-rx),round(cy-ry),round(cx+rx),round(cy+ry)],fill=f)
def poly(d,pts,f=255): d.polygon([(round(x),round(y)) for x,y in pts],fill=f)

def lerp(a,b,t): return tuple(int(round(a[i]+(b[i]-a[i])*t)) for i in range(3))
def dark(c,f=0.6): return tuple(int(v*f) for v in c[:3])

def paste(dst,src,x,y,flip=False):
    if flip: src=src.transpose(Image.FLIP_LEFT_RIGHT)
    dst.alpha_composite(src,(int(x),int(y)))

def up(img,s=5): return img.convert('RGB').resize((img.width*s,img.height*s),Image.NEAREST)
