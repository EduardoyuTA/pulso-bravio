import numpy as np, random
from PIL import Image, ImageDraw
from lib import *
W,H=384,216
SKY=[(48,30,84),(70,36,100),(100,44,114),(136,52,116),(176,62,108),(212,84,92),(236,116,76),(248,152,80),(253,190,100),(255,220,132)]
def band_fill(buf,y0,y1,cols,x0=0,x1=W):
    n=len(cols)
    for y in range(y0,y1):
        t=(y-y0)/(y1-y0)*(n-1); i=int(t); f=t-i
        for x in range(x0,x1):
            # ordered dither between bands
            th=[[0,.5],[.75,.25]][y%2][x%2]
            c=cols[min(n-1,i+(1 if f>th+0.0 and f>0.5-0.25+th*0.5 else 0))] if False else cols[min(n-1,i+(1 if f>[[0.2,0.6],[0.8,0.4]][y%2][x%2] else 0))]
            buf[y,x,:3]=c; buf[y,x,3]=255

def scene(seed=3):
    random.seed(seed)
    img=new(W,H); buf=np.array(img)
    HZ=104   # horizon (far shore base)
    band_fill(buf,0,HZ,SKY)
    img=Image.fromarray(buf); d=ImageDraw.Draw(img)
    # clouds: long streaks
    def cloud(x,y,w,c1,c2):
        d.rectangle([x,y,x+w,y+1],fill=c1); d.rectangle([x+4,y-1,x+w-6,y-1],fill=c2)
        d.rectangle([x+8,y-2,x+w//2,y-2],fill=c2); d.line([x+3,y+2,x+w-3,y+2],fill=dark(c1,.8))
    for (x,y,w,c1,c2) in [(10,20,70,(120,50,120),(150,70,140)),(60,30,50,(150,58,120),(180,80,140)),(230,14,90,(110,46,116),(140,66,134)),
                          (280,44,70,(200,80,110),(230,110,120)),(120,52,60,(214,96,100),(246,140,110)),(30,64,80,(230,112,90),(252,160,100)),
                          (210,70,60,(240,130,86),(255,180,110)),(160,40,40,(180,70,116),(214,100,130)),(310,76,50,(245,150,90),(255,196,120))]:
        cloud(x,y,w,c1,c2)
    # sun with stripes
    sx,sy,r=168,94,15
    for y in range(sy-r,sy+r+1):
        for x in range(sx-r,sx+r+1):
            dd=(x-sx)**2+(y-sy)**2
            if dd<=r*r+r:
                c=(255,246,190) if dd<(r-4)**2 else (255,226,130)
                if y>sy and (y-sy)%4 in (0,) : continue
                img.putpixel((x,y),c+(255,))
    # far shore forest
    buf=np.array(img)
    rr=random.Random(5)
    top=[HZ-6]*W
    h=HZ-7
    for x in range(W):
        h+=rr.choice([-1,0,0,1]); h=max(HZ-14,min(HZ-3,h)); top[x]=h
    for x in range(W):
        for y in range(top[x],HZ+1):
            buf[y,x,:3]=(86,40,84) if y<top[x]+2 else (64,30,70); buf[y,x,3]=255
    img=Image.fromarray(buf); d=ImageDraw.Draw(img)
    # palms (açaí) on far shore
    def palm(x,base,hgt,c):
        d.line([x,base,x+1,base-hgt],fill=c)
        t=(x+1,base-hgt)
        for dx,dy in [(-6,2),(-5,-2),(6,2),(5,-2),(-3,4),(3,4),(0,-3)]:
            d.line([t,(t[0]+dx,t[1]+dy)],fill=c)
    for x,hg in [(8,20),(26,16),(44,24),(70,18),(110,22),(214,19),(240,25),(262,17),(300,22),(330,18),(356,24),(372,15)]:
        palm(x,HZ-3,hg,(70,32,74))
    # water
    buf=np.array(img)
    WT=[(255,196,120),(120,200,180),(70,186,182),(44,160,164),(32,136,146),(26,112,128),(20,90,110)]
    band_fill(buf,HZ+1,150,WT)
    img=Image.fromarray(buf); d=ImageDraw.Draw(img)
    rr=random.Random(9)
    # sun reflection column + sky glints
    for y in range(HZ+2,150,2):
        w=max(4,16-(y-HZ)//4)+rr.randint(-3,3)
        x=sx-w//2+rr.randint(-3,3)
        d.line([x,y,x+w,y],fill=(255,214,130) if y<126 else (250,170,96))
    for i in range(70):
        y=rr.randrange(HZ+3,150); x=rr.randrange(0,W); w=rr.randint(2,8)
        c=rr.choice([(250,160,100),(150,220,200),(110,210,196),(232,120,96)])
        d.line([x,y,x+w,y],fill=c)
    return img

def boat(img,x,y,big=True):
    """regional river boat ('recreio'), y = waterline"""
    d=ImageDraw.Draw(img)
    L=86 if big else 54
    # reflection
    for i in range(0,8,2): d.line([x+4,y+2+i,x+L-6,y+2+i],fill=(220,220,220) if i<4 else (90,170,170))
    # hull
    d.polygon([(x,y-12),(x+L+6,y-12),(x+L-4,y),(x+4,y)],fill=(236,232,222))
    d.line([x+1,y-6,x+L+2,y-6],fill=(40,96,170)); d.line([x+2,y-5,x+L+1,y-5],fill=(40,96,170))
    d.line([x+3,y-2,x+L-2,y-2],fill=(190,44,44))
    d.line([x,y-12,x+L+6,y-12],fill=OUT); d.line([x+4,y,x+L-4,y],fill=OUT)
    # deck 1 windows
    deck=[(y-22,y-12)]+([(y-31,y-22)] if big else [])
    for i,(a,b) in enumerate(deck):
        x0=x+4+i*8; x1=x+L-6-i*6
        d.rectangle([x0,a,x1,b-1],fill=(244,240,230)); d.line([x0,a,x1,a],fill=OUT)
        for wx in range(x0+3,x1-3,6): d.rectangle([wx,a+3,wx+2,a+5],fill=(60,64,90)); d.point((wx,a+3),fill=(250,200,120))
        d.line([x0-2,a,x1+2,a],fill=(180,40,40)); d.line([x0-2,a-1,x1+2,a-1],fill=(220,70,60))
        d.line([x0,a+1,x0,b-1],fill=(150,150,150))
    a=deck[-1][0]
    # cabin top + flag
    d.rectangle([x+L-26,a-6,x+L-14,a-1],fill=(240,236,226)); d.line([x+L-26,a-6,x+L-14,a-6],fill=(40,96,170))
    d.line([x+L-16,a-7,x+L-16,a-16],fill=OUT); d.polygon([(x+L-15,a-16),(x+L-8,a-14),(x+L-15,a-12)],fill=(250,206,40))
    # lifebuoy
    d.ellipse([x+L-30,y-21,x+L-26,y-17],fill=(240,90,40)); d.point((x+L-28,y-19),fill=(236,232,222))
    # shading under decks
    d.line([x+4,y-11,x+L-6,y-11],fill=(190,180,170))
    return img

IRON=[(18,46,48),(30,76,74),(48,110,100),(80,150,130)]
def market(img,x0=262):
    d=ImageDraw.Draw(img)
    # back roof & interior shadow
    d.polygon([(x0,40),(W,18),(W,150),(x0,150)],fill=(92,52,52))
    d.rectangle([x0,60,W,92],fill=(120,66,56))
    # stalls interior warm glow
    for i,x in enumerate(range(x0+6,W,22)):
        d.rectangle([x,96,x+18,140],fill=(130,74,58))
        d.rectangle([x+1,98,x+17,104],fill=(110,56,44))
        # awning stripes
        for j in range(0,18,3):
            d.rectangle([x+j,92,x+j+1,97],fill=(214,60,50) if (j//3)%2==0 else (240,226,200))
        d.line([x,97,x+18,97],fill=OUT)
        # goods
        rr=random.Random(i)
        for k in range(6):
            gx=x+2+k*3; c=rr.choice([(250,200,50),(230,120,40),(120,40,90),(90,160,60),(200,60,40)])
            d.rectangle([gx,108+rr.randint(0,2),gx+1,112],fill=c)
        d.rectangle([x+1,113,x+17,118],fill=(120,74,40)); d.line([x+1,113,x+17,113],fill=(160,100,56))
        # hanging bulb
        d.point((x+9,100),fill=(255,230,140)); d.point((x+9,99),fill=(255,180,80))
    # iron columns + arches (front facade)
    for x in range(x0,W+30,30):
        d.rectangle([x,44,x+3,150],fill=IRON[1]); d.line([x,44,x,150],fill=IRON[3]); d.line([x+3,44,x+3,150],fill=IRON[0])
        d.rectangle([x-2,146,x+5,150],fill=IRON[0]); d.rectangle([x-1,44,x+4,47],fill=IRON[2])
        # arch
        for t in range(0,31):
            ax=x+3+t; ay=48+int(10*(1-((t-13.5)/13.5)**2)) if t<28 else 48
            if t<27: d.point((ax,ay),fill=IRON[2]); d.point((ax,ay+1),fill=IRON[0])
        # lacework
        for t in range(6,24,4): d.line([x+3+t,49,x+3+t,54],fill=IRON[1])
    # roof eaves (sloped, receding left)
    d.polygon([(x0-6,40),(W,14),(W,22),(x0-6,46)],fill=IRON[1])
    d.line([x0-6,40,W,14],fill=IRON[3]); d.line([x0-6,46,W,22],fill=IRON[0])
    for x in range(x0-4,W,6):
        y=40-int((x-x0+6)*26/(W-x0+6)); d.line([x,y+6,x,y+9],fill=IRON[0])
    # tower/spire tip
    d.polygon([(W-30,0),(W-22,-4),(W,0),(W,14),(W-30,26)],fill=IRON[0])
    return img

def bandeirolas(img,y0,x0,x1,sag=10,seed=1):
    d=ImageDraw.Draw(img); rr=random.Random(seed)
    cols=[(250,206,40),(236,80,60),(40,190,170),(240,130,30),(150,70,170),(90,190,80),(240,240,230)]
    pts=[]
    for x in range(x0,x1+1):
        t=(x-x0)/(x1-x0); y=y0+int(sag*4*t*(1-t)); pts.append((x,y))
    d.line(pts,fill=(40,24,30))
    for i in range(0,len(pts)-5,7):
        x,y=pts[i]; c=cols[(i//7+seed)%len(cols)]
        d.polygon([(x,y+1),(x+4,y+1),(x+2,y+6)],fill=c); d.point((x+1,y+2),fill=lerp(c,(255,255,255),.4))
        d.point((x+2,y+6),fill=dark(c,.7))

def lamp(img,x,y_ground,h=60):
    d=ImageDraw.Draw(img)
    d.rectangle([x,y_ground-h,x+1,y_ground],fill=(24,40,40)); d.point((x,y_ground-h),fill=IRON[2])
    d.line([x,y_ground-h,x+8,y_ground-h],fill=(24,40,40))
    d.rectangle([x+7,y_ground-h+1,x+10,y_ground-h+5],fill=(255,220,120)); d.point((x+8,y_ground-h+2),fill=(255,255,220))
    d.line([x+6,y_ground-h+1,x+11,y_ground-h+1],fill=(24,40,40))

DECK=[(70,38,30),(104,60,38),(136,82,48),(168,108,62),(204,140,80)]
def deck(img,top=150):
    d=ImageDraw.Draw(img)
    # back edge beam
    d.rectangle([0,top,W,top+3],fill=DECK[1]); d.line([0,top,W,top],fill=DECK[3]); d.line([0,top+3,W,top+3],fill=DECK[0])
    rr=random.Random(4)
    y=top+4; hgt=4; row=0
    while y<H:
        d.rectangle([0,y,W,y+hgt-1],fill=DECK[2] if row%2==0 else DECK[1+ (row%3==1)])
        d.line([0,y,W,y],fill=DECK[3] if row%2==0 else DECK[2])  # lit top edge (sunset)
        d.line([0,y+hgt-1,W,y+hgt-1],fill=DECK[0])
        # seams
        off=rr.randint(0,60)
        for x in range(off,W,rr.randint(48,70)):
            d.line([x,y,x,y+hgt-1],fill=DECK[0]); d.point((x+1,y+1),fill=DECK[3])
        # nails / grain
        for k in range(6):
            gx=rr.randrange(W); d.line([gx,y+hgt//2,gx+rr.randint(3,9),y+hgt//2],fill=DECK[1] if row%2==0 else DECK[0])
        y+=hgt; row+=1; hgt=min(9,hgt+ (1 if row%2==0 else 0))
    # warm sunset glow on far planks
    return img

def rail(img,top=150,x_ranges=((0,384),)):
    d=ImageDraw.Draw(img)
    posts=list(range(6,W,44))
    for x in posts:
        d.rectangle([x,top-20,x+4,top],fill=DECK[1]); d.line([x,top-20,x,top],fill=DECK[3]); d.line([x+4,top-20,x+4,top],fill=DECK[0])
        d.rectangle([x-1,top-21,x+5,top-20],fill=DECK[2]); d.line([x-1,top-22,x+5,top-22],fill=OUT)
        d.line([x-1,top-21,x-1,top],fill=OUT); d.line([x+5,top-21,x+5,top],fill=OUT)
    for a,b in zip(posts,posts[1:]):
        for yy,sg in ((top-16,5),(top-8,3)):
            pts=[(x,yy+int(sg*4*((x-a)/(b-a))*(1-(x-a)/(b-a)))) for x in range(a+5,b)]
            d.line(pts,fill=(196,160,100)); d.line([(x,y+1) for x,y in pts],fill=(110,80,50))

def crates(img,x,y):
    d=ImageDraw.Draw(img)
    def crate(cx,cy,w,h):
        d.rectangle([cx,cy,cx+w,cy+h],fill=DECK[2]); d.rectangle([cx,cy,cx+w,cy+h],outline=OUT)
        d.line([cx+1,cy+1,cx+w-1,cy+1],fill=DECK[4]); d.line([cx+1,cy+h-1,cx+w-1,cy+h-1],fill=DECK[0])
        d.line([cx+2,cy+2,cx+w-2,cy+h-2],fill=DECK[1]); d.line([cx+1,cy+h//2,cx+w-1,cy+h//2],fill=DECK[1])
    crate(x,y-16,18,16); crate(x+18,y-12,14,12); crate(x+4,y-28,13,12)
    # baskets of açaí
    d.ellipse([x+36,y-10,x+48,y],fill=(150,110,50)); d.ellipse([x+36,y-10,x+48,y],outline=OUT)
    for i in range(37,48,2): d.point((i,y-9),fill=(70,20,60)); d.point((i+1,y-8),fill=(110,40,90))
    for i in range(38,47,3): d.line([i+x-36+36-36,y-6,i+x-36+36-36,y-2],fill=(110,80,36))
    # banana bunch
def arena(no_deck=False):
    im=scene()
    boat(im,6,126); boat(im,196,120,False)
    market(im)
    # pilings in water left
    d=ImageDraw.Draw(im)
    for x in (2,22,90,110,128):
        d.rectangle([x,118,x+4,150],fill=DECK[1]); d.line([x,118,x,150],fill=DECK[3]); d.line([x+4,118,x+4,150],fill=OUT)
        d.line([x,117,x+4,117],fill=OUT); d.line([x,140,x+4,140],fill=(30,80,90))
    lamp(im,62,150,74); lamp(im,250,150,80)
    bandeirolas(im,2,-4,200,14,0); bandeirolas(im,0,180,392,12,3); bandeirolas(im,24,250,390,8,5)
    if not no_deck:
        rail(im); deck(im)
    return im
