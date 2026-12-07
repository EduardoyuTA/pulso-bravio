"""Anima os lutadores desenhados pelo Eduardo (folha em fundo magenta) por recorte:
braço da frente e perna da frente viram camadas que giram/esticam sobre o corpo.
Gera folhas de quadros + caixas de golpe/corpo em JSON."""
import numpy as np, json, sys
from PIL import Image, ImageDraw, ImageFilter

SRC='/mnt/user-data/uploads/ec4510d2-Quarteto_de_lutadores_em_pixel_art-1.png'
SC=0.52
FW,FH=460,360          # frame size after scaling
AX,AY=200,345          # anchor (feet centre) inside frame

CH={
 'iris':dict(x0=32,x1=470,anchor=(235,634),waist=300,
   arm=[(292,168),(340,150),(408,155),(410,222),(360,282),(318,282),(292,250)],
   arm_piv=(300,190),fist_cut=342,
   chest=[(285,175),(330,175),(330,270),(285,270)],chest_col=(38,30,38),
   leg=[(238,318),(335,318),(392,400),(405,500),(445,560),(440,640),(312,640),(318,560),(285,480),(248,420),(238,360)],
   leg_piv=(285,340),hole_col=(44,36,42)),
 'breu':dict(x0=586,x1=1020,anchor=(225,634),waist=300,
   arm=[(300,118),(352,130),(412,140),(418,286),(330,296),(298,262),(296,170)],
   arm_piv=(305,150),fist_cut=342,
   chest=[(280,130),(330,130),(330,280),(280,280)],chest_col=(92,28,40),
   leg=[(238,312),(330,300),(380,400),(398,470),(420,560),(425,640),(282,640),(286,520),(250,430),(234,360)],
   leg_piv=(285,330),hole_col=(150,120,84)),
}

def load():
    im=np.array(Image.open(SRC).convert('RGB')).astype(int)
    r,g,b=im[...,0],im[...,1],im[...,2]
    mag=(r>150)&(b>150)&(g<110)&(np.abs(r-b)<90)
    a=np.where(mag,0,255).astype(np.uint8)
    out=np.dstack([im.astype(np.uint8),a])
    # despill: pixels bordering transparency that are pinkish -> darken
    img=Image.fromarray(out,'RGBA')
    return img

def polymask(size,pts):
    m=Image.new('L',size,0); ImageDraw.Draw(m).polygon(pts,fill=255); return m

def split_layers(full,c):
    sp=full.crop((c['x0'],50,c['x1'],690))
    W,H=sp.size
    am=polymask((W,H),c['arm']); lm=polymask((W,H),c['leg'])
    alpha=sp.getchannel('A')
    def layer(m):
        L=Image.new('RGBA',(W,H),(0,0,0,0)); L.paste(sp,(0,0),Image.fromarray(np.minimum(np.array(m),np.array(alpha))))
        return L
    arm=layer(am); leg=layer(lm)
    base=sp.copy(); ba=np.array(base)
    ba[np.array(am)>0,3]=0; ba[np.array(lm)>0,3]=0
    base=Image.fromarray(ba)
    # fill holes: chest patch behind arm, crotch/hip patch behind leg
    d=ImageDraw.Draw(base)
    chest=np.array(polymask((W,H),c['chest']))>0
    hole=chest&(np.array(am)>0)&(np.array(alpha)>0)
    ba=np.array(base)
    ys,xs=np.nonzero(hole)
    for y in sorted(set(ys.tolist())):
        row=xs[ys==y]
        x0=row.min()-1
        while x0>0 and ba[y,x0,3]==0: x0-=1
        src=ba[y,max(0,x0-6):x0+1].copy()
        if len(src)==0 or src[...,3].max()==0: continue
        for i,x in enumerate(sorted(row.tolist())):
            ba[y,x]=src[-1-((i//2)%len(src))] if False else src[(len(src)-1-(i%len(src)))]
            ba[y,x,3]=255
    hip=np.array(polymask((W,H),[(c['leg'][0][0]-5,c['leg'][0][1]),(c['leg'][1][0],c['leg'][1][1]),(c['leg_piv'][0]+25,c['leg_piv'][1]+40),(c['leg_piv'][0]-30,c['leg_piv'][1]+40)]))>0
    hole2=hip&(np.array(lm)>0)&(np.array(alpha)>0)
    ba[hole2,:3]=c['hole_col']; ba[hole2,3]=255
    region=np.array(lm.filter(ImageFilter.MaxFilter(25)))>0
    al=Image.fromarray(ba[...,3]).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    al=np.array(al)
    ba[...,3]=np.where(region,np.minimum(ba[...,3],al),ba[...,3])
    base=Image.fromarray(ba)
    return base,arm,leg

def rot_about(img,deg,piv):
    if deg==0: return img
    return img.rotate(deg,resample=Image.NEAREST,center=piv)

def stretch_arm(arm,piv,cut,s):
    if s==1: return arm
    W,H=arm.size
    out=Image.new('RGBA',(W*2,H),(0,0,0,0))
    px=piv[0]
    left=arm.crop((0,0,px,H)); out.alpha_composite(left,(0,0))
    mid=arm.crop((px,0,cut,H)); nw=max(1,int(round((cut-px)*s)))
    out.alpha_composite(mid.resize((nw,H),Image.NEAREST),(px,0))
    fist=arm.crop((cut,0,W,H)); out.alpha_composite(fist,(px+nw,0))
    return out

def squash_lower(img,waist,ky,ay):
    W,H=img.size
    up=img.crop((0,0,W,waist)); lo=img.crop((0,waist,W,ay+2))
    nh=max(1,int(round((ay+2-waist)*ky)))
    lo=lo.resize((W,nh),Image.NEAREST)
    out=Image.new('RGBA',(W,H),(0,0,0,0)); dy=(ay+2-waist)-nh
    out.alpha_composite(up,(0,dy)); out.alpha_composite(lo,(0,ay+2-nh))
    return out,dy

PAD=400
def padI(img):
    W,H=img.size; o=Image.new('RGBA',(W+2*PAD,H+2*PAD),(0,0,0,0)); o.alpha_composite(img,(PAD,PAD)); return o
def frame(c,L,p):
    base,arm,leg=[padI(x) for x in L]
    W,H=base.size
    ax,ay=c['anchor']; ax+=PAD; ay+=PAD
    waist=c['waist']+PAD
    ky=p.get('ky',1.0); bob=p.get('bob',0)
    lp=(c['leg_piv'][0]+PAD,c['leg_piv'][1]+PAD); apv=(c['arm_piv'][0]+PAD,c['arm_piv'][1]+PAD)
    legL=rot_about(leg,p.get('leg',0),lp)
    body=base; legI=legL; dy=0
    if ky!=1.0:
        body,dy=squash_lower(base,waist,ky,ay)
        if p.get('leg',0)==0:
            legI,_=squash_lower(leg,waist,ky,ay)
        else:
            legI=Image.new('RGBA',(W,H),(0,0,0,0)); legI.alpha_composite(legL,(0,dy))
    if bob:
        b2=Image.new('RGBA',(W,H),(0,0,0,0)); up=body.crop((0,0,W,waist)); lo=body.crop((0,waist,W,H))
        b2.alpha_composite(lo,(0,waist)); b2.alpha_composite(up,(0,bob)); body=b2
    dy+=bob
    armI=stretch_arm(arm,apv,c['fist_cut']+PAD,p.get('ast',1.0)).crop((0,0,W,H))
    armI=rot_about(armI,p.get('arm',0),apv)
    big=Image.new('RGBA',(W,H),(0,0,0,0))
    big.alpha_composite(body); big.alpha_composite(legI)
    a2=Image.new('RGBA',(W,H),(0,0,0,0)); a2.alpha_composite(armI,(0,dy)); big.alpha_composite(a2)
    am=a2.getchannel('A'); lm=legI.getchannel('A')
    A=(ax,ay); rot=p.get('rot',0)
    if rot:
        big=big.rotate(rot,resample=Image.NEAREST,center=A)
        am=am.rotate(rot,resample=Image.NEAREST,center=A); lm=lm.rotate(rot,resample=Image.NEAREST,center=A)
    sx,sy=p.get('dx',0),p.get('dy',0)
    S=SC; bw,bh=big.size
    small=big.resize((int(bw*S),int(bh*S)),Image.BOX)
    amS=am.resize(small.size,Image.BOX); lmS=lm.resize(small.size,Image.BOX)
    ox=int(round(AX-A[0]*S+sx)); oy=int(round(AY-A[1]*S+sy))
    fr=Image.new('RGBA',(FW,FH),(0,0,0,0)); fr.paste(small,(ox,oy),small)
    def bbox(m,thr=128):
        a=np.array(m)>thr
        if not a.any(): return None
        ys,xs=np.nonzero(a)
        return [int(xs.min()+ox-AX),int(xs.max()+ox-AX),int(AY-(ys.max()+oy)),int(AY-(ys.min()+oy))]
    fa=np.array(fr); fa[...,3]=np.where(fa[...,3]>110,255,0); fr=Image.fromarray(fa)
    a3=fa[...,3]>0; ys,xs=np.nonzero(a3)
    bb=[int(xs.min()-AX),int(xs.max()-AX),int(AY-ys.max()),int(AY-ys.min())]
    info={'body':bb,'arm':bbox(amS),'leg':bbox(lmS)}
    return fr,info

def poses():
    P={}
    for i,b in enumerate((0,3,5,3)): P[f'idle{i}']=dict(bob=b)
    for i,(lg,b) in enumerate(((10,2),(0,5),(-10,2),(0,5))): P[f'walk{i}']=dict(leg=lg,bob=b)
    P['crouch']=dict(ky=0.5)
    P['jump']=dict(ky=0.72,leg=35)
    P['jumpk']=dict(ky=0.8,leg=80,rot=-6)
    P['punch0']=dict(arm=14,ast=0.85,bob=3)
    P['punch1']=dict(arm=-4,ast=3.0,dx=10,rot=-5)
    P['kick0']=dict(leg=40)
    P['kick1']=dict(leg=92,rot=12,dx=-6)
    P['ckick0']=dict(ky=0.5,leg=40)
    P['ckick1']=dict(ky=0.5,leg=78,dx=4)
    P['cpunch1']=dict(ky=0.5,arm=-4,ast=2.8,dx=6)
    P['block']=dict(arm=28,dx=-6,rot=6)
    P['cblock']=dict(ky=0.5,arm=28,dx=-4)
    P['hit']=dict(rot=10,dx=-10,bob=3)
    P['hit2']=dict(rot=16,dx=-16,bob=5)
    P['fall']=dict(rot=50,dx=110,dy=-40)
    P['ko']=dict(rot=90,dx=205,dy=-10)
    P['win']=dict(arm=88,ast=1.1,bob=0)
    P['spec0']=dict(arm=22,ast=0.8,rot=6,dx=-8,bob=4)
    P['spec1']=dict(arm=-2,ast=3.0,rot=-8,dx=16)
    return P

def build(out):
    import os; os.makedirs(out,exist_ok=True)
    full=load(); meta={'fw':FW,'fh':FH,'ax':AX,'ay':AY,'chars':{}}
    P=poses()
    for n,c in CH.items():
        L=split_layers(full,c)
        keys=list(P); sheet=Image.new('RGBA',(FW*len(keys),FH),(0,0,0,0)); infos={}
        for i,k in enumerate(keys):
            fr,info=frame(c,L,P[k]); sheet.alpha_composite(fr,(i*FW,0)); infos[k]=info
        sheet.save(f'{out}/{n}.png',optimize=True)
        meta['chars'][n]={'keys':keys,'info':infos}
    json.dump(meta,open(f'{out}/sprites.json','w'))
    return meta

if __name__=='__main__':
    out=sys.argv[1] if len(sys.argv)>1 else '/tmp/pb/assets2'
    meta=build(out)
    for n in CH:
        s=Image.open(f'{out}/{n}.png'); ks=meta['chars'][n]['keys']
        cols=8; rows=(len(ks)+cols-1)//cols
        c=Image.new('RGBA',(FW*cols,FH*rows),(60,50,80,255)); d=ImageDraw.Draw(c)
        for i,k in enumerate(ks):
            X,Y=(i%cols)*FW,(i//cols)*FH
            c.alpha_composite(s.crop((i*FW,0,i*FW+FW,FH)),(X,Y)); d.text((X+4,Y+2),k,fill=(255,255,255))
            d.line([(X+AX-5,Y+AY),(X+AX+5,Y+AY)],fill=(0,255,0))
        c.convert('RGB').save(f'/tmp/pb/prev2_{n}.png')

# ---- exporta folhas no MESMO formato pedido ao Eduardo (para testar o importador) ----
ANIMS={'parado':['idle0','idle1','idle2','idle3'],'andar':['walk0','walk1','walk2','walk3'],'agachar':['crouch'],
 'pular':['jump'],'soco_fraco':['punch0','punch1','punch0'],'soco_forte':['spec0','punch1','punch0'],
 'chute_fraco':['kick0','kick1','kick0'],'chute_forte':['kick0','kick1','kick1','kick0'],
 'soco_agachado':['crouch','cpunch1','crouch'],'chute_agachado':['ckick0','ckick1','ckick0'],
 'soco_no_ar':['punch1'],'chute_no_ar':['jumpk'],'especial':['spec0','spec1','spec1'],
 'defesa':['block'],'defesa_agachado':['cblock'],'levar_golpe':['hit','hit2'],
 'nocaute':['hit2','fall','ko'],'levantar':['crouch'],'vitoria':['win','idle0']}
def export_sheets(out):
    global SC,FW,FH,AX,AY
    SC,FW,FH,AX,AY=1.0,1000,760,420,700
    import os; os.makedirs(out,exist_ok=True)
    full=load(); P=poses()
    for n,c in CH.items():
        L=split_layers(full,c); cache={}
        for an,keys in ANIMS.items():
            frs=[]
            for k in keys:
                if k not in cache:
                    p=dict(P[k]); p.pop('dx',None); p.pop('dy',None)
                    if k in ('fall','ko'): p['dx']=0 if k=='fall' else 300
                    fr,_=frame(c,L,p); cache[k]=fr.crop(fr.getbbox())
                frs.append(cache[k])
            W=sum(f.width for f in frs)+60*(len(frs)+1); Hh=max(f.height for f in frs)+120
            sh=Image.new('RGB',(W,Hh),(255,0,255)); x=60
            for f in frs: sh.paste(f,(x,Hh-60-f.height),f); x+=f.width+60
            sh.save(f'{out}/{n}_{an}.png')
