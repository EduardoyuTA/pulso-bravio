import numpy as np
from PIL import Image, ImageDraw
from lib import *
from pal import *
import bg
from font import draw_text, text_mask
from sprites import iris_sprite, breu_sprite
from busts import iris_bust, breu_bust
from ui import portrait, small_portrait, frame
from logo import logo
W,H=384,216
GOLDT=[(255,250,200),(255,226,110),(255,196,60),(240,150,40)]
WHITET=[(255,255,255),(240,236,226),(214,208,200)]
CYANT=[(220,255,250),(120,240,226),(50,200,190)]
ORGT=[(255,230,170),(255,180,80),(240,120,40)]

def shadow(img,cx,y,rx):
    a=np.array(img)
    for yy in range(y-2,y+3):
        for xx in range(cx-rx,cx+rx+1):
            if ((xx-cx)/rx)**2+((yy-y)/2.6)**2<=1 and 0<=xx<W:
                if (xx+yy)%2==0 or abs(xx-cx)<rx*0.7: a[yy,xx,:3]=(a[yy,xx,:3]*0.55).astype(np.uint8)
    img.paste(Image.fromarray(a))

def bar(img,x,y,w,frac,flip=False):
    d=ImageDraw.Draw(img); h=8
    d.rectangle([x-2,y-2,x+w+1,y+h+1],fill=OUT)
    d.rectangle([x-1,y-1,x+w,y+h],outline=(120,90,60))
    d.rectangle([x,y,x+w-1,y+h-1],fill=(84,12,32))
    d.line([x,y+h-1,x+w-1,y+h-1],fill=(60,8,24)); d.line([x,y,x+w-1,y],fill=(110,26,44))
    fw=int(round(w*frac))
    x0=x+w-fw if not flip else x  # P1 bar anchored to the timer side
    x0= x+(w-fw) if not flip else x
    if fw>0:
        x1=x0+fw-1
        cols=[(255,246,180),(255,226,90),(255,206,50),(250,184,40),(240,160,30),(220,130,24),(190,100,20),(150,72,16)]
        for i,c in enumerate(cols): d.line([x0,y+i,x1,y+i],fill=c)
        for xx in range(x0+3,x1,6): d.point((xx,y+1),fill=(255,255,230))
        d.line([x0,y,x0,y+h-1],fill=OUT) if not flip else d.line([x1,y,x1,y+h-1],fill=OUT)
    # segment ticks
    for xx in range(x+10,x+w,10): d.point((xx,y+h-2),fill=OUT)

def roundmark(img,x,y,on=False):
    d=ImageDraw.Draw(img)
    d.polygon([(x+3,y-1),(x+7,y+3),(x+3,y+7),(x-1,y+3)],fill=OUT)
    d.polygon([(x+3,y),(x+6,y+3),(x+3,y+6),(x,y+3)],fill=(255,210,60) if on else (60,50,70))
    d.point((x+3,y+2),fill=(255,250,200) if on else (100,90,110))

def hud(img):
    d=ImageDraw.Draw(img)
    # timer
    tx=W//2-17
    d.polygon([(tx,3),(tx+34,3),(tx+38,8),(tx+38,26),(tx+34,31),(tx,31),(tx-4,26),(tx-4,8)],fill=OUT)
    d.polygon([(tx+1,5),(tx+33,5),(tx+36,9),(tx+36,25),(tx+33,29),(tx+1,29),(tx-2,25),(tx-2,9)],fill=(30,22,44))
    d.line([(tx+1,5),(tx+33,5),(tx+36,9)],fill=(255,206,60)); d.line([(tx-2,25),(tx+1,29),(tx+33,29),(tx+36,25)],fill=(190,110,30))
    d.line([(tx-2,9),(tx+1,5)],fill=(255,206,60)); d.line([(tx+36,9),(tx+36,25)],fill=(220,150,40)); d.line([(tx-2,9),(tx-2,25)],fill=(220,150,40))
    draw_text(img,'86',W//2+1,6,GOLDT,sc=2,align='c',sp=2)
    for side in (0,1):
        flip=side==1
        # panel plate
        px=4 if not flip else W-4-28
        frame(img,px,4,26,26,(40,220,200) if not flip else (255,130,30),thick=2,bg=(40,30,60))
        sp=small_portrait('iris' if not flip else 'breu')
        if flip: sp=sp.transpose(Image.FLIP_LEFT_RIGHT)
        img.alpha_composite(sp,(px+2,px and 6 or 6))
        bw=132
        bx=34 if not flip else W-34-bw
        bar(img,bx,16,bw,1.0 if not flip else 0.70,flip=flip)
        name='ÍRIS' if not flip else 'BREU'
        if not flip: draw_text(img,name,bx,4,WHITET)
        else: draw_text(img,name,bx+bw,4,WHITET,align='r')
        # round markers near timer side
        mx=[bx+bw-20,bx+bw-10] if not flip else [bx+2,bx+12]
        for m in mx: roundmark(img,m,27)

def fight():
    img=bg.arena(); bg.crates(img,330,150)
    ground=204
    shadow(img,112,ground,30); shadow(img,290,ground,36)
    I=iris_sprite(); B=breu_sprite().transpose(Image.FLIP_LEFT_RIGHT)
    img.alpha_composite(I,(66,ground-104))
    img.alpha_composite(B,(234,ground-123))
    hud(img)
    return img

def darken(img,f=0.45,dither=True):
    a=np.array(img).astype(float)
    tint=np.array([30,16,50],float)
    a[...,:3]=a[...,:3]*f+tint*(1-f)*0.6
    if dither:
        yy,xx=np.mgrid[0:a.shape[0],0:a.shape[1]]
        m=((yy+xx)%2==0)&((yy%2)==0)
        a[m,:3]*=0.85
    return Image.fromarray(a.clip(0,255).astype(np.uint8))

def title():
    img=bg.arena()
    # vignette-ish darker sides
    a=np.array(img).astype(float)
    for x in range(W):
        t=min(x,W-1-x)/(W/2); f=0.55+0.45*min(1,t*1.6)
        a[:,x,:3]*=f
    img=Image.fromarray(a.clip(0,255).astype(np.uint8))
    # heartbeat line behind logo
    d=ImageDraw.Draw(img)
    yb=56; pts=[(0,yb),(120,yb),(130,yb-4),(138,yb+6),(148,yb-30),(160,yb+26),(170,yb-8),(178,yb),(250,yb),(258,yb-10),(266,yb+12),(274,yb),(W,yb)]
    for o,c in ((1,OUT),(0,(80,240,220))): d.line([(x,y+o) for x,y in pts],fill=c,width=2)
    L=logo(5)
    img.alpha_composite(L,((W-L.width)//2,6))
    Ib=iris_bust(); Bb=breu_bust().transpose(Image.FLIP_LEFT_RIGHT)
    img.alpha_composite(Ib,(-30,H-200+4))
    img.alpha_composite(Bb,(W-176+40,H-200+4))
    # menu
    cy=124
    d=ImageDraw.Draw(img)
    # selected plate
    def plate(x0,x1,y0,y1,fill,edge):
        d.polygon([(x0+4,y0),(x1-4,y0),(x1,y0+4),(x1,y1-4),(x1-4,y1),(x0+4,y1),(x0,y1-4),(x0,y0+4)],fill=OUT)
        d.polygon([(x0+5,y0+1),(x1-5,y0+1),(x1-1,y0+5),(x1-1,y1-5),(x1-5,y1-1),(x0+5,y1-1),(x0+1,y1-5),(x0+1,y0+5)],fill=edge)
        d.polygon([(x0+6,y0+3),(x1-6,y0+3),(x1-3,y0+6),(x1-3,y1-6),(x1-6,y1-3),(x0+6,y1-3),(x0+3,y1-6),(x0+3,y0+6)],fill=fill)
    plate(W//2-34,W//2+34,cy,cy+20,(40,20,40),(255,196,60))
    draw_text(img,'LUTAR',W//2,cy+4,GOLDT,align='c',sc=1)
    # arcade arrows
    for s in (-1,1):
        bx=W//2+s*44
        for k in range(2):
            x=bx+s*k*7
            pts=[(x-s*3,cy+4),(x+s*2,cy+10),(x-s*3,cy+16),(x-s*0,cy+16),(x+s*5,cy+10),(x,cy+4)]
            d.polygon(pts,fill=(255,210,60)); d.line(pts+[pts[0]],fill=OUT)
    plate(W//2-30,W//2+30,cy+26,cy+42,(26,20,40),(90,80,110))
    draw_text(img,'OPÇÕES',W//2,cy+28,[(200,196,210),(170,164,186)],align='c')
    draw_text(img,'© 2026 PULSO BRAVIO',W//2,H-11,[(220,210,230),(180,170,200)],align='c',bold=False,shadow=False)
    return img

def select():
    base=bg.arena()
    img=darken(base,0.38).convert('RGBA')
    d=ImageDraw.Draw(img)
    # title band
    draw_text(img,'SELEÇÃO DE PERSONAGEM',W//2,5,GOLDT,align='c')
    d.line([W//2-96,19,W//2+96,19],fill=(40,220,200)); d.line([W//2-96,20,W//2+96,20],fill=OUT)
    for s in (-1,1):
        x=W//2+s*100; d.polygon([(x,16),(x+s*4,19),(x,22),(x-s*4,19)],fill=(255,196,60))
    # side busts (waist up)
    Ib=iris_bust(); Bb=breu_bust().transpose(Image.FLIP_LEFT_RIGHT)
    img.alpha_composite(Ib,(-10,H-200-14))
    img.alpha_composite(Bb,(W-176+16,H-200-14))
    # name plates
    def nameplate(cx,name,col,ramp):
        x0,x1,y0,y1=cx-46,cx+46,H-26,H-6
        d.polygon([(x0+8,y0),(x1,y0),(x1-8,y1),(x0,y1)],fill=OUT)
        d.polygon([(x0+9,y0+1),(x1-2,y0+1),(x1-9,y1-1),(x0+2,y1-1)],fill=col)
        d.polygon([(x0+11,y0+3),(x1-5,y0+3),(x1-11,y1-3),(x0+5,y1-3)],fill=(28,18,38))
        draw_text(img,name,cx,y0+2,ramp,align='c',sc=1)
    nameplate(62,'ÍRIS',(40,220,200),CYANT)
    nameplate(W-62,'BREU',(255,130,30),ORGT)
    # grid 2x2
    cs=56; gap=6; gx=W//2-cs-gap//2; gy=36
    whos=[['iris','breu'],['vio','red']]
    for r in range(2):
        for c in range(2):
            x=gx+c*(cs+gap); y=gy+r*(cs+gap); who=whos[r][c]
            col={'iris':(40,220,200),'breu':(255,130,30)}.get(who,(96,86,120))
            d.rectangle([x-3,y-3,x+cs+2,y+cs+2],fill=OUT)
            inner=Image.new('RGBA',(cs,cs),(0,0,0,0))
            # cell bg: sunset gradient bands
            ia=np.array(inner)
            bands=[(70,36,100),(98,44,112),(136,52,116),(176,62,108)] if who in('iris','breu') else [(40,34,62),(50,40,74),(60,46,84),(70,52,94)]
            for yy in range(cs): ia[yy,:,:3]=bands[min(3,yy*4//cs)]; ia[yy,:,3]=255
            inner=Image.fromarray(ia); inner.alpha_composite(portrait(who,cs),(0,0))
            if who not in('iris','breu'):
                inner=Image.fromarray((np.array(inner).astype(float)*np.array([0.8,0.8,0.85,1])).astype(np.uint8))
            img.alpha_composite(inner,(x,y))
            t=3 if who in ('iris','breu') else 1
            for k in range(t): d.rectangle([x-1-k+1-1,y-1-k+1-1,x+cs+k-1+1,y+cs+k-1+1],outline=col)
            d.rectangle([x-3-t+2,y-3-t+2,x+cs+t,y+cs+t],outline=OUT)
            if who=='iris':
                d.rectangle([x-2,y-2,x+15,y+9],fill=col); d.rectangle([x-2,y-2,x+15,y+9],outline=OUT)
                draw_text(img,'1P',x+1,y-2,[(255,255,255),(220,255,250)],shadow=False)
            if who=='breu':
                d.rectangle([x+cs-22,y-2,x+cs+1,y+9],fill=col); d.rectangle([x+cs-22,y-2,x+cs+1,y+9],outline=OUT)
                draw_text(img,'CPU',x+cs-20,y-2,[(255,255,255),(255,236,200)],shadow=False)
    # VS hint under grid
    draw_text(img,'1P  VS  CPU',W//2,gy+2*cs+gap+12,[(255,255,255),(220,214,230)],align='c')
    draw_text(img,'CONFIRME COM SOCO',W//2,gy+2*cs+gap+26,[(170,160,190),(150,140,170)],align='c',bold=False,shadow=False)
    return img

if __name__=='__main__':
    import os; os.makedirs('/tmp/out',exist_ok=True)
    for n,f in (('luta',fight),('inicio',title),('selecao',select)):
        im=f(); up(im,5).save(f'/tmp/out/{n}.png'); up(im,3).save(f'/tmp/out/{n}_prev.png')
