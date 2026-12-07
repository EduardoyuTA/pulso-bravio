"""Importa as folhas de animação do Eduardo para o jogo.

Uso:  python3 importar_folhas.py <pasta_com_pngs> <pasta_assets_do_jogo>

Cada PNG: fundo magenta, quadros lado a lado (uma ou mais linhas) separados por magenta,
personagem virado para a direita. Nome: <personagem>_<animacao>.png
(ex.: iris_soco_forte.png). Gera <assets>/<personagem>.png (atlas) e atualiza <assets>/sprites.json.
"""
import sys, os, re, json, glob
import numpy as np
from PIL import Image

# nomes em português aceitos -> nome interno da animação
ALIAS = {
 'parado':'idle','idle':'idle','andar':'walk','andando':'walk','walk':'walk',
 'agachar':'crouch','agachado':'crouch','crouch':'crouch',
 'pular':'jump','pulo':'jump','jump':'jump',
 'soco_fraco':'jab','soco':'jab','jab':'jab','soco_forte':'strong','strong':'strong',
 'chute_fraco':'kick','chute':'kick','kick':'kick','chute_forte':'hkick','hkick':'hkick',
 'soco_agachado':'cpunch','cpunch':'cpunch','chute_agachado':'ckick','rasteira':'ckick','ckick':'ckick',
 'soco_no_ar':'jp','soco_pulando':'jp','soco_pulo':'jp','jp':'jp',
 'chute_no_ar':'jk','chute_pulando':'jk','chute_pulo':'jk','voadora':'jk','jk':'jk',
 'especial':'spec','spec':'spec','especial_efeito':'fx','efeito':'fx','fx':'fx',
 'especial2':'spec2','especial_2':'spec2','spec2':'spec2','efeito2':'fx2','especial2_efeito':'fx2',
 'defesa':'block','block':'block','defesa_agachado':'cblock','cblock':'cblock',
 'levar_golpe':'hit','golpe_sofrido':'hit','dano':'hit','hit':'hit',
 'nocaute':'ko','queda':'ko','cair':'ko','ko':'ko','levantar':'rise','rise':'rise',
 'vitoria':'win','vitória':'win','win':'win',
}
AIR = {'jump','jp','jk'}
ATTACKS = {'jab','strong','kick','hkick','cpunch','ckick','jp','jk','spec','spec2'}
HEIGHT = {'iris':323,'breu':328}     # altura em pé no jogo (px)
DEFAULT_H = 320

def key(img):
    a = np.array(img.convert('RGBA')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mag = (r > 150) & (b > 150) & (g < 110) & (np.abs(r - b) < 90)
    a[..., 3] = np.where(mag | (a[..., 3] < 20), 0, 255)
    return a.astype(np.uint8)

def runs(v, gap):
    """split indexes where v>0 into runs separated by >= gap empty slots"""
    out = []; s = None; empty = 0
    for i, x in enumerate(v):
        if x > 0:
            if s is None: s = i
            e = i; empty = 0
        elif s is not None:
            empty += 1
            if empty >= gap: out.append((s, e + 1)); s = None
    if s is not None: out.append((s, e + 1))
    return out

def split_frames(arr):
    fg = arr[..., 3] > 0
    frames = []
    for (y0, y1) in runs(fg.sum(1) > 2, 12):
        band = fg[y0:y1]
        for (x0, x1) in runs(band.sum(0) > 1, 10):
            sub = arr[y0:y1, x0:x1]
            ys, xs = np.nonzero(sub[..., 3])
            if len(xs) < 400: continue          # sujeira
            frames.append(sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
    return frames

def torso_x(a, h_ref):
    """centre of mass of the band 30%..60% of standing height above the feet"""
    fg = a[..., 3] > 0; H = fg.shape[0]
    y0 = max(0, int(H - h_ref * 0.62)); y1 = max(y0 + 1, int(H - h_ref * 0.30))
    ys, xs = np.nonzero(fg[y0:y1])
    if len(xs) == 0: ys, xs = np.nonzero(fg)
    return float(xs.mean())

def load_char(files):
    anims = {}
    for name, path in files:
        arr = key(Image.open(path))
        fr = split_frames(arr)
        if fr: anims[name] = fr
    return anims

def build(src_dir, assets):
    meta_path = os.path.join(assets, 'sprites.json')
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    if meta.get('version') != 2: meta = {'version': 2, 'chars': {}}
    per = {}
    for p in sorted(glob.glob(os.path.join(src_dir, '*.png'))):
        stem = os.path.splitext(os.path.basename(p))[0].lower()
        m = re.match(r'([a-zà-ú0-9]+)_(.+)$', stem)
        if not m: print('ignorado (nome):', p); continue
        ch, an = m.group(1).replace('í', 'i'), m.group(2)
        if an not in ALIAS: print('ignorado (animação desconhecida):', p); continue
        per.setdefault(ch, []).append((ALIAS[an], p))
    for ch, files in per.items():
        anims = load_char(files)
        if 'idle' not in anims: print(f'{ch}: falta a animação parado (idle)'); continue
        idle0 = anims['idle'][0]; h_src = idle0.shape[0]
        S = HEIGHT.get(ch, DEFAULT_H) / h_src
        # reference: idle front extent relative to torso
        ix = torso_x(idle0, h_src)
        front_idle = (idle0.shape[1] - 1 - ix) * S
        out = {}; tiles = []
        for name, frs in anims.items():
            lst = []
            for a in frs:
                img = Image.fromarray(a, 'RGBA')
                w, h = max(1, round(a.shape[1] * S)), max(1, round(a.shape[0] * S))
                small = img.resize((w, h), Image.BOX)
                sa = np.array(small); sa[..., 3] = np.where(sa[..., 3] > 110, 255, 0); small = Image.fromarray(sa)
                ax = torso_x(a, h_src) * S; ay = h - 1
                if name == 'ko' and lst: ax = w / 2           # lying frames: centre
                fg = sa[..., 3] > 0; ys, xs = np.nonzero(fg)
                body = [int(xs.min() - ax), int(xs.max() - ax), int(ay - ys.max()), int(ay - ys.min())]
                reach = None
                if name in ATTACKS:
                    lim = ax + front_idle + 14
                    sel = fg & (np.arange(w)[None, :] > lim)
                    if sel.sum() > 40:
                        yy, xx = np.nonzero(sel)
                        reach = [int(xx.min() - ax), int(xx.max() - ax), int(ay - yy.max()), int(ay - yy.min())]
                fx = xs.max(); sel2 = fg & (np.arange(w)[None, :] > fx - 50); yy, xx = np.nonzero(sel2)
                front = [int(xx.min() - ax), int(xx.max() - ax), int(ay - yy.max()), int(ay - yy.min())]
                lst.append({'img': small, 'ax': round(ax), 'ay': int(ay), 'body': body, 'reach': reach, 'front': front})
                tiles.append(lst[-1])
            out[name] = lst
        # shelf-pack atlas
        W = 4096; x = y = rowh = 0
        for t in sorted(tiles, key=lambda t: -t['img'].height):
            w, h = t['img'].size
            if x + w > W: x = 0; y += rowh + 2; rowh = 0
            t['x'], t['y'] = x, y; x += w + 2; rowh = max(rowh, h)
        atlas = Image.new('RGBA', (W, y + rowh), (0, 0, 0, 0))
        for t in tiles: atlas.alpha_composite(t['img'], (t['x'], t['y']))
        bbox = atlas.getbbox(); atlas = atlas.crop((0, 0, bbox[2], bbox[3]))
        atlas.save(os.path.join(assets, f'{ch}.png'), optimize=True)
        meta['chars'][ch] = {'sheet': f'{ch}.png', 'anims': {
            n: [{'x': t['x'], 'y': t['y'], 'w': t['img'].width, 'h': t['img'].height, 'ax': t['ax'], 'ay': t['ay'],
                 'body': t['body'], 'reach': t['reach'], 'front': t['front']} for t in lst] for n, lst in out.items()}}
        print(ch, {n: len(v) for n, v in out.items()})
    json.dump(meta, open(meta_path, 'w'))

if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
