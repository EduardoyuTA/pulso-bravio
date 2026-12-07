"""Sprites animados de Pulso Bravio: esqueleto 2D + formas presas aos ossos,
com o mesmo sombreamento cel e paleta de sprites.py."""
import numpy as np, json, math
from PIL import Image, ImageDraw
from lib import *
from pal import *
from heads_small import iris_head, breu_head
LT=(1,-1)
FW,FH=200,150
AX,AY=100,142   # anchor (ground centre) inside a frame

V=lambda a:np.array(a,float)
def unit(v):
    L=np.hypot(*v); return v/(L or 1)
def perp(u): return np.array([-u[1],u[0]])

def ik(S,T,a,b,sgn):
    S=V(S);T=V(T); d=T-S; D=np.hypot(*d)
    D2=min(max(D,abs(a-b)+0.5),a+b-0.3)
    u=unit(d) if D>0 else np.array([1.0,0])
    T=S+u*D2
    ca=(a*a+D2*D2-b*b)/(2*a*D2); ang=math.acos(max(-1,min(1,ca)))*sgn
    r=np.array([u[0]*math.cos(ang)-u[1]*math.sin(ang),u[0]*math.sin(ang)+u[1]*math.cos(ang)])
    return S+r*a,T

class Rig:
    """base: joints in sprite coords. bones: name->(j0,j1). shapes are in base coords."""
    def __init__(s,base,anchor,limbs):
        s.base={k:V(v) for k,v in base.items()}; s.anchor=V(anchor); s.limbs=limbs
        s.len={}; s.sgn={}
        for name,(r,m,e) in limbs.items():
            S,M_,E=s.base[r],s.base[m],s.base[e]
            s.len[name]=(np.hypot(*(M_-S)),np.hypot(*(E-M_)))
            c=(E-S)[0]*(M_-S)[1]-(E-S)[1]*(M_-S)[0]
            s.sgn[name]=-1 if c>0 else 1
    def solve(s,pose):
        """pose: dict with N,P (neck, pelvis) and end effectors, coords relative to anchor"""
        J={}
        b=s.base
        J['N']=V(pose['N'])+s.anchor; J['P']=V(pose['P'])+s.anchor
        # joints rigid to torso
        for k in b:
            if k in s.torso_rigid: J[k]=s.xf('N','P',b[k],J)
        for name,(r,m,e) in s.limbs.items():
            T=V(pose[e])+s.anchor if e in pose else J[r]+(b[e]-b[r])
            sg=pose.get('sg_'+name,s.sgn[name])
            M_,E=ik(J[r],T,*s.len[name],sg)
            J[m]=M_; J[e]=E
        J['hr']=pose.get('hr',0)
        return J
    def xf(s,j0,j1,p,J):
        A0,B0=s.base[j0],s.base[j1]; A1,B1=J[j0],J[j1]
        L0=np.hypot(*(B0-A0)); L1=np.hypot(*(B1-A1))
        u0=unit(B0-A0); v0=perp(u0); u1=unit(B1-A1); v1=perp(u1)
        d=V(p)-A0; la=d@u0; lp=d@v0
        if j0=='N': la=la*L1/(L0 or 1)
        return A1+u1*la+v1*lp

def render(rig,pose,draw_fn):
    J=rig.solve(pose)
    off=V((AX,AY))-rig.anchor
    sp=Sprite(FW,FH)
    def T(j0,j1,pts): return [tuple(rig.xf(j0,j1,p,J)+off) for p in pts]
    def j(k): return tuple(J[k]+off)
    def C(p,q,r0,r1=None):
        m,d=M(FW,FH); capsule(d,p,q,r0,r1); return arr(m)
    def Pg(pts):
        m,d=M(FW,FH); poly(d,pts); return arr(m)
    def E(c,rx,ry):
        m,d=M(FW,FH); ell(d,c[0],c[1],rx,ry); return arr(m)
    def Ln(pts):
        m,d=M(FW,FH); d.line([(round(x),round(y)) for x,y in pts],fill=255,width=1); return arr(m)
    draw_fn(sp,J,T,j,C,Pg,E,Ln,off)
    sp.outline()
    return sp.img()

def paste_head(sp,img,tl,rot=0):
    if rot: img=img.rotate(rot,expand=True)
    h=np.array(img); a=h[...,3]>0
    x,y=int(round(tl[0])),int(round(tl[1]))
    H,W=a.shape
    for yy in range(H):
        for xx in range(W):
            if a[yy,xx] and 0<=y+yy<FH and 0<=x+xx<FW: sp.buf[y+yy,x+xx]=h[yy,xx]

# ---------------------------------------------------------------- ÍRIS
IRIS_BASE=dict(N=(50,25),P=(45,55),hipF=(39,61),hipN=(47,61),kneeF=(29,80),footF=(20,96),
               kneeN=(63,75),footN=(66,96),shR=(50,30),elR=(56,44),handR=(64,28),
               shL=(56,30),elL=(67,40),handL=(79,29))
iris=Rig(IRIS_BASE,(45,104),{'legF':('hipF','kneeF','footF'),'legN':('hipN','kneeN','footN'),
                            'armR':('shR','elR','handR'),'armL':('shL','elL','handL')})
iris.torso_rigid={'hipF','hipN','shR','shL'}
IH=iris_head()
def iris_draw(sp,J,T,j,C,Pg,E,L,off):
    hr=J['hr']
    htl=V(j('N'))+V((-5,-20))
    def H(pts): return [tuple(V(p)-V((45,5))+htl) for p in pts]
    if hr==0:
        braid=np.zeros((FH,FW),bool)
        pts=H([(49,3),(44,1),(39,3),(35,8),(32,14),(30,20),(29,26),(28,32)])
        for i,(x,y) in enumerate(pts): braid|=E((x,y),3.2-i*0.15,3)
        sp.part(braid,HAIR_I,LT,k=1)
        sp.part(Pg(H([(47,2),(41,-1),(33,0),(27,-3),(23,0),(30,3),(38,4)])),ORG,LT,k=1)
        sp.part(Pg(H([(46,4),(39,7),(32,11),(25,10),(22,14),(30,15),(38,10)])),ORG,LT,k=1)
    # far leg
    sp.part(C(j('hipF'),j('kneeF'),7.5,6),BLK,LT,k=2)
    sp.part(C(j('kneeF'),j('footF'),6,4.5),BLK,LT,k=2)
    sp.part(Pg(T('kneeF','footF',[(16,94),(25,95),(26,99),(15,99)])),ORG,LT,k=1)
    sp.part(Pg(T('kneeF','footF',[(11,99),(26,98),(29,104),(10,104)])),TEAL,LT,k=1)
    sp.paint(L(T('kneeF','footF',[(10,104),(29,104)])),(230,226,214))
    # torso
    torso=Pg(T('N','P',[(44,27),(58,27),(60,34),(55,44),(51,54),(39,55),(38,44),(40,33)]))
    sp.part(torso,SK_I,LT,k=2)
    sp.paint(Pg(T('N','P',[(46,43),(52,43),(50,52),(45,52)]))&torso,SK_I[2])
    sp.paint(L(T('N','P',[(48,45),(47,51)])),SK_I[0])
    sp.part(Pg(T('N','P',[(43,27),(59,28),(59,35),(54,40),(41,41),(41,32)])),BLK,LT,k=1)
    sp.part(Pg(T('N','P',[(41,25),(52,25),(49,32),(49,42),(40,42),(38,33)])),TEAL,LT,k=2)
    sp.paint(L(T('N','P',[(50,26),(48,41)])),TEAL[3])
    sp.part(Pg(T('N','P',[(54,26),(59,27),(57,31)])),TEAL,LT,k=1)
    sp.part(Pg(T('N','P',[(38,52),(52,51),(53,57),(38,58)])),ORG,LT,k=1)
    # near leg
    sp.part(C(j('hipN'),j('kneeN'),8.5,6.5),BLK,LT,k=2)
    sp.part(C(j('kneeN'),j('footN'),6.5,4.5),BLK,LT,k=2)
    sp.part(Pg(T('kneeN','footN',[(61,94),(70,94),(71,98),(61,99)])),ORG,LT,k=1)
    sp.part(Pg(T('kneeN','footN',[(59,98),(73,97),(80,101),(80,104),(59,104)])),TEAL,LT,k=1)
    sp.paint(L(T('kneeN','footN',[(59,104),(80,104)])),(230,226,214))
    # sash tail (flows behind hip)
    sp.part(Pg(T('N','P',[(39,56),(43,57),(38,68),(33,66)])),ORG,LT,k=1)
    for a in ('R','L'):
        big=a=='L'
        sp.part(C(j('sh'+a),j('el'+a),4 if big else 3.5,3.5 if big else 3),SK_I,LT,k=1)
        sp.part(C(j('el'+a),j('hand'+a),3.5 if big else 3,3.5 if big else 3),SK_I,LT,k=1)
        e,h=V(j('el'+a)),V(j('hand'+a))
        sp.part(C(tuple(e+(h-e)*0.55),tuple(e+(h-e)*0.8),3.6,3.6),ORG,LT,k=1)
        sp.part(E(tuple(h),5.5 if big else 4.5,5 if big else 4.5),ORG,LT,k=2)
        sp.paint(E(tuple(h+V((1,-2))),1.2,1),ORG[3])
    if hr==0:
        paste_head(sp,IH,htl)
        sp.part(Pg(H([(46,4),(50,1),(51,5),(48,7)])),ORG,LT,k=1,hi=False)
    else:
        paste_head(sp,IH,htl+V((-14,10)),hr)

# ---------------------------------------------------------------- BREU
BREU_BASE=dict(N=(57,24),P=(57,71),hipF=(50,80),hipN=(62,80),kneeF=(34,98),footF=(27,114),
               kneeN=(80,96),footN=(86,113),shR=(47,34),elR=(58,56),handR=(71,28),
               shL=(70,33),elL=(84,52),handL=(93,27))
breu=Rig(BREU_BASE,(57,123),{'legF':('hipF','kneeF','footF'),'legN':('hipN','kneeN','footN'),
                            'armR':('shR','elR','handR'),'armL':('shL','elL','handL')})
breu.torso_rigid={'hipF','hipN','shR','shL'}
BH=breu_head()
def breu_draw(sp,J,T,j,C,Pg,E,L,off):
    hr=J['hr']
    htl=V(j('N'))+V((-6,-23))
    sp.part(C(j('hipF'),j('kneeF'),9,8),BEIGE,LT,k=2)
    sp.part(C(j('kneeF'),j('footF'),8,6),BEIGE,LT,k=2)
    sp.part(Pg(T('kneeF','footF',[(16,111),(34,110),(35,123),(13,123),(14,117)])),BOOT,LT,k=1)
    sp.part(Pg(T('N','P',[(56,15),(66,15),(78,30),(40,30)])),SK_B,LT,k=2,hi=False)
    torso=Pg(T('N','P',[(40,27),(72,27),(78,36),(74,54),(69,70),(45,71),(40,56),(37,38)]))
    sp.part(torso,SK_B,LT,k=3)
    sp.paint(L(T('N','P',[(50,42),(60,45),(70,42)])),SK_B[0]); sp.paint(L(T('N','P',[(60,34),(60,66)])),SK_B[0])
    for y in (50,56,62): sp.paint(L(T('N','P',[(54,y),(66,y)])),SK_B[0])
    sp.paint(Pg(T('N','P',[(62,36),(70,36),(70,41),(62,43)]))&torso,SK_B[2])
    sp.part(Pg(T('N','P',[(38,27),(52,27),(52,40),(48,58),(49,70),(42,70),(39,56),(36,38)])),WINE,LT,k=2)
    sp.part(Pg(T('N','P',[(68,27),(76,30),(79,38),(75,55),(71,70),(68,70),(71,52),(70,38)])),WINE,LT,k=1)
    sp.paint(L(T('N','P',[(51,28),(48,56)])),WINE[3])
    def arm(a,r0,r1):
        sp.part(C(j('sh'+a),j('el'+a),r0,r1),SK_B,LT,k=2)
        sp.part(C(j('el'+a),j('hand'+a),r1,r1),SK_B,LT,k=2)
        e,h=V(j('el'+a)),V(j('hand'+a))
        p,q=tuple(e+(h-e)*0.35),tuple(e+(h-e)*0.72)
        sp.part(C(p,q,7,7),BRASS,LT,k=1)
        u=unit(h-e); v=perp(u)
        for t in (0.42,0.65):
            c=e+(h-e)*t; sp.paint(L([tuple(c+v*6),tuple(c-v*6)]),BRASS[0])
        sp.part(E(tuple(h),6.5,6),SK_B,LT,k=2)
        sp.paint(E(tuple(h+V((-1,-2))),2,1),SK_B[2])
    arm('R',6,5)
    sp.part(Pg(T('N','P',[(43,68),(71,67),(72,73),(43,74)])),BOOT,LT,k=1)
    sp.part(Pg(T('N','P',[(57,67),(63,67),(63,73),(57,73)])),BRASS,LT,k=1)
    sp.part(C(j('hipN'),j('kneeN'),9.5,8),BEIGE,LT,k=2)
    sp.part(C(j('kneeN'),j('footN'),8,6.5),BEIGE,LT,k=2)
    k,h=V(j('hipN')),V(j('kneeN')); c=k+(h-k)*0.6
    sp.part(E(tuple(c+V((0,1))),4,4),BEIGE,LT,k=1)
    sp.part(Pg(T('kneeN','footN',[(78,110),(94,110),(101,116),(101,123),(77,123)])),BOOT,LT,k=1)
    arm('L',7,6)
    if hr==0: paste_head(sp,BH,htl)
    else: paste_head(sp,BH,htl+V((-16,12)),hr)

# ---------------------------------------------------------------- poses
def rel(rig,**kw):
    """pose from base (anchor relative) with overrides; values may be deltas via d_ prefix"""
    b=rig.base; a=rig.anchor
    p={k:tuple(b[k]-a) for k in ('N','P','footF','footN','handR','handL')}
    for k,v in kw.items():
        if k.startswith('d_'):
            kk=k[2:]; p[kk]=(p[kk][0]+v[0],p[kk][1]+v[1])
        else: p[k]=v
    return p
def body(p,dx,dy,limbs=('handR','handL')):
    """move upper body (N,P + hands) by dx,dy"""
    q=dict(p)
    for k in ('N','P')+tuple(limbs): q[k]=(q[k][0]+dx,q[k][1]+dy)
    return q

def iris_poses():
    R=iris; B=rel(R)
    P={}
    P['idle0']=B
    P['idle1']=body(B,0,2)
    P['idle2']=body(B,0,3)
    P['idle3']=body(B,0,1)
    # walk: swap feet progressively
    P['walk0']=body(rel(R,footF=(-16,-8),footN=(15,-8)),1,1)
    P['walk1']=body(rel(R,footF=(-6,-12),footN=(8,-8)),2,-1)
    P['walk2']=body(rel(R,footF=(4,-8),footN=(-2,-10)),1,1)
    P['walk3']=body(rel(R,footF=(-10,-8),footN=(22,-12)),0,-1)
    P['crouch']=body(rel(R,footF=(-24,-8),footN=(22,-8),N=(9,-58),P=(1,-28),handR=(20,-60),handL=(30,-58)),0,0,())
    P['jump']=rel(R,N=(4,-80),P=(0,-52),footF=(-10,-30),footN=(14,-28),handR=(18,-82),handL=(30,-80))
    P['jumpk']=rel(R,N=(0,-80),P=(0,-52),footF=(-12,-30),footN=(40,-22),handR=(14,-84),handL=(22,-82))
    P['punch0']=rel(R,d_handL=(-6,2),d_N=(-1,0))
    P['punch1']=rel(R,d_N=(4,0),d_P=(1,0),handL=(58,-76),d_handR=(-2,2))
    P['kick0']=rel(R,N=(1,-79),footN=(24,-36),d_handL=(-4,0))
    P['kick1']=rel(R,N=(-5,-78),P=(-2,-50),footF=(-18,-8),footN=(56,-64),handL=(26,-82),handR=(14,-78))
    P['ckick0']=dict(P['crouch'],footN=(30,-8))
    P['ckick1']=dict(P['crouch'],footN=(60,-6),N=(3,-58),P=(-2,-28))
    P['cpunch1']=dict(P['crouch'],handL=(50,-56),N=(12,-58))
    P['block']=rel(R,d_N=(-3,0),handL=(22,-86),handR=(16,-76),footN=(16,-8))
    P['cblock']=dict(P['crouch'],handL=(20,-66),handR=(14,-58),N=(5,-58))
    P['hit']=rel(R,N=(-8,-77),P=(-3,-52),handL=(10,-66),handR=(2,-64),footN=(14,-8),footF=(-26,-8))
    P['hit2']=rel(R,N=(-12,-74),P=(-5,-51),handL=(4,-60),handR=(-2,-58),footN=(12,-8),footF=(-26,-8))
    P['fall']=rel(R,N=(-30,-50),P=(-6,-34),footN=(22,-40),footF=(14,-26),handL=(-30,-74),handR=(-40,-60))
    P['ko']=dict(rel(R,N=(-46,-12),P=(-12,-10),footN=(24,-6),footF=(20,-4),handL=(-30,-6),handR=(-58,-8)),hr=90,sg_legN=1,sg_legF=1,sg_armL=-1)
    P['win']=rel(R,handL=(14,-112),handR=(16,-66),footN=(16,-8),footF=(-14,-8))
    P['spec0']=rel(R,N=(-2,-79),handL=(-2,-56),handR=(-8,-58))
    P['spec1']=rel(R,N=(8,-78),P=(2,-49),handL=(42,-72),handR=(40,-64),footN=(26,-8),footF=(-24,-8))
    return P

def breu_poses():
    R=breu; B=rel(R); P={}
    P['idle0']=B; P['idle1']=body(B,0,2); P['idle2']=body(B,0,3); P['idle3']=body(B,0,1)
    P['walk0']=body(rel(R,footF=(-24,-9),footN=(22,-9)),1,1)
    P['walk1']=body(rel(R,footF=(-10,-14),footN=(12,-9)),2,-1)
    P['walk2']=body(rel(R,footF=(4,-9),footN=(0,-12)),1,1)
    P['walk3']=body(rel(R,footF=(-16,-9),footN=(30,-14)),0,-1)
    P['crouch']=rel(R,N=(8,-70),P=(0,-34),footF=(-30,-9),footN=(30,-9),handR=(18,-76),handL=(34,-74))
    P['jump']=rel(R,N=(4,-98),P=(0,-54),footF=(-14,-32),footN=(18,-30),handR=(16,-100),handL=(34,-98))
    P['jumpk']=rel(R,N=(-2,-98),P=(0,-54),footF=(-16,-32),footN=(48,-28),handR=(10,-100),handL=(28,-100))
    P['punch0']=rel(R,d_handL=(-8,6),d_N=(-2,0))
    P['punch1']=rel(R,d_N=(6,0),d_P=(2,0),handL=(70,-92),d_handR=(-4,4))
    P['kick0']=rel(R,footN=(30,-44),d_handL=(-4,0))
    P['kick1']=rel(R,N=(-6,-96),P=(-2,-52),footF=(-24,-9),footN=(68,-60),handL=(30,-100),handR=(16,-96))
    P['ckick0']=dict(P['crouch'],footN=(38,-9))
    P['ckick1']=dict(P['crouch'],footN=(72,-8),N=(2,-70),P=(-2,-34))
    P['cpunch1']=dict(P['crouch'],handL=(62,-70),N=(12,-70))
    P['block']=rel(R,d_N=(-4,0),handL=(24,-106),handR=(18,-94),footN=(20,-9))
    P['cblock']=dict(P['crouch'],handL=(24,-82),handR=(16,-72),N=(4,-70))
    P['hit']=rel(R,N=(-9,-95),P=(-3,-52),handL=(14,-82),handR=(4,-80),footN=(18,-9),footF=(-30,-9))
    P['hit2']=rel(R,N=(-14,-92),P=(-6,-52),handL=(8,-76),handR=(-2,-74),footN=(16,-9),footF=(-30,-9))
    P['fall']=rel(R,N=(-36,-58),P=(-8,-38),footN=(26,-46),footF=(16,-30),handL=(-34,-86),handR=(-46,-72))
    P['ko']=dict(rel(R,N=(-56,-14),P=(-12,-12),footN=(30,-8),footF=(26,-5),handL=(-36,-8),handR=(-70,-10)),hr=90,sg_legN=1,sg_legF=1,sg_armL=-1)
    P['win']=rel(R,handL=(10,-104),handR=(-14,-104),N=(0,-98),footN=(22,-9),footF=(-22,-9))
    P['spec0']=rel(R,N=(-8,-92),P=(-4,-52),handL=(6,-70),handR=(-4,-74),footF=(-30,-9))
    P['spec1']=rel(R,N=(22,-86),P=(4,-50),handL=(44,-86),handR=(36,-76),footN=(34,-9),footF=(-30,-9))
    return P

def projectile(t):
    """Íris' Pulso: teal/orange energy wave"""
    sp=Sprite(40,28);
    m,d=M(40,28)
    w=3 if t==0 else 4
    ell(d,24,14,12,9)
    core=arr(m)
    m2,d2=M(40,28); poly(d2,[(2,14),(14,6+t),(26,14),(14,22-t)]); tail=arr(m2)
    sp.part(tail,ORG,LT,k=1)
    sp.part(core,CYAN,LT,k=2)
    m3,d3=M(40,28); ell(d3,27,12,5,4); sp.paint(arr(m3),(240,255,255))
    sp.outline()
    return sp.img()

def build(out):
    import os; os.makedirs(out,exist_ok=True)
    meta={'fw':FW,'fh':FH,'ax':AX,'ay':AY,'chars':{}}
    for name,rig,fn,poses in (('iris',iris,iris_draw,iris_poses()),('breu',breu,breu_draw,breu_poses())):
        keys=list(poses)
        sheet=Image.new('RGBA',(FW*len(keys),FH),(0,0,0,0))
        for i,k in enumerate(keys):
            sheet.alpha_composite(render(rig,poses[k],fn),(i*FW,0))
        sheet.save(f'{out}/{name}.png')
        meta['chars'][name]=keys
    pr=Image.new('RGBA',(80,28))
    pr.alpha_composite(projectile(0),(0,0)); pr.alpha_composite(projectile(1),(40,0))
    pr.save(f'{out}/pulso.png')
    json.dump(meta,open(f'{out}/sprites.json','w'))
    return meta

if __name__=='__main__':
    meta=build('/tmp/pb/assets')
    # contact sheet preview
    for n in ('iris','breu'):
        s=Image.open(f'/tmp/pb/assets/{n}.png'); k=len(meta['chars'][n])
        cols=8; rows=(k+cols-1)//cols
        c=Image.new('RGBA',(FW*cols,FH*rows),(70,60,90,255))
        for i in range(k):
            c.alpha_composite(s.crop((i*FW,0,i*FW+FW,FH)),((i%cols)*FW,(i//cols)*FH))
            ImageDraw.Draw(c).text(((i%cols)*FW+4,(i//cols)*FH+2),meta['chars'][n][i],fill=(255,255,255))
        up(c,2).save(f'/tmp/pb/prev_{n}.png')
