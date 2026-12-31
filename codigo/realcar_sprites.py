"""Redesenha os sprites em alta definição: traço liso no lugar do serrilhado, sombra em degradê,
volume, textura (realismo.py) e pele com cor mais natural. O desenho, as poses e as medidas do jogo não mudam.

Uso (na raiz do repositório, depois de importar_artes.py e antes de otimizar_sprites.py):
    pip install openvino onnx scipy numpy pillow
    python3 codigo/realcar_sprites.py <pasta dos modelos> jogo/assets [id ...]
    python3 codigo/realcar_sprites.py <pasta dos modelos> retratos   (depois de retratos_selecao.py; precisa do cwebp)

<pasta dos modelos> tem realesrgan-x4plus.(param|bin) e realesrgan-x4plus-anime.(param|bin), do projeto
Real-ESRGAN (licença BSD). Eles vêm dentro do pacote realesrgan-ncnn-py do PyPI (o .whl é um zip;
a pasta é realesrgan_ncnn_py/models).

Cada quadro é ampliado 4x pela rede, corrigido para manter as cores do original e guardado em 2x (campo "res"
de sprites.json). As coordenadas de sprites.json continuam na medida original: quem lê a folha multiplica
x, y, w e h por "res". Por isso caixas, alcance e equilíbrio ficam iguais.
Lutador que já tem "res" é pulado. São de 1 a 6 s por quadro em 4 núcleos, conforme o processador; os quadros
prontos ficam em cache na pasta temporária, então dá para interromper e continuar.
"""
import hashlib, json, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from realismo import realismo

RES = 2
CORRIGE, TINTA, PELE, BORDA = .45, .35, .3, 8   # volta das cores originais, alívio das linhas pretas, pele, margem
REALISMO, REALISMO_RETRATO = 1., .7   # força do acabamento de realismo.py nos quadros de luta e nos retratos
COM_FRANJA = {'brasa'}   # folhas com resto do fundo branco no contorno
NETS = {}
CACHE = os.path.join(tempfile.gettempdir(), 'pulso-realce')


def net(models, name):
    if name not in NETS:
        import openvino as ov
        from ncnn_onnx import converte
        f = os.path.join(CACHE, name + '.onnx')
        if not os.path.exists(f): converte(models, name, f)
        NETS[name] = ov.Core().compile_model(f, 'CPU', {'PERFORMANCE_HINT': 'LATENCY'})
    return NETS[name]


def x4(n, rgb):
    o = n(rgb.transpose(2, 0, 1)[None].astype(np.float32))[0][0]
    return np.clip(o.transpose(1, 2, 0), 0, 1)


def rs(a, size, f):
    return np.stack([np.array(Image.fromarray(a[..., c].astype(np.float32)).resize(size, f)) for c in range(a.shape[2])], -1)


def lum(c): return c @ np.array([.299, .587, .114], np.float32)
def ss(x, p, q): return np.clip((x - p) / (q - p), 0, 1)
def blur(a, s): return np.stack([nd.gaussian_filter(a[..., q], s) for q in range(a.shape[2])], -1)


def pele(o):   # tom menos alaranjado só onde a cor é de pele
    r, g, b = o[..., 0], o[..., 1], o[..., 2]
    sk = ss(r, .3, .5) * ss(r - g, .02, .1) * ss(g - b, 0, .06) * ss((r - b) / np.maximum(r, .01), .95, .8)
    sk = nd.gaussian_filter(sk, 2)[..., None] * PELE
    return o * (1 - sk) + lum(o)[..., None] * np.array([1.12, .97, .88], np.float32) * sk


def realca(im, models, corpo=True):
    P = BORDA
    A = np.pad(np.array(im.convert('RGBA')).astype(np.float32) / 255, ((P, P), (P, P), (0, 0)))
    a, c = A[..., 3], A[..., :3].copy()
    m = a > (.5 if corpo else .02)
    if not m.any(): return im.resize((im.width * RES, im.height * RES))
    if corpo:   # franja roxa ou verde deixada pelo recorte do fundo vira contorno neutro
        r, g, b = c[..., 0], c[..., 1], c[..., 2]
        edge = m & ~nd.binary_erosion(m, iterations=2) & (lum(c) < .32)
        fr = edge & ((np.minimum(r, b) - g > .06) | (g - np.maximum(r, b) > .03))
        c[fr] = (lum(c)[..., None] * np.array([.8, .66, .7], np.float32))[fr]
    duro = ((a > .02) & (a < .98)).mean() < .02   # efeito recortado, sem transparência parcial
    dentro = m
    if not corpo and duro:   # só a franja roxa do recorte sai; borda verde ou azul é cor do próprio poder
        roxo = np.minimum(c[..., 0], c[..., 2]) - c[..., 1] > .06
        dentro = m & ~(roxo & ~nd.binary_erosion(m, iterations=2))
        if not dentro.any(): dentro = m
    i = nd.distance_transform_edt(~dentro, return_indices=True)[1]; c = c[i[0], i[1]]   # a cor da borda continua para fora
    h, w = a.shape; big = (w * 4, h * 4)
    if corpo: o = x4(net(models, 'realesrgan-x4plus'), c)
    else:   # os efeitos foram desenhados com pixel de 2x2: entram pela metade, senão a rede preserva os blocos
        o = rs(x4(net(models, 'realesrgan-x4plus'), rs(c, (w // 2, h // 2), Image.BOX)), big, Image.BICUBIC)
    if corpo: o = np.clip(o + CORRIGE * rs(c - rs(o, (w, h), Image.BOX), big, Image.BICUBIC), 0, 1)
    if corpo:
        al = x4(net(models, 'realesrgan-x4plus-anime'), np.repeat(a[..., None], 3, 2)).mean(2)
        al = ss(nd.gaussian_filter(al, 1.8), .3, .7)
        L = lum(o); fundo = ss(nd.distance_transform_edt(al > .5), 7, 13)
        k = ss(nd.grey_closing(L, size=(9, 9)) - L, 0, .35) * fundo * TINTA
        o = o * (1 - k[..., None]) + blur(o, 5) * k[..., None]
        o = pele(o)
    else:
        al = rs(a[..., None], big, Image.BICUBIC)[..., 0]
        if duro: al = ss(nd.gaussian_filter(al, 4), .3, .7)
    size = (w * RES, h * RES)
    out = np.concatenate([rs(o, size, Image.BOX), np.clip(rs(al[..., None], size, Image.BOX), 0, 1)], -1)
    out = np.clip(out * 255 + .5, 0, 255).astype(np.uint8); out[out[..., 3] == 0] = 0
    return Image.fromarray(out[P * RES:-P * RES, P * RES:-P * RES])


def retratos(models):
    """Retratos grandes (1254 px, desenhados em 627) e a tira de rostos, a partir das artes originais."""
    import retratos_selecao as rt
    os.makedirs(CACHE, exist_ok=True); F = rt.FACE
    def liso(im, lado):   # a arte tem pixel de 2x2: entra pela metade e sai no dobro
        a = np.array(im.convert('RGB')).astype(np.float32) / 255; h = (im.width + 1) // 2
        o = pele(x4(net(models, 'realesrgan-x4plus'), rs(a, (h, h), Image.BOX)))
        o = Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)).convert('RGBA')
        return realismo(o, 0, 0, REALISMO_RETRATO).convert('RGB').resize((lado, lado), Image.LANCZOS)
    def grava(im, nome):
        p = os.path.join(CACHE, 'r.png'); im.save(p)
        subprocess.run(['cwebp', '-quiet', '-q', '90', '-m', '6', '-sharp_yuv', p, '-o', os.path.join(rt.OUT, nome)], check=True)
    tira = Image.new('RGB', (F * len(rt.IDS), F))
    for i, cid in enumerate(rt.IDS):
        g = liso(Image.open(os.path.join(rt.SRC, cid + '.png')), 627 * RES); grava(g, cid + '_grande.webp')
        close = os.path.join(rt.ROOT, 'artes', 'retratos', 'rostos', cid + '.png'); cx, cy = rt.CENTER[cid]; q = F // 2
        tira.paste(liso(Image.open(close).resize((F, F), Image.LANCZOS), F) if os.path.exists(close)
                   else g.crop(((cx - q) * RES, (cy - q) * RES, (cx + q) * RES, (cy + q) * RES)).resize((F, F), Image.LANCZOS), (i * F, 0))
        print('retrato', cid, flush=True)
    grava(tira, 'rostos.webp')


def sem_franja_branca(im):
    """Tira o fio branco de 1 a 2 pixels que sobrou do fundo em volta de alguns quadros (chutes da Brasa).
    Só vale para COM_FRANJA: em outros lutadores apagaria os arcos claros dos golpes."""
    A = np.array(im); c = A[..., :3].astype(int)
    for volta in range(2):
        m = np.pad(A[..., 3] > 0, 1); borda = (m & ~nd.binary_erosion(m, np.ones((3, 3))))[1:-1, 1:-1]
        claro = (A[..., 3] > 0) & (c.min(-1) > 135) & (c.max(-1) - c.min(-1) < 45)
        fio = borda & claro & ~nd.binary_dilation(nd.binary_opening(claro, np.ones((3, 3))), np.ones((3, 3)))
        if volta == 0 and fio.sum() < 60: return im
        A[fio] = 0
    return Image.fromarray(A)


def job(j):
    im, models, corpo, out = j
    if not os.path.exists(out):
        realca(im, models, corpo).save(out + '.tmp', 'PNG'); os.replace(out + '.tmp', out)
    return out


def main(models, assets, ids):
    path = os.path.join(assets, 'sprites.json'); meta = json.load(open(path, encoding='utf-8'))
    os.makedirs(CACHE, exist_ok=True)
    for cid in ids or list(meta['chars']):
        c = meta['chars'][cid]
        if c.get('res'): print(cid, 'já está em alta definição'); continue
        for corpo in (False, True):
            info = c if corpo else c['fx']
            if not info: continue
            frames = [f for an in c['anims'].values() for f in an['frames']] if corpo else info['frames']
            sheet = os.path.join(assets, info['sheet']); im = Image.open(sheet).convert('RGBA')
            uniq = {(f['x'], f['y'], f['w'], f['h']) for f in frames}; jobs = {}
            for x, y, w, h in uniq:
                q = im.crop((x, y, x + w, y + h))
                if corpo and cid in COM_FRANJA: q = sem_franja_branca(q)
                key = hashlib.sha1(q.tobytes() + repr((w, h, corpo, CORRIGE, TINTA, PELE)).encode()).hexdigest()
                jobs[x, y] = (q, models, corpo, os.path.join(CACHE, key + '.png'))
            new = Image.new('RGBA', (im.width * RES, im.height * RES))
            pes = {(f['x'], f['y']): (f['ax'] * RES, f['ay'] * RES) for f in frames}
            for (x, y), p in zip(jobs, map(job, jobs.values())):
                q = Image.open(p); new.paste(realismo(q, *pes[x, y], REALISMO) if corpo else q, (x * RES, y * RES))
            if corpo: new.save(sheet, lossless=True, method=4)
            else: new.save(sheet, optimize=True)
        c['res'] = RES; c.pop('opt', None)
        json.dump(meta, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
        print(cid, len(uniq), 'quadros', flush=True)


if __name__ == '__main__':
    retratos(sys.argv[1]) if sys.argv[2] == 'retratos' else main(sys.argv[1], sys.argv[2], sys.argv[3:])
