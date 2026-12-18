"""Importa as artes do supergolpe (o corte que aparece quando um lutador solta o super).

Uso (na raiz do repositório):  python3 codigo/arte_supergolpe.py
Precisa do Pillow e do cwebp (apt install webp).

Entrada: artes/supergolpe/<id>.png, uma por lutador (iris, breu, dalia, faisca, brasa, garanca, lastro, pulso, elastica, matinta).
  - pixel art em escala 1:1 (1 pixel da arte = 1 pixel da tela de 1152x648), até 560 px de altura e 560 de largura;
  - lutador olhando para a DIREITA (o jogo espelha quando quem solta o golpe está do lado direito);
  - fundo transparente, ou verde puro #00FF00 (o script recorta);
  - corpo cortado na altura da cintura ou do quadril fica melhor: a borda de baixo some atrás da faixa do golpe.
  Se a arte vier ampliada (cada pixel virou um bloco 2x2, 3x3...), o script volta para 1:1 sozinho,
  e se ainda passar de 560 px reduz pelo menor fator inteiro que couber, sem misturar pixels.

Saída: jogo/assets/<id>_super.webp ("quase sem perda", como as folhas) e a lista SUPER_ART do jogo/index.html,
que diz ao jogo quais lutadores já têm arte (quem não tem usa o retrato grande da seleção).
"""
import os, re, subprocess, sys, tempfile
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'artes', 'supergolpe')
OUT = os.path.join(ROOT, 'jogo', 'assets')
HTML = os.path.join(ROOT, 'jogo', 'index.html')
IDS = ['iris', 'breu', 'dalia', 'faisca', 'brasa', 'garanca', 'lastro', 'pulso', 'elastica', 'matinta']
MAX = 560


def pixel_scale(a):
    """Maior fator k em que a imagem é feita de blocos k x k iguais (arte ampliada sem filtro)."""
    h, w = a.shape[:2]
    for k in range(8, 1, -1):
        if h % k or w % k:
            continue
        small = a[::k, ::k]
        if np.array_equal(np.repeat(np.repeat(small, k, 0), k, 1), a):
            return k
    return 1


def load(path):
    im = Image.open(path)
    a = np.array(im.convert('RGBA'))
    if im.mode not in ('RGBA', 'LA', 'PA') or a[..., 3].min() == 255:
        # sem transparência: recorta o verde do fundo
        r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
        key = (g > 200) & (r < 90) & (b < 90)
        a[key, 3] = 0
    a[a[..., 3] == 0] = 0
    k = pixel_scale(a)
    if k > 1:
        a = a[::k, ::k]
        print(f'  {os.path.basename(path)}: arte ampliada {k}x, voltou para 1:1')
    ys, xs = np.nonzero(a[..., 3])
    if not len(ys):
        sys.exit(f'{path}: imagem toda transparente')
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape[:2]
    if h > MAX or w > MAX:
        k = -(-max(h, w) // MAX)
        a = a[::k, ::k]
        print(f'  {os.path.basename(path)}: {w}x{h} passa de {MAX}, reduzida por {k} (vizinho mais próximo)')
    return Image.fromarray(a, 'RGBA')


def main():
    have = []
    for cid in IDS:
        src = os.path.join(SRC, cid + '.png')
        if not os.path.exists(src):
            continue
        im = load(src)
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as t:
            im.save(t.name)
        dst = os.path.join(OUT, cid + '_super.webp')
        subprocess.run(['cwebp', '-quiet', '-near_lossless', '20', '-exact', '-m', '6', t.name, '-o', dst], check=True)
        os.unlink(t.name)
        have.append(cid)
        print(f'{cid}: {im.width}x{im.height} -> {os.path.relpath(dst, ROOT)}')
    for cid in IDS:  # arte removida: tira o arquivo velho
        old = os.path.join(OUT, cid + '_super.webp')
        if cid not in have and os.path.exists(old):
            os.remove(old)
    html = open(HTML, encoding='utf8').read()
    lista = 'const SUPER_ART=[' + ','.join(f"'{c}'" for c in have) + '];'
    html, n = re.subn(r"const SUPER_ART=\[[^\]]*\];", lista, html)
    if n != 1:
        sys.exit('não achei a linha const SUPER_ART=[...] no index.html')
    open(HTML, 'w', encoding='utf8').write(html)
    print('com arte própria:', ', '.join(have) or 'nenhum (todos usam o retrato grande)')


if __name__ == '__main__':
    main()
