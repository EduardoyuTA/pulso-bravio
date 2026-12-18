"""Importa a pasta Pulso-Bravio-Artes (formato do Eduardo: animacoes.json + folhas/*.png,
células de tamanho fixo com origem nos pés) para o jogo.

Uso: python3 importar_artes.py <Pulso-Bravio-Artes> <jogo/assets> [escala]
Gera assets/<id>.png (atlas dos quadros recortados), assets/<id>_fx.png e assets/sprites.json (versão 3).
"""
import sys, os, json, unicodedata
import numpy as np
from PIL import Image

NAMES = {'parado':'idle','andar':'walk','pular':'jump','agachar':'crouch','soco-fraco':'jab','soco-forte':'strong',
 'soco-agachado':'cpunch','soco-aereo':'jp','chute-fraco':'kick','chute-forte':'hkick','chute-agachado':'ckick',
 'chute-aereo':'jk','especial':'spec','defesa-em-pe':'block','defesa-agachada':'cblock','dano':'hit',
 'nocaute':'ko','levantar':'rise','vitoria':'win','agarrao':'grab','especial-2':'spec2','supergolpe':'super'}
ATTACKS = {'super','jab','strong','kick','hkick','cpunch','ckick','jp','jk','spec','spec2'}

def slug(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')

def pack(tiles, W=2048):
    x = y = rowh = 0
    for t in sorted(tiles, key=lambda t: -t['img'].height):
        w, h = t['img'].size
        if x + w > W: x = 0; y += rowh + 2; rowh = 0
        t['x'], t['y'] = x, y; x += w + 2; rowh = max(rowh, h)
    atlas = Image.new('RGBA', (W, y + rowh), (0, 0, 0, 0))
    for t in tiles: atlas.alpha_composite(t['img'], (t['x'], t['y']))
    b = atlas.getbbox(); return atlas.crop((0, 0, b[2], b[3]))

def run(src, assets, SC):
    meta = {'version': 3, 'scale': SC, 'chars': {}}
    for d in sorted(os.listdir(src)):
        jp = os.path.join(src, d, 'animacoes.json')
        if not os.path.exists(jp): continue
        j = json.load(open(jp, encoding='utf-8'))
        cid = slug(d)
        cw, chh = j['celula']; ox, oy = j['origem']
        anims = {}; tiles = []
        # reference front of the idle pose (relative to origin)
        idle = np.array(Image.open(os.path.join(src, d, j['animacoes']['parado']['folha'])).convert('RGBA'))[:, :cw, 3] > 0
        _, xs = np.nonzero(idle); front_idle = xs.max() - ox
        for key, a in j['animacoes'].items():
            if key == 'efeito-especial': continue
            name = NAMES.get(key)
            if not name: print('  ignorada:', key); continue
            sheet = Image.open(os.path.join(src, d, a['folha'])).convert('RGBA')
            n = a['quadros']; lst = []
            for i in range(n):
                cell = sheet.crop((i * cw, 0, i * cw + cw, chh))
                arr = np.array(cell); fg = arr[..., 3] > 0
                ys, xs = np.nonzero(fg)
                if len(xs) == 0: continue
                x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
                img = cell.crop((x0, y0, x1 + 1, y1 + 1))
                S = lambda v: int(round(v * SC))
                body = [S(x0 - ox), S(x1 - ox), S(oy - y1), S(oy - y0)]
                reach = None
                if name in ATTACKS:
                    sel = fg & (np.arange(cw)[None, :] > ox + front_idle + 6)
                    if sel.sum() > 25:
                        yy, xx = np.nonzero(sel)
                        xm = xx.max(); ym = yy[xx >= xm - 3].mean()
                        k = (xx >= xm - 60) & (np.abs(yy - ym) <= 40)
                        yy, xx = yy[k], xx[k]
                        reach = [S(xx.min() - ox), S(xx.max() - ox), S(oy - yy.max()), S(oy - yy.min())]
                sel2 = fg & (np.arange(cw)[None, :] > x1 - 34); yy, xx = np.nonzero(sel2)
                front = [S(xx.min() - ox), S(xx.max() - ox), S(oy - yy.max()), S(oy - yy.min())]
                t = {'img': img, 'ax': int(ox - x0), 'ay': int(oy - y0), 'body': body, 'reach': reach, 'front': front}
                lst.append(t); tiles.append(t)
            anims[name] = {'fps': a.get('fps', 8), 'loop': bool(a.get('repetir')), 'frames': lst}
        atlas = pack(tiles); atlas.save(os.path.join(assets, f'{cid}.webp'), lossless=True, quality=100, method=6)
        fxinfo = None
        fa = j['animacoes'].get('efeito-especial')
        fxp = os.path.join(src, d, 'efeitos', 'efeito-especial.png')
        if os.path.exists(fxp):
            fx = Image.open(fxp).convert('RGBA'); n = (fa or {}).get('quadros', 4); w = fx.width // n
            ftiles = []
            for i in range(n):
                cell = fx.crop((i * w, 0, i * w + w, fx.height)); b = cell.getbbox()
                t = {'img': cell.crop(b), 'ax': int(w / 2 - b[0]), 'ay': int(fx.height / 2 - b[1]),
                     'hw': int(round(max(b[2] - w / 2, w / 2 - b[0]) * SC)), 'hh': int(round(max(b[3] - fx.height / 2, fx.height / 2 - b[1]) * SC))}
                ftiles.append(t)
            pack(ftiles, 1024).save(os.path.join(assets, f'{cid}_fx.png'), optimize=True)
            fxinfo = {'fps': (fa or {}).get('fps', 10), 'frames': [{k: t[k] for k in ('x', 'y', 'ax', 'ay', 'hw', 'hh')} | {'w': t['img'].width, 'h': t['img'].height} for t in ftiles]}
        meta['chars'][cid] = {'name': j['personagem'], 'style': j.get('estilo', ''), 'special': j.get('especial', ''),
            'sheet': f'{cid}.webp', 'fx': fxinfo and {'sheet': f'{cid}_fx.png', **fxinfo},
            'anims': {n: {'fps': v['fps'], 'loop': v['loop'], 'frames': [
                {'x': t['x'], 'y': t['y'], 'w': t['img'].width, 'h': t['img'].height, 'ax': t['ax'], 'ay': t['ay'],
                 'body': t['body'], 'reach': t['reach'], 'front': t['front']} for t in v['frames']]} for n, v in anims.items()}}
        print(cid, j['personagem'], {n: len(v['frames']) for n, v in anims.items()})
    json.dump(meta, open(os.path.join(assets, 'sprites.json'), 'w'), ensure_ascii=False)
    # caixas de vulnerabilidade por quadro (ver caixas_combate.py)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import caixas_combate; caixas_combate.run(assets)

if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 1.45)
