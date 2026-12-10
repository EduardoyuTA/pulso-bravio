"""Junta os golpes novos do Eduardo (agarrão e 2º especial) às folhas de cada lutador.

Uso (na raiz do repositório):
    python3 codigo/importar_golpes.py <Pulso-Bravio-Golpes-Originais> artes/Pulso-Bravio-Artes
    python3 codigo/importar_artes.py artes/Pulso-Bravio-Artes jogo/assets
    python3 codigo/otimizar_sprites.py jogo/assets

A pasta do Eduardo tem uma subpasta por lutador com 6 quadros 384x320 em fundo verde chapado (#00FF00):
    01-aproximacao, 02-agarrao, 03-lancamento   -> animação "agarrao"    (folhas/agarrao.png)
    04-preparacao, 05-especial, 06-recuperacao  -> animação "especial-2" (folhas/especial-2.png)
Os quadros já vêm com a origem nos pés (192, 290). O script:
  - troca o verde exato por transparente (o verde não aparece em nenhuma outra parte do desenho, então
    não sobra borda; a flor da Dália já é vazada nas folhas antigas e continua igual);
  - reduz a Elástica para 0,8 em torno dos pés, como no resto das folhas dela;
  - grava folhas/<anim>.png, quadros/<anim>/NN.png e acrescenta as duas animações no animacoes.json.
"""
import sys, os, json
import numpy as np
from PIL import Image

CELL = (384, 320)
ORIG = (192, 290)
ANIMS = {
    'agarrao': {'nome': 'Agarrão', 'fps': 8, 'src': ['01-aproximacao', '02-agarrao', '03-lancamento']},
    'especial-2': {'nome': 'Especial 2', 'fps': 8, 'src': ['04-preparacao', '05-especial', '06-recuperacao']},
}
SCALE = {'Elastica': 0.8}


def key_green(im):
    a = np.array(im.convert('RGBA'))
    g = (a[..., 0] == 0) & (a[..., 1] == 255) & (a[..., 2] == 0)
    a[g] = 0
    a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    a[a[..., 3] == 0] = 0
    return Image.fromarray(a)


def rescale(im, s):
    """Reduz em torno da origem nos pés, com alfa 0/255 e cor pré-multiplicada (sem halo escuro)."""
    a = np.array(im).astype(np.float32) / 255
    rgb = a[..., :3] * a[..., 3:4]
    pm = Image.fromarray((np.dstack([rgb, a[..., 3:4]]) * 255).round().astype('uint8'))
    w, h = CELL
    nw, nh = round(w * s), round(h * s)
    small = np.array(pm.resize((nw, nh), Image.LANCZOS)).astype(np.float32)
    al = small[..., 3:4]
    rgb = np.where(al > 0, small[..., :3] * 255 / np.maximum(al, 1), 0)
    out = np.dstack([rgb, np.where(al >= 128, 255, 0)]).clip(0, 255).astype('uint8')
    out[out[..., 3] == 0] = 0
    cell = Image.new('RGBA', CELL, (0, 0, 0, 0))
    cell.paste(Image.fromarray(out), (round(ORIG[0] - ORIG[0] * s), round(ORIG[1] - ORIG[1] * s)))
    return cell


def run(src, dst):
    for d in sorted(os.listdir(src)):
        sd, dd = os.path.join(src, d), os.path.join(dst, d)
        jp = os.path.join(dd, 'animacoes.json')
        if not os.path.isdir(sd) or not os.path.exists(jp):
            continue
        raw = open(jp, 'rb').read()
        nl = '\r\n' if b'\r\n' in raw else '\n'
        j = json.loads(raw.decode('utf-8'))
        assert tuple(j['celula']) == CELL and tuple(j['origem']) == ORIG, d
        for key, spec in ANIMS.items():
            frames = []
            for name in spec['src']:
                im = key_green(Image.open(os.path.join(sd, name + '.png')))
                assert im.size == CELL, (d, name, im.size)
                if d in SCALE:
                    im = rescale(im, SCALE[d])
                frames.append(im)
            os.makedirs(os.path.join(dd, 'folhas'), exist_ok=True)
            os.makedirs(os.path.join(dd, 'quadros', key), exist_ok=True)
            sheet = Image.new('RGBA', (CELL[0] * len(frames), CELL[1]), (0, 0, 0, 0))
            files = []
            for i, im in enumerate(frames):
                sheet.paste(im, (i * CELL[0], 0))
                rel = f'quadros/{key}/{i + 1:02d}.png'
                im.save(os.path.join(dd, rel), optimize=True)
                files.append(rel)
            sheet.save(os.path.join(dd, 'folhas', key + '.png'), optimize=True)
            j['animacoes'][key] = {'nome': spec['nome'], 'fps': spec['fps'], 'repetir': False,
                                   'folha': f'folhas/{key}.png', 'arquivos': files, 'quadros': len(frames),
                                   'largura': CELL[0], 'altura': CELL[1]}
        with open(jp, 'w', encoding='utf-8', newline=nl) as fo:  # mantém o fim de linha do arquivo
            fo.write(json.dumps(j, ensure_ascii=False, indent=2) + ('\n' if raw.endswith(b'\n') else ''))
        print(d, 'ok')


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2])
