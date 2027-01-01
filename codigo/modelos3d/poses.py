"""Passa as poses dos desenhos do Eduardo para o esqueleto 3D.

Entrada: pontos.json (pontos do corpo achados em cada quadro por pontos.py). Saída: poses_<id>.npz
com a rotação de cada osso, a raiz e o esticão dos braços, na medida dos desenhos (âncora nos pés, y para cima).
"""
import json, sys, numpy as np, torch
from pathlib import Path
DADOS = Path(__file__).resolve().parent / 'dados'
import corpo as K
torch.manual_seed(1)
N = {n: i for i, n in enumerate(K.NOMES)}
M0 = torch.tensor([[1., 0, 0], [0, 0, 1], [0, -1, 0]])          # modelo -> tela (x direita, y cima, z para a câmera)
ESTICA = ['spec1', 'spec2', 'spec3', 'grab0', 'grab1', 'grab2', 'spec21', 'strong1', 'cpunch1', 'jp1', 'jab1']

# acertos à mão onde o desenho esconde o braço ou a perna: posição no desenho (x, y), a partir da âncora
def consertos(nome, mp):
    def q(f): return mp[f'umbra/{f}']
    if nome != 'umbra': return
    a, b = q('jab1')['p'], q('strong1')['p']
    for m in (13, 15, 17, 19, 21): b[m] = [b[11][0] + a[m][0] - a[11][0], b[11][1] + a[m][1] - a[11][1], 1.]
    h = q('hkick1')['p']
    for m, x, y in ((23, 4, 103), (25, 50, 145), (27, 92, 175), (31, 110, 191), (29, 92, 168), (24, -10, 101), (26, -12, 52), (28, -15, 12), (32, 6, 4), (30, -20, 5)): h[m] = [x, y, 1.]
    for m in range(23, 33): q('hkick1')['w'][m] = [h[m][0] / 120, -h[m][1] / 120, q('kick1')['w'][m][2]]
    mp['umbra/super8'] = q('super7')
    for f, g in (('cpunch2', 'cpunch0'), ('ckick2', 'ckick0')): mp[f'umbra/{f}'] = q(g)
    # o braço de trás some debaixo da capa: fica em guarda, sem peso do palpite
    for f in ('idle0 idle1 idle2 idle3 walk0 walk1 walk2 walk3 walk4 walk5 jab0 jab1 jab2 strong1 strong2 kick0 kick1 kick2 hkick0 hkick1 hkick2 cpunch0 cpunch1 ckick0 ckick1 crouch0 cblock0 jp0 jp1 jp2 jk0 jk1 jk2 jump0 jump1 jump2 win0 win1 win2 win3 grab0 grab1 grab2 rise1 super10 super11 spec20').split():
        for m in (14, 16, 18, 20, 22): q(f)['p'][m][2] = 0.
LIVRE = ('hit', 'ko', 'rise', 'win', 'super3', 'super4', 'super5')   # quadros em que o rosto não precisa olhar para o adversário

def expm(w):                                                    # eixo-ângulo -> matriz
    t = (w * w).sum(-1, keepdim=True).add(1e-12).sqrt(); k = w / t; s, c = t.sin(), t.cos()
    x, y, z = k.unbind(-1); o = torch.zeros_like(x); S = torch.stack([o, -z, y, z, o, -x, -y, x, o], -1).view(*w.shape[:-1], 3, 3)
    return torch.eye(3) + s[..., None] * S + (1 - c)[..., None] * S @ S

def ajustar(nome, mp, passos=600):
    c = K.corpo(nome); J = torch.tensor(c['J'], dtype=torch.float32); V = c['V']; W = c['W']
    fr = [k.split('/')[1] for k in mp if k.startswith(nome + '/')]; B = len(fr)
    P = torch.tensor([mp[f'{nome}/{k}']['p'] for k in fr]); Wd = torch.tensor([mp[f'{nome}/{k}']['w'] for k in fr]) * torch.tensor([1., -1, -1])
    cab = np.where(W[:, N['cabeca']] > .9)[0]; nariz = V[cab[V[cab][:, 1].argmin()]]; ol = [V[cab[(s * V[cab][:, 0]).argmax()]] for s in (1, -1)]
    guarda = torch.tensor([[0. if nome == 'umbra' and mp[f'{nome}/{k}']['p'][14][2] > 0 or nome != 'umbra' else 1.] for k in fr])
    olha = torch.tensor([0. if k.startswith(LIVRE) else 1. for k in fr])
    pt = {}                                                     # ponto do mediapipe -> (osso, posição no modelo)
    pt[0] = ('cabeca', nariz); pt[7] = ('cabeca', ol[0]); pt[8] = ('cabeca', ol[1])
    for k, s in enumerate('LR'):
        for m, o in ((11, 'braco'), (13, 'ante'), (15, 'mao'), (23, 'coxa'), (25, 'perna'), (27, 'pe')): pt[m + k] = (o + s, c['J'][N[o + s]])
        pt[17 + k] = (f'mao{s}', c['J'][N['d51' + s]]); pt[19 + k] = (f'mao{s}', c['J'][N['d21' + s]])
        pe = np.where(W[:, N['pe' + s]] + W[:, N['dedos' + s]] > .8)[0]; pt[31 + k] = (f'pe{s}', V[pe[V[pe][:, 1].argmin()]]); pt[29 + k] = (f'pe{s}', V[pe[V[pe][:, 1].argmax()]])
    mk = sorted(pt); mo = [N[pt[m][0]] for m in mk]; mr = torch.tensor(np.array([pt[m][1] - c['J'][N[pt[m][0]]] for m in mk]), dtype=torch.float32)
    wt = P[:, mk, 2].clamp(0, 1) ** 1.5
    for m, v in ((0, .7), (7, .5), (8, .5), (17, .25), (18, .25), (19, .25), (20, .25), (29, .5), (30, .5), (31, .6), (32, .6)): wt[:, mk.index(m)] *= v
    alvo = P[:, mk, :2]
    # inclinação inicial do tronco pelo desenho
    tr = P[:, 11:13, :2].mean(1) - P[:, 23:25, :2].mean(1); ang = torch.atan2(-tr[:, 0], tr[:, 1])
    Z = torch.zeros
    par = dict(raiz=torch.stack([Z(B), torch.full((B,), .6), Z(B)], -1), col=Z(B, 3), pesc=Z(B, 3), cab=Z(B, 3), esc=torch.tensor(118.), t=torch.cat([P[:, 23:25, :2].mean(1), Z(B, 1)], 1) / 100)
    for s in 'LR':
        par.update({'clav' + s: Z(B, 3), 'braco' + s: Z(B, 3), 'cot' + s: torch.full((B,), .8), 'tor' + s: Z(B), 'mao' + s: Z(B, 3), 'coxa' + s: Z(B, 3), 'joe' + s: torch.full((B,), .4), 'pe' + s: Z(B, 3), 'est' + s: Z(B)})
    par = {k: v.clone().requires_grad_(True) for k, v in par.items()}
    def eixo(v): v = v / v.norm(); return v
    jx = {}
    for s in 'LR':
        u = J[N['ante' + s]] - J[N['braco' + s]]; f = J[N['mao' + s]] - J[N['ante' + s]]; jx['cot' + s] = eixo(torch.linalg.cross(u, f)); jx['tor' + s] = eixo(f)
        u = J[N['perna' + s]] - J[N['coxa' + s]]; e = torch.tensor([1., 0, 0]); jx['joe' + s] = eixo(e - (e @ eixo(u)) * eixo(u))
    R0 = expm(torch.stack([Z(B), Z(B), ang], -1))
    pode = torch.tensor([[1. if nome == 'elastica' and k in ESTICA else 0.] for k in fr])[:, 0]
    nu = len(K.NOMES)
    def locais(p):
        I = torch.eye(3).expand(B, 3, 3); R = [I] * nu
        R[0] = R0 @ expm(p['raiz']) @ M0
        for o in ('col1', 'col2', 'col3', 'peito'): R[N[o]] = expm(p['col'] / 4)
        R[N['pescoco']] = expm(p['pesc']); R[N['cabeca']] = expm(p['cab'])
        for s in 'LR':
            R[N['clav' + s]] = expm(p['clav' + s]); R[N['braco' + s]] = expm(p['braco' + s]); R[N['ante' + s]] = expm(p['cot' + s][:, None] * jx['cot' + s])
            R[N['antb' + s]] = expm(p['tor' + s][:, None] * jx['tor' + s]); R[N['mao' + s]] = expm(p['mao' + s])
            R[N['coxa' + s]] = expm(p['coxa' + s]); R[N['perna' + s]] = expm(p['joe' + s][:, None] * jx['joe' + s]); R[N['pe' + s]] = expm(p['pe' + s])
        return R
    def frente(p, R=None):
        R = R or locais(p); G = [None] * nu; X = [None] * nu; e = p['esc'] / 100
        est = {s: 1 + pode * torch.sigmoid(p['est' + s] - 2) * 1.3 for s in 'LR'}
        for j in range(nu):
            q = K.PAIS[j]
            if q < 0: G[j] = R[j]; X[j] = p['t'] / e; continue
            d = J[j] - J[q]
            nm = K.NOMES[j]
            v = (G[q] @ d)
            if nm[:-1] in ('ante', 'antb', 'mao'): v = v * est[nm[-1]][:, None]
            G[j] = G[q] @ R[j]; X[j] = X[q] + v
        return G, X, est
    opt = torch.optim.Adam([{'params': [par['esc']], 'lr': .05}, {'params': [v for k, v in par.items() if k != 'esc'], 'lr': .03}])
    hid = {k: i for i, k in enumerate(mk)}
    vis3 = P[..., 2]
    for it in range(passos):
        if it == passos * 2 // 3: opt.param_groups[1]['lr'] = .01
        G, X, est = frente(par)
        pos = torch.stack([X[o] + (G[o] @ r) for o, r in zip(mo, mr)], 1)
        pr = pos[..., :2] * par['esc']
        e2 = ((pr - alvo) ** 2).sum(-1); L = (wt * e2 / (1 + e2 / 900)).sum(1).mean() / 40
        # direção 3D dos membros, apoio fraco para saber o que está na frente
        q = dict(zip(mk, pos.unbind(1))); d3 = 0
        for a, b in ((11, 12), (23, 24), (11, 13), (13, 15), (12, 14), (14, 16), (23, 25), (25, 27), (24, 26), (26, 28), (7, 8)):
            u = q[b] - q[a]; v = Wd[:, b] - Wd[:, a]; cs = (u * v).sum(-1) / (u.norm(dim=-1) * v.norm(dim=-1) + 1e-6)
            d3 = d3 + ((1 - cs) * torch.minimum(vis3[:, a], vis3[:, b]) * (.5 if a in (7, 11, 23) and b in (8, 12, 24) else 1)).mean()
        L = L + .8 * d3
        reg = .5 * (par['col'] ** 2).sum(-1).mean() + .9 * (par['pesc'] ** 2).sum(-1).mean() + .9 * (par['cab'] ** 2).sum(-1).mean()
        for s in 'LR':
            reg = reg + 3 * (par['clav' + s] ** 2).sum(-1).mean() + .12 * (par['braco' + s] ** 2).sum(-1).mean() + .5 * (par['tor' + s] ** 2).mean() + 1.2 * (par['mao' + s] ** 2).sum(-1).mean() + 1.0 * (par['pe' + s] ** 2).sum(-1).mean()
            reg = reg + .15 * (par['coxa' + s] ** 2).sum(-1).mean() + .3 * (par['coxa' + s][:, 2] ** 2).mean() + .05 * (par['cot' + s] - .9).pow(2).mean()
            for k, lo, hi in (('cot', -.25, 2.2), ('joe', .03, 2.5)): v = par[k + s]; reg = reg + 20 * ((lo - v).clamp(min=0) ** 2 + (v - hi).clamp(min=0) ** 2).mean()
            reg = reg + .4 * (pode * (est[s] - 1)).pow(2).mean()
        # braço de trás escondido: punho junto do peito
        alvoG = X[N['peito']] + (G[N['peito']] @ torch.tensor([-.06, -.25, -.03])); reg = reg + 12 * (guarda * (X[N['maoR']] - alvoG) ** 2).sum(-1).mean()
        fc = G[N['cabeca']] @ torch.tensor([0., -1, 0]); reg = reg + 3 * (olha * (1 - fc @ eixo(torch.tensor([1., -.05, .22])))).mean()
        reg = reg + .05 * (par['t'][:, 2] ** 2).mean()
        L = L + .25 * reg
        opt.zero_grad(); L.backward(); opt.step()
        if it % 300 == 0 or it == passos - 1: print(nome, it, round(float(L.detach()), 3), 'escala', round(float(par['esc'].detach()), 1), 'erro px', round(float((wt * e2.sqrt()).sum().detach() / wt.sum()), 2))
    with torch.no_grad():
        R = locais(par); G, X, est = frente(par, R); R = torch.stack([r.expand(B, 3, 3) for r in R], 1)
        # cabeça: nos golpes o rosto olha para o adversário; no supergolpe, para o orbe lá em cima
        from scipy.spatial.transform import Rotation as Ro
        pt_, cb, pc = N['peito'], N['cabeca'], N['pescoco']
        for i, k in enumerate(fr):
            if not olha[i] and not k.startswith('super'): continue
            olhar = Ro.from_euler('yz', [70, 30 if k in ('super4', 'super5') else -3], degrees=True)
            q = (Ro.from_matrix(G[pt_][i].numpy().astype(float)).inv() * olhar * Ro.from_matrix(M0.numpy().astype(float))).as_rotvec(); t = np.linalg.norm(q); q = q * min(1, 1.35 / max(t, 1e-6)) / 2
            R[i, pc] = R[i, cb] = torch.tensor(Ro.from_rotvec(q).as_matrix(), dtype=torch.float32)
        err = ((wt * e2.sqrt()).sum(1) / wt.sum(1)).numpy()
    np.savez(DADOS / f'poses_{nome}.npz', fr=np.array(fr), R=R.numpy(), raiz=(par['t'] * 100 / par['esc']).detach().numpy(), esc=float(par['esc']), est=torch.stack([est['L'], est['R']], 1).numpy(), err=err)
    print('piores', sorted(zip(err.round(1).tolist(), fr))[-8:])

if __name__ == '__main__':
    mp = json.load(open(DADOS / 'pontos.json')); consertos(sys.argv[1], mp); ajustar(sys.argv[1], mp)
