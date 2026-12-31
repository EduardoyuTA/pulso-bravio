"""Acabamento mais realista de um quadro em alta definição. Chamado por realcar_sprites.py.

1. contorno preto e linhas internas viram sombra da cor vizinha
2. blocos de cor chapada viram degradê
3. volume: luz de cima, dobras mais escuras, brilho macio na pele
4. textura de pele e de tecido, presa aos pés do lutador para não tremer entre os quadros
Para mudar a força de tudo de uma vez, veja REALISMO em realcar_sprites.py.
"""
import numpy as np
from PIL import Image
from scipy import ndimage as nd

lum=lambda c:c@np.array([.299,.587,.114],np.float32)
ss=lambda x,p,q:np.clip((x-p)/(q-p),0,1)
G=lambda a,s:nd.gaussian_filter(a,s) if a.ndim==2 else np.stack([nd.gaussian_filter(a[...,i],s) for i in range(a.shape[2])],-1)
def guiado(I,p,r,eps):
    b=lambda a:nd.uniform_filter(a,2*r+1);mi,mp=b(I),b(p);a=(b(I*p)-mi*mp)/(b(I*I)-mi*mi+eps);return b(a)*I+b(mp-a*mi)
rng=np.random.RandomState(7);N=1024
def ruido(s): a=nd.gaussian_filter(rng.randn(N,N).astype(np.float32),s,mode='wrap');return a/a.std()
R1,R2,R3=ruido(.7),ruido(2.2),ruido(9)
yy,xx=np.mgrid[:N,:N];TR=(np.sin((xx+yy)*np.pi/2.0*.9)+np.sin((xx-yy)*np.pi/2*.45)*.6)*.7
def realismo(im,ax,ay,f=1.):
    """im: quadro RGBA em 2x; ax, ay: posição dos pés nele; f: força, de 0 a 1."""
    P=12;A=np.pad(np.array(im).astype(np.float32)/255,((P,P),(P,P),(0,0)));a=A[...,3];m=a>.5
    if not m.any():return im
    i=nd.distance_transform_edt(~m,return_indices=True)[1];o=A[...,:3][i[0],i[1]]
    d=nd.distance_transform_edt(m);L=lum(o)
    o0=o;br0=(o.min(-1)>.62)&m;ol=br0&~nd.binary_opening(br0,np.ones((9,9)))
    # 1 contorno preto e linhas internas viram sombra da cor vizinha
    cl=nd.grey_closing(L,size=(9,9));k=ss(cl-L,.04,.3);den=ss(L,.12,.3)
    w=(L>.16)*m+1e-3;viz=G(o*w[...,None],3.5)/G(w.astype(np.float32),3.5)[...,None]
    borda=ss(d,5,2)*ss(.3-L,0,.15);k=np.maximum(k*.55*(1-ss(o[...,2]-o[...,0],-.02,.08)*ss(d,4,7)),borda*.6)*f   # tatuagem azul não é linha
    o=o*(1-k[...,None])+viz*.62*k[...,None]
    # 2 blocos de cor viram degradê, detalhe fino volta em parte
    cor=o-lum(o)[...,None];L=lum(o);b=np.stack([guiado(L,o[...,q],5,.006) for q in range(3)],-1)
    b=np.stack([guiado(lum(b),b[...,q],7,.004) for q in range(3)],-1);o=b+(o-b)*(1-.6*f);o=o+(cor-(o-lum(o)[...,None]))*.85   # degradê na luz, sem misturar cores vizinhas
    # 3 volume: relevo do contorno + claro e escuro do desenho, luz vinda de cima
    h=np.sqrt(np.clip(d,0,34)/34)*14;h=G(h*m,3)+G(L,3)*9
    gy,gx=np.gradient(G(h,1.2));n=1/np.sqrt(gx*gx+gy*gy+1);ny=gy*n   # >0: superficie olha para cima
    sh=1+f*(.50*np.clip(ny,-.8,.8)+.16*(n-.8));occ=np.clip(G(L,9)-G(L,2),0,.3);sh-=f*occ*1.1
    r,g,bb=o[...,0],o[...,1],o[...,2];sat=(o.max(-1)-o.min(-1))/np.maximum(o.max(-1),.02)
    sk=ss(r,.25,.42)*ss(r-g,.03,.1)*ss(g-bb,.0,.05)*ss(sat,.85,.7);sk=G(sk,1.5)
    o=o*sh[...,None]
    # sombra da pele puxa para o vermelho; luz de cima da brilho macio
    o=o+(sk*np.clip(-ny,0,.6)*f)[...,None]*np.array([.05,-.01,-.015],np.float32)
    br=np.clip(ny-.25,0,1)*n*np.clip(L-.25,0,1);o=o+(br*f*(.12+.30*sk))[...,None]*np.array([1,.93,.85],np.float32)
    # 4 textura presa aos pes do lutador, para nao tremer entre quadros
    H,W=a.shape;Y=(np.arange(H)-P-ay+4*N)%N;X=(np.arange(W)-P-ax+4*N)%N;t=lambda z:z[np.ix_(Y,X)]
    L=lum(o);meio=ss(L,.04,.16)*ss(L,.92,.7);metal=ss(sat,.45,.7)*ss(o[...,0],.5,.7)*ss(o[...,1],.35,.55)*ss(o[...,2],.5,.3);tec=(1-sk)*meio*(1-G(metal,2))
    tx=sk*(t(R1)*.010+t(R2)*.012+t(R3)*.010)+tec*(t(TR)*.022+t(R1)*.016+t(R3)*.014)
    o=o*(1+tx*f*1.6)[...,None]
    # olhos e dentes: pontos claros pequenos no meio da pele guardam o desenho original
    pr=nd.binary_dilation(ol,iterations=3)&(G(sk,5)>.35);pr=G(pr.astype(np.float32),1.5)[...,None]*.85;o=o*(1-pr)+o0*pr
    out=np.concatenate([np.clip(o,0,1),a[...,None]],-1);out=(out*255+.5).astype(np.uint8);out[out[...,3]==0]=0
    return Image.fromarray(out[P:-P,P:-P])
