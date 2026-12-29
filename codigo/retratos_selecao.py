"""Gera as imagens da tela de seleção a partir das artes do Eduardo.

Uso (na raiz do repositório):  python3 codigo/retratos_selecao.py
Precisa do cwebp (apt install webp) e do Pillow.

- artes/retratos/grandes/<id>.png (627x627, retrato grande com o cais ao fundo)
    -> jogo/assets/<id>_grande.webp  (mesmo tamanho, "quase sem perda" near_lossless 20)
- recorte quadrado do rosto de cada retrato grande, em tamanho nativo (sem reamostrar a pixel art)
    -> jogo/assets/rostos.webp  (tira 11 x 240 px, na ordem de IDS)
  (se existir artes/retratos/rostos/<id>.png, esse close 240x240 entra na tira no lugar do recorte)
- jogo/assets/arena.jpg (Porto de Manaus) recolorido para o anoitecer
    -> jogo/assets/selecao_fundo.jpg
"""
import os, subprocess, tempfile
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'artes', 'retratos', 'grandes')
OUT = os.path.join(ROOT, 'jogo', 'assets')
IDS = ['iris', 'breu', 'dalia', 'faisca', 'brasa', 'garanca', 'lastro', 'pulso', 'elastica', 'matinta', 'umbra']
FACE = 240  # lado do recorte do rosto, em pixels do retrato de 627
# centro do rosto em cada retrato de 627 px
CENTER = {'iris': (355, 165), 'breu': (310, 140), 'dalia': (330, 140), 'faisca': (320, 135),
          'brasa': (322, 160), 'garanca': (320, 178), 'lastro': (320, 152), 'pulso': (322, 160), 'elastica': (330, 150), 'matinta': (320, 160), 'umbra': (310, 205)}


def webp(src, dst):
    subprocess.run(['cwebp', '-quiet', '-near_lossless', '20', '-m', '6', src, '-o', dst], check=True)


def main():
    strip = Image.new('RGB', (FACE * len(IDS), FACE))
    for i, cid in enumerate(IDS):
        src = os.path.join(SRC, cid + '.png')
        webp(src, os.path.join(OUT, cid + '_grande.webp'))
        im = Image.open(src).convert('RGB')
        rosto = os.path.join(ROOT, 'artes', 'retratos', 'rostos', cid + '.png')
        if os.path.exists(rosto):  # close próprio do Eduardo (240x240), no lugar do recorte do retrato grande
            strip.paste(Image.open(rosto).convert('RGB').resize((FACE, FACE), Image.LANCZOS), (i * FACE, 0))
            continue
        cx, cy = CENTER[cid]
        strip.paste(im.crop((cx - FACE // 2, cy - FACE // 2, cx + FACE // 2, cy + FACE // 2)), (i * FACE, 0))
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, 'rostos.png')
        strip.save(p)
        webp(p, os.path.join(OUT, 'rostos.webp'))

    a = np.asarray(Image.open(os.path.join(OUT, 'arena.jpg')).convert('RGB')).astype(float) / 255
    lum = a @ [.3, .55, .15]
    dark = np.stack([lum * .30 + .04, lum * .36 + .05, lum * .72 + .13], -1)
    out = dark * .8 + a * .2 * .55
    yy = np.arange(lum.shape[0])[:, None] / lum.shape[0]
    warm = np.clip((a[..., 0] - a[..., 2] - .25) * 3, 0, 1) * np.clip((lum - .6) * 3, 0, 1) * (yy > .4)
    out = out * (1 - warm[..., None]) + np.array([1, .75, .35]) * warm[..., None]
    Image.fromarray((np.clip(out * .9, 0, 1) * 255).astype('uint8')).save(os.path.join(OUT, 'selecao_fundo.jpg'), quality=88)


if __name__ == '__main__':
    main()
