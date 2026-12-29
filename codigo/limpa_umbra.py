"""Limpa as folhas originais da Umbra: alfa 0/255, sem ciscos, pés na linha do elenco, mesma cor em todas.
Uso: python3 codigo/limpa_umbra.py <pasta original> artes/Pulso-Bravio-Artes/Umbra (precisa de numpy, scipy e Pillow)."""
import json,os,shutil,sys
import numpy as np
from PIL import Image
from scipy import ndimage as N
SRC,DST=sys.argv[1:3]
W,H=384,320; CHAO,AR=289,254
j=json.load(open(SRC+'/animacoes.json',encoding='utf8'))
load=lambda n:np.array(Image.open(f'{SRC}/folhas/{n}.png').convert('RGBA'))
def cells(a):return [a[:,i*W:i*W+W].copy() for i in range(a.shape[1]//W)]
def glow(c):
    r,g,b=[c[...,k].astype(int) for k in range(3)]
    return ((g>r+35)&(b>r+25))|((r>g+70)&(b>g+70)&(r>150))|((r>235)&(g>235)&(b>235))
def clean(c,thr=128,keep=12):
    m=c[...,3]>=thr; l,n=N.label(m,np.ones((3,3)))
    if n:
        s=N.sum(m,l,range(1,n+1)); gl=N.sum(glow(c)&m,l,range(1,n+1))
        for i in range(n):
            if s[i]<keep or (s[i]<400 and gl[i]<s[i]*.3 and s[i]<s.max()*.05): m[l==i+1]=False
    c[...,3]=np.where(m,255,0); c[~m]=0; return c
def corpo(c):   # corpo = maior parte sem o brilho dos efeitos
    m=(c[...,3]>0)&~glow(c); l,n=N.label(m,np.ones((3,3))); s=N.sum(m,l,range(1,n+1)); return l==1+int(np.argmax(s))
# folhas de movimento vieram mais escuras que as de golpe: iguala por quantil, canal a canal
ESC=['parado','andar','pular','agachar','defesa-em-pe','defesa-agachada']
def px(ns,first=None):
    o=[]
    for n in ns:
        for c in cells(load(n))[:first]: c=clean(c); o.append(c[(c[...,3]>0)&~glow(c)][:,:3])
    return np.concatenate(o)
q=np.linspace(0,1,65); A=px(['parado']); B=px(['soco-fraco','chute-fraco'],1)
lut=[np.interp(np.arange(256),np.maximum.accumulate(np.quantile(A[:,k],q)+np.arange(65)*1e-4),np.quantile(B[:,k],q)) for k in range(3)]
def cor(c):
    for k in range(3): c[...,k]=np.where(c[...,3]>0,np.rint(lut[k][c[...,k]]),0).astype(np.uint8)
    return c
NOAR={'soco-aereo':(0,1,2),'chute-aereo':(0,1,2),'pular':(0,1,2),'nocaute':(1,),'especial-2':(2,),'supergolpe':tuple(range(3,10))}
os.makedirs(DST+'/folhas',exist_ok=True); os.makedirs(DST+'/efeitos',exist_ok=True)
for n,a in j['animacoes'].items():
    cs=[clean(c,64 if n=='efeito-especial' else 128) if n!='efeito-especial' else c for c in cells(load(n))]
    if n=='efeito-especial':
        for c in cs:
            m=c[...,3]>=24;l,k=N.label(m,np.ones((3,3)));s=N.sum(m,l,range(1,k+1))
            for i in range(k):
                if s[i]<8:m[l==i+1]=False
            c[~m]=0; c[...,3][c[...,3]>=224]=255
            # centra o orbe na célula (o jogo desenha o efeito pelo centro)
        out=cs; shift=[]
    else:
        out=[];shift=[]
        base=[]
        for i,c in enumerate(cs):
            if n in ESC or (n=='levantar' and i==1): c=cor(c)
            ys=np.nonzero(corpo(c))[0]; base.append(int(ys.max()))
            out.append(c)
        ar=NOAR.get(n,())
        med=int(np.median([base[i] for i in ar])) if ar else 0
        for i,c in enumerate(out):
            d=(AR-med) if i in ar else CHAO-base[i]
            if n=='nocaute' and i==1: d=-8
            if n=='especial-2' and i==1: d=10
            if n=='chute-aereo': d=0
            s=np.zeros_like(c)
            if d<0: s[:d]=c[-d:]
            elif d>0: s[d:]=c[:-d]
            else: s=c
            # nada abaixo do chão, a não ser no ar
            out[i]=s; shift.append(d)
    im=Image.fromarray(np.concatenate(out,1))
    if n=='efeito-especial': im.save(DST+'/efeitos/efeito-especial.png',optimize=True); a['folha']='efeitos/efeito-especial.png'
    else: im.save(f'{DST}/folhas/{n}.png',optimize=True)
    qd=DST+('/efeitos/quadros' if n=='efeito-especial' else '/quadros/'+n); os.makedirs(qd,exist_ok=True)
    for i,c in enumerate(out): Image.fromarray(c).save(f'{qd}/{i+1:02}.png',optimize=True)
    if n=='efeito-especial': a['arquivos']=[f'efeitos/quadros/{i+1:02}.png' for i in range(4)]
    print(n,'base',base if shift else '','desloc',shift)
an=j['animacoes'];an['efeito-especial']['nome']='Orbe do Vazio';an['especial']['nome']='Orbe do Vazio';an['especial-2']['nome']='Passagem Sombria';an['supergolpe']['nome']='Eclipse Total'
json.dump(j,open(DST+'/animacoes.json','w',encoding='utf8'),ensure_ascii=False,indent=2)
