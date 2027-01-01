"""Separa da folha desenhada os efeitos pintados junto com o corpo (magia da Umbra, laço da Elástica).

O modelo 3D substitui só o corpo; estes recortes são desenhados por cima (ou por trás) dele, no mesmo ponto do quadro.
Uso: python3 efeitos.py   (grava jogo/assets/3d/<id>_efeitos.webp e devolve as medidas para o montar.py)
"""
import json, re
from pathlib import Path
import cv2, numpy as np
from PIL import Image

ASSETS = Path(__file__).resolve().parents[2] / 'jogo/assets'
CHEIO = re.compile('spec[123]$|super[4578]$'); TRAS = re.compile('spec2[012]$'); ROSA = re.compile('grab[12]$')   # orbe cheia; portal atrás do corpo; magia rosa
SEM = {'umbra': re.compile('spec0$'), 'elastica': re.compile('(?!spec21$)')}

def limpa(m, n):
    k, r, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8); return np.isin(r, [i for i in range(1, k) if st[i, 4] >= n])

def mascara(id, nome, im):
    h = cv2.cvtColor(im[..., :3], cv2.COLOR_RGB2HSV).astype(int); H, S, V = h[..., 0], h[..., 1], h[..., 2]; a = im[..., 3] > 20; alt, larg = a.shape
    if id == 'elastica':                                          # laço rosa abaixo do braço
        y, x = np.mgrid[:alt, :larg]; return limpa(a & ((H > 160) | (H < 4)) & (S > 60) & (V > 70) & (x > larg * .595) & (y > alt * .21) & (y < alt * .66), 200)
    if ROSA.match(nome): return limpa(a & (H > 139) & (H < 158) & (S > 105) & (V > 120), 10)
    c = a & (H > 72) & (H < 106) & (S > 45) & ((V > 40) | bool(TRAS.match(nome) or CHEIO.match(nome))); forte = limpa(c & (S > 90) & (V > 110), 24)
    k, r = cv2.connectedComponents(c.astype(np.uint8), connectivity=8); m = np.isin(r, np.unique(r[forte & c])) & c
    if not forte.any(): return forte
    branco = a & (V > 185) & (((S < 130) & (H > 55) & (H < 115)) | (S < 32))     # miolo branco encostado no ciano
    for _ in range(22): m = m | (cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & branco)
    if CHEIO.match(nome):
        ct, _ = cv2.findContours(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); M = max(ct, key=cv2.contourArea); z = np.zeros(m.shape, np.uint8); cv2.drawContours(z, [M], -1, 1, -1); m = m | (z.astype(bool) & a & ~((H > 120) & (S > 40) & (V > 45)))
    return m

def efeitos(id):
    c = json.loads((ASSETS / 'sprites.json').read_text())['chars'][id]; k = c.get('res', 1); folha = np.array(Image.open(ASSETS / c['sheet']).convert('RGBA')); P = []
    for n, an in c['anims'].items():
        for i, f in enumerate(an['frames']):
            nome = f'{n}{i}'
            if SEM[id].match(nome): continue
            x, y, w, h = [int(f[q] * k) for q in 'xywh']; im = folha[y:y + h, x:x + w]; m = mascara(id, nome, im)
            if m.sum() < 120: continue
            al = im[..., 3] / 255 * np.maximum(m, cv2.GaussianBlur(m.astype(np.float32), (3, 3), 0) * .8); ys, xs = np.where(al > .03); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            q = im.copy(); q[..., 3] = al * 255; P.append((nome, q[y0:y1, x0:x1], f['ax'] * k - x0, f['ay'] * k - y0))
    L = 1400; P.sort(key=lambda p: -p[1].shape[0]); x = y = alt = 0; pos = {}; itens = []
    for nome, q, ax, ay in P:
        h, w = q.shape[:2]
        if x + w > L: x = 0; y += alt + 4; alt = 0
        itens.append((q, x, y)); pos[nome] = dict(x=x, y=y, w=w, h=h, ax=round(float(ax), 1), ay=round(float(ay), 1), tras=int(bool(TRAS.match(nome)))); x += w + 4; alt = max(alt, h)
    S = np.zeros((y + alt, max(a + q.shape[1] for q, a, _ in itens), 4), np.uint8)
    for q, a, b in itens: S[b:b + q.shape[0], a:a + q.shape[1]] = q
    (ASSETS / '3d').mkdir(exist_ok=True); Image.fromarray(S).save(ASSETS / f'3d/{id}_efeitos.webp', quality=88, method=6); return dict(k=k, q=pos)

if __name__ == '__main__':
    for i in ('umbra', 'elastica'): e = efeitos(i); print(i, len(e['q']), list(e['q']))
