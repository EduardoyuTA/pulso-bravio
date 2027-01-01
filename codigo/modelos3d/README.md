# Lutadores em 3D

Monta os modelos 3D usados por `jogo/modelos3d.js`. Hoje: Umbra e Elástica, em teste.

| Arquivo | O que faz |
| --- | --- |
| `pontos.py` | Acha ombros, mãos, joelhos e pés em cada quadro desenhado (MediaPipe) |
| `poses.py` | Gira o esqueleto 3D até ele ficar na pose de cada desenho; grava `dados/poses_<id>.npz` |
| `corpo.py` | Corpo de base, proporções e rosto de cada lutadora, esqueleto reduzido |
| `roupa.py` | Pinta pele, roupa, relevo e material na textura |
| `montar.py` | Cabelo, botas, joias, capa e faixa; grava tudo em `jogo/assets/3d/` |
| `efeitos.py` | Recorta da folha a magia pintada junto com o corpo, para ela continuar na luta em 3D |

```bash
python3.13 -m venv .venv && . .venv/bin/activate
pip install anny==0.6.2 torch scipy pillow opencv-python-headless bpy mediapipe
python codigo/modelos3d/montar.py umbra        # cerca de 1 minuto
```

As poses já estão em `dados/`: `pontos.py` e `poses.py` só são precisos para lutador novo ou folha nova.

**Lutador novo:** entrada em `CORPOS` (corpo.py), roupa em `roupa.py`, cabelo e acessórios em `montar.py`, e o id em `TEM3D` (jogo/index.html).

**Licenças:** o corpo de base vem do MakeHuman (CC0, uso livre inclusive comercial) pelo pacote `anny` (código Apache-2.0). Roupa, cabelo, texturas e poses são feitos aqui, a partir dos desenhos do Eduardo.
