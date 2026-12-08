"""Prepara a arte de um novo lutador no formato Pulso-Bravio-Artes, igual ao dos 4 atuais.

Formato (o mesmo de Íris, Breu, Dália e Faísca):
  <Pasta>/animacoes.json        dados das 19 animações + efeito
  <Pasta>/folhas/<anim>.png     quadros lado a lado em células 384x320, fundo transparente
  <Pasta>/quadros/<anim>/NN.png cada quadro separado (mesma célula 384x320)
  <Pasta>/efeitos/efeito-especial.png  4 quadros em células 256x256 (+ efeitos/quadros/NN.png)
  <Pasta>/Visualizar.html       visualizador de animações (mesmo do elenco)
Origem nos pés em (192, 290): o pixel mais baixo de um quadro no chão fica na linha 289,
quadros no ar ficam com o pé na linha 254. Lutador virado para a DIREITA.

Comandos:
  python3 codigo/nova_lutadora.py normalizar <imagem> <Pasta> <anim> [--grade N] [--dx N] [--dy N] [--sem-paleta] [--forcar]
      Uma imagem com 1 ou mais poses de UMA animação (lado a lado, na ordem). Remove o fundo,
      detecta a grade de pixel (o tamanho do "pixel de arte") e reduz pela grade, sem reamostrar.
      Recusa ilustração sem grade (não aplica filtro pixelado). Se a imagem já for uma folha pronta
      (altura 320, largura múltipla de 384, fundo transparente), só copia e fatia.
  python3 codigo/nova_lutadora.py efeito <imagem> <Pasta> [--grade N]
      4 quadros do efeito do especial, centralizados em células 256x256.
  python3 codigo/nova_lutadora.py montar <Pasta> --nome "Nome" --estilo "Estilo" --especial "Especial"
      Gera animacoes.json e Visualizar.html a partir dos quadros existentes.
  python3 codigo/nova_lutadora.py conferir <Pasta> [--elenco artes/Pulso-Bravio-Artes]
      Confere tudo contra o padrão e compara altura/largura com o elenco.

Depois: python3 codigo/importar_artes.py artes/Pulso-Bravio-Artes jogo/assets   (escala 1.45, gera .webp)
"""
import sys, os, json, argparse, shutil
import numpy as np
from PIL import Image, ImageDraw

CW, CH, OX, OY = 384, 320, 192, 290
AIR_Y = 255            # linha logo abaixo do pé nos quadros no ar (pé em 254)
FX = 256
# animação: (nome em pt-BR, quadros, fps, repetir) — igual ao elenco atual
ANIMS = {
 'parado': ('Parado', 4, 6, True), 'andar': ('Andar', 6, 9, True), 'pular': ('Pular', 3, 8, False),
 'agachar': ('Agachar', 1, 8, False), 'soco-fraco': ('Soco fraco', 3, 12, False),
 'soco-forte': ('Soco forte', 3, 9, False), 'soco-agachado': ('Soco agachado', 3, 9, False),
 'soco-aereo': ('Soco no ar', 3, 9, False), 'chute-fraco': ('Chute fraco', 3, 12, False),
 'chute-forte': ('Chute forte', 3, 9, False), 'chute-agachado': ('Rasteira', 3, 9, False),
 'chute-aereo': ('Chute no ar', 3, 9, False), 'especial': ('Especial', 4, 8, False),
 'defesa-em-pe': ('Defesa em pé', 1, 6, False), 'defesa-agachada': ('Defesa agachada', 1, 6, False),
 'dano': ('Receber golpe', 2, 8, False), 'nocaute': ('Nocaute', 4, 7, False),
 'levantar': ('Levantar', 2, 7, False), 'vitoria': ('Vitória', 4, 6, False)}
# quadros que ficam no ar (índice a partir de 0); None = todos
AIR = {'pular': [1], 'soco-aereo': None, 'chute-aereo': None}
NOCAUTE_QUICA = {2: 271}   # nocaute: 3º quadro quica (pé em 270)
CROUCH = {'agachar', 'soco-agachado', 'chute-agachado', 'defesa-agachada'}
# onde fica o centro do tronco em relação à origem (média do elenco, por quadro): x_tronco = 192 + TRONCO
TRONCO = {'parado': [-3, -5, -4, -3], 'andar': [-4, 5, -3, -2, 4, -6], 'pular': [0, -8, 0], 'agachar': [3],
 'soco-fraco': [-4, -12, -13], 'soco-forte': [-4, -10, -11], 'soco-agachado': [-2, 10, 0], 'soco-aereo': [-2, 9, -12],
 'chute-fraco': [-3, 13, 7], 'chute-forte': [2, 17, 3], 'chute-agachado': [-12, -26, -36], 'chute-aereo': [-8, -10, -12],
 'especial': [-5, -4, -5, 0], 'defesa-em-pe': [-3], 'defesa-agachada': [6], 'dano': [-20, -16],
 'nocaute': [-35, -60, -40, 0], 'levantar': [-19, 9], 'vitoria': [-7, -5, -6, -6]}
CORES = 64                 # paleta por personagem (tirada do quadro "parado")


def erro(msg):
    print('ERRO:', msg); sys.exit(1)


# ---------- fundo ----------
def mascara(im, tol=40):
    """Primeiro plano: usa o alfa se houver; senão inunda o fundo a partir das bordas."""
    a = np.array(im.convert('RGBA'))
    if (a[..., 3] < 250).mean() > 0.02:
        return a[..., 3] >= 128
    rgb = Image.fromarray(a[..., :3]).copy()
    h, w = a.shape[:2]
    SENT = (1, 254, 3)
    seeds = [(x, 0) for x in range(0, w, 16)] + [(x, h - 1) for x in range(0, w, 16)] + \
            [(0, y) for y in range(0, h, 16)] + [(w - 1, y) for y in range(0, h, 16)]
    for p in seeds:
        if rgb.getpixel(p) != SENT:
            ImageDraw.floodfill(rgb, p, SENT, thresh=tol)
    r = np.array(rgb)
    return ~np.all(r == SENT, axis=-1)


# ---------- grade de pixel ----------
def _fase(chg, k):
    """Fração das trocas de cor que caem na mesma fase módulo k, e essa fase."""
    if chg.size == 0: return 0.0, 0
    h = np.bincount(chg % k, minlength=k); return h.max() / h.sum(), int(h.argmax())


def grade(rgb, fg, kmax=16):
    """Maior k (>=1) tal que a imagem é feita de blocos k x k. Devolve (k, fase_x, fase_y, erro).
    Olha onde a cor muda: numa grade k, as trocas caem todas na mesma posição módulo k."""
    img = rgb.astype(np.int16)
    dx = (np.abs(img[:, 1:] - img[:, :-1]).sum(-1) > 40) & fg[:, 1:] & fg[:, :-1]
    dy = (np.abs(img[1:] - img[:-1]).sum(-1) > 40) & fg[1:] & fg[:-1]
    cx = np.nonzero(dx)[1] + 1; cy = np.nonzero(dy)[0] + 1
    best = (1, 0, 0, 0.0)
    for k in range(2, kmax + 1):
        sx, px = _fase(cx, k); sy, py = _fase(cy, k)
        if min(sx, sy) >= 0.6: best = (k, px, py, 1 - min(sx, sy))
    return best


def reduzir(rgb, fg, k, fx, fy):
    if k == 1: return rgb, fg
    sub = rgb[fy:, fx:]; m = fg[fy:, fx:]
    H, W = sub.shape[0] // k * k, sub.shape[1] // k * k
    b = sub[:H, :W].reshape(H // k, k, W // k, k, 3)
    mb = m[:H, :W].reshape(H // k, k, W // k, k)
    # cor do bloco = pixel central (sem média: não cria cores novas); bloco é opaco se a maioria for
    return b[:, k // 2, :, k // 2].copy(), mb.mean((1, 3)) >= 0.5


# ---------- separação das poses ----------
def separar(fg, gap=4, minfrac=0.01):
    cols = fg.any(0); runs = []; x = 0; W = len(cols)
    while x < W:
        if cols[x]:
            s = x
            while x < W and (cols[x] or cols[x:x + gap].any()): x += 1
            runs.append((s, x))
        else: x += 1
    tot = fg.sum()
    return [(s, e) for s, e in runs if fg[:, s:e].sum() > tot * minfrac]


def limpar(m, it=2):
    """Tira pontinhos soltos que sobram do fundo (pixel com menos de 2 vizinhos opacos)."""
    m = m.copy()
    for _ in range(it):
        p = np.pad(m, 1).astype(np.int8)
        viz = sum(np.roll(np.roll(p, a, 0), b, 1) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)[1:-1, 1:-1]
        m &= viz >= 2
    return m


# ---------- paleta ----------
def paleta_de(rgba):
    a = np.array(rgba); op = a[..., 3] > 0
    px = Image.fromarray(a[op][:, :3].reshape(1, -1, 3))
    return px.quantize(CORES, method=Image.Quantize.MEDIANCUT)


def aplicar_paleta(rgba, pal):
    a = np.array(rgba); op = a[..., 3] > 0
    q = Image.fromarray(a[..., :3]).quantize(palette=pal, dither=Image.Dither.NONE).convert('RGB')
    out = np.zeros_like(a); out[..., :3] = np.array(q); out[..., 3] = op * 255
    out[~op] = 0
    return Image.fromarray(out)


# ---------- célula ----------
def celula(rgb, m, anim, i, dx=0, dy=0):
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    h = y1 - y0 + 1
    # alinhamento horizontal: centro do tronco (faixa de 30% a 55% da altura, de cima)
    band = m[y0 + int(h * .30): y0 + int(h * .55) + 1]
    if anim in CROUCH or anim in ('nocaute', 'levantar'):
        band = m[y0 + int(h * .15): y0 + int(h * .45) + 1]
    bys, bxs = np.nonzero(band)
    cx = int(np.median(bxs)) if len(bxs) else (x0 + x1) // 2
    foot = OY
    if anim in AIR and (AIR[anim] is None or i in AIR[anim]): foot = AIR_Y
    if anim == 'nocaute' and i in NOCAUTE_QUICA: foot = NOCAUTE_QUICA[i]
    t = TRONCO.get(anim, [0]); off = t[i] if i < len(t) else t[-1]
    px, py = OX + off - cx + dx, foot - 1 - y1 + dy
    out = np.zeros((CH, CW, 4), np.uint8)
    for (yy, xx) in zip(ys, xs):
        ty, tx = yy + py, xx + px
        if 0 <= ty < CH and 0 <= tx < CW:
            out[ty, tx, :3] = rgb[yy, xx]; out[ty, tx, 3] = 255
    cut = len(ys) - int((out[..., 3] > 0).sum())
    if cut: print(f'  aviso: quadro {i + 1} perdeu {cut} pixels fora da célula 384x320 (use --dx/--dy)')
    return Image.fromarray(out)


def gravar_folha(pasta, anim, quadros):
    os.makedirs(os.path.join(pasta, 'folhas'), exist_ok=True)
    qd = os.path.join(pasta, 'quadros', anim); os.makedirs(qd, exist_ok=True)
    for f in os.listdir(qd): os.remove(os.path.join(qd, f))
    w, h = quadros[0].size
    folha = Image.new('RGBA', (w * len(quadros), h), (0, 0, 0, 0))
    for i, q in enumerate(quadros):
        folha.paste(q, (i * w, 0)); q.save(os.path.join(qd, f'{i + 1:02d}.png'))
    return folha


def cmd_normalizar(a):
    if a.anim not in ANIMS: erro(f'animação "{a.anim}" não existe. Use: {", ".join(ANIMS)}')
    im = Image.open(a.imagem).convert('RGBA'); arr = np.array(im)
    n = ANIMS[a.anim][1]
    # folha já no padrão: só copia
    pronta = im.height == CH and im.width % CW == 0 and set(np.unique(arr[..., 3])) <= {0, 255}
    if pronta:
        qs = [im.crop((i * CW, 0, i * CW + CW, CH)) for i in range(im.width // CW)]
        print(f'{a.anim}: folha já no padrão ({len(qs)} quadros), copiada sem mudar nenhum pixel')
    else:
        fg = mascara(im); rgb = arr[..., :3]
        if fg.sum() == 0: erro('não achei a personagem (fundo não removido)')
        k, fx, fy, e = grade(rgb, fg)
        if a.grade:   # grade informada à mão: só procura a fase
            k = a.grade; cx = np.nonzero(fg)[1]; fx = fy = 0
        rgb, fg = reduzir(rgb, fg, k, fx, fy); fg = limpar(fg)
        print(f'{a.anim}: grade de pixel {k}x{k} (erro {e:.0%}), {fg.shape[1]}x{fg.shape[0]} pixels de arte')
        runs = separar(fg)
        hs = []
        qs = []
        for i, (s, t) in enumerate(runs):
            m = fg[:, s:t]; ys = np.nonzero(m)[0]; hs.append(ys.max() - ys.min() + 1)
        maxh = max(hs)
        if maxh > 300 and not a.forcar:
            erro(f'a pose tem {maxh} pixels de altura sem grade de pixel visível: parece ilustração, não pixel art. '
                 'Gere de novo como pixel art (personagem com ~220 pixels de arte de altura) em vez de pixelar.')
        for i, (s, t) in enumerate(runs):
            qs.append(celula(rgb[:, s:t], fg[:, s:t], a.anim, i, a.dx, a.dy))
    if len(qs) != n: print(f'  aviso: {a.anim} tem {len(qs)} quadros, o padrão é {n} (o montar usa o que houver)')
    palp = os.path.join(a.pasta, 'paleta.png')
    os.makedirs(a.pasta, exist_ok=True)
    if a.anim == 'parado' and (not os.path.exists(palp) or a.nova_paleta):
        paleta_de(qs[0]).save(palp); print(f'  paleta de {CORES} cores criada a partir do parado (paleta.png)')
    # folha pronta (do Eduardo) não é tocada; poses geradas usam a paleta do parado
    if not pronta and not a.sem_paleta:
        if os.path.exists(palp): qs = [aplicar_paleta(q, Image.open(palp)) for q in qs]
        else: print('  aviso: sem paleta.png ainda; normalize o "parado" primeiro para as cores ficarem iguais em todos os quadros')
    gravar_folha(a.pasta, a.anim, qs).save(os.path.join(a.pasta, 'folhas', a.anim + '.png'))
    print(f'  gravado folhas/{a.anim}.png e quadros/{a.anim}/')


def cmd_efeito(a):
    im = Image.open(a.imagem).convert('RGBA'); arr = np.array(im)
    fg = mascara(im); rgb = arr[..., :3]
    k, fx, fy, e = grade(rgb, fg)
    if a.grade: k, fx, fy = a.grade, 0, 0
    rgb, fg = reduzir(rgb, fg, k, fx, fy); fg = limpar(fg, 1)
    runs = separar(fg, gap=6, minfrac=0.003)
    print(f'efeito: grade {k}x{k}, {len(runs)} quadros')
    if len(runs) != 4: print('  aviso: o padrão é 4 quadros (surgir, crescer, máximo, dissipar)')
    qs = []
    for s, t in runs:
        m = fg[:, s:t]; c = rgb[:, s:t]; ys, xs = np.nonzero(m)
        cy, cx = (ys.min() + ys.max()) // 2, (xs.min() + xs.max()) // 2
        out = np.zeros((FX, FX, 4), np.uint8)
        for yy, xx in zip(ys, xs):
            ty, tx = yy - cy + FX // 2, xx - cx + FX // 2
            if 0 <= ty < FX and 0 <= tx < FX: out[ty, tx, :3] = c[yy, xx]; out[ty, tx, 3] = 255
        qs.append(Image.fromarray(out))
    d = os.path.join(a.pasta, 'efeitos'); os.makedirs(os.path.join(d, 'quadros'), exist_ok=True)
    folha = Image.new('RGBA', (FX * len(qs), FX), (0, 0, 0, 0))
    for i, q in enumerate(qs):
        folha.paste(q, (i * FX, 0)); q.save(os.path.join(d, 'quadros', f'{i + 1:02d}.png'))
    folha.save(os.path.join(d, 'efeito-especial.png')); print('  gravado efeitos/efeito-especial.png')


def cmd_montar(a):
    data = {'personagem': a.nome, 'estilo': a.estilo, 'especial': a.especial, 'direcao': 'direita',
            'celula': [CW, CH], 'origem': [OX, OY], 'animacoes': {}}
    falta = []
    for k, (nome, n, fps, rep) in ANIMS.items():
        f = os.path.join(a.pasta, 'folhas', k + '.png')
        if not os.path.exists(f): falta.append(k); continue
        q = Image.open(f).width // CW
        data['animacoes'][k] = {'nome': nome, 'fps': fps, 'repetir': rep, 'folha': f'folhas/{k}.png',
            'arquivos': [f'quadros/{k}/{i:02d}.png' for i in range(1, q + 1)], 'quadros': q, 'largura': CW, 'altura': CH}
    fx = os.path.join(a.pasta, 'efeitos', 'efeito-especial.png')
    if os.path.exists(fx):
        q = Image.open(fx).width // FX
        data['animacoes']['efeito-especial'] = {'nome': f'Efeito especial · {a.especial}', 'fps': 10, 'repetir': False,
            'folha': 'efeitos/efeito-especial.png', 'arquivos': [f'efeitos/quadros/{i:02d}.png' for i in range(1, q + 1)],
            'quadros': q, 'largura': FX, 'altura': FX}
    else: falta.append('efeito-especial')
    json.dump(data, open(os.path.join(a.pasta, 'animacoes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    # visualizador: o mesmo HTML do elenco, com os dados trocados
    modelo = os.path.join(a.elenco, 'Iris', 'Visualizar.html')
    if os.path.exists(modelo):
        h = open(modelo, encoding='utf-8').read()
        i0 = h.index('const data=') + len('const data='); i1 = h.index(';const el=', i0)
        h = h[:i0] + json.dumps(data, ensure_ascii=False) + h[i1:]
        h = h.replace('<title>Íris · Pulso Bravio</title>', f'<title>{a.nome} · Pulso Bravio</title>')
        open(os.path.join(a.pasta, 'Visualizar.html'), 'w', encoding='utf-8').write(h)
    print('animacoes.json e Visualizar.html gravados.' + (f' Faltam: {", ".join(falta)}' if falta else ' Completo.'))


def medidas(pasta, anim='parado'):
    im = np.array(Image.open(os.path.join(pasta, 'folhas', anim + '.png')).convert('RGBA'))[:, :CW, 3] > 0
    ys, xs = np.nonzero(im); return ys.max() - ys.min() + 1, xs.max() - xs.min() + 1


def cmd_conferir(a):
    p = a.pasta; prob = []
    jp = os.path.join(p, 'animacoes.json')
    if not os.path.exists(jp): erro('falta animacoes.json (rode "montar")')
    j = json.load(open(jp, encoding='utf-8'))
    if j.get('celula') != [CW, CH] or j.get('origem') != [OX, OY]: prob.append('célula/origem fora do padrão 384x320 / (192,290)')
    for k, (nome, n, fps, rep) in ANIMS.items():
        e = j['animacoes'].get(k)
        if not e: prob.append(f'falta a animação {k}'); continue
        im = Image.open(os.path.join(p, e['folha'])).convert('RGBA'); A = np.array(im)
        if im.height != CH or im.width != CW * e['quadros']: prob.append(f'{k}: folha {im.size}, esperado {CW * e["quadros"]}x{CH}')
        if not set(np.unique(A[..., 3])) <= {0, 255}: prob.append(f'{k}: alfa com meio-tom (tem que ser 0 ou 255)')
        if e['quadros'] != n: print(f'  nota: {k} tem {e["quadros"]} quadros (elenco usa {n})')
        for i in range(e['quadros']):
            c = A[:, i * CW:(i + 1) * CW, 3] > 0
            if not c.any(): prob.append(f'{k} quadro {i + 1} vazio'); continue
            ys, xs = np.nonzero(c); y1 = ys.max()
            ar = k in AIR and (AIR[k] is None or i in AIR[k])
            alvo = AIR_Y - 1 if ar else (NOCAUTE_QUICA[i] - 1 if k == 'nocaute' and i in NOCAUTE_QUICA else OY - 1)
            if abs(y1 - alvo) > 1: prob.append(f'{k} quadro {i + 1}: pé na linha {y1}, esperado {alvo}')
            if xs.min() == 0 or xs.max() == CW - 1 or ys.min() == 0: prob.append(f'{k} quadro {i + 1}: encosta na borda da célula')
    fx = j['animacoes'].get('efeito-especial')
    if not fx: prob.append('falta o efeito-especial (4 quadros 256x256)')
    elif Image.open(os.path.join(p, fx['folha'])).size != (FX * fx['quadros'], FX): prob.append('efeito fora de 256x256 por quadro')
    # escala de pixel: grade 1 (um pixel de arte = um pixel da folha)
    if 'parado' in j['animacoes']:
        A = np.array(Image.open(os.path.join(p, 'folhas/parado.png')).convert('RGB'))[:, :CW]
        fg = np.array(Image.open(os.path.join(p, 'folhas/parado.png')).convert('RGBA'))[:, :CW, 3] > 0
        k = grade(A, fg)[0]
        if k > 1: prob.append(f'parado: pixel de arte {k}x{k} (o elenco usa 1x1; reduza pela grade)')
        h, w = medidas(p)
        if os.path.isdir(a.elenco):
            ref = [medidas(os.path.join(a.elenco, d)) for d in sorted(os.listdir(a.elenco))
                   if os.path.exists(os.path.join(a.elenco, d, 'folhas', 'parado.png')) and os.path.abspath(os.path.join(a.elenco, d)) != os.path.abspath(p)]
            if ref:
                hs = [r[0] for r in ref]
                print(f'  altura no parado: {h} px (elenco: {min(hs)}–{max(hs)} px); largura {w} px')
                if not (min(hs) * .9 <= h <= max(hs) * 1.08): prob.append(f'altura {h} px fora da faixa do elenco ({min(hs)}–{max(hs)})')
        cores = len(np.unique(A[fg].reshape(-1, 3), axis=0)); print(f'  cores no parado: {cores}')
    print('\n'.join('  ✗ ' + x for x in prob) if prob else '  ✓ tudo no padrão do elenco')
    sys.exit(1 if prob else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    n = sp.add_parser('normalizar'); n.add_argument('imagem'); n.add_argument('pasta'); n.add_argument('anim')
    n.add_argument('--grade', type=int); n.add_argument('--dx', type=int, default=0); n.add_argument('--dy', type=int, default=0)
    n.add_argument('--sem-paleta', action='store_true'); n.add_argument('--nova-paleta', action='store_true'); n.add_argument('--forcar', action='store_true')
    e = sp.add_parser('efeito'); e.add_argument('imagem'); e.add_argument('pasta'); e.add_argument('--grade', type=int)
    m = sp.add_parser('montar'); m.add_argument('pasta'); m.add_argument('--nome', required=True)
    m.add_argument('--estilo', required=True); m.add_argument('--especial', required=True)
    m.add_argument('--elenco', default='artes/Pulso-Bravio-Artes')
    c = sp.add_parser('conferir'); c.add_argument('pasta'); c.add_argument('--elenco', default='artes/Pulso-Bravio-Artes')
    a = ap.parse_args()
    {'normalizar': cmd_normalizar, 'efeito': cmd_efeito, 'montar': cmd_montar, 'conferir': cmd_conferir}[a.cmd](a)


if __name__ == '__main__':
    main()
