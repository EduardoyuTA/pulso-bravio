"""Deixa os sprites leves para o navegador.

Uso (na raiz do repositório, depois de importar_artes.py):
    python3 codigo/otimizar_sprites.py jogo/assets

Para cada lutador de sprites.json:
  1. regrava <id>.webp em "quase sem perda" (cwebp -near_lossless), que mexe no máximo
     alguns tons por canal e não borra contorno nem muda a grade de pixel;
  2. gera <id>_parado.webp, uma folha pequena só com os quadros parados, usada na
     seleção e na tela VS antes de a folha inteira terminar de baixar.

Um lutador já otimizado (campo "opt" em sprites.json) não é recomprimido: rodar duas
vezes não acumula perda. importar_artes.py regrava a folha sem perda e apaga o campo,
então basta rodar este script de novo depois de importar.
Lutador em alta definição (campo "res", ver realcar_sprites.py) é gravado com perda leve (qualidade 90): o traço dele
é liso, não há grade de pixel para preservar, e sem perda a folha passaria de 5 MB.
Precisa do cwebp (pacote "webp" no Linux, "brew install webp" no Mac).
"""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

NEAR = 20  # 0 = mais compressão, 100 = sem perda; 20 erra no máximo ~8 de 255 por canal


def cwebp(png, out):
    subprocess.run(['cwebp', '-quiet', '-lossless', '-near_lossless', str(NEAR), '-z', '9', '-exact', png, '-o', out], check=True)


def cwebp_hd(png, out):
    subprocess.run(['cwebp', '-quiet', '-q', '90', '-alpha_q', '100', '-m', '4', '-sharp_yuv', '-mt', png, '-o', out], check=True)


def main(assets):
    path = os.path.join(assets, 'sprites.json')
    meta = json.load(open(path, encoding='utf-8'))
    tmp = tempfile.mkdtemp()
    def um(par):
        cid, c = par
        sheet = os.path.join(assets, c['sheet'])
        k = c.get('res', 1); enc = cwebp_hd if k > 1 else cwebp
        im = Image.open(sheet).convert('RGBA')
        before = os.path.getsize(sheet)
        # folha do parado: quadros lado a lado, mesma escala e mesma origem nos pés
        fr = c['anims']['idle']['frames']
        idle = Image.new('RGBA', ((sum(f['w'] for f in fr) + len(fr)) * k, max(f['h'] for f in fr) * k))
        pos, x = [], 0
        for f in fr:
            idle.paste(im.crop((f['x'] * k, f['y'] * k, (f['x'] + f['w']) * k, (f['y'] + f['h']) * k)), (x * k, 0))
            pos.append({'x': x, 'y': 0}); x += f['w'] + 1
        p = os.path.join(tmp, cid + '_parado.png'); idle.save(p)
        if c.get('opt') != NEAR or k == 1: enc(p, os.path.join(assets, cid + '_parado.webp'))
        c['idleSheet'] = {'sheet': cid + '_parado.webp', 'frames': pos}
        if c.get('opt') != NEAR:
            p = os.path.join(tmp, cid + '.png'); im.save(p)
            enc(p, sheet); c['opt'] = NEAR
        print(f'{cid:8s} {before // 1024:5d} KB -> {os.path.getsize(sheet) // 1024:5d} KB'
              f'  (parado {os.path.getsize(os.path.join(assets, cid + "_parado.webp")) // 1024} KB)')
    with ThreadPoolExecutor(os.cpu_count()) as ex: list(ex.map(um, meta['chars'].items()))
    json.dump(meta, open(path, 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'jogo/assets')
