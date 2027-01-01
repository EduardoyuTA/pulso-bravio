"""Corpo 3D de cada lutadora: malha de base livre (MakeHuman, CC0, pelo pacote 'anny'), esqueleto reduzido e pesos.

Eixos do modelo: x = esquerda da lutadora, -y = frente, z = cima, em metros.
"""
import numpy as np, torch, anny

CORPOS = {
    'umbra': dict(
        fen=dict(gender=1., age=.71, muscle=.72, weight=.5, height=.66, proportions=.85),
        loc={'measure-waist-circ-incr': -.35, 'measure-hips-circ-incr': .45, 'torso-vshape-incr': .25, 'measure-thigh-circ-incr': .6,
             'chin-jaw-drop-incr': -.2, 'chin-width-incr': -.3, 'l-cheek-bones-incr': .5, 'r-cheek-bones-incr': .5, 'nose-scale-horiz-incr': -.35,
             'nose-point-up': .25, 'mouth-upperlip-volume-incr': .5, 'mouth-lowerlip-volume-incr': .5, 'l-eye-scale-incr': .35, 'r-eye-scale-incr': .35,
             'l-eye-corner2-up': .35, 'r-eye-corner2-up': .35, 'eyebrows-angle-up': .4, 'measure-neck-circ-incr': -.25, 'breast-point-incr': -1., 'breast-volume-vert-up': .3},
        face={'mouthSmileLeft': .35, 'mouthSmileRight': .15, 'browDownLeft': .85, 'browDownRight': .85, 'eyeSquintLeft': .25, 'eyeSquintRight': .25}),
    'elastica': dict(
        fen=dict(gender=.9, age=.71, muscle=1., weight=.6, height=.66, proportions=.75),
        loc={'measure-waist-circ-incr': -.35, 'measure-hips-circ-incr': .9, 'measure-thigh-circ-incr': 1., 'torso-vshape-incr': .5, 'measure-calf-circ-incr': .6,
             'l-upperarm-muscle-incr': .9, 'r-upperarm-muscle-incr': .9, 'l-upperarm-shoulder-muscle-incr': .9, 'r-upperarm-shoulder-muscle-incr': .9,
             'l-lowerarm-muscle-incr': .7, 'r-lowerarm-muscle-incr': .7, 'l-upperleg-muscle-incr': .8, 'r-upperleg-muscle-incr': .8,
             'l-lowerleg-muscle-incr': .7, 'r-lowerleg-muscle-incr': .7, 'measure-upperarm-circ-incr': .35, 'nose-scale-horiz-incr': .1, 'mouth-lowerlip-volume-incr': .4,
             'mouth-upperlip-volume-incr': .35, 'l-eye-scale-incr': .3, 'r-eye-scale-incr': .3, 'chin-width-incr': -.15, 'l-cheek-bones-incr': .4, 'r-cheek-bones-incr': .4,
             'l-foot-scale-incr': .25, 'r-foot-scale-incr': .25, 'torso-muscle-pectoral-incr': .3, 'torso-muscle-dorsi-incr': .6, 'breast-point-incr': -1., 'breast-volume-vert-up': .3},
        face={'mouthSmileLeft': .3, 'mouthSmileRight': .3, 'browDownLeft': .75, 'browDownRight': .75}),
}
# osso reduzido: (nome, pai, osso do anny que dá a posição, ossos do anny cujos pesos entram nele)
def ossos():
    B = [('quadril', -1, 'spine05', ['root', 'pelvis.L', 'pelvis.R', 'spine05']),
         ('col1', 0, 'spine04', ['spine04']), ('col2', 1, 'spine03', ['spine03']), ('col3', 2, 'spine02', ['spine02']), ('peito', 3, 'spine01', ['spine01']),
         ('pescoco', 4, 'neck01', ['neck01', 'neck02', 'neck03']), ('cabeca', 5, 'head', ['head', 'eye.L', 'eye.R'])]
    for s in 'LR':
        i = len(B)
        B += [('clav' + s, 4, 'clavicle.' + s, ['clavicle.' + s, 'shoulder01.' + s]), ('braco' + s, i, 'upperarm01.' + s, ['upperarm01.' + s, 'upperarm02.' + s]),
              ('ante' + s, i + 1, 'lowerarm01.' + s, ['lowerarm01.' + s]), ('antb' + s, i + 2, 'lowerarm02.' + s, ['lowerarm02.' + s]),
              ('mao' + s, i + 3, 'wrist.' + s, ['wrist.' + s] + [f'metacarpal{k}.{s}' for k in range(1, 5)])]
        h = i + 4
        for d in range(1, 6):
            for k in range(1, 4):
                B.append((f'd{d}{k}{s}', h if k == 1 else len(B) - 1, f'finger{d}-{k}.{s}', [f'finger{d}-{k}.{s}']))
    for s in 'LR':
        i = len(B)
        B += [('coxa' + s, 0, 'upperleg01.' + s, ['upperleg01.' + s, 'upperleg02.' + s]), ('perna' + s, i, 'lowerleg01.' + s, ['lowerleg01.' + s, 'lowerleg02.' + s]),
              ('pe' + s, i + 1, 'foot.' + s, ['foot.' + s]), ('dedos' + s, i + 2, 'toe3-1.' + s, [f'toe{d}-{k}.{s}' for d in range(1, 6) for k in range(1, 4) if (d, k) != (1, 3)])]
    return B
OSSOS = ossos()
NOMES = [b[0] for b in OSSOS]
PAIS = [b[1] for b in OSSOS]
_m = None
def modelo():
    global _m
    if _m is None:
        _m = anny.Anny(local_changes='default', facial_actions='all').to(dtype=torch.float32)
    return _m

def corpo(nome):
    m = modelo(); c = CORPOS[nome]
    with torch.no_grad():
        o = m(phenotype_kwargs=c['fen'], local_changes_kwargs=c['loc'], facial_actions=c['face'])
    V = o['rest_vertices'][0].numpy().astype(np.float64); H = o['rest_bone_heads'][0].numpy().astype(np.float64)
    lab = m.bone_labels; idx = {b: i for i, b in enumerate(lab)}
    J = np.array([H[idx[b[2]]] for b in OSSOS])
    mapa = np.zeros(len(lab), int)
    for k, b in enumerate(OSSOS):
        for q in b[3]: mapa[idx[q]] = k
    W = np.zeros((len(V), len(OSSOS)))
    bi, bw = m.vertex_bone_indices.numpy(), m.vertex_bone_weights.numpy()
    for j in range(bi.shape[1]): np.add.at(W, (np.arange(len(V)), mapa[bi[:, j]]), bw[:, j])
    F = m.faces.numpy(); uv = m.texture_coordinates.numpy().astype(np.float64); Fuv = m.face_texture_coordinate_indices.numpy()
    olhos = np.array([H[idx['eye.L']], H[idx['eye.R']]])
    # cabeça e mãos um pouco maiores, como nos desenhos
    for o, k in (('cabeca', 1.07), ('maoL', 1.08), ('maoR', 1.08)):
        j = NOMES.index(o); filhos = [j] + [i for i in range(len(OSSOS)) if o != 'cabeca' and OSSOS[i][0][0] == 'd' and OSSOS[i][0][-1] == o[-1] and OSSOS[i][0][1].isdigit()]
        w = W[:, filhos].sum(1, keepdims=True); V = V + w * (k - 1) * (V - J[j]); c0 = J[j].copy(); J[filhos] = c0 + k * (J[filhos] - c0)
        if o == 'cabeca': olhos = c0 + k * (olhos - c0)
    eW = np.zeros(len(V))
    for j in range(bi.shape[1]): eW += bw[:, j] * np.isin(bi[:, j], [idx['eye.L'], idx['eye.R']])
    return dict(olho=eW > .5, V=V, F=F, uv=uv, Fuv=Fuv, J=J, W=W, olhos=olhos)

def normais(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
