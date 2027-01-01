"""Monta a lutadora 3D: corpo + roupa + cabelo + calçado, e grava jogo/assets/3d/<id>.bin e as 3 texturas.

Uso: python montar.py <id> [--sem-textura]   (precisa de anny, numpy, scipy, opencv, pillow, bpy; poses.py já rodado)
"""
import sys, json, struct, numpy as np, re
from pathlib import Path
from scipy.spatial import cKDTree, ConvexHull
from scipy.spatial.transform import Rotation as Ro
import scipy.sparse as sp
import corpo as K, roupa as Rp
import efeitos
from PIL import Image
N = {n: i for i, n in enumerate(K.NOMES)}
RAIZ = Path(__file__).resolve().parents[2]; SAI = RAIZ / 'jogo/assets/3d'; W3D = Path(__file__).resolve().parent / 'dados'
cor = Rp.cor
ALT = {'umbra': 24., 'elastica': 0.}                             # inclinação do pé no salto (graus)
TEC, CAB, PANO, METAL, COURO, MANTO = 0, 1, 2, 3, 4, 5                      # materiais por vértice

def suavizar(V, F, peso, n):
    nv = len(V); e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (nv, nv)).tocsr(); A = ((A + A.T) > 0).astype(float); A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(n): V = V + peso[:, None] * (A @ V - V)
    return V

class Malha:
    def __init__(s): s.P, s.Nn, s.uv, s.c, s.w, s.x, s.F, s.n = [], [], [], [], [], [], [], 0
    def soma(s, P, Nm, F, W, uv=None, c=None, mat=0, balanco=0., u=0., ao=1.):
        k = len(P); g = lambda a: np.broadcast_to(np.asarray(a, float), (k,)).copy()
        s.P.append(P); s.Nn.append(Nm); s.uv.append(uv if uv is not None else np.zeros((k, 2))); s.c.append(np.broadcast_to(c if c is not None else np.ones(3), (k, 3)).copy())
        s.w.append(W); s.x.append(np.c_[g(mat), g(balanco), g(u), g(ao)]); s.F.append(F + s.n); s.n += k
    def junta(s): return [np.concatenate(a) for a in (s.P, s.Nn, s.uv, s.c, s.w, s.x, s.F)]

def tubo(C, larg, esp, lados, fora, fecha=True):
    """fita arredondada ao longo de C (n,3); larg/esp por ponto; fora = direção para fora"""
    n = len(C); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    L = np.cross(T, fora); L /= np.linalg.norm(L, axis=1, keepdims=True) + 1e-9; O = np.cross(L, T)
    a = np.arange(lados) * 2 * np.pi / lados; ca, sa = np.cos(a), np.sin(a)
    P = C[:, None] + L[:, None] * (ca[None, :, None] * larg[:, None, None]) + O[:, None] * (sa[None, :, None] * esp[:, None, None])
    Nm = L[:, None] * (ca[None, :, None] * (esp / np.maximum(larg, 1e-6))[:, None, None]) + O[:, None] * sa[None, :, None]; Nm /= np.linalg.norm(Nm, axis=2, keepdims=True) + 1e-9
    F = []
    for i in range(n - 1):
        for j in range(lados):
            p, q = i * lados + j, i * lados + (j + 1) % lados; F += [[p, q, p + lados], [q, q + lados, p + lados]]
    F = np.array(F); n0 = np.cross(P.reshape(-1, 3)[F[0, 1]] - P.reshape(-1, 3)[F[0, 0]], P.reshape(-1, 3)[F[0, 2]] - P.reshape(-1, 3)[F[0, 0]])
    if n0 @ Nm.reshape(-1, 3)[F[0, 0]] < 0: F = F[:, ::-1]
    return P.reshape(-1, 3), Nm.reshape(-1, 3), F, np.repeat(np.linspace(0, 1, n), lados), np.tile(np.arange(lados) / lados, n)

def osso(nome, k):
    w = np.zeros((k, len(K.NOMES))); w[:, N[nome]] = 1; return w

def cabelo(nome, c, M, rng):
    V, F, Nv = c['V'], c['F'], c['N']; h = Rp.hairline(c, V); pel = (c['W'][:, N['cabeca']] > .5) & (h > .002) & ~c['olho']
    fs = F[pel[F].all(1)]; ar = np.linalg.norm(np.cross(V[fs[:, 1]] - V[fs[:, 0]], V[fs[:, 2]] - V[fs[:, 0]]), axis=1); E = c['olhos'][0]
    topo = V[pel]; cen = np.array([0, (topo[:, 1].min() + topo[:, 1].max()) / 2, E[2] + .035]); rad = np.array([abs(topo[:, 0]).max(), (topo[:, 1].max() - topo[:, 1].min()) / 2, topo[:, 2].max() - cen[2]]) + .004
    um = nome == 'umbra'; quantos = 360 if um else 400
    k = rng.choice(len(fs), quantos * 3, p=ar / ar.sum()); b = rng.dirichlet([1, 1, 1], quantos * 3); S = np.einsum('ij,ijk->ik', b, V[fs[k]]); SN = np.einsum('ij,ijk->ik', b, Nv[fs[k]])
    sel = []; tr = []
    for i, s in enumerate(S):                                     # espalha as raízes
        if not tr or min(np.linalg.norm(np.array(tr) - s, axis=1)) > (.0088 if um else .0088): sel.append(i); tr.append(s)
        if len(sel) >= quantos: break
    # a linha da frente ganha mechas a mais
    cb = cor('#642548') if um else cor('#33201f'); br = cor('#efe9ee') if um else cor('#eee3cf'); part = -.016 if um else .018
    for i in sel:
        s, n = S[i], SN[i] / np.linalg.norm(SN[i]); fr_ = np.clip((E[1] + .05 - s[1]) / .05, 0, 1); alto = np.clip((s[2] - E[2] - .03) / .05, 0, 1)
        lado = 1. if s[0] > part else -1.
        mecha = (s[1] < E[1] + .062) and (-.024 < s[0] < .052 if um else -.050 < s[0] < -.018 and s[1] < E[1] + .034) and s[2] > E[2] + .035
        v = rng.normal(0, 1, 3)
        if um:
            L = .190 + .030 * rng.random() - .07 * np.clip((E[2] - .02 - s[2]) / .06, 0, 1); ns = 9
            fluxo = np.array([lado * (.95 - .30 * alto), .30 + .35 * (1 - fr_), .10 * alto - .25 * (1 - alto)]); grav = .46; vira = .22
            if mecha: fluxo = np.array([.95, .02, .10]); L = .235; grav = .30; vira = .1
        else:
            L = .13 + .05 * rng.random() - .05 * np.clip((E[2] - s[2]) / .06, 0, 1); ns = 13
            fluxo = np.array([lado * .45, .95, .12]); grav = .20; vira = .1; L += .03
            if mecha: fluxo = np.array([-.62, .75, .10]); L = .27; grav = .16; v = v * .45
        fluxo = fluxo + v * (.06 if um else .16); d = n * (.75 if um else 1.0) + fluxo * .6; d /= np.linalg.norm(d); p = s - n * .003; C = [p]; st = L / (ns - 1)
        for j in range(ns - 1):
            t = (j + 1) / (ns - 1); rq = (p - cen) / rad; rr = np.linalg.norm(rq); no = rq / rad; no /= np.linalg.norm(no)
            d = d * .62 + .38 * (fluxo / np.linalg.norm(fluxo) * (1 - t * .75)) + np.array([0, 0, -1]) * grav * (.5 + t)
            if um and t > .6 and not mecha: d = d + np.array([lado * .25, .55, .22]) * vira * (t - .5)
            folga = (1.10 + .16 * np.sin(t * 2.6) + .05 * v[0]) if um else (1.14 + .22 * t + .05 * v[0])
            if mecha: folga = 1.10 + .10 * np.sin(t * 3) if um else 1.22 + .18 * t
            q = p + d / np.linalg.norm(d) * st; rq = (q - cen) / rad; zz = np.clip((q[2] - (E[2] - .05)) / .05, 0, 1); rr = np.linalg.norm(rq * [1, 1, zz if rq[2] < 0 else 1]) + 1e-6; al = 1 + (folga - 1) * min(1, t * 2.2)
            if rr < al and q[2] > E[2] - .14: f2 = al / rr; q[:2] = cen[:2] + (q[:2] - cen[:2]) * (1 + (f2 - 1) * .8); q[2] = q[2] + (max(rq[2], 0) * rad[2] * (f2 - 1)) * .8
            # não tampa o rosto
            if um and not mecha and q[1] < E[1] + .035 and q[2] < E[2] + .045: q[1] = E[1] + .035 + .2 * (q[1] - E[1] - .035); q[0] = lado * max(abs(q[0]), .078)
            if mecha and um and q[2] < E[2] + .05: q[0] = max(q[0], .060 + .012 * rng.random()); q[1] = max(q[1], E[1] - .012)
            if not um and q[2] < E[2] + .055 and q[1] < E[1] + .05: q[1] = E[1] + .05; q[0] = np.sign(q[0]) * max(abs(q[0]), .084)
            d = (q - p) / (np.linalg.norm(q - p) + 1e-9); p = q; C.append(p)
        C = np.array(C); t = np.linspace(0, 1, len(C)); fora = C - cen; fora /= np.linalg.norm(fora, axis=1, keepdims=True)
        if not um:                                                # cachos
            T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; A = np.cross(T, fora); A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9; B = np.cross(A, T); a = t * (2 * np.pi * (1.0 + .5 * rng.random())) + rng.random() * 6.28; rc = (.0165 if not mecha else .011) * np.clip(t * 3, 0, 1)
            C = C + (A * np.cos(a)[:, None] + B * np.sin(a)[:, None]) * rc[:, None]
        w0 = (.0200 if um else .0235) * (.8 + .5 * rng.random()); larg = w0 * np.clip(.55 + t * 2.2, 0, 1) * np.sqrt(np.clip(1.01 - t ** (3.6 if um else 2.6), 0, 1)) + .0004; esp = larg * (.36 if um else .42)
        if mecha: larg = larg * 1.25
        P, Nm, Fq, tt, uu = tubo(C, larg, esp, 5, fora); m = np.clip(v[1] * .5 + .5, 0, 1); col = (br if mecha else cb) * (.80 + .45 * m); col = col[None] * (.55 + .5 * np.clip(tt * 2.5, 0, 1))[:, None]
        if um and not mecha: col = col * (1 - .35 * tt[:, None]) + cor('#94406c') * (.35 * tt[:, None])
        no = P - cen; no /= np.linalg.norm(no, axis=1, keepdims=True); Nm = Nm * .62 + no * .5; Nm /= np.linalg.norm(Nm, axis=1, keepdims=True)
        W = osso('cabeca', len(P)); M.soma(P, Nm, Fq, W, c=col, mat=CAB, balanco=tt ** 1.6 * (1. if um else .45), u=(uu + rng.random()) % 1)

def argola(M, cen, r, e, eixo, col, nome, mat=METAL, n=18, m=6, arco=2 * np.pi):
    a = np.linspace(0, arco, n); eixo = np.array(eixo, float); eixo /= np.linalg.norm(eixo); u = np.cross(eixo, [0, 0, 1.]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > .1 else np.array([1., 0, 0]); v = np.cross(eixo, u)
    C = cen + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v); P, Nm, F, _, _ = tubo(C, np.full(n, e), np.full(n, e), m, (C - cen) / r); M.soma(P, Nm, F, osso(nome, len(P)), c=col, mat=mat)

def manguito(M, c, cen, eixo, raio, alt, nome, col, mat=METAL, n=26):
    """pulseira larga: perfil girado em volta do antebraço"""
    eixo = eixo / np.linalg.norm(eixo); u = np.cross(eixo, [0, 1., 0]); u /= np.linalg.norm(u); v = np.cross(eixo, u); pf = np.array([[-.5, .93], [-.5, 1.06], [-.42, 1.12], [-.34, 1.07], [.34, 1.07], [.42, 1.12], [.5, 1.06], [.5, .93]]); a = np.arange(n + 1) * 2 * np.pi / n
    P = np.array([cen + eixo * q[0] * alt + raio * q[1] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) for q in pf]).reshape(-1, 3); F = []
    for i in range(len(pf) - 1):
        for j in range(n): p, q = i * (n + 1) + j, i * (n + 1) + j + 1; F += [[p, q, p + n + 1], [q, q + n + 1, p + n + 1]]
    F = np.array(F); Nm = K.normais(P, F); ra = P - cen; ra = ra - (ra @ eixo)[:, None] * eixo
    if (Nm * ra).sum() < 0: F = F[:, ::-1]; Nm = -Nm
    M.soma(P, Nm, F, osso(nome, len(P)), c=col, mat=mat)

def solado(nome, M, c):
    for s in 'LR':
        W = c['W']; pe = np.where(W[:, N['pe' + s]] + W[:, N['dedos' + s]] > .6)[0]; V = c['V'][pe]; zm = V[:, 2].min(); b = V[V[:, 2] < zm + .03][:, :2]; h = b[ConvexHull(b).vertices]; cen = h.mean(0)
        per = np.r_[h, h[:1]]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(per, axis=0), axis=1))]; t = np.linspace(0, L[-1], 41)[:-1]; o = np.c_[np.interp(t, L, per[:, 0]), np.interp(t, L, per[:, 1])]
        for _ in range(3): o = (np.roll(o, 1, 0) + o * 2 + np.roll(o, -1, 0)) / 4
        d = o - cen; d /= np.linalg.norm(d, axis=1, keepdims=True); o = o + d * (.006 if nome == 'umbra' else .009)
        alt = .012 if nome == 'umbra' else .026; an = [(zm + .012, 1.0), (zm + .010, 1.02), (zm - alt * .8, 1.02), (zm - alt, .97)]; P = []; col = []
        for z, k in an: P.append(np.c_[cen + (o - cen) * k, np.full(len(o), z)])
        P.append(np.array([[*cen, zm - alt]])); P = np.concatenate(P); n = len(o); F = []
        for i in range(3):
            for j in range(n): p, q = i * n + j, i * n + (j + 1) % n; F += [[p, q, p + n], [q, q + n, p + n]]
        F += [[3 * n + j, 3 * n + (j + 1) % n, 4 * n] for j in range(n)]; F = np.array(F); Nm = K.normais(P, F)
        if (Nm[n:2 * n, :2] * d).sum() < 0: F = F[:, ::-1]; Nm = -Nm
        w = np.zeros((len(P), len(K.NOMES))); fr = Rp.sm(c['J'][N['dedos' + s]][1] + .02, c['J'][N['dedos' + s]][1] - .02, P[:, 1]); w[:, N['dedos' + s]] = fr; w[:, N['pe' + s]] = 1 - fr
        M.soma(P, Nm, F, w, c=cor('#1a1218') if nome == 'umbra' else cor('#3a2418'), mat=COURO)
        if nome == 'umbra':                                       # salto: coluna vertical quando o pé está inclinado
            tras = V[V[:, 1] > V[:, 1].max() - .055]; x0 = tras[:, 0].mean(); y0 = V[:, 1].max() - .030; r = np.radians(ALT[nome]); baixo = np.array([0, np.sin(r), -np.cos(r)]) * 1.
            comp = (y0 - c['J'][N['dedos' + s]][1]) * np.tan(r) + .010; a = np.linspace(0, 2 * np.pi, 17)[:-1]; C = np.array([np.array([x0, y0, zm + .004]) + baixo * comp * t for t in (0, .35, .8, 1.0)]); P = []
            for q, (rx, ry) in zip(C, ((.028, .032), (.021, .022), (.019, .019), (.021, .021))): P.append(q + np.c_[np.sign(np.cos(a)) * abs(np.cos(a)) ** .7 * rx, np.sign(np.sin(a)) * abs(np.sin(a)) ** .7 * ry, np.zeros(16)])
            P.append(C[-1:]); P = np.concatenate(P); F = []
            for i in range(3):
                for j in range(16): p, q = i * 16 + j, i * 16 + (j + 1) % 16; F += [[p, q, p + 16], [q, q + 16, p + 16]]
            F += [[48 + j, 48 + (j + 1) % 16, 64] for j in range(16)]; F = np.array(F); Nm = K.normais(P, F)
            if (Nm[16:32, 0] * np.cos(a)).sum() < 0: F = F[:, ::-1]; Nm = -Nm
            M.soma(P, Nm, F, osso('pe' + s, len(P)), c=cor('#1a1218'), mat=COURO)

def oclusao(P, Nm, F, raios=40, dist=.35):
    import bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector
    bv = BVHTree.FromPolygons(P.tolist(), F.tolist()); rng = np.random.default_rng(3); d = rng.normal(size=(raios, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); o = np.ones(len(P))
    for i in range(len(P)):
        n = Nm[i]; r = d + n * 1.0; r /= np.linalg.norm(r, axis=1, keepdims=True); q = Vector(P[i] + n * .0025); s = 0
        for a in r:
            h = bv.ray_cast(q, Vector(a), dist)
            if h[0] is not None: s += 1 - h[3] / dist * .6
        o[i] = 1 - s / raios
    return o

def maos(c):
    """rotação dos dedos para punho, garra e mão aberta"""
    J = c['J']; out = {}
    for k, ang in dict(punho=(1.5, 1.85, 1.15), garra=(.25, .75, .6), aberta=(.12, .22, .15)).items():
        q = {}
        for s in 'LR':
            d = J[N['d32' + s]] - J[N['d31' + s]]; d /= np.linalg.norm(d); lat = J[N['d51' + s]] - J[N['d21' + s]]; palma = np.cross(d, lat); palma /= np.linalg.norm(palma)
            if palma @ (J[N['d13' + s]] - J[N['d21' + s]]) < 0: palma = -palma
            for f in range(2, 6):
                for j in range(1, 4):
                    b = f'd{f}{j}{s}'; dd = J[N[f'd{f}{min(j + 1, 3)}{s}']] - J[N[f'd{f}{min(j + 1, 3) - 1}{s}']]; ex = np.cross(dd, palma); ex /= np.linalg.norm(ex); q[b] = Ro.from_rotvec(ex * ang[j - 1])
            dd = J[N['d13' + s]] - J[N['d11' + s]]; dd /= np.linalg.norm(dd); alvo = lat / np.linalg.norm(lat) * .8 + palma * .7; ex = np.cross(dd, alvo); ex /= np.linalg.norm(ex)
            if k == 'punho':                                      # o polegar fecha por cima dos dedos: procura a dobra que leva a ponta até lá
                def fk(rot, ds):
                    G, X = np.eye(3), J[N[ds[0]]].copy(); out_ = [X]
                    for a_, b_ in zip(ds[:-1], ds[1:]): G = G @ rot[a_].as_matrix(); X = X + G @ (J[N[b_]] - J[N[a_]]); out_.append(X)
                    return np.array(out_), G
                cad = [f'd{{}}{j}{s}' for j in (1, 2, 3)]; meio = []
                for f in (2, 3): pt, G = fk(q, [c_.format(f) for c_ in cad]); meio.append((pt[1] + pt[2]) / 2)
                meio = np.array(meio); alvo_ = meio.mean(0) + palma * .012; d1 = [c_.format(1) for c_ in cad]; rg = np.random.default_rng(3); ul = J[N[d1[2]]] - J[N[d1[1]]]; eixo2 = np.cross(ul / np.linalg.norm(ul), lat); eixo2 /= np.linalg.norm(eixo2)
                def custo(v):
                    rt = {d1[0]: Ro.from_rotvec(v[:3]), d1[1]: Ro.from_rotvec(eixo2 * v[3])}; pt, G = fk(rt, d1); ponta = pt[2] + G @ Ro.from_rotvec(eixo2 * v[4]).as_matrix() @ ul * .9; me = (pt[1] + pt[2]) / 2; fora_ = max(0, .016 - (pt[2] - meio.mean(0)) @ palma) + max(0, .013 - (me - meio[0]) @ palma) * .5
                    return np.linalg.norm(ponta - alvo_ - lat / np.linalg.norm(lat) * .006) + 2 * fora_ + .004 * np.linalg.norm(v[:3]) + .003 * (abs(v[3]) + abs(v[4]))
                me_, mc = np.zeros(5), custo(np.zeros(5))
                for it in range(6000):
                    v = me_ + rg.normal(0, .5 * .9992 ** it + .01, 5); v[3:] = np.clip(v[3:], -1.3, 1.3); cu = custo(v) if np.linalg.norm(v[:3]) < 1.5 else 9
                    if cu < mc: me_, mc = v, cu
                q[d1[0]] = Ro.from_rotvec(me_[:3]); q[d1[1]] = Ro.from_rotvec(eixo2 * me_[3]); q[d1[2]] = Ro.from_rotvec(eixo2 * me_[4]); print('polegar', s, round(mc, 4)); continue
            for j, a in zip((1, 2, 3), dict(punho=(.45, .6, .8), garra=(.0, .25, .3), aberta=(-.1, .0, .1))[k]): q[f'd1{j}{s}'] = Ro.from_rotvec(ex * a)
        out[k] = q
    return out
ABERTA = {'umbra': {'garra': r'spec0|spec1|spec2|spec3|hit|ko[012]|grab|super[345678]|win[123]L|super10L|rise0', 'aberta': r'ko3|win0'}, 'elastica': {'garra': r'hit|ko[012]|rise0|ckick[12]R', 'aberta': r'ko3|rise1'}}
NOAR = re.compile(r'jump|jp|jk|spec22|super[3456789]$|ko1')

def principal(nome, textura=True):
    rng = np.random.default_rng(11); c = K.corpo(nome); V, F, W = c['V'], c['F'], c['W']
    if nome == 'elastica':                                        # pescoço mais curto e forte
        ca_ = W[:, N['cabeca']]; pk = W[:, N['pescoco']]; V = V - np.array([0, 0, .030]) * (ca_ + .5 * pk)[:, None]; c['J'][N['cabeca']] = c['J'][N['cabeca']] - [0, 0, .022]; c['olhos'] = np.array(c['olhos']) - [0, 0, .030]; ey = c['J'][N['pescoco']][1]; V[:, :2] = V[:, :2] + (V[:, :2] - [0, ey - .01]) * (.12 * pk * (1 - ca_))[:, None]
    # roupa justa: alisa o tronco por baixo do maiô e os pés por baixo da bota
    corpo_ = sum(W[:, N[k]] for k in ('quadril', 'col1', 'col2', 'col3', 'peito')); pz = corpo_ * Rp.sm(-.02, .06, V[:, 2]) * Rp.sm(.80, .70, V[:, 2]) * (W[:, N['cabeca']] < .05)
    V = suavizar(V, F, pz * .85, 14); virilha = np.exp(-((V[:, 0] / .07) ** 2 + ((V[:, 2] - .13) / .09) ** 2)); V = suavizar(V, F, virilha * .9, 40)
    frente = np.exp(-((V[:, 0] / .10) ** 2)) * Rp.sm(.5, .55, V[:, 2]) * Rp.sm(.72, .66, V[:, 2]) * (V[:, 1] < -.05); V = suavizar(V, F, frente * .8, 30)
    Jb = c['J'][N['peito']]; bu = np.exp(-(((abs(V[:, 0]) - .085) / .055) ** 2 + ((V[:, 2] - Jb[2] + .09) / .06) ** 2)) * (V[:, 1] < -.07); V = suavizar(V, F, np.clip(bu * 1.3, 0, 1) * .9, 30)
    # volume dos desenhos: braços, coxas e panturrilhas mais cheios, e músculos mais marcados
    GR = (('braco', 'ante', .15), ('ante', 'mao', .13), ('antb', 'mao', .10), ('coxa', 'perna', .10), ('perna', 'pe', .05)) if nome == 'elastica' else (('braco', 'ante', .07), ('coxa', 'perna', .15), ('perna', 'pe', .10))
    mus = np.zeros(len(V))
    for s_ in 'LR':
        for o_, f_, k in GR:
            a_, b_ = c['J'][N[o_ + s_]], c['J'][N[f_ + s_]]; e_ = (b_ - a_) / np.linalg.norm(b_ - a_); t_ = (V - a_) @ e_ / np.linalg.norm(b_ - a_); pf = W[:, N[o_ + s_]] * (np.exp(-((t_ - .42) / .50) ** 2) if o_ != 'antb' else np.clip(.7 - t_, 0, 1)); mus = np.maximum(mus, pf); rd_ = V - a_ - ((V - a_) @ e_)[:, None] * e_; V = V + rd_ * (k * pf)[:, None]
    rel_ = V - suavizar(V, F, np.full(len(V), .8), 16); rel_ = rel_ - suavizar(rel_, F, np.full(len(V), .8), 40); V = V + rel_ * (mus * (.8 if nome == 'elastica' else .3))[:, None]
    for s_ in 'LR':                                               # mãos maiores, como nos desenhos
        o_ = c['J'][N['mao' + s_]].copy(); ks = [j for j, b in enumerate(K.NOMES) if b[-1] == s_ and (b[:3] == 'mao' or (b[0] == 'd' and b[1].isdigit()))]; g_ = .20 if nome == 'elastica' else .10; V = V + (V - o_) * (g_ * W[:, ks].sum(1))[:, None]
        for j in ks: c['J'][j] = c['J'][j] + (c['J'][j] - o_) * g_
    for sg in (-1, 1):                                            # a roupa passa lisa pelo peito: alisa em volta do ponto mais à frente de cada lado
        z_ = (V[:, 0] * sg > .04) & (V[:, 0] * sg < .15) & (abs(V[:, 2] - Jb[2] + .08) < .11) & (corpo_ > .5); k = np.where(z_)[0][V[z_, 1].argmin()]; w_ = np.exp(-(np.linalg.norm(V - V[k], axis=1) / .042) ** 2); V = suavizar(V, F, w_ * .95, 90); V = suavizar(V, F, np.exp(-(np.linalg.norm(V - V[k], axis=1) / .022) ** 2) * .95, 60)
    pes = sum(W[:, N[k + s]] for k in ('pe', 'dedos') for s in 'LR'); ded = sum(W[:, N['dedos' + s]] for s in 'LR'); V = suavizar(V, F, np.clip(pes, 0, 1) * .8, 10); V = suavizar(V, F, np.clip(ded * 1.3, 0, 1) * .6, 3)
    bicos = []; bicoN = np.zeros_like(V); bicoM = np.zeros(len(V))              # normais do bico: as da malha dobrada entre os dedos não servem
    for s in 'LR':                                                 # bico da bota: junta os dedos numa forma só
        jy = c['J'][N['dedos' + s]][1]; w = W[:, N['dedos' + s]] + W[:, N['pe' + s]]; i = np.where((w > .5) & (V[:, 1] < jy + .045))[0]; q = V[i]; ys = np.linspace(q[:, 1].min(), q[:, 1].max(), 14)
        fx = np.array([[*np.percentile(q[abs(q[:, 1] - y) < .016][:, 0], [1, 99]), q[abs(q[:, 1] - y) < .016][:, 2].min(), q[abs(q[:, 1] - y) < .016][:, 2].max()] for y in ys]); fx = np.array([np.interp(q[:, 1], ys, np.convolve(np.pad(fx[:, k], 2, 'edge'), np.ones(5) / 5, 'valid')) for k in range(4)]).T
        cx, rx, cz, rz = (fx[:, 0] + fx[:, 1]) / 2, (fx[:, 1] - fx[:, 0]) / 2, (fx[:, 2] + fx[:, 3]) / 2, np.maximum((fx[:, 3] - fx[:, 2]) / 2, .016); t = np.clip((q[:, 1] - ys[0]) / .05, 0, 1); pt = np.sqrt(np.clip(1 - (1 - t) ** 2.4, .0, 1)) * .9 + .1
        a = np.arctan2((q[:, 2] - cz) / rz, (q[:, 0] - cx) / rx); e = .72; nx = cx + rx * pt * np.sign(np.cos(a)) * abs(np.cos(a)) ** e; nz = cz - rz * (1 - pt) * .35 + rz * pt * np.sign(np.sin(a)) * abs(np.sin(a)) ** e; m = Rp.sm(jy + .045, jy + .005, q[:, 1]); V[i, 0] += (nx - q[:, 0]) * m; V[i, 2] += (nz - q[:, 2]) * m
        g = np.c_[np.cos(a) * pt / rx, -(1 - t) ** 1.4 / .03, np.sin(a) * pt / rz]; bicoN[i] = g / np.linalg.norm(g, axis=1, keepdims=True); bicoM[i] = m
        # biqueira: casca lisa por cima dos dedos
        fo_ = .0095 if nome == 'umbra' else .0135; yb = ys[0] - fo_ + (jy + .012 - ys[0] + fo_) * np.linspace(0, 1, 15) ** 1.6; tb = np.clip((yb - yb[0]) / .05, 0, 1); pb = np.sqrt(np.clip(1 - (1 - tb) ** 2.4, 0, 1)) + 1e-3; g_ = lambda k: np.interp(yb, ys, np.convolve(np.pad(np.array([fx[abs(q[:, 1] - y_).argmin(), k] for y_ in ys]), 2, 'edge'), np.ones(5) / 5, 'valid'))
        x0, x1, z0, z1 = (g_(k) for k in range(4)); cxb, rxb, czb, rzb = (x0 + x1) / 2, (x1 - x0) / 2 + fo_, (z0 + z1) / 2, np.maximum((z1 - z0) / 2, .016) + fo_; an = np.linspace(0, 2 * np.pi, 29)[:-1]; ca, sa = np.sign(np.cos(an)) * abs(np.cos(an)) ** .8, np.sign(np.sin(an)) * abs(np.sin(an)) ** .8
        Pb = np.array([np.c_[cxb[k] + rxb[k] * pb[k] * ca, np.full(28, yb[k]), czb[k] - rzb[k] * (1 - pb[k]) * .35 + rzb[k] * pb[k] * sa] for k in range(15)]).reshape(-1, 3); Fb = []
        for a_ in range(14):
            for b_ in range(28): u_, w_ = a_ * 28 + b_, a_ * 28 + (b_ + 1) % 28; Fb += [[u_, w_, u_ + 28], [w_, w_ + 28, u_ + 28]]
        Fb = np.array(Fb); Nb = K.normais(Pb, Fb); mi = Pb.mean(0)
        if ((Pb - mi) * Nb).sum() < 0: Fb = Fb[:, ::-1]; Nb = -Nb
        wb = np.zeros((len(Pb), len(K.NOMES))); fr = Rp.sm(jy + .02, jy - .02, Pb[:, 1]); wb[:, N['dedos' + s]] = fr; wb[:, N['pe' + s]] = 1 - fr; bicos.append((Pb, Nb, Fb, wb))
    def lisa(n): n = n * (1 - bicoM[:, None]) + bicoN * bicoM[:, None]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
    Nv = lisa(K.normais(V, F)); V = V + Nv * (np.clip(pes, 0, 1) * (.006 if nome == 'umbra' else .009))[:, None]
    hm = Rp.sm(0, .012, Rp.hairline(c, V)) * (W[:, N['cabeca']] > .5) * ~c['olho'] * (abs(V[:, 0]) < .083); V = V + Nv * (hm * .007)[:, None]
    c['V'] = V; Nv = c['N'] = lisa(K.normais(V, F))
    M = Malha(); cabelo(nome, c, M, rng); solado(nome, M, c); J = c['J']
    for Pb, Nb, Fb, wb in bicos: M.soma(Pb, Nb, Fb, wb, c=cor('#2e2129') if nome == 'umbra' else cor('#1f5257'), mat=COURO)
    cab = W[:, N['cabeca']] > .5; panos = []
    for s, sg in (('L', 1), ('R', -1)):                            # brincos
        o = V[cab & (V[:, 0] * sg > .07) & (V[:, 2] < c['olhos'][0][2] - .012)]
        if len(o): lob = o[abs(o[:, 0]).argmax()] + [0, 0, -.004]; r = .019 if nome == 'umbra' else .010; argola(M, lob + [0, 0, -r], r, .0026, [1, .35 * sg, 0], cor('#e0aa45') if nome == 'umbra' else cor('#d8d3c8'), 'cabeca')
    if nome == 'umbra':
        # gola do capuz, broche e ponto onde a capa prende
        pc = J[N['pescoco']]; a = np.linspace(0, 2 * np.pi, 41); tor = V[(W[:, N['cabeca']] < .3) & (V[:, 2] > .45)]
        def chao(x, y): d = np.hypot(tor[:, 0] - x, tor[:, 1] - y); return tor[d < max(.016, d.min() + .004), 2].max()
        def anel(t, rx, ry): x, y = np.sin(t) * rx, pc[1] + .010 - np.cos(t) * ry; return x, y
        for rx, ry, sb, ee, k in ((.088, .080, .016, .020, 0), (.106, .094, .012, .021, 1), (.122, .106, .006, .010, 2)):
            C = np.array([[*anel(t, rx, ry), 0] for t in a]); z = np.array([chao(x, y) for x, y, _ in C]); z = np.convolve(np.r_[z[-4:-1], z, z[1:4]], np.ones(7) / 7, 'valid'); C[:, 2] = z + sb + .003 * np.sin(a * 5 + k); fo = C - [0, pc[1] + .01, pc[2] - .06]; fo /= np.linalg.norm(fo, axis=1, keepdims=True)
            P, Nm, Fq, tt, uu = tubo(C, np.full(41, ee), np.full(41, ee * .9), 8, fo); w = osso('peito', len(P)); M.soma(P, Nm, Fq, w, c=cor('#3b2b3a') if k < 2 else cor('#d9a441'), mat=PANO if k < 2 else METAL)
        by = pc[1] + .010 - .112; br = np.array([0, by - .012, chao(0, by) + .004]); argola(M, br, .019, .006, [0, -1, .35], cor('#e6b04c'), 'peito'); k = 14; a2 = np.linspace(0, 2 * np.pi, k + 1)[:-1]; P = np.r_[br[None] + [0, -.009, .002], br + np.c_[np.cos(a2) * .016, np.full(k, -.003), np.sin(a2) * .016]]; Fq = np.array([[0, 1 + i, 1 + (i + 1) % k] for i in range(k)]); Nm = K.normais(P, Fq)
        if Nm[0, 1] > 0: Fq = Fq[:, ::-1]; Nm = -Nm
        M.soma(P, Nm, Fq, osso('peito', len(P)), c=cor('#1d1220'), mat=COURO)
        # nó da faixa e fivela
        no = np.array([-.165, -.135, .255]); d = np.linalg.norm(V - no, axis=1); q = V[d.argmin()]; nn = Nv[d.argmin()]
        for t_, e in (([1, .3, .35], .040), ([.9, .3, -.45], .036)):
            t_ = np.array(t_, float); t_ -= (t_ @ nn) * nn; t_ /= np.linalg.norm(t_); C = q + nn * .014 + np.linspace(-.062, .062, 9)[:, None] * t_; P, Nm, Fq, _, _ = tubo(C, e * np.sqrt(np.clip(1.05 - np.linspace(-1, 1, 9) ** 2, 0, 1)), .024 * np.sqrt(np.clip(1.05 - np.linspace(-1, 1, 9) ** 2, 0, 1)), 9, np.tile(nn, (9, 1))); M.soma(P, Nm, Fq, osso('quadril', len(P)), c=cor('#a04478'), mat=PANO)
        # manto curto sobre os ombros: casca por cima do corpo, acompanha os braços; a borda é cortada no desenho (shader)
        ua = J[N['anteL']] - J[N['bracoL']]; La = np.linalg.norm(ua); pm = V * [1, 1, 1]; pm[:, 0] = abs(V[:, 0]); sbr = (pm - J[N['bracoL']]) @ (ua / La); ax = pm[:, 0]
        fr_ = Rp.sm(-.02, -.07, V[:, 1]); zl = fr_ * np.clip(.79 - 1.35 * ax, .585, 1) + (1 - fr_) * .56; db = np.minimum(V[:, 2] - zl, .125 - sbr); db = np.where((W[:, N['cabeca']] > .2) | (V[:, 2] < .5) | (W[:, N['anteL']] + W[:, N['anteR']] > .5), -.05, db)
        sel = db > -.03; Fm = F[sel[F].all(1)]; usa = np.unique(Fm); ma_ = np.full(len(V), -1); ma_[usa] = np.arange(len(usa)); Vs = suavizar(V, F, (db > -.06) * .9, 26); Ns = K.normais(Vs, F); fl = np.clip(1 - db / .10, 0, 1)
        Pm = np.maximum(0, 1) * Vs + Ns * (.019 + .016 * fl ** 2 + .004 * np.sin(np.arctan2(V[:, 0], -V[:, 1] + .02) * 11) * fl)[:, None]; Pm = Pm[usa]; Fm = ma_[Fm]; M.soma(Pm, K.normais(Pm, Fm), Fm, W[usa], c=cor('#65395c'), mat=MANTO, u=np.clip(.2 + db[usa] * 4, 0, 1))
        # panos simulados no jogo: capa (em volta do pescoço) e duas pontas da faixa
        na, nr = 27, 15; an = np.radians(np.linspace(-128, 128, na)); pin = []; comp = []        # 0 = costas
        for x in an:
            k = np.cos(x / 2) if False else (np.cos(x) + 1) / 2; px, py = anel(x + np.pi, -.118, .118); px = np.sin(x) * .168; pin.append([px, py, chao(px, py) + .014]); comp.append(.68 + .28 * Rp.sm(.40, .85, k))
        panos.append(dict(tipo='capa', nu=na, nv=nr, osso='peito', pinos=np.round(pin, 4).tolist(), comp=np.round(comp, 3).tolist(), abre=2.3, infla=1, cor=[.40, .22, .36], forro=[.44, .11, .32], borda=[.80, .55, .20], dir=[[round(float(np.sin(x)), 3), round(float(np.cos(x)), 3), 0.] for x in an]))
        for dx, L in ((-.030, .46), (.040, .36)):
            p0 = q + nn * .018; lat = np.cross(nn, [0, 0, 1.]); lat /= np.linalg.norm(lat); panos.append(dict(tipo='faixa', nu=5, nv=10, osso='quadril', pinos=np.round([p0 + lat * (dx + (i - 2) * .024) + [0, 0, -.012] for i in range(5)], 4).tolist(), comp=[L] * 5, abre=1.9, cor=[.60, .24, .45], forro=[.46, .16, .34], borda=None, dir=[np.round(nn * .2, 3).tolist()] * 5))
    else:
        for s in 'LR':
            f = J[N['mao' + s]] - J[N['ante' + s]]; f /= np.linalg.norm(f); ce = J[N['mao' + s]] - f * .034; pr = V[W[:, N['antb' + s]] > .4]; t_ = (pr - ce) @ f; q = pr[abs(t_) < .014]; q = q - ce - ((q - ce) @ f)[:, None] * f; manguito(M, c, ce + q.mean(0), f, np.percentile(np.linalg.norm(q - q.mean(0), axis=1), 88) * 1.06, .058, 'antb' + s, cor('#d98a3c'))
        # gola alta com vivo dourado
        pc = W[:, N['pescoco']] > .5; P0 = J[N['pescoco']]; a = np.linspace(0, 2 * np.pi, 33); nk = V[(W[:, N['pescoco']] + W[:, N['cabeca']] > .7) & (abs(V[:, 0]) < .085)]; cy = nk[abs(nk[:, 2] - P0[2] - .016) < .010][:, 1]; cy = (cy.min() + cy.max()) / 2; C = []
        for t_ in a:                                              # encosta no pescoço, mais alta atrás
            z_ = P0[2] + .016 - .012 * np.cos(t_); d_ = np.array([np.sin(t_), -np.cos(t_)]); f_ = nk[abs(nk[:, 2] - z_) < .010]; v_ = f_[:, :2] - [0, cy]; ra_ = np.linalg.norm(v_, axis=1); k_ = (v_ @ d_) / (ra_ + 1e-9) > .93; C.append([*(np.array([0, cy]) + d_ * (np.percentile(ra_[k_], 80) + .003)), z_])
        C = np.array(C); C[:-1] = (np.roll(C[:-1], 1, 0) + 2 * C[:-1] + np.roll(C[:-1], -1, 0)) / 4; C[-1] = C[0]
        P, Nm, Fq, _, _ = tubo(C, np.full(33, .0055), np.full(33, .004), 6, np.c_[np.sin(a), -np.cos(a), a * 0]); M.soma(P, Nm, Fq, osso('pescoco', len(P)), c=cor('#e6ddd2'), mat=PANO)
    # corpo: separa vértices por posição na textura
    ex = list(zip(*[a.tolist() for a in (F.ravel(), c['Fuv'].ravel())])); mapa = {}; idx = np.array([mapa.setdefault(k, len(mapa)) for k in ex]).reshape(-1, 3); pares = np.array(list(mapa))
    extra = M.junta(); todosP = np.r_[V, extra[0]]; todosF = np.r_[F, extra[6] + len(V)]; print('ao', len(todosP)); AO = oclusao(todosP, np.r_[Nv, extra[1]], todosF); ab_ = AO[:len(V), None]; ab_ = np.maximum(ab_, suavizar(ab_, F, np.ones(len(V)), 1) - .04); ab_ = np.maximum(ab_, suavizar(ab_, F, np.ones(len(V)), 2) - .05); AOb = suavizar(ab_, F, np.full(len(V), .5), 2)[:, 0]; AOb = AOb * (1 - bicoM) + .85 * bicoM; off = 0
    M.soma(V[pares[:, 0]], Nv[pares[:, 0]], idx, W[pares[:, 0]], uv=c['uv'][pares[:, 1]], mat=TEC)
    P, Nm, uv, cv_, Wt, X, Fo = M.junta(); ne = len(extra[0]); X[:ne, 3] = AO[len(V):]; X[ne:, 3] = AOb[pares[:, 0]]
    print(nome, 'vértices', len(P), 'triângulos', len(Fo))
    if textura:
        c['cav'] = np.einsum('ij,ij->i', suavizar(V, F, np.ones(len(V)), 10) - V, Nv) * (1 - bicoM); t = Rp.pintar(nome, c, Nv, AOb); SAI.mkdir(parents=True, exist_ok=True)
        for q, k, ql in zip(t, ('cor', 'rel', 'mat'), (88, 90, 84)): Image.fromarray((q * 255 + .5).astype(np.uint8)).save(SAI / f'{nome}_{k}.webp', quality=ql, method=5)
    # ---------- poses ----------
    d = np.load(W3D / f'poses_{nome}.npz'); R = d['R'].astype(float).copy(); raiz = d['raiz'].astype(float).copy(); est = d['est']; fr = [str(f) for f in d['fr']]; r = np.radians(ALT[nome])
    if r:
        for s in 'LR': R[:, N['pe' + s]] = R[:, N['pe' + s]] @ Ro.from_euler('x', r).as_matrix(); R[:, N['dedos' + s]] = Ro.from_euler('x', -r * .92).as_matrix()
    o4 = np.argsort(-Wt, 1)[:, :4]; w4 = np.take_along_axis(Wt, o4, 1); w4 /= w4.sum(1, keepdims=True); am = rng.choice(len(P), 6000, replace=False); am = np.r_[am, np.where(P[:, 2] < -.74)[0]]
    hm_ = maos(c)
    for i in range(len(fr)):
        G, Xj = [], []
        for j, (b, p, _, _) in enumerate(K.OSSOS):
            if p < 0: G.append(R[i, j]); Xj.append(raiz[i]); continue
            v = G[p] @ (J[j] - J[p]); v = v * est[i]['LR'.index(b[-1])] if b[:-1] in ('ante', 'antb', 'mao') else v; G.append(G[p] @ R[i, j]); Xj.append(Xj[p] + v)
        G = np.array(G); Xj = np.array(Xj); y = Xj[:, 1] - np.einsum('ja,ja->j', G[:, 1], J); py = (w4[am] * (np.einsum('vka,va->vk', G[o4[am], 1], P[am]) + y[o4[am]])).sum(1); lo = np.percentile(py, .05)
        if not NOAR.match(fr[i]) or lo < 0: raiz[i, 1] -= lo
    usados = [j for j, b in enumerate(K.NOMES) if not (b[0] == 'd' and b[1].isdigit())]; q = Ro.from_matrix(R[:, usados].reshape(-1, 3, 3)).as_quat().reshape(len(fr), len(usados), 4); dd = [j for j in range(len(K.NOMES)) if j not in usados]
    ma = []
    for f in fr:
        l = []
        for s in 'LR':
            t = 'punho'
            for k, rx in ABERTA[nome].items():
                if re.search(rf'^(?:{rx})$', f) or re.search(rf'^(?:{rx})', f) and 'L' not in rx[:0] and re.match(rf'(?:{rx})', f): t = k
                if re.match(rf'(?:{rx})', f + s): t = k
            l.append(['punho', 'garra', 'aberta'].index(t))
        ma.append(l)
    cab_ = dict(id=nome, nv=len(P), nf=len(Fo), ossos=K.NOMES, pais=K.PAIS, J=np.round(J, 5).tolist(), esc=round(float(d['esc']), 3), min=P.min(0).tolist(), max=P.max(0).tolist(), quadros=fr, usados=usados, dedos=dd,
        maos=[[np.round(hm_[k][K.NOMES[j]].as_quat(), 4).tolist() for j in dd] for k in ('punho', 'garra', 'aberta')], mao=ma, est=np.round(est, 3).tolist(), raiz=np.round(raiz, 4).tolist(), panos=panos, cabeca=np.round((c['olhos'].mean(0) + [0, .09, .035]), 4).tolist())
    Xs = np.c_[X[:, 0], X[:, 1:] * 255]; u8 = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8); mn, mx = P.min(0), P.max(0); w8 = u8(w4 * 255); w8[:, 0] += (255 - w8.sum(1, dtype=int)).astype(np.uint8)
    v = np.zeros(len(P), np.dtype([('p', '<u2', 4), ('n', 'i1', 4), ('uv', '<u2', 2), ('c', 'u1', 4), ('j', 'u1', 4), ('w', 'u1', 4), ('x', 'u1', 4)])); v['p'][:, :3] = np.round((P - mn) / (mx - mn) * 65535); v['n'][:, :3] = np.round(Nm * 127); v['uv'] = np.round(np.c_[uv[:, 0], 1 - uv[:, 1]] * 65535); v['c'][:, :3] = u8(cv_ * 255); v['j'] = o4; v['w'] = w8; v['x'] = u8(Xs)
    cab_['efeitos'] = efeitos.efeitos(nome); js = json.dumps(cab_, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); SAI.mkdir(parents=True, exist_ok=True)
    (SAI / f'{nome}.bin').write_bytes(struct.pack('<I', len(js)) + js + v.tobytes() + Fo.astype('<u4').tobytes() + np.round(q * 32767).astype('<i2').tobytes())
    print({f.name: round(f.stat().st_size / 1024) for f in SAI.glob(nome + '*')})
    return P, Nm, Fo, cv_, c

if __name__ == '__main__': principal(sys.argv[1], '--sem-textura' not in sys.argv)
