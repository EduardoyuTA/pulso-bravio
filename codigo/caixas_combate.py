"""Calcula as caixas de vulnerabilidade (hurtboxes) de cada quadro a partir do próprio desenho
e grava em jogo/assets/sprites.json (campo "hurt" de cada quadro).

Uso: python3 codigo/caixas_combate.py jogo/assets
(o importar_artes.py chama este passo no fim, então normalmente não é preciso rodar à mão)

Cada quadro ganha até 5 faixas horizontais [x0, x1, y0, y1] na mesma convenção de "body"/"reach":
x relativo à origem (positivo = para a frente do lutador), y = altura acima do chão, já na escala do jogo.
Em cada faixa só contam colunas com pixels suficientes, para que pontas de cabelo, fitas e roupa solta
não aumentem a área atingível. O jogo ainda limita a parte de trás de cada faixa pela largura do tronco.
"""
import sys, os, json
import numpy as np
from PIL import Image

BANDS = 5


def hurt_bands(mask, ax, ay, sc):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return []
    top, bot = ys.min(), ys.max()
    out = []
    edges = np.linspace(top, bot + 1, BANDS + 1).round().astype(int)
    for b in range(BANDS):
        r0, r1 = edges[b], edges[b + 1]
        if r1 <= r0:
            continue
        band = mask[r0:r1]
        cnt = band.sum(axis=0)
        need = max(4, int(0.18 * (r1 - r0)))
        cols = np.nonzero(cnt >= need)[0]
        if len(cols) == 0:
            continue
        x0, x1 = cols.min(), cols.max()
        out.append([int(round((x0 - ax) * sc)), int(round((x1 + 1 - ax) * sc)) - 3,
                    int(round((ay - r1) * sc)), int(round((ay - r0) * sc))])
    return out


def run(assets):
    path = os.path.join(assets, 'sprites.json')
    meta = json.load(open(path, encoding='utf-8'))
    sc = meta.get('scale', 1.45)
    for cid, ch in meta['chars'].items():
        atlas = np.array(Image.open(os.path.join(assets, ch['sheet'])).convert('RGBA'))[..., 3] > 0
        k = ch.get('res', 1)   # folha em alta definição: volta para a medida do desenho
        atlas = atlas[k // 2::k, k // 2::k]
        for an in ch['anims'].values():
            for f in an['frames']:
                m = atlas[f['y']:f['y'] + f['h'], f['x']:f['x'] + f['w']]
                f['hurt'] = hurt_bands(m, f['ax'], f['ay'], sc)
    json.dump(meta, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    print('hurtboxes gravadas em', path)


if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv) > 1 else 'jogo/assets')
