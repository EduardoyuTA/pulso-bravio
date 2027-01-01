"""Pintura das texturas (cor, relevo, brilho) das lutadoras, ponto a ponto, a partir da posição no corpo."""
import numpy as np, cv2
from pathlib import Path
import anny
import corpo as K
T = 2048
TEX = Path(anny.__file__).parent / 'data/mpfb2/textures'
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def cor(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def mix(a, b, m): m = np.asarray(m)[..., None]; return a * (1 - m) + b * m

_g = np.random.default_rng(7)
_vol = [_g.random((32, 32, 32)).astype(np.float32) for _ in range(3)]
def ruido(p, f, k=0):                                          # ruído suave em 3D, 0..1
    from scipy.ndimage import map_coordinates
    return map_coordinates(_vol[k], (p * f).T, order=1, mode='grid-wrap')
def fbm(p, f, k=0): return (ruido(p, f, k) * .5 + ruido(p + 3.1, f * 2.1, k) * .3 + ruido(p + 7.7, f * 4.3, k) * .2)

def rasterizar(c, N):
    """para cada ponto da textura: triângulo e coordenadas baricêntricas"""
    tri = np.full((T, T), -1, np.int32); q = np.c_[c['uv'][:, 0] * T, (1 - c['uv'][:, 1]) * T]
    for i, t in enumerate(c['Fuv']):
        p = q[t]; cv2.fillConvexPoly(tri, np.round(p * 16 - 8).astype(np.int32), i, lineType=8, shift=4)
    yy, xx = np.nonzero(tri >= 0); f = tri[yy, xx]; P = q[c['Fuv'][f]]; s = np.c_[xx + .5, yy + .5]
    a, b, d = P[:, 0], P[:, 1], P[:, 2]; v0, v1, v2 = b - a, d - a, s - a
    den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]; den[abs(den) < 1e-9] = 1e-9
    w1 = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den; w2 = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
    B = np.clip(np.c_[1 - w1 - w2, w1, w2], 0, 1); B /= B.sum(1, keepdims=True)
    return yy, xx, f, B, q

def pintar(nome, c, N, AO):
    yy, xx, f, B, q = rasterizar(c, N); F = c['F'][f]
    inter = lambda A: np.einsum('ij,ij...->i...', B, A[F])
    p = inter(c['V']); n = inter(N); n /= np.linalg.norm(n, axis=1, keepdims=True); ao = inter(AO); W = inter(c['W'])
    J = c['J']; I = {k: i for i, k in enumerate(K.NOMES)}
    lado = np.where(p[:, 0] > 0, 1., -1.); ax = abs(p[:, 0]); x, y, z = p.T
    br = sum(W[:, i] for k, i in I.items() if k[:-1] in ('braco', 'ante', 'antb', 'mao') or (k[0] == 'd' and k[1].isdigit()))
    fora = sum(W[:, i] for k, i in I.items() if k[:-1] in ('ante', 'antb', 'mao') or (k[0] == 'd' and k[1].isdigit()))
    pe = sum(W[:, I[k + s]] for k in ('pe', 'dedos') for s in 'LR')
    cab = W[:, I['cabeca']] + W[:, I['pescoco']]
    pm = p * [1, 1, 1]; pm[:, 0] = ax
    ua = J[I['anteL']] - J[I['bracoL']]; La = np.linalg.norm(ua); s_br = (pm - J[I['bracoL']]) @ (ua / La)
    fa = J[I['maoL']] - J[I['anteL']]; Lf = np.linalg.norm(fa); s_an = (pm - J[I['anteL']]) @ (fa / Lf); vu = J[I['maoL']]; s_mao = (pm - vu) @ (fa / Lf)
    olho = c['olho'][F].all(1); E = c['olhos'][0]; r = pm - E; rd = np.linalg.norm(r, axis=1)
    face = (cab > .6) & (y < -.05)
    # ---------- pele ----------
    u = nome == 'umbra'
    pele = cor('#dcb5a8') if u else cor('#c4855a')
    C = np.tile(pele, (len(p), 1)); v = fbm(p, 60) - .5; C = C * (1 + .10 * v[:, None]); C *= 1 + (fbm(p, 420, 1)[:, None] - .5) * .10
    C = mix(C, C * ([1.06, .86, .82] if u else [1.05, .84, .78]), .7 * sm(.52, .7, fbm(p, 24, 2)))
    H = (fbm(p, 900, 1) - .5) * .00022 + (fbm(p, 260, 2) - .5) * .0003                       # poros
    Ro = np.full(len(p), .5) + (fbm(p, 90, 2) - .5) * .16; Me = np.zeros(len(p)); Sk = np.ones(len(p))
    def veste(d, col, ro, borda=None, lar=.011, esp=.0018, met=0, alto=.0025, dobra=0.):
        """peça de roupa: d = distância até a borda (positivo dentro)"""
        nonlocal C, H, Ro, Me, Sk
        m = sm(-.0008, .0008, d); col = np.asarray(col); col = np.tile(col, (len(p), 1)) if col.ndim == 1 else col
        C = mix(C, col, m); Ro = Ro * (1 - m) + ro * m; Me = Me * (1 - m) + met * m; Sk = Sk * (1 - m)
        H = H * (1 - m * .9) + m * esp * sm(0, .003, d) + m * dobra
        sombra = sm(-.012, 0, d) * (1 - m); C = C * (1 - .28 * sombra)[:, None]
        if borda is not None:
            b = m * sm(lar + .0008, lar - .0008, d); C = mix(C, np.tile(borda, (len(p), 1)) * (1 + .12 * (fbm(p, 120) - .5))[:, None], b); Ro = Ro * (1 - b) + .28 * b; Me = Me * (1 - b) + b
            H = H + b * alto * np.sqrt(np.clip(1 - ((d - lar / 2) / (lar / 2)) ** 2, 0, 1)); g = m * np.exp(-((d - lar - .0015) / .0016) ** 2); C = C * (1 - .45 * g)[:, None]
    def costura(d, w=.0011, f=.0012):
        nonlocal C, H
        g = np.exp(-(d / w) ** 2); C = C * (1 - .45 * g)[:, None]; H = H - f * g + .0006 * np.exp(-((abs(d) - .0035) / .0018) ** 2)
    def sulco(d, w=.004, f=.0016, e=.30):                         # vinco macio de músculo ou de painel
        nonlocal C, H
        g = np.exp(-(d / w) ** 2); C = C * (1 - e * g)[:, None]; H = H - f * g
    def membro(a, b):                                             # posição no membro: altura 0..1 e ângulo (0 = frente, + = lado de fora)
        q = J[I[b + 'L']] - J[I[a + 'L']]; L_ = np.linalg.norm(q); q = q / L_; v = pm - J[I[a + 'L']]; t = v @ q; v = v - t[:, None] * q; return t / L_, np.arctan2(v[:, 0], -v[:, 1]), np.linalg.norm(v, axis=1)
    rugas = lambda e, k=1: (fbm(p * [1, 1, 2.2], e, 1) - .5) * .0035 * k
    ouro = cor('#d9a441') if u else cor('#d98f3a')
    alto_cabelo = sm(0, .006, hairline(c, p))
    if u:
        couro = cor('#2e2129'); couro = np.tile(couro, (len(p), 1)) * (1 + .35 * (fbm(p, 30) - .5))[:, None]
        poly = .0004 * np.sin(x * 900) * 0
        # maiô de couro
        d_top = np.minimum(.745 - z, .142 - ax + np.clip(.63 - z, 0, 1) * 1.1); d_bx = z - (.045 + .58 * ax); d = np.minimum(d_top, d_bx); d = np.where(br > .35, -.02, d); d = np.where(cab > .5, -.02, d)
        veste(d, couro, .44, None, dobra=rugas(16) * .8)
        e = (d > 0); bd = np.exp(-((d - .005) / .003) ** 2) * (d > 0); H += bd * .001
        for s0 in (.088 + .05 * np.clip(z - .45, -1, 1),): costura(np.where(e, ax - s0, 1.))
        Ro = np.maximum(Ro, .72 * e * np.exp(-((ax / .07) ** 2 + ((z - .13) / .10) ** 2)))
        # painel de couro violeta na frente
        pn = (1 - np.abs(z - .40) / .175) * .062 - ax; pn = np.where((y < -.04) & e, pn * .9, -.02); veste(pn, cor('#6d2f5f') * (1 + .3 * (fbm(p, 50) - .5))[:, None], .42, ouro, .0055, esp=.001)
        ml = np.minimum(abs(((x + z) / .026) % 1 - .5), abs(((x - z) / .026) % 1 - .5)) * .026; costura(np.where(pn > .008, ml, 1.), .0009, .0011)
        # faixa da cintura
        fx = .034 - abs(z - (.262 + .03 * sm(-.05, .05, -y) * 0)); veste(np.where(br > .3, -.02, fx), cor('#93406e') * (1 + .25 * (fbm(p * [1, 1, 7], 26) - .5))[:, None], .72, None, esp=.006, dobra=(fbm(p * [.4, .4, 9], 24) - .5) * .006)
        # luvas e botas
        gl = np.where(fora > .5, .2, np.where(br > .3, s_br - .125, -.02)); veste(gl, couro, .40, ouro, .012, dobra=rugas(26, .9) * (1 + 1.2 * np.exp(-((s_br - La) / .05) ** 2)))
        bt = np.where((z < .05) & (br < .3), -.055 + .05 * (-y - .05) - z, -.02); dob = rugas(18, 1.0) * (1 + 1.5 * np.exp(-((z + .29) / .05) ** 2) + 1.8 * np.exp(-((z + .70) / .06) ** 2)); veste(bt, couro, .38, ouro, .014, dobra=dob)
        costura(np.where((bt > .02) & (y > -.01) & (pe < .5), x - lado * np.interp(z, [-.75, -.29, .0], [.192, .152, .125]), 1.))
        for zz in (-.40, -.52): costura(np.where(bt > .02, z - zz - .02 * (y + .05) * 8, 1.))
    else:
        verm = cor('#7d0e1f'); verm2 = cor('#6c0c1c'); teal = cor('#1f4c58')
        tec = (np.sin(p[:, 0] * 2600) * np.sin(p[:, 2] * 2600)) * .00012
        d_top = np.minimum(np.minimum(.90 - z, .150 - ax + np.clip(.66 - z, 0, 1) * 1.1 - .62 * np.clip(z - .70, 0, 1) * 1.0), .2); d_lo = z + .060 + .105 * np.clip(1 - abs(ax - .135) / .095, 0, 1) * sm(-.02, .03, -y)
        d = np.minimum(d_top, d_lo); d = np.where((br > .35) & (z < .9), -.02, d); d = np.where(W[:, I['cabeca']] > .6, -.02, d)
        listra = sm(.5, .62, np.sin((z * 1.0 + abs(ax - .11) * 1.9) * 62 + 2.5 * (fbm(p, 9) - .5)) * .5 + .5) * 0
        abd = np.exp(-(ax / .004) ** 2) * (y < -.05) * sm(.24, .3, z) * sm(.60, .54, z)
        base = np.tile(verm, (len(p), 1)) * (1 + .18 * (fbm(p, 40) - .5))[:, None]; base = mix(base, np.tile(verm2, (len(p), 1)), listra); veste(d, base, .62, ouro, .017, dobra=tec + rugas(14, .55) - .0014 * abd)
        w = np.interp(z, [.16, .22, .30, .40, .5, .6, .70, .78, .86], [.40, .22, .115, .078, .098, .125, .090, .075, .09]); lat = np.where(d > .012, np.minimum(ax - w, d - .012), -.02); lat = np.where(z > .79, -.02, lat)
        veste(lat, np.tile(teal, (len(p), 1)) * (1 + .22 * (fbm(p, 40, 1) - .5))[:, None], .42, ouro, .0085, esp=.0012, dobra=tec + rugas(18, .5))
        # músculos marcados na roupa: abdome, peitoral e coxas
        ok = (d > .02) & (y < -.03) & (br < .3); dz_ = z - .012 * np.cos(ax * 60)
        sulco(np.where(ok & (z > .26) & (z < .60), ax, 1.), .0045, .0020, .28)
        for zz in (.345, .415, .485): sulco(np.where(ok & (ax < .060), dz_ - zz, 1.), .0045, .0018, .22)
        sulco(np.where(ok & (z > .24) & (z < .56), ax - (.064 + .10 * (z - .42) ** 2 * 6), 1.), .0055, .0020, .25)
        tc, ac, rc_ = membro('coxa', 'perna'); cx = (z < .12) & (pe < .1) & (d > 0)
        for a0, a1, t0, t1 in ((-.55, -.05, .12, .62), (.95, .35, .05, .62), (.35, .15, .30, .75)): sulco(np.where(cx & (tc > t0) & (tc < t1), (ac - np.interp(tc, [t0, t1], [a0, a1])) * rc_, 1.), .006, .0026, .28)
        gola = np.where((cab > .15) & (d > 0), z - .872, -.02)
        # botas altas
        bt = np.where((z < 0) & (br < .3), -.063 - .105 * np.clip(1 - abs(ax - .135) / .095, 0, 1) * sm(-.02, .03, -y) - z, -.02)
        cb = np.tile(cor('#1f5257'), (len(p), 1)) * (1 + .25 * (fbm(p, 36, 1) - .5))[:, None]; veste(bt, cb, .48, None, dobra=rugas(17, .8) + tec)
        tp, ap, rp_ = membro('perna', 'pe'); bo = (bt > .006) & (pe < .6); L2 = lambda m, d_: sulco(np.where(bo & m, d_, 1.), .0028, .0022, .62)
        jo = np.where(y < .02, .058 - np.hypot((ax - .152) * 1.0, (z + .30) * .78), -.02); veste(np.where(bt > 0, jo, -.02), cb * 1.08, .42, None, esp=.007); L2(jo < .004, jo)
        an_ = abs(ap); L2(tp > .02, (tp - (.16 + .10 * np.cos(ap))) * .42)                                     # volta de baixo da joelheira
        for s0 in (-1, 1): L2((tp > .22) & (tp < .82), (ap * s0 - np.interp(tp, [.22, .48, .82], [.55, 1.15, .62])) * rp_)   # canela
        L2(tp > .3, (tp - (.56 - .09 * np.cos(ap * 2))) * .42 + (an_ < 1.0) * .1); L2(tp > .5, (tp - (.86 + .03 * np.cos(ap))) * .42); L2(tp > .5, (tp - (.91 + .03 * np.cos(ap))) * .42)
        # luvas pretas
        gl = np.where(br > .5, s_mao + .012, -.02); veste(gl, np.tile(cor('#3a393f'), (len(p), 1)) * (1 + .3 * (fbm(p, 60) - .5))[:, None], .5, None, dobra=rugas(30, .8))
    # ---------- solado pintado ----------
    solo = pe * sm(.012, .004, z - c['V'][:, 2].min()); C = mix(C, np.tile(cor('#181216') if u else cor('#2a1a14'), (len(p), 1)), solo)
    # ---------- rosto ----------
    ys, xs = yy, xx; lip = cv2.imread(str(TEX / 'mpfb_lips.jpg'), 0)[ys, xs] / 255.
    boca = cv2.imread(str(TEX / 'mpfb_inside-mouth.jpg'), 0)[ys, xs] / 255.
    fc = np.where(face, 1., 0.)
    co = pm - (E + [.028, .01, -.036]); bl = np.exp(-(co ** 2).sum(1) / .0005) * fc; C = mix(C, C * [1.08, .74, .72], .55 * bl)
    nz = np.exp(-((ax / .016) ** 2 + ((z - E[2] + .036) / .012) ** 2)) * (y < E[1] - .01) * fc; C = mix(C, C * [1.05, .82, .8], .4 * nz)
    C = mix(C, np.tile(cor('#a8414f') if u else cor('#99433a'), (len(p), 1)) * (1 + .2 * (fbm(p, 300) - .5))[:, None], lip * (.85 if u else .72)); Ro = np.where(lip > .3, .3, Ro); H = H + lip * (np.sin(x * 2600 + 6 * ruido(p, 200)) * .00012)
    C = mix(C, np.tile(cor('#3a1216'), (len(p), 1)), boca)
    R0 = np.percentile(np.linalg.norm(c['V'][c['olho'] & (c['V'][:, 0] > 0)] - E, axis=1), 60)
    dx, dz = pm[:, 0] - E[0], z - E[2]                          # dx > 0 é para fora do rosto
    if u:
        so = np.exp(-(((dx - .006) / .021) ** 2 + ((dz - .008) / .0105) ** 2)) * fc * ~olho; C = mix(C, np.tile(cor('#5a1f4a'), (len(p), 1)), .88 * np.clip(so * 1.25, 0, 1))
    else:
        so = np.exp(-(((dx - .004) / .019) ** 2 + ((dz - .007) / .009) ** 2)) * fc * ~olho; C = mix(C, C * [.62, .5, .48], .6 * so)
    lash = sm(.0042, .0018, rd - R0) * (y < E[1] - .002) * ~olho * np.where(dz > -.002, 1, .55); C = mix(C, np.tile(cor('#140a0e'), (len(p), 1)), np.clip(lash, 0, 1) * fc)
    gat = np.exp(-(((dz - .0015 - .42 * (dx - .0135)) / .0014) ** 2)) * sm(.011, .0135, dx) * sm(.027, .019, dx) * fc; C = mix(C, np.tile(cor('#140a0e'), (len(p), 1)), (.95 if u else .5) * gat)
    bx = np.clip((dx + .019) / .045, 0, 1); arco = .0150 + .0105 * np.sin(np.clip(bx * 1.15, 0, 1) * 2.35) - .004 * bx; esp_ = np.interp(bx, [0, .15, .6, 1], [.0026, .0034, .0026, .0006]) * (1 if u else 1.15)
    sb = sm(1.25, .6, abs(dz - arco) / esp_) * (dx > -.0195) * (dx < .027) * fc * (.75 + .5 * (np.sin((dx * 1.4 + dz) * 3800 + 7 * ruido(p, 300)) * .5 + .5)); C = mix(C, np.tile(cor('#4d1c38') if u else cor('#1c110f'), (len(p), 1)), np.clip(sb, 0, .95)); H = H + sb * .0006
    # olhos
    dirx = (pm - E) / np.maximum(rd, 1e-6)[:, None]; fr_ = np.array([-.03, -1., -.03]); fr_ /= np.linalg.norm(fr_); an = np.arccos(np.clip(dirx @ fr_, -1, 1)); th = np.arctan2(dirx[:, 2], dirx[:, 0])
    esc = np.tile(cor('#ece5e0'), (len(p), 1)); esc = mix(esc, esc * [.95, .72, .70], sm(.75, 1.2, an) * .6)
    iris = (cor('#ffc23a') if u else cor('#6b3a1c')); raio = .7 + .5 * np.sin(th * 23 + 4 * ruido(p, 900)) ** 2; ic = np.tile(iris, (len(p), 1)) * (raio * np.interp(an, [.15, .3, .46], [1.5, 1.2, .6]))[:, None]
    ec = mix(esc, ic, sm(.49, .45, an)); ec = mix(ec, np.tile([.02, .012, .012], (len(p), 1)), sm(.21, .17, an)); ec = mix(ec, ec * .25, np.exp(-((an - .475) / .035) ** 2))
    ec = ec * (1 - .55 * sm(.1, .9, dirx[:, 2]))[:, None]; ec = mix(ec, np.ones((len(p), 3)), sm(.10, .06, np.hypot(dirx[:, 0] + .17, dirx[:, 2] - .20)) * (an < .6))
    C = np.where(olho[:, None], ec, C); Ro = np.where(olho, .08, Ro); H = np.where(olho, 0, H); Sk = np.where(olho, 0, Sk)
    # couro cabeludo
    hc = cor('#5a1f3e') if u else cor('#1d1211'); hm = alto_cabelo * (1 - olho); C = mix(C, np.tile(hc, (len(p), 1)) * (.7 + .5 * fbm(p * [1, .3, .3], 160))[:, None], hm); Ro = Ro * (1 - hm) + .6 * hm; Sk = Sk * (1 - hm)
    cv_ = np.clip(inter(c['cav']) / .0035, -1, 1) * (1 - olho); C = C * (1 - np.where(cv_ > 0, .42, .16) * cv_)[:, None]   # reentrâncias mais escuras, saliências mais claras
    # ---------- relevo -> normal no espaço do modelo ----------
    hh = np.zeros((T, T), np.float64); hh[yy, xx] = H; ok = np.zeros((T, T), np.uint8); ok[yy, xx] = 1
    hh = dilatar(hh[..., None], ok, 4)[..., 0]; gu = (np.roll(hh, -1, 1) - np.roll(hh, 1, 1))[yy, xx] / 2; gv = (np.roll(hh, -1, 0) - np.roll(hh, 1, 0))[yy, xx] / 2
    Pq = q[c['Fuv']]; Pv3 = c['V'][c['F']]; e1, e2 = Pq[:, 1] - Pq[:, 0], Pq[:, 2] - Pq[:, 0]; E1, E2 = Pv3[:, 1] - Pv3[:, 0], Pv3[:, 2] - Pv3[:, 0]
    dt = e1[:, 0] * e2[:, 1] - e2[:, 0] * e1[:, 1]; dt[abs(dt) < 1e-9] = 1e-9
    Pu = (E1 * e2[:, 1:2] - E2 * e1[:, 1:2]) / dt[:, None]; Pv = (E2 * e1[:, 0:1] - E1 * e2[:, 0:1]) / dt[:, None]; Pu, Pv = Pu[f], Pv[f]
    vol = np.einsum('ij,ij->i', n, np.cross(Pu, Pv)); vol = np.where(abs(vol) < 1e-12, 1e-12, vol)
    gr = (gu[:, None] * np.cross(Pv, n) + gv[:, None] * np.cross(n, Pu)) / vol[:, None]; gl_ = np.linalg.norm(gr, axis=1, keepdims=True); gr = gr / np.maximum(1, gl_ / 1.2)
    nn = n - gr; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    A = np.zeros((T, T, 3)); Nn = np.zeros((T, T, 3)); O = np.zeros((T, T, 3)); A[yy, xx] = np.clip(C, 0, 1); Nn[yy, xx] = nn * .5 + .5
    # canais: oclusão, rugosidade, e material (0 tecido, .5 pele, 1 metal)
    O[yy, xx] = np.c_[ao, np.clip(Ro, .05, 1), np.clip(np.where(Me > .5, 1., .5 * Sk), 0, 1)]
    return [dilatar(t, ok, 8) for t in (A, Nn, O)]

def hairline(c, p):
    """quanto o ponto está para dentro da linha do cabelo (metros)"""
    E = c['olhos'][0]; ax = abs(p[:, 0]); y, z = p[:, 1], p[:, 2]
    yr = y - c['J'][6][1]                                       # relativo ao centro da cabeça
    linha = np.interp(y, [E[1] - .03, E[1] + .004, E[1] + .035, E[1] + .075, E[1] + .10, E[1] + .135, E[1] + .22], [E[2] + .066, E[2] + .062, E[2] + .03, E[2] - .005, E[2] + .012, E[2] - .065, E[2] - .075])
    linha = linha - .01 * np.exp(-(ax / .02) ** 2) * (y < E[1] + .01)
    return np.where(z > E[2] - .09, z - linha, -.05)

def dilatar(im, ok, n):
    im = im.copy(); ok = ok.astype(bool).copy()
    for _ in range(n):
        s = np.zeros_like(im); w = np.zeros(ok.shape)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            o = np.roll(ok, (dy, dx), (0, 1)); s += np.roll(im, (dy, dx), (0, 1)) * o[..., None]; w += o
        m = ~ok & (w > 0); im[m] = s[m] / w[m][:, None]; ok |= m
    return im
