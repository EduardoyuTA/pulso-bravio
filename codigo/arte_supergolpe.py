"""Importa as artes do supergolpe (o corte que aparece quando um lutador solta o super).

Uso (na raiz do repositório):  python3 codigo/arte_supergolpe.py
Precisa do Pillow e do cwebp (apt install webp).

Entrada: artes/supergolpe/<id>.png, uma por lutador (o nome do arquivo é o id: iris, breu, matinta...). Dois formatos:

Formato 'faixa' (detectado sozinho: imagem sem transparência e pelo menos 1,6x mais larga que alta, como 2172x724):
  a cena inteira, com fundo, vira a faixa inclinada que atravessa a tela; o lutador fica do lado ESQUERDO da arte
  e o nome do golpe é escrito embaixo, à direita. É reduzida para 1280 px de largura.

Formato 'recorte':
  - pixel art em escala 1:1 (1 pixel da arte = 1 pixel da tela de 1152x648), até 560 px de altura e 560 de largura;
  - lutador olhando para a DIREITA (o jogo espelha quando quem solta o golpe está do lado direito);
  - fundo transparente, ou verde puro #00FF00 (o script recorta);
  - corpo cortado na altura da cintura ou do quadril fica melhor: a borda de baixo some atrás da faixa do golpe.
  Se a arte vier ampliada (cada pixel virou um bloco 2x2, 3x3...), o script volta para 1:1 sozinho,
  e se ainda passar de 560 px reduz pelo menor fator inteiro que couber, sem misturar pixels.

Saída: jogo/assets/<id>_super.webp ("quase sem perda", como as folhas) e a tabela SUPER_ART do jogo/index.html,
que diz ao jogo quais lutadores já têm arte (quem não tem usa o retrato grande da seleção).
"""
import os, re, subprocess, sys, tempfile
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'artes', 'supergolpe')
OUT = os.path.join(ROOT, 'jogo', 'assets')
HTML = os.path.join(ROOT, 'jogo', 'index.html')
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


WIDE_W = 1280  # largura da arte no formato 'faixa' (um pouco mais que a tela, para deslizar)


def load(path):
    """Devolve (imagem, formato). Imagem opaca e larga = 'faixa'; com transparência ou fundo verde = 'recorte'."""
    im = Image.open(path)
    a = np.array(im.convert('RGBA'))
    opaca = im.mode not in ('RGBA', 'LA', 'PA') or a[..., 3].min() == 255
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    verde = (g > 200) & (r < 90) & (b < 90)
    if opaca and a.shape[1] >= 1.6 * a.shape[0] and verde.mean() < .2:
        # cena larga com fundo: vira a faixa inteira do golpe
        w, h = im.size
        k = WIDE_W / w
        print(f'  {os.path.basename(path)}: cena larga {w}x{h}, formato faixa ({WIDE_W}x{round(h * k)})')
        return im.convert('RGB').resize((WIDE_W, round(h * k)), Image.LANCZOS), 'faixa'
    if opaca:  # sem transparência: recorta o verde do fundo
        a[verde, 3] = 0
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
    return Image.fromarray(a, 'RGBA'), 'recorte'


def main():
    have = {}
    ids = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith('.png') and re.fullmatch(r'[a-z]+', f[:-4]))
    for cid in ids:
        src = os.path.join(SRC, cid + '.png')
        im, fmt = load(src)
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as t:
            im.save(t.name)
        dst = os.path.join(OUT, cid + '_super.webp')
        # recorte: "quase sem perda", como as folhas; faixa é uma cena pintada, como as arenas: qualidade 95 basta
        q = ['-near_lossless', '20', '-exact'] if fmt == 'recorte' else ['-q', '95']
        subprocess.run(['cwebp', '-quiet', *q, '-m', '6', t.name, '-o', dst], check=True)
        os.unlink(t.name)
        have[cid] = fmt
        print(f'{cid}: {fmt} {im.width}x{im.height} -> {os.path.relpath(dst, ROOT)}')
    for f in os.listdir(OUT):  # arte removida: tira o arquivo velho
        if f.endswith('_super.webp') and f[:-len('_super.webp')] not in have:
            os.remove(os.path.join(OUT, f))
    html = open(HTML, encoding='utf8').read()
    tabela = 'const SUPER_ART={' + ','.join(f"{c}:'{m}'" for c, m in have.items()) + '};'
    html, n = re.subn(r"const SUPER_ART=\{[^}]*\};", tabela, html)
    if n != 1:
        sys.exit('não achei a linha const SUPER_ART={...} no index.html')
    open(HTML, 'w', encoding='utf8').write(html)
    print('com arte própria:', ', '.join(f'{c} ({m})' for c, m in have.items()) or 'nenhum (todos usam o retrato grande)')


if __name__ == '__main__':
    main()
