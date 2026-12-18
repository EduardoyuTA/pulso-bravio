# Artes do supergolpe

Uma arte por lutador, mostrada no corte que aparece quando ele solta o supergolpe.

- Nome do arquivo: `<id>.png` (`iris`, `breu`, `dalia`, `faisca`, `brasa`, `garanca`, `lastro`, `pulso`, `elastica`, `matinta`).
- Pixel art em escala 1:1 com a tela do jogo (1152x648): até **560 x 560 px**. Arte ampliada por um fator inteiro (2x, 3x...) também serve, o script volta para 1:1.
- Fundo transparente ou verde puro `#00FF00`.
- Lutador olhando para a **direita**, em pose de ataque. O jogo espelha quando quem solta o golpe está do lado direito.
- Melhor cortar na cintura ou no quadril: a borda de baixo some atrás da faixa com o nome do golpe, e o resto do corpo "salta" para fora dela.
- Sem texto na arte (o nome do golpe é escrito pelo jogo).

Depois de colocar os arquivos aqui: `python3 codigo/arte_supergolpe.py` (gera `jogo/assets/<id>_super.webp` e atualiza a lista `SUPER_ART` do `jogo/index.html`).
Quem ainda não tem arte usa o retrato grande da tela de seleção numa moldura inclinada.
