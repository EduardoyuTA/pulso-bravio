# PULSO BRAVIO

Jogo de luta 2D no estilo fliperama dos anos 90, com lutadores em alta definição e duas arenas em pixel art: **Porto de Manaus ao pôr do sol** e **Pátio das Oficinas após a chuva**. Roda direto no navegador (HTML5 Canvas, sem instalar nada).

**Jogar online:** https://eduardoyuta.github.io/pulso-bravio/

![Tela de luta](telas/03-luta.png)

| Início | Seleção | Lista de golpes na pausa |
|---|---|---|
| ![Início](telas/01-inicio.png) | ![Seleção](telas/02-selecao.png) | ![Sequências](telas/04-sequencias.png) |

## Como jogar

- **Online:** abra o link acima. Funciona com teclado, toque ou controle de videogame, e dá para instalar como app.
- **No computador:** o jogo carrega as imagens com `fetch`, então precisa de um servidor local (abrir o `index.html` com dois cliques não funciona em todos os navegadores):

```bash
cd jogo
python -m http.server 8000
# abra http://localhost:8000
```

### Modos

- **História (A Noite da Vazante):** na seca mais forte que o porto já viu, o Comodoro Vazante quer comprar o cais e propõe um torneio. Cada lutador tem a sua história: abertura, 7 lutas (o rival na 6ª e o campeão da Companhia na final), conversas antes e depois das lutas e um final próprio. Enter avança a conversa, Esc pula. O progresso fica salvo no navegador, e quem já terminou a história ganha uma estrela na seleção.
- **Arcade:** escolha seu lutador e enfrente os outros 10 em ordem sorteada, com a CPU ficando mais difícil a cada luta. Perdeu, pode continuar contra o mesmo adversário. No fim vem a tela de campeão com o epílogo do lutador, as lutas vencidas, os continues e o tempo.
- **1P x CPU:** escolha seu lutador; a CPU sorteia o adversário.
- **2 jogadores:** dois jogadores no mesmo teclado.
- **Treino:** boneco que não cai, com contador de combo e dano e a vantagem do último golpe em quadros (positiva: você age primeiro; negativa: o adversário pode punir). `T` muda o comportamento do boneco (parado, defende, luta). `V` mostra as caixas de golpe (azul: onde o lutador pode ser atingido; vermelho: golpe no impacto; tracejado: golpe ainda em preparação). No celular, toque na metade esquerda ou direita do painel de treino.
- **Aprender:** 24 lições curtas que só passam quando você faz o golpe de verdade. As 17 primeiras ensinam o básico (arrancada, defesa, agarrão, especiais, emenda, golpe fatal, defesa perfeita, contra-golpe) e as 7 últimas são as sequências e um combo no ar do lutador escolhido. `T` pula para a próxima, `V` volta; no celular, toque na metade direita ou esquerda do painel. O que você já fez fica salvo, e quem completa tudo com um lutador ganha uma estrela na seleção.

A luta pausa sozinha quando você sai da janela. Na pausa dá para recomeçar ou trocar de lutador (menos no arcade e na história). Os menus aceitam mouse e toque.

Em **Opções** dá para ajustar dificuldade, tempo do round, efeitos, música, locutor, arena (alternar a cada luta, ou fixar o Porto de Manaus ou o Pátio das Oficinas) e lutadores 3D (ligados ou desligados).

### Controles (1 jogador)

| Ação | Tecla |
|---|---|
| Andar / pular / agachar | `←` `→` `↑` `↓` |
| Arrancada / recuo rápido | `→` `→` / `←` `←` (dois toques rápidos) |
| Soco / soco forte | `Z` / `A` |
| Chute / chute forte | `X` / `S` |
| Especial | `C` ou `↓ ↘ →` + soco (a meia-lua precisa ser rápida e o soco logo em seguida) |
| Especial 2 | `↓` + `C` ou `↓ ↙ ←` + chute |
| Agarrão (colado no adversário) | `Z` + `X` juntos; com `→` arremessa para a frente |
| Turbinar o especial (1 bloco da barra de ataque) | `D` durante o especial |
| Sequências (6 por lutador) | botões em ordem, por exemplo `Z` `Z` `A`; algumas começam com `→` ou `←` junto do 1º golpe (lista completa na pausa, `←` `→` troca a página) |
| Gancho (lança o adversário no ar) | `↓` + `A` |
| Pulo curto | `↑` junto com um golpe |
| Contra-golpe | `↑` + `A` ou `↑` + `S` depois de uma defesa perfeita ou ao levantar (1 bloco de cada barra) |
| Rolar no chão / levantar depois | `→` `→` ou `←` `←` / segurar `↓` |
| Escape (apanhando no ar) | `↓` + `F` (2 blocos de defesa) |
| Golpe fatal (vida em 30% ou menos) | `D`, uma vez por luta, sem gastar a barra |
| Defender | segurar `F` (com `↓`, defesa agachada) |
| Confirmar / pausar | `Enter` |

As teclas podem ser trocadas em **Opções → CONTROLES** (ficam salvas no navegador).

### Controles (2 jogadores)

| | Movimento | Golpes |
|---|---|---|
| Jogador 1 | `W` `A` `S` `D` | `F` `R` `G` `T` `H` `Y`, defesa `E` |
| Jogador 2 | setas | `J` `U` `K` `I` `L` `O`, defesa `P` |

No celular aparecem botões na tela.

### Controle de videogame

Qualquer controle que o navegador reconheça (Xbox, PlayStation, Switch Pro, 8BitDo...). Conecte e aperte um botão. No modo 2 jogadores, o 1º controle ligado é o J1 e o 2º é o J2; dá para misturar controle e teclado.

| Ação | Botão |
|---|---|
| Mover | direcional ou alavanca esquerda |
| Soco / soco forte | `□`/`X` e `△`/`Y` |
| Chute / chute forte | `✕`/`A` e `○`/`B` |
| Especial / turbinar e golpe fatal | `R1` / `L1` (ou `L2`) |
| Defesa | `R2` |
| Pausar / voltar | `Start` / `Select` |
| Nos menus | `✕`/`A` confirma, `○`/`B` volta |
| Treino | `R3` muda o boneco, `L3` mostra as caixas |

### Jogar sem internet e instalar

Na primeira visita o jogo guarda os menus no aparelho e baixa só os dois lutadores da luta escolhida; depois que a primeira luta começa, o resto do elenco baixa aos poucos em segundo plano. Daí em diante abre sem internet. No Chrome/Edge aparece "Instalar app"; no iPhone, Compartilhar > Adicionar à Tela de Início.

## Lutadores

| Lutador | Estilo | Especial | Especial 2 | Supergolpe |
|---|---|---|---|---|
| **Íris** | Boxe ágil | Maré de Punhos | Gancho da Correnteza (antiaéreo) | Tempestade de Punhos |
| **Breu** | Força com manoplas de latão | Estouro de Latão | Tremor do Cais (onda baixa) | Martelo do Porto |
| **Dália** | Capoeira | Giro Violeta | Meia-Lua de Compasso (atravessa projéteis) | Ciranda Violeta |
| **Faísca** | Kickboxing de longo alcance | Curto-Circuito | Voadora Elétrica (atravessa projéteis) | Descarga Total |
| **Brasa** | Contra-ataque com golpes de palma | Estalo de Brasa | Leque de Brasa (palma de fogo de perto) | Labareda de Palmas |
| **Garança** | Esquiva e chutes de varredura | Vazante (carrinho baixo) | Redemoinho (pega na frente e atrás) | Pororoca |
| **Lastro** | Caratê de base baixa | Âncora (onda rasteira) | Estacas do Cais (baixo, de longe) | Âncora do Cais |
| **Pulso** | Esquivas baixas e joelhadas | Pulso Ascendente (avanço baixo e joelhada) | Joelhada Cardíaca (alta) | Taquicardia |
| **Elástica** | Combate elástico de longo alcance | Estalo Elástico (braço esticado de longe) | Laço Elástico (puxa o adversário) | Onda de Retorno |
| **Matinta** | Distância e surpresa | Assobio da Matinta (onda de som lenta) | Voo da Rasga-Mortalha (some e reaparece chutando) | Noite da Matinta |
| **Umbra** | Magia e portais | Orbe do Vazio (orbe lento) | Passagem Sombria (entra no portal e sai atrás com um gancho) | Eclipse Total |

Todos têm agarrão (3 quadros: aproximação, agarrão e lançamento). As artes do agarrão e do especial 2 entram com
`codigo/importar_golpes.py` (ver o cabeçalho do script).

### Sequências

Teclas do modo 1 jogador: `Z` soco, `A` soco forte, `X` chute, `S` chute forte. A sequência 2 de todos os lutadores lança o adversário no ar. A lista da pausa diz o efeito de cada sequência.

| Lutador | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| **Íris** | Correnteza: `Z` `Z` `A` | Rebojo: `A` `Z` `S` | Remanso: `→` + `X` `Z` `A` | Pé na Água: `←` + `S` `X` | Contramaré: `Z` `Z` `X` | Cachoeira: `→` + `A` `Z` `A` |
| **Breu** | Bate-estaca: `Z` `A` | Guindaste: `A` `S` | Carga Pesada: `→` + `X` `A` | Porão: `←` + `S` `X` | Marreta: `X` `A` | Alavanca: `→` + `A` `A` |
| **Dália** | Ginga: `Z` `X` `S` | Armada: `X` `X` `S` | Martelo de Roda: `→` + `X` `S` | Rasteira Dupla: `←` + `S` `X` `S` | Negativa: `Z` `Z` `X` | Meia-Lua: `→` + `A` `X` `S` |
| **Brasa** | Fagulha: `Z` `Z` `A` | Fogo Alto: `A` `Z` `S` | Cinza Quente: `→` + `X` `A` | Braseiro: `←` + `S` `Z` `X` | Tição: `X` `Z` `X` | Labareda Alta: `→` + `A` `Z` `A` |
| **Faísca** | Choque: `X` `X` `S` | Alta Tensão: `Z` `Z` `S` | Fase Dupla: `→` + `S` `X` `Z` | Fio Terra: `←` + `X` `X` | Fusível: `Z` `X` `X` | Sobrecarga: `→` + `X` `X` `S` |
| **Garança** | Maresia: `X` `X` | Onda Alta: `Z` `X` `S` | Ressaca: `→` + `S` `Z` `S` | Contracorrente: `←` + `X` `S` | Arrebentação: `Z` `Z` `A` | Preamar: `→` + `X` `Z` `A` |
| **Lastro** | Proa: `Z` `A` | Cabrestante: `A` `X` `S` | Quebra-mar: `→` + `X` `A` | Casco: `←` + `S` `X` | Quilha: `X` `X` | Mastro: `→` + `A` `A` |
| **Pulso** | Batimento: `Z` `Z` `X` | Sístole: `X` `Z` `S` | Diástole: `→` + `X` `X` `A` | Arritmia: `←` + `S` `X` `S` | Compasso: `Z` `X` `X` | Pico: `→` + `A` `X` `A` |
| **Elástica** | Estica e Puxa: `Z` `Z` `A` | Ricochete: `A` `X` `S` | Mola: `→` + `S` `A` | Laçada: `←` + `X` `Z` `X` | Chicote: `Z` `Z` `X` | Estilingue: `→` + `A` `X` `A` |
| **Matinta** | Asa Curta: `Z` `X` `A` | Revoada: `X` `Z` `S` | Rasante: `→` + `S` `X` | Agouro: `←` + `X` `A` | Rastro: `Z` `Z` `X` | Assombro: `→` + `X` `Z` `S` |
| **Umbra** | Penumbra: `Z` `Z` `A` | Ascensão: `A` `X` `S` | Véu: `→` + `X` `S` | Fenda: `←` + `S` `Z` `X` | Meia-noite: `Z` `Z` `X` | Crepúsculo: `→` + `A` `Z` `S` |

### Regras no estilo do Mortal Kombat 11

Valem para os 11 lutadores.

| Regra | Como funciona |
|---|---|
| Barra de ataque | 2 blocos que enchem sozinhos. Não há supergolpe com barra cheia |
| Turbinar | `D` durante o especial (`C`), gasta 1 bloco |
| Golpe fatal | `D` com a vida em 30% ou menos, uma vez por luta |
| Defesa | só no botão (`F`); andar para trás não defende |
| Golpes altos | `Z` e `S` em pé passam por cima de quem se abaixa |
| Golpes baixos | `↓` + `X` cutuca, `↓` + `S` derruba; defenda com `↓` + `F` |
| Agarrão | `Z` + `X` juntos (com `→` arremessa para a frente, sem direção para trás); quem se abaixa sem defender escapa |
| Soltar do agarrão | arremesso para a frente: `A` ou `S`; para trás: `Z` ou `X`. Só vale o primeiro botão |
| Contra-golpe | depois da defesa perfeita ou ao levantar: `↑` + `A` é o rápido, de perto; `↑` + `S` avança e pega de mais longe. Gasta 1 bloco de ataque e 1 de defesa |
| Golpe esmagador | uma vez por luta cada: gancho, fim de sequência (contra-ataque ou punição), turbinado (punição), rasteira em quem defende em pé e o terceiro agarrão |
| FINALIZE! | no round que decide a luta, `↓` `↓` + `D` |
| Misericórdia | no terceiro round, uma vez por luta: no FINALIZE!, `↓` `↓` + `F` devolve 10% de vida ao adversário e a luta continua |
| Câmera | chega mais quando os dois estão perto e mostra a arena toda quando se afastam |

## Estrutura

```
jogo/            O jogo em si (index.html + assets/)
  assets/        Cenário, telas de título/seleção, sprites (.webp), efeitos e sprites.json
codigo/          Scripts Python (Pillow) de importação de artes, caixas de combate e geração de telas
testes/          Testes automáticos de combate (Node + Playwright)
telas/           Capturas das telas de início, seleção, luta e lista de golpes
artes/           Artes originais
  Pulso-Bravio-Artes/<Lutador>/
    animacoes.json   Lista de animações (célula 384x320, origem nos pés em 192,290)
    folhas/          Uma folha PNG por animação
    quadros/         Os mesmos quadros recortados, um PNG por quadro
    efeitos/         Efeito do especial (4 quadros)
    Visualizar.html  Visualizador das animações
  Previa.mp4         Prévia das animações
  *.png              Cenário do porto, arte de capa e quarteto de lutadores
```

## Regras de combate

- Todo golpe tem três fases contadas no mesmo relógio da animação (60 atualizações por segundo): **preparação** (sem dano), **impacto** (o único intervalo em que o golpe acerta) e **recuperação** (sem dano). Os tempos ficam em `CH.<lutador>.moves` no `index.html` (`s`, `a`, `r`, em quadros).
- O quadro de impacto é o de maior alcance do membro. Quando a escolha automática erra, o golpe indica o quadro com `imp` e a área com `box` (`[x0, x1, y0, y1]` para a frente e para cima a partir dos pés).
- Golpe aéreo: depois da recuperação o lutador volta à pose de salto; tocar o chão encerra o ataque. Um ataque por salto, e cada execução acerta no máximo uma vez.
- A área atingível de cada quadro vem do próprio desenho (`hurt` no `sprites.json`, gerado por `codigo/caixas_combate.py`): pontas de cabelo, fitas e roupa solta não contam, e a mão ou o pé que está golpeando não pode ser atingido durante o impacto.
- Contatos são resolvidos em duas etapas: primeiro o jogo lista todos os contatos válidos dos dois lutadores naquele quadro, depois aplica todos. Dois golpes no mesmo quadro se trocam; duplo nocaute é empate de round.
- Canto: quando o adversário está encostado na borda e não pode recuar, o empurrão do golpe (acertado ou defendido) afasta quem bateu. Sem isso, golpes rápidos viravam sequência infinita.
- Supergolpe: o lutador corre até o adversário (`SRUSH`) e começa a sequência. Se o primeiro golpe não encostar, nem na defesa, ela acaba ali e quem errou fica aberto. Se encostar, é invulnerável até o impacto do último golpe; a recuperação desse último golpe fica aberta, e quem defende sai do atordoamento logo (`SUPER_BLK`), então um supergolpe defendido pode ser punido. Todos os golpes da sequência podem ser defendidos em pé ou agachado.
- Especial turbinado (`EX`): com meia barra, o botão de super solta o especial mais forte (↓ + super: o especial 2). Gasta 50 da barra, é invulnerável até o impacto, tira 35% a mais, sempre derruba, e o projétil turbinado apaga o comum. Com a barra cheia o botão solta o supergolpe; `↓ ↘ →` ou `↓ ↙ ←` + super ainda escolhe o turbinado.
- Meia-lua: `↓` ainda pressionado até 18 quadros antes do `→`, e o soco até 6 quadros depois do `→` (ajustável em `CMD`). A frente é para onde o lutador está virado, e o histórico é apagado ao virar de lado, ao soltar o especial e a cada round.

## Física dos corpos e efeitos visuais

- Os números da física ficam em `PHYS` e o peso de cada lutador em `MASS`, no `index.html`. O passo acelera e freia em poucos quadros, o golpe dado andando leva o embalo, o pulo tem 3 quadros de preparo no chão (dá para escolher a direção neles), o pouso tem 2 quadros sem golpear (4 depois de golpe aéreo, mas dá para defender) e quem é derrubado quica uma vez e desliza.
- Lutador pesado (Breu, Lastro) recua menos e cede menos no empurra-empurra.
- Cada arena tem a sua luz (`luz` em `ARENAS`): posição da fonte, cor do ambiente, contorno aceso e inclinação da sombra. Com `molhado: true` o piso reflete os lutadores. A sombra é a silhueta do próprio quadro.
- Em aparelho lento os efeitos baixam sozinhos (primeiro `GXQ`, depois `FXQ`), sem mudar a jogabilidade.

### Poder de cada lutador

- `ELEM` dá a cada lutador as cores, o jeito das partículas e o som do poder (água, latão, pétalas, fogo, raio...). Vale para especiais e supergolpes; os golpes normais seguem com a faísca laranja.
- `FINAL` é a cena do último golpe do supergolpe: cópias do efeito desenhado pelo Eduardo, sempre no tamanho original, mais formas em quadradinhos (`pilar`, `onda`, `raio`, `anel`, `implosao`, `ecg`). É só visual: não muda dano nem alcance.
- Lutador novo precisa entrar em `SUPER`, `ELEM` e `FINAL`.

### Lutadores em 3D (`jogo/modelos3d.js`), em teste

Umbra e Elástica lutam com modelos 3D, e a luta continua vista de lado. Só o corpo muda: caixas de golpe, tempos e alcance continuam vindo da folha desenhada, e cada quadro dela tem a sua pose em 3D. Capa e faixa são simuladas, e a magia pintada nos quadros é desenhada junto.

A luta usa os desenhos quando o modelo ainda não chegou, quando não há placa de vídeo, quando o aparelho é lento ou quando a opção está desligada. Menus e retratos também usam os desenhos. Para refazer os modelos: `codigo/modelos3d/README.md`.

### Motor de luz (`jogo/graficos.js`)

A luta é desenhada em WebGL2, sem bibliotecas e sem arte nova: os mapas são calculados na placa de vídeo a partir dos sprites e cenários que já existem. Sem placa de vídeo, ou se algo falhar, o jogo usa o desenho 2D anterior.

| Efeito | O que faz na luta |
| --- | --- |
| Ruído procedural | Névoa, poças, variação do piso, nuvens e brilho da água |
| Mapa de normais | Relevo dos lutadores e do cenário, que reage à posição da luz |
| Mapa de rugosidade | Latão e cabelo brilham, tecido fica fosco, poça espelha |
| Oclusão ambiental | Escurece dobras, encontros do corpo e o contato dos pés com o chão |
| Céu HDRI | Panorama em alta faixa feito do céu da própria arena; ilumina e reflete nos lutadores |
| Sombras suaves | A penumbra abre com a distância do pé e a altura do pulo; um lutador faz sombra no outro |
| Reflexo plano | O piso espelha o cenário; no pátio molhado, também os lutadores |
| Dispersão interna | A pele fina deixa passar luz avermelhada |
| Partículas | Brasas e fumaça nos golpes, rastro nos projéteis, gotas no piso molhado |
| Luz volumétrica | Raios do sol no porto e cones das lâmpadas no pátio, tapados pelos lutadores |
| Desfoque de movimento | Rastro em arrancadas, pulos, golpes e projéteis; o desenho principal continua nítido |
| Correção de cor | Tom próprio de cada arena, com queda de saturação no nocaute |

Os valores de cada arena ficam em `gx`, dentro de `ARENAS`. Arena nova precisa dessa entrada. Para ver o motor num navegador sem placa de vídeo: `index.html?teste&gx=1`.

A tela é desenhada na definição do monitor (até 2x a medida de 1152x648, até 1,5x no celular). Se a luta ficar lenta, a definição cai primeiro, depois o motor de luz e por último os efeitos 2D.

## Arrancada, emenda e contra-ataque

- **Arrancada:** dois toques para a frente. A partir do 4º quadro ela pode virar golpe, pulo ou defesa (botão). **Recuo rápido:** dois toques para trás; é invulnerável só nos primeiros quadros. Números em `DASH`.
- **Emenda:** golpe normal que encosta no adversário (acertado ou defendido) pode ser interrompido por especial ou supergolpe até `CANCEL` quadros depois do impacto. Golpe que derruba não emenda.
- **Contra-ataque:** acertar quem está no preparo ou no impacto de um golpe dá 20% a mais de dano e prende por mais 6 quadros (`CTR`). Acertar na recuperação mostra PUNIÇÃO, sem bônus.
- Quem acerta o primeiro golpe do round ganha 8 pontos de barra SUPER.

## Combate cadenciado (sequências, corpo no ar e defesa)

O ritmo segue a lógica dos jogos de luta de sequência fixa, com o Mortal Kombat 11 como referência do Eduardo. Lutadores, nomes e combinações são do Pulso Bravio.

- **Ritmo:** `RITMO` deixa a preparação e a recuperação dos golpes normais mais longas (soco fraco da Íris: 3+3+5 quadros virou 5+3+10), o passo mais lento e o pulo e a arrancada mais longos. A vantagem de quem acerta não muda.
- **Sequências:** a tabela `SEQ` tem 4 por lutador, escritas como `'p k K:L'` (botões, `=animação` e as marcas `l` baixo, `o` alto, `D` derruba, `L` lança). Os botões entram numa fila, então dá para digitar tudo de uma vez.
- **Corpo no ar:** golpe que lança (`JUG`) deixa o adversário solto no ar. Cada golpe levanta menos e a gravidade pesa mais, com limite de golpes; ao tocar o chão ninguém mais o acerta.
- **Golpe esmagador:** gancho ou fim de sequência que pega um contra-ataque ou uma punição tira 30% a mais, com câmera lenta. Uma vez por luta para cada um dos dois (`ESM`).
- **Barra de defesa:** 2 blocos que enchem sozinhos (`DEF`). Pagam o contra-golpe, o rolamento e o escape.
- **Defesa perfeita:** apertar a defesa até 5 quadros antes do golpe. Não desgasta e abre o contra-golpe; errar o tempo trava a defesa perfeita por 1 segundo.
- **Golpe fatal:** com 30% de vida ou menos, o supergolpe sai de graça uma vez por luta (`FATAL`).
- Lutador novo precisa entrar em `SEQ` e `GANCHO`.

## Testes

```bash
npm install          # instala o Playwright
npx playwright install chromium
npm test
```

`testes/modelos3d.test.mjs` confere os lutadores em 3D: todas as poses, o lugar do corpo na tela, a capa, a opção de desligar e que a luta não muda de resultado.

`testes/navegador.test.mjs` confere a carga em duas etapas, o controle de videogame (1 e 2 jogadores) e os arquivos do app (manifesto, service worker, fontes locais).

`testes/atualizacao.test.mjs` abre uma versão antiga, publica outra por cima e confere que o jogo nunca mistura artes das duas (e que abre sem internet).

`testes/combate.test.mjs` abre o jogo num navegador sem janela, avança a simulação quadro a quadro e confere os golpes aéreos, a troca simultânea, a defesa, o comando de especial, projéteis, supergolpe (inclusive a punição quando defendido), canto sem sequência infinita, queda e partidas inteiras CPU contra CPU.

### Equilíbrio

```bash
npm run equilibrio        # ou: node testes/equilibrio.mjs 200
```

Põe a CPU contra a CPU em todos os pares de lutadores, dos dois lados, e mostra a porcentagem de vitórias. Mede o lutador junto com o estilo da CPU, então vale como termômetro e não substitui jogar.

## Publicar

- **GitHub Pages:** `.github/workflows/publicar.yml` roda os testes e publica a pasta `jogo/` a cada push na `main`. Precisa ligar uma vez em *Settings > Pages > Source: GitHub Actions*.
- **itch.io:** `bash codigo/empacotar.sh` gera `dist/pulso-bravio-web.zip` (o mesmo zip fica nos *Artifacts* de cada execução do workflow). No itch.io: novo projeto, tipo *HTML*, envie o zip e marque "This file will be played in the browser", tamanho 1152 x 648 com botão de tela cheia.

O script troca a versão do service worker em cada publicação, para os jogadores receberem os arquivos novos.

### Atualizar os sprites do jogo

Depois de mudar as folhas em `artes/Pulso-Bravio-Artes`, gere os assets do jogo de novo:

```bash
pip install pillow
python codigo/importar_artes.py artes/Pulso-Bravio-Artes jogo/assets
```

O script junta as folhas de cada lutador em um `.webp`, escala 1,45x, atualiza `jogo/assets/sprites.json` e recalcula as áreas atingíveis de cada quadro (`codigo/caixas_combate.py`).

Em seguida, redesenhe os quadros em alta definição (traço liso, tinta interna mais leve, pele mais natural) e com acabamento realista (degradê, volume e textura de pele e tecido, em `codigo/realismo.py`; a força fica em `REALISMO`, no `realcar_sprites.py`). As artes originais em `artes/` não mudam, e as medidas, caixas e alcances do jogo também não: o campo `res` de `sprites.json` diz quantos pixels da folha há por medida.

```bash
pip install openvino onnx scipy numpy
python codigo/realcar_sprites.py <pasta dos modelos> jogo/assets
```

O começo do script explica de onde vêm os modelos (Real-ESRGAN, licença BSD). Leva uns 2 minutos por lutador. Para os retratos, rode `retratos_selecao.py` e depois `python codigo/realcar_sprites.py <pasta dos modelos> retratos`.

Por fim, deixe as folhas leves para o navegador (precisa do `cwebp`: pacote `webp` no Linux, `brew install webp` no Mac):

```bash
python codigo/otimizar_sprites.py jogo/assets
```

Ele comprime cada folha (qualidade 90 nas de alta definição, "quase sem perda" nas de pixel) e gera `<id>_parado.webp`, a folha pequena que a seleção usa antes de a folha inteira baixar.

---

Arte e direção: Eduardo.
