# DESIGN_GAUGES_200.md — Catalogo Oficial de 200 Estilos de Medidores (Antigravity Quota Monitor / Skuld)

Direcao de arte, especificacao vetorial 1:1 (Cairo GTK3 + Flutter `CustomPainter`) e arquitetura UX de seletor para expandir o **Antigravity Quota Monitor** de **50** para **200 estilos genuinamente distintos** (`50 existentes + 150 novos`), sem repeticao trivial e com nitidez maxima em `44x44px` (`side`) e `~52-100x15px` (`row`).

---

## 1. Contrato Tecnico e Regras Inviolaveis (Paridade Cairo GTK3 / Flutter 1:1)

1. **Dimensoes canonicas:**
   - **`side` (`44x44px`):** medidor individual quadrado. Area grafica util de `36x34px` a `40x36px`, rotulo (`5h`/`Sem`) compacto (`8.5px-9.5px`) e percentual `XX%` sempre legivel (`8.5px-10.5px` tabular bold).
   - **`row` (`~52-100x15px`):** barra em linha dentro do grupo de `104px` (popup). Estrutura fixa: rotulo a esquerda (`5h`/`Sem`, ~`24px`), trilha/metafora vetorial ao centro (`48-56px` x `12-15px`), percentual `XX%` tabular a direita (`~26-30px`).
2. **Simbolo `%` sempre visivel e de alto contraste:**
   - Todo medidor exibe `%` (ex.: `78%`, `34%`, `12%`, `--` quando `pct == None`).
   - Quando o texto sobrepoe preenchimento colorido, usar contraste dinamico (`_contrast_fg` no Cairo / `computeLuminance() > 0.5` no Flutter) garantindo `WCAG AA >= 4.5:1`.
   - **Proibido** glifos Unicode raros, caracteres braille, box-drawing ou emojis. Apenas ASCII (`0-9`, `%`, `5h`, `Sem`, `E`, `F`, `>`) + geometria vetorial pura.
3. **Tokens de cor dinamicos (respeito integral a claro e escuro):**
   - `ok` (`pct >= 50`), `warn` (`20 <= pct < 50`), `crit` (`pct < 20`), `track` (trilha vazia com alpha adequado em `_IS_LIGHT`), `fg` (texto primario), `bg_card` (superficie base/recorte).
   - Nenhum estilo pode depender de cor fixa que desapareca em tema claro ou escuro.
4. **Criterio anti-repeticao:**
   - Cada um dos 150 novos estilos possui **silhueta, metafora visual ou mecanica de preenchimento propria**.
   - Zero spam do tipo "barra fina 1", "barra fina 2" ou "anel azul/verde".
5. **Regras de UI do projeto (`DESIGN_V2.md`):**
   - Zero travessao longo e zero emoji decorativo em nomes/descricoes que vao para a interface.
   - Numeros sempre tabulares (`tnum`).
   - Traços minimos `>= 1.0px` para nitidez em monitores `1x` e HiDPI `2x`.

---

## 2. Resumo Quantitativo do Catalogo (50 + 150 = 200)

| Origem | Categoria (`id`) | Nome na UI | Qtd |
|---|---|---|---:|
| Existente | `rings` | Aneis e Arcos | 9 |
| Existente | `bars` | Barras e Trilhas | 10 |
| Existente | `columns` | Colunas e Ondas | 8 |
| Existente | `tech` | Hardware e Tech | 8 |
| Existente | `geo` | Geometricos | 8 |
| Existente | `minimal` | Minimal e Dados | 7 |
| **Subtotal existente** | **6 categorias** | | **50** |
| Nova | `aviation` | Aviacao e Instrumentos | 13 |
| Nova | `automotive` | Automotivo e Racing | 12 |
| Nova | `time` | Relogios e Tempo | 13 |
| Nova | `rpg` | Jogos e RPG HUD | 13 |
| Nova | `energy` | Energia e Liquidos | 13 |
| Nova | `retro` | Retro e Terminal | 13 |
| Nova | `nature` | Natureza e Organicos | 12 |
| Nova | `science` | Ciencia e Lab | 12 |
| Nova | `editorial` | Editorial e Suico | 12 |
| Nova | `architecture` | Arquitetura e Geometria | 12 |
| Nova | `audio` | Audio e Estudio | 12 |
| Nova | `space` | Astronomia e Espaco | 13 |
| **Subtotal novo** | **12 categorias** | | **150** |
| **TOTAL GERAL** | **18 categorias** | | **200** |

**Distribuicao de IDs existentes preservados (nao repetir):**
- `rings` (9): `circular`, `gauge`, `arc_270`, `ring_dashed`, `ring_thick`, `ring_double`, `ring_ticks`, `pie_fill`, `compass_arc`
- `bars` (10): `horizontal`, `segmented`, `table`, `slim_line`, `pill_bar`, `chevron_bar`, `stripe_bar`, `gradient_bar`, `ruler_bar`, `split_bar`
- `columns` (8): `vertical`, `eq_stack`, `eq_mirror`, `capsule_vert`, `waterfall_cols`, `signal_bars`, `cylinder_3d`, `wave_bars`
- `tech` (8): `battery_h`, `battery_v`, `dot_matrix`, `pixel_bar`, `vu_meter`, `hex_cells`, `radar_sweep`, `chip_die`
- `geo` (8): `liquid_orb`, `diamond_fill`, `shield_fill`, `hex_gauge`, `square_gauge`, `triangle_fill`, `hourglass_fill`, `star_5`
- `minimal` (7): `numeric_badge`, `numeric_mono`, `dots_row`, `spark_area`, `bracket_bar`, `progress_pin`, `rings_nested`

---

## 3. Catalogo Completo dos 150 Novos Estilos

Formato da tabela:
`id | nome_pt | descricao_curta | categoria | layout | geometria_chave`

### 3.1 Aviacao e Instrumentos (`aviation`, 13 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `altimeter` | Altimetro | Mostrador de aviao com dois ponteiros | aviation | side | Circulo com 10 marcas curtas, ponteiro fino longo (unidade) e ponteiro curto largo (dezena) indicando `%`; valor `XX%` no terco inferior limpo. |
| `attitude_horizon` | Horizonte artificial | Esfera inclinada por nivel de cota | aviation | side | Circulo recortado dividido em faixa `track` (ceu) e area preenchida (solo) subindo pela cota, com linha de asa fixa em `fg` e `XX%` central com halo de contraste. |
| `airspeed_tape` | Fita de velocidade | Escala HUD deslizante com janela | aviation | row | Trilha retangular com tracos verticais de escala e marcador central triangular fixo; barra interna cresce da esquerda para a janela do valor `%`. |
| `heading_bug` | Giroscopio | Rosa direcional com bug triangular | aviation | side | Anel fino de 8 graus cardinais com arco preenchido no sentido horario e triangulo solido (bug) travado na ponta; `XX%` central. |
| `vario_needle` | Variometro VSI | Escala vertical direita com ponteiro | aviation | side | Semiarco lateral direito graduado de baixo para cima e agulha fina saindo do polo esquerdo; `XX%` alinhado a esquerda sobre `bg_card`. |
| `prop_blade` | Disco de helice | Tres pas radiais com setor colorido | aviation | side | Disco guia com 3 pas estreitas em 120 graus e arco interno sombreado representando rotacao/cota; `XX%` em placa central compacta. |
| `runway_lights` | Luzes de pista | Fileira em perspectiva de farois ALS | aviation | row | 6 pequenos discos/retangulos em largura crescente da esquerda a direita (efeito perspectiva de pista), acesos conforme `%`. |
| `glide_slope` | Localizador ILS | Cruz de aproximacao com losango | aviation | side | Eixo horizontal e vertical finos formando mira ILS com escala de 5 pontos e losango solido que sobe conforme a cota; `XX%` no canto superior limpo. |
| `mach_chevron` | Cone Mach | Agulha supersonica com onda em V | aviation | row | Trilha horizontal fina cuja ponta ativa termina em seta dupla aberta (cone de choque em V) apontando para o valor `%`. |
| `fuel_tank_wing` | Tanque de asa | Trapezio inclinado com defletores | aviation | row | Contorno em trapezio afilado para a direita (perfil de asa) dividido por 3 nervuras verticais; preenchimento continuo acompanha o angulo. |
| `beacon_strobe` | Baliza aerea | Cruz cardinal com halos de alcance | aviation | side | Ponto central + cruz de 4 riscos e ate 4 aneis concentricos finos ativados em faixas de 25%; `XX%` na faixa inferior contrastada. |
| `flight_level_steps` | Degraus de altitude | Perfil de subida em degraus finos | aviation | row | Trajeto poligonal em 5 patamares ascendentes com area sob a curva preenchida da esquerda ate `%`. |
| `compass_bar_h` | Bussola HUD | Regua linear com mira central | aviation | row | Regua horizontal com ticks longos em `0/50/100` e curtos intermediarios, com faixa preenchida ate o triangulo marcador no topo. |

### 3.2 Automotivo e Racing (`automotive`, 12 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `tacho_redline` | Conta-giros | Arco 240 graus com faixa critica | automotive | side | Arco grosso aberto embaixo com segmento inicial (0-20%) hachurado em `crit` sutil, agulha curta em `fg` e `XX%` central em fonte tabular. |
| `speedo_digital` | Velocimetro | Arco segmentado sob numero grande | automotive | side | 9 blocos em arco de ferradura superior (espessura crescente da esquerda para direita) envolvendo `XX%` em destaque grande. |
| `gear_shift_leds` | Shift lights | Fila F1 de 8 LEDs progressivos | automotive | row | 8 LEDs circulares/ovalados em leve arco raso; preenchidos em `ok`/`warn`/`crit` da esquerda para direita, com aro de `track` nos apagados. |
| `boost_turbo` | Manometro turbo | Arco com zero marcado e ponteiro | automotive | side | Arco de 210 graus com pino central, faixa preenchida a partir do piso e pequeno marcador triangular indicando a reserva `%`. |
| `odometer_drum` | Odometro | Tambores mecanicos lado a lado | automotive | row | 4 pequenos quadros chanfrados contiguos simulando roletes de painel, com barra de nivel sincronizada por baixo/dentro de cada rolete. |
| `fuel_pump_dial` | Marcador E-F | Semiarco raso classico de tanque | automotive | side | Arco horizontal largo na parte superior (`140 graus`), letras `E` (esquerda) e `F` (direita) em `8px`, agulha curta subindo e `XX%` na base. |
| `nitro_bottle` | Cilindro NOS | Tanque vertical com valvula superior | automotive | side | Garrafa cilindrica estreita com colar e pequena valvula em T no topo; liquido colorido sobe do fundo e `XX%` aparece com contraste no centro. |
| `race_track_oval` | Circuito oval | Pista em estadio percorrida pela cor | automotive | row | Perimetro de capsula oca fina (`stroke` 3px) funcionando como pista, preenchido ao longo do trajeto fechado a partir da linha de largada. |
| `brake_caliper` | Disco de freio | Anel perfurado com pinca lateral | automotive | side | Anel espesso com 6 microfuros radiais e bloco lateral representando a pinca cobrindo o quadrante direito; carga no anel e `XX%` no miolo. |
| `checkered_bar` | Quadriculada | Faixa xadrez de bandeira de chegada | automotive | row | Grade de `2x10` quadradinhos alternados tipo bandeira; celulas ate `%` acendem na cor semantica e restantes ficam em `track` discreto. |
| `rpm_curve_bar` | Barra volante F1 | Trilha afilada que engrossa a direita | automotive | row | Poligono em cunha curva (altura `3px` a esquerda crescendo ate `10px` a direita), preenchido por recorte horizontal ate `%`. |
| `pit_lane_board` | Placa de boxes | Quadro chanfrado com faixa diagonal | automotive | side | Retangulo com cantos cortados superiores, barra de nivel na faixa inferior, filete diagonal no canto e `XX%` bem grande no centro. |

### 3.3 Relogios e Tempo (`time`, 13 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `clock_analog` | Relogio analogico | Setor varrido com ponteiro fino | time | side | Circulo com 12 ticks de hora, fatia translucida varrida a partir das 12h ate o angulo `%`, ponteiro em `fg` e `XX%` limpo abaixo do centro. |
| `stopwatch_crown` | Cronometro | Anel com coroa superior e pino | time | side | Circulo com haste e botao achatado no topo mais dois pinos laterais curtos (45 graus), anel de progresso e `XX%` central. |
| `sundial` | Relogio de sol | Semicirculo com sombra do gnomon | time | side | Semicirculo plano sobre base reta; linha do gnomon inclina conforme `%` e projeta cunha preenchida sobre o quadrante. |
| `flip_clock` | Relogio flip | Plaqueta dividida por vinco central | time | side | Cartao arredondado em duas metades separadas por linha horizontal de `1px` em `bg_card`, preenchimento de nivel nas metades e `XX%` central. |
| `calendar_grid` | Calendario | Cabecalho solido e matriz de dias | time | side | Retangulo com faixa superior espessa (lombada) e grade `5x3` de quadradinhos preenchidos na ordem de leitura; `XX%` discreto no rodape do card. |
| `timeline_dots` | Linha do tempo | Eixo ligando 5 marcos circulares | time | row | Linha fina horizontal conectando 5 nos circulares de `5px`; elo entre nos e preenchimento parcial do ultimo no acompanham `%`. |
| `metronome` | Metronomo | Trapezio com haste inclinada | time | side | Contorno trapezoidal vertical de base larga com haste articulada no fundo que gira de `-35` a `+35 graus` conforme `%`; `XX%` central inferior. |
| `pocket_watch` | Relogio de bolso | Mostrador com argola no topo | time | side | Argola vazada circular acima de mostrador de anel duplo fino com marcadores cardinais mais fortes e `XX%` central. |
| `sand_bar_h` | Areia horizontal | Tubo com declive de graos na ponta | time | row | Capsula fina contendo preenchimento com borda direita inclinada diagonalmente (efeito talude de areia) em vez de corte reto. |
| `ring_sectors_4` | Trimestres | 4 arcos largos cardinais separados | time | side | 4 arcos espessos de `78 graus` com pausas amplas de `12 graus` nos eixos N/S/L/O, com preenchimento continuo do 1o ao 4o quadrante e `XX%` central. |
| `sun_path_arc` | Arco solar | Parabola diurna com disco solar | time | row | Curva arco suave de ponta a ponta sobre linha de horizonte, com parte percorrida solida e pequeno disco (`r=2.5px`) na posicao `%`. |
| `film_reel` | Carretel de filme | Bobina com 5 janelas preenchidas | time | side | Disco circular com 5 furos redondos distribuidos em circulo interno que se preenchem radialmente; `XX%` pequeno acima ou no miolo. |
| `countdown_block` | Fita regressiva | Blocos de largura decrescente | time | row | 6 segmentos retangulares cujas larguras diminuem em progressao (`12, 10, 8, 6, 5, 4px`), dando sensacao de tempo restante ate o fim. |

### 3.4 Jogos e RPG HUD (`rpg`, 13 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `hp_bevel_bar` | Barra de HP | Barra chanfrada com brilho superior | rpg | row | Paralelogramo inclinado em 15 graus com faixa superior sutil de brilho (`alpha 0.25`) e moldura fina escura estilo HUD de acao. |
| `hearts_row` | Coracoes | 5 coracoes com preenchimento parcial | rpg | row | 5 coracoes vetoriais (`Bezier` simetrico) lado a lado com recorte horizontal (`clip`) permitindo enchimento exato ate meios/fracoes. |
| `mana_flask` | Frasco de mana | Pocao bojuda com liquido interno | rpg | side | Garrafa arredondada de gargalo curto e rolha retangular; liquido com menisco curvo sobe conforme `%` e `XX%` fica em alto contraste no bojo. |
| `xp_diamond_bar` | Barra de XP | Trilha fina com losango marcador | rpg | row | Linha dupla central encerrada por pequenos losangos nas pontas e um losango solido maior posicionado exatamente em `%`. |
| `stamina_ring` | Roda de vigor | Anel robusto de aventura | rpg | side | Anel espesso com borda externa fina em `track`, ponta reta angular (sem `round cap`) estilo medidor de energia de exploracao e `XX%` central. |
| `energy_cells_3` | Celulas de escudo | 3 capsulas robustas emolduradas | rpg | row | 3 modulos grandes com cantos chanfrados (proporcao 1/3 cada) preenchidos de forma continua com fracao exata dentro de cada modulo. |
| `shield_pip_bar` | Escudos em fila | 5 mini-escudos sequenciais | rpg | row | 5 pequenos escudos heraldicos em linha preenchidos parcialmente conforme a cota cruza cada quinto (20%). |
| `boss_bar_ornate` | Barra de chefe | Trilha com pontas em lanca | rpg | row | Retangulo fino finalizado em pontas triangulares a esquerda e direita mais duplo filete central sutil; preenchimento simetrico ou linear. |
| `ammo_mag` | Pente tatico | 8 cartuchos verticais inclinados | rpg | row | 8 silhuetas estreitas inclinadas em 12 graus (ponta afilada superior), acendendo em sequencia da esquerda ate `%`. |
| `dice_d20_outline` | Dado d20 | Decagono facetado com enchimento | rpg | side | Silhueta poligonal com arestas internas de triangulacao leve (`alpha 0.25`) preenchida de baixo para cima e `XX%` no plano central. |
| `quest_banner` | Estandarte | Bandeirola vertical com entalhe V | rpg | side | Flamula retangular presa a haste superior com corte em V invertido na base; cor sobe da ponta inferior e `XX%` ocupa o terco superior/medio. |
| `crosshair_hud` | Mira tatica | 4 colchetes em arco que se preenchem | rpg | side | Quatro arcos curtos separados em 45/135/225/315 graus mais tracos centrais curtos de mira; arcos preenchem radialmente ao redor de `XX%`. |
| `coin_stack` | Pilha de moedas | 6 discos elipticos empilhados | rpg | side | 6 elipses achatadas empilhadas verticalmente com deslocamento fixo e contorno sutil, acendendo de baixo para cima; `XX%` em badge discreto ou topo. |

### 3.5 Energia e Liquidos (`energy`, 13 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `bolt_fill` | Raio | Relampago vetorial preenchido | energy | side | Contorno de raio de 6 vertices preenchido de baixo para cima via `clip` horizontal; `XX%` exibido com contraste sobre o raio ou logo abaixo em placa fina. |
| `water_drop` | Gota liquida | Gota afilada com menisco curvo | energy | side | Forma de gota desenhada por duas curvas Bezier; preenchimento com topo em onda suave e `XX%` legivel na parte larga inferior. |
| `tank_sight_glass` | Visor de tanque | Cilindro com janela estreita graduada | energy | side | Retangulo vertical robusto com coluna central clara (visor) e 4 riscos de medida laterais; liquido colorido no visor e `XX%` ao lado/base. |
| `wave_pool` | Piscina de onda | Barra com superficie senoidal | energy | row | Moldura retangular cheia da esquerda para direita com aresta vertical substituida por pequena onda S estatica suavizando a fronteira. |
| `solar_panel` | Painel solar | Grade inclinada fotovoltaica | energy | row | Paralelogramo em perspectiva leve dividido em `2x5` celulas solares com linhas de malha finas em `bg_card`; celulas acendem progressivamente. |
| `turbine_fan` | Turbina eolica | Cubo central com 4 pas curvas | energy | side | Quatro pas em helice suave saindo de cubo central, preenchidas em fracao radial crescente em torno de `XX%`. |
| `capacitor_plates` | Capacitor | Duas placas com dieletrico ativo | energy | side | Duas barras verticais espessas (placas) nas laterais e 5 laminas horizontais internas acesas de baixo para cima simbolizando carga; `XX%` central. |
| `plug_charge_bar` | Cabo de carga | Pino de tomada conectado a trilha | energy | row | Pequeno bloco de plugue com 2 pinos a esquerda ligado a uma barra de carga horizontal continua que cresce para a direita. |
| `level_bubble` | Nivel de bolha | Tubo com marcas e marcador central | energy | row | Capsula fina com duas linhas guia verticais espacadas no centro e bloco/bolha luminosa de largura fixa posicionado exatamente na cota `%`. |
| `pipette_drop` | Ampola graduada | Tubo afunilado preenchido da ponta | energy | side | Tubo reto superior afunilando para ponta conica embaixo, com marcas horizontais de graduacao e nivel interno; `XX%` centralizado com contraste. |
| `lava_column` | Coluna de fluido | Tubo vertical com menisco concavo | energy | side | Capsula vertical estreita preenchida com topo curvo concavo e leve variacao de luminosidade no fundo; `XX%` ao centro em alto contraste. |
| `hydro_dam` | Reservatorio | Corte de represa com coluna d'agua | energy | row | Trapezio retangulo inclinado a direita (parede da barragem) retendo barra liquida proporcional a esquerda com crista reta. |
| `coil_spring` | Mola de carga | Ziguezague helicoidal colorido | energy | row | Trajeto triangular continuo em `7` picos (mola) colorido da esquerda ate `%` e mantido em `track` no restante. |

### 3.6 Retro e Terminal (`retro`, 13 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `crt_scanbar` | Barra CRT | Trilha com scanlines horizontais | retro | row | Barra retangular recortada por 2 finas linhas de varredura horizontais em `bg_card` (`1px`), dando textura classica de monitor fosforo. |
| `cassette_spools` | Fita cassete | Dois carreteis com janela de fita | retro | row | Moldura retangular com 2 pequenos circulos internos nas extremidades e barra central transferindo preenchimento do esquerdo para o direito. |
| `nixie_pill` | Tubo Nixie | Capsula de vidro com base escura | retro | side | Retangulo vertical muito arredondado no topo, linha de filamento em grade leve de fundo, base plana escura e `XX%` bem nitido dentro do tubo. |
| `floppy_disk` | Disquete 3.5 | Silhueta com obturador metalico | retro | side | Quadrado com canto superior direito chanfrado, janela de metal no topo em `track` e area de etiqueta inferior preenchida de baixo para cima com `XX%`. |
| `ascii_hash_bar` | Barra hash | Fileira densa de tracos estilo CLI | retro | row | 12 barras verticais curtas e robustas com espaco de `1px` entre elas (evoca `[########----]` desenhado vetorialmente sem fonte mono). |
| `ansi_block_bar` | Blocos ANSI | 8 blocos com transicao pontilhada | retro | row | 8 retangulos em linha; blocos cheios solidos, bloco de fronteira preenchido com hachura/pontos `2x2` (efeito shade ANSI) e vazios em `track`. |
| `tape_ticker` | Fita perfurada | Faixa com furos circulares acesos | retro | row | Faixa de papel virtual contendo 8 furos redondos alinhados ao centro; furos ate `%` sao solidos na cor semantica, demais apenas contorno. |
| `seven_seg_bar` | LCD italico | Segmentos inclinados de calculadora | retro | row | 10 segmentos em paralelogramo inclinados em 15 graus para a direita, estilo display de cristal liquido vintage. |
| `scope_grid_bar` | Osciloscopio | Reticula fina com traco horizontal | retro | row | Fundo com micrograde pontilhada (`track` sutil) atravessado por linha luminosa continua de `2px` com pequeno pulso/pico na ponta `%`. |
| `keycap_fill` | Tecla mecanica | Keycap chanfrada com faixa frontal | retro | side | Quadrado externo em leve perspectiva de topo (trapezio interno deslocado para cima) + barra de nivel na face frontal e `XX%` na face superior. |
| `terminal_prompt` | Cursor CLI | Chevron `>` com traco sublinhado | retro | row | Chevron vetorial `>` a esquerda seguido de linha grossa horizontal preenchida ate `%` terminando em pequeno bloco retangular (cursor). |
| `punch_card` | Cartao perfurado | Grade 4x3 em cartao chanfrado | retro | side | Retangulo de canto superior esquerdo cortado com grade `4x3` de furos retangulares preenchidos na ordem vertical; `XX%` no rodape limpo. |
| `vfd_bar_dual` | Display VFD | Moldura vintage com barras duplas | retro | side | Retangulo chanfrado com 6 duplas de barras horizontais empilhadas de baixo para cima (estilo receiver anos 80) e `XX%` em faixa superior limpa. |

### 3.7 Natureza e Organicos (`nature`, 12 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `leaf_fill` | Folha botanica | Folha afilada com nervura central | nature | side | Silhueta organica vertical inclinada em 20 graus com nervura fina interna em `bg_card`; cor preenche da base ate a ponta e `XX%` centralizado. |
| `mountain_peak` | Montanha | Picos duplos em camadas de altitude | nature | side | Dois triangulos sobrepostos (pico menor e pico principal) preenchidos horizontalmente da base ao cume; `XX%` na base com contraste. |
| `moon_phase` | Fase lunar | Crescente geometrico iluminado | nature | side | Disco base `track` onde a intersecao de uma elipse movel revela a fracao crescente de luz proporcional a `%`; `XX%` centrado legivel. |
| `sun_rays` | Sol radiante | Disco central com 12 raios curtos | nature | side | Nucleo circular contendo `XX%` cercado por 12 raios curtos e grossos que acendem em sentido horario conforme a cota. |
| `bamboo_stalk` | Bambu | Colmo vertical em 5 nos | nature | side | 5 segmentos verticais com extremidades levemente alargadas simulando nos de bambu, empilhados ao lado/atras de `XX%` nitido. |
| `petal_bloom` | Flor de petalas | 6 petalas acesas ao redor do miolo | nature | side | 6 petalas em gota distribuidas em 60 graus acendendo uma a uma com preenchimento parcial na borda; `XX%` no miolo central. |
| `honeycomb_cluster` | Favo roseta | Aglomerado de 7 hexagonos 2D | nature | side | 1 hexagono central cercado por 6 hexagonos formando roseta compacta; preenchimento em espiral de fora/baixo e `XX%` no nucleo limpo. |
| `wave_crest` | Onda circular | Disco com crista marinha curva | nature | side | Circulo contendo silhueta de onda ascendente (`Bezier` S-curve com crista), altura geral proporcional a `%` e `XX%` em destaque. |
| `tree_rings` | Aneis de arvore | 5 aneis organicos concentricos | nature | side | 5 aneis concentricos de espessura fina com pequena ondulacao senoidal sutil preenchendo de dentro para fora; `XX%` central. |
| `feather_bar` | Pena vetorial | Haste com barbas diagonais | nature | row | Linha central fina horizontal com 10 pares de riscos inclinados simetricos (barbas) que se iluminam da base para a ponta. |
| `tide_steps` | Mare | Curvas suaves sobrepostas | nature | row | Retangulo baixo contendo 3 faixas de onda suaves em profundidade crescente da esquerda ate `%`. |
| `aurora_ribbon` | Fita aurora | Faixa sinuosa translucida | nature | row | Trilha em curva S suave (onda vertical delicada de `3px`) com borda macia sem preenchimento quadrado duro, truncada em `%`. |

### 3.8 Ciencia e Lab (`science`, 12 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `beaker_fill` | Bequer | Copo de lab com riscos de medida | science | side | Retangulo aberto no topo com bico triangular a esquerda, 4 riscos de graduacao a direita e liquido colorido; `XX%` no corpo do liquido. |
| `erlenmeyer` | Erlenmeyer | Frasco conico com gargalo estreito | science | side | Base larga trapezoidal sob pescoco vertical curto; liquido preenche exatamente por altura (ou volume) e `XX%` fica na secao conica. |
| `test_tube_h` | Tubo de ensaio | Tubo arredondado com graduacao | science | row | Retangulo aberto na tampa a esquerda e fechado em semicirculo perfeito a direita com 5 tracos curtos de volume no topo. |
| `atom_orbit` | Orbita atomica | Elipses cruzadas com eletrons ativos | science | side | Duas elipses inclinadas em `+45` e `-45` graus cruzando um nucleo central; comprimento do traco e microesferas acesos conforme `%`. |
| `dna_helix` | Helice DNA | Dupla senoide com pares de base | science | row | Duas curvas senoidais defasadas em 180 graus ligadas por 8 degraus verticais coloridos apenas ate a fracao `%`. |
| `prism_beam` | Prisma optico | Triangulo atravessado por feixe | science | side | Triangulo equilatero com feixe entrando a esquerda e leque interno preenchido em camadas geometricas proporcionais; `XX%` central baixo. |
| `petri_dish` | Placa de Petri | Circulo duplo com setor de cultura | science | side | Anel externo fino + circulo interno contendo setor circular organico preenchendo proporcionalmente a `%`; `XX%` em alto contraste no centro. |
| `molecule_chain` | Cadeia molecular | 5 nos ligados por ligacoes quimicas | science | row | 5 pequenos discos (`r=3px`) em leve ziguezague unidos por ligacoes simples/duplas acesas progressivamente da esquerda para direita. |
| `barometer_u` | Manometro em U | Tubo em U com coluna elevada | science | side | Contorno tubular em U espesso: nivel do lado esquerdo desce enquanto o direito sobe segundo `%`; `XX%` posicionado no vao superior central. |
| `micro_slide` | Lamina | Placa de vidro com laminula central | science | row | Retangulo longo com retangulo menor central elevado (laminula) onde o preenchimento colorido e os riscos de foco ficam ancorados. |
| `geiger_arc` | Contador Geiger | Escala assimetrica com zona critica | science | side | Arco logaritmico inclinado para a direita com pequenos ticks espacados irregularmente (mais densos no inicio) e ponteiro curto sobre `XX%`. |
| `periodic_tile` | Celula periodica | Quadrado com numero e barra inferior | science | side | Moldura quadrada limpa com canto superior esquerdo (`%` pequeno), barra de massa/cota horizontal solida na base e digitos principais ao centro. |

### 3.9 Editorial e Suico (`editorial`, 12 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `swiss_rule` | Fio suico | Hairline de 1.5px com bloco reto | editorial | row | Linha ultrafina continua em `track` (`1.5px`) sobreposta por barra solida totalmente quadrada (`6px`, raio `0`) ate `%`. |
| `bauhaus_quarter` | Quarto Bauhaus | Quadrado em blocos proporcionais | editorial | side | Quadrado dividido em composicao modular (faixa + bloco maior + disco de canto) que se preenche em etapas geometricas puras com `XX%` claro. |
| `poster_tab` | Etiqueta poster | Bloco com cabecalho e coluna | editorial | side | Retangulo de canto vivo com barra fina solida no topo (`fg`), preenchimento lateral esquerdo em `25%` de largura e `XX%` tipografico forte. |
| `fraction_bar` | Barra fracionada | Trilha marcada em quartos exatos | editorial | row | Barra limpa de canto reto cortada por 3 fios verticais finos (`bg_card`) marcando `1/4`, `1/2` e `3/4`. |
| `baseline_underscore` | Sublinhado forte | Linha base espessa ancorada | editorial | row | Barra totalmente plana apoiada no piso inferior da linha (`height: 4px`, sem moldura de fundo no lado vazio alem de `1px` hairline). |
| `corner_ticks_box` | Mira editorial | Quatro cantoneiras L abertas | editorial | side | Apenas 4 angulos L curtos nos cantos (zero borda fechada) emoldurando retangulo interno preenchido proporcionalmente com `XX%` ao centro. |
| `column_ratio` | Razao editorial | Retangulo dividido por proporcao | editorial | side | Retangulo de fundo `track` dividido verticalmente por linha nitida em parte cheia (esquerda) e vazia (direita); `XX%` centralizado com contraste. |
| `ledger_dots` | Linha pontilhada | Pontos tipograficos que solidificam | editorial | row | Sequencia de 12 pequenos pontos circulares alinhados na linha base; ate `%` viram linha continua solida de `2px`. |
| `tab_pill_index` | Indice de guia | Pequenas abas retangulares | editorial | row | 5 retangulos baixos tipo divisorias de fichario unidos na base, acendendo de baixo-esquerda para a direita conforme `%`. |
| `typographic_arc` | Arco editorial | Fio ultrafino com ponto terminal | editorial | side | Arco `2px` aberto `90 graus` embaixo com pequeno disco terminal solido (`r=2.5px`) na ponta ativa e `XX%` de peso bold central. |
| `duotone_split` | Cartao duotone | Quadrado partido na diagonal 45 | editorial | side | Quadrado dividido por diagonal de 45 graus onde a faixa de cor expande perpendicularmente do canto inferior esquerdo ao superior direito. |
| `swiss_cross` | Cruz suica | Cruz equilatera preenchida de baixo | editorial | side | Silhueta limpa de cruz `+` larga (espessura 1/3 da largura) preenchida verticalmente via `clip` com `XX%` nitido no braco horizontal. |

### 3.10 Arquitetura e Geometria (`architecture`, 12 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `arch_vault` | Arco romano | Portal arquitetonico preenchido | architecture | side | Retangulo com topo em arco pleno (portal) preenchido do piso ate a cota com moldura interna fina e `XX%` centralizado. |
| `blueprint_frame` | Planta tecnica | Quadro com linhas de cota externas | architecture | side | Quadrado central de nivel cercado por linhas finas de extensao e tracinhos diagonais de cota arquitetonica em `fg_muted`; `XX%` no centro. |
| `isometric_cube` | Cubo isometrico | Prisma 3D de tres faces | architecture | side | Hexagono com 3 linhas em Y formando cubo isometrico; faces esquerda, direita e topo preenchem em tercos proporcionais (luminancia graduada). |
| `octagon_frame` | Octogono | Moldura de 8 lados com progresso | architecture | side | Octogono regular de borda fina com progresso perimetral em `3px` e `XX%` em fonte tabular no centro. |
| `trapezoid_bar` | Barra trapezoidal | Barra em rampa de ponta inclinada | architecture | row | Trilha com aresta direita inclinada em 20 graus (paralelogramo esquerdo reto, direito inclinado) preenchida proporcionalmente. |
| `stepped_pyramid` | Zigurate | 5 degraus em piramide truncada | architecture | side | 5 placas horizontais simetricas que diminuem de largura para cima, preenchidas degrau por degrau com `XX%` no centro. |
| `bridge_truss` | Trelica de ponte | Vigas em X preenchidas em linha | architecture | row | Duas vigas horizontais paralelas ligadas por 6 diagonais em X; trechos ate `%` recebem cor semantica e demais ficam em `track`. |
| `spiral_square` | Espiral quadrada | Labirinto quadrado progressivo | architecture | side | Trajeto ortogonal em espiral quadrada (3 voltas) desenhado de fora para dentro ate o comprimento equivalente a `%`; `XX%` discreto no centro ou base. |
| `chevron_ring` | Anel de cunhas | 8 trapezios radiais estilo engrenagem | architecture | side | 8 setores trapezoidais separados por raios finos apontando para o miolo (tipo obturador mecanico) acendendo em sentido horario com `XX%` central. |
| `columns_doric` | Colunata | 5 pilares sob arquitrave | architecture | side | Trave fina horizontal superior e inferior sustentadas por 5 colunas verticais esbeltas que acendem em ordem; `XX%` centralizado sobre a trave/fundo. |
| `ribbon_fold` | Fita dobrada | Barra com vinco de dobra no limite | architecture | row | Trilha horizontal onde o exato ponto `%` apresenta uma pequena aba diagonal dobrada (`3px`) dando profundidade geometrica. |
| `cathedral_rose` | Rosacea gotica | Vitral circular de 8 raios | architecture | side | Moldura circular com 8 raios chanfrados em lanceta convergindo em octogono central; cada setor acende radialmente com `XX%` nitido no centro. |

### 3.11 Audio e Estudio (`audio`, 12 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `waveform_pos` | Forma de onda | 14 bastoes assimetricos de voz | audio | row | 14 palitos verticais finos com alturas pre-definidas organicas (padrao podcast/audio); bastoes ate `%` acesos, demais em `track`. |
| `mixer_fader_v` | Fader vertical | Trilho estreito com knob deslizante | audio | side | Fenda vertical de `4px` com tracos de dB laterais e cursor retangular horizontal (`14x6px`) posicionado na altura `%`; `XX%` ao lado ou abaixo. |
| `mixer_fader_h` | Slider de mesa | Trilho horizontal com botao movel | audio | row | Fenda fina horizontal com 5 marcas de escala e cursor vertical arredondado (`6x12px`) com risco central em `bg_card` parado em `%`. |
| `rotary_knob` | Knob de estudio | Botao giratorio com traco marcador | audio | side | Disco circular interno com leve borda de chanfro e traco radial curto girando de `-135` a `+135 graus`, acompanhado por arco fino externo e `XX%`. |
| `vinyl_grooves` | Disco de vinil | Sulcos concentricos acesos de fora | audio | side | 5 aneis ultrafinos bem proximos evocando sulcos de LP que se iluminam de fora para dentro ao redor do selo central com `XX%`. |
| `tape_meter_dual` | Estereo L/R | Duas tiras paralelas com marca dB | audio | row | Par de barras horizontais finas (`3.5px` cada, `gap 2px`): superior reflete `%` cheio e inferior reflete mesmo nivel com pequeno recorte de pico (`dB`). |
| `boom_bars_radial` | Espectro radial | 16 palitos curtos em coroa sonora | audio | side | 16 tracos radiais curtos (comprimento alternado sutil) disparados a partir de um anel imaginario ao redor de `XX%`. |
| `speaker_cone` | Alto-falante | Suspensao em aneis com cone central | audio | side | Circulo externo (aro com 4 pontos de parafuso), anel de suspensao e cupula central cujo raio/cor expande de acordo com `%`; `XX%` central. |
| `pan_arc_bar` | Barra Pan | Trilha com marca central e faixa | audio | row | Barra de `6px` com divisor vertical proeminente em `50%`; preenchimento da esquerda para a direita mostra imediatamente se esta acima/abaixo da metade. |
| `midi_pads` | Pads MPC | Grade 2x2 de 4 pads quadrados | audio | side | 4 botoes quadrados arredondados (`2x2`) com borda fina; cada pad representa `25%` (com preenchimento interno parcial no pad ativo) e `XX%` central/base. |
| `patch_jack` | Cabo P10 | Barra com conector e aneis TRS | audio | row | Ponta metalica estilizada a esquerda (cilindro com anel) ligada a trilha horizontal segmentada por 2 riscos de isolamento (TRS). |
| `peak_hold_bar` | Peak hold | Barra com marcador fino de reserva | audio | row | Barra horizontal continua acompanhada por linha vertical solta (`1.5px`) destacada `+8%` a frente como referencia visual de folga (travada em `100%`). |

### 3.12 Astronomia e Espaco (`space`, 13 estilos)

| id | nome_pt | descricao_curta | categoria | layout | geometria_chave |
|---|---|---|---|---|---|
| `eclipse_ring` | Eclipse | Disco lunar deslocado com corona | space | side | Circulo colorido de fundo parcialmente coberto por disco em `bg_card` deslocado conforme `%`, deixando crescente luminoso ao redor de `XX%`. |
| `saturn_ring` | Saturno | Esfera preenchida com anel eliptico | space | side | Esfera com nivel preenchido verticalmente cruzada na diagonal por anel eliptico aberto passando pela frente e por tras; `XX%` central. |
| `constellation_bar` | Constelacao | Linha ligando 6 estrelas em rota | space | row | Trajeto em ziguezague suave unindo 6 pontos de raios variados (`1.5-2.8px`) acesos em ordem da esquerda ate `%`. |
| `comet_tail` | Cometa | Cabeca circular com cauda afilada | space | row | Triangulo alongado que nasce fino a esquerda e alarga ate pequeno disco luminoso parado exatamente em `%`. |
| `orbit_ellipse` | Orbita eliptica | Elipse inclinada com satelite | space | side | Elipse fina girada em `-25 graus` com porcao percorrida colorida e bolinha (planeta) posicionada no angulo `%`; `XX%` no centro. |
| `rocket_fuel_v` | Foguete | Silhueta vertical com ogiva e aletas | space | side | Corpo vertical estreito com ponta ogival e 2 pequenas aletas triangulares na base, preenchido do bocal ao topo; `XX%` sobre faixa central contrastada. |
| `telemetry_arc` | Telemetria orbital | Arco fino com 3 estacoes | space | side | Arco `220 graus` fino cruzado por 3 pequenos quadrados (estacoes em `25/50/75%`) que acendem ao serem ultrapassados; `XX%` central. |
| `black_hole_disk` | Disco de acrecao | Anel eliptico assimetrico com nucleo | space | side | Nucleo escuro circular (`bg_card`) cercado por elipse espessa inclinada preenchida em arco proporcional a `%`; `XX%` centrado no horizonte. |
| `starburst_8` | Estrela polar | Estrela de 8 pontas alternadas | space | side | Poligono estelar simetrico de 8 pontas (4 longas e 4 curtas) preenchido por `clip` horizontal ou setor radial com `XX%` central. |
| `lunar_lander_bar` | Barra de pouso | Regua de descida com seta acima | space | row | Trilha fina horizontal com riscos de aproximacao e pequeno triangulo apontando para baixo (modulo) marcando a altura `%`. |
| `signal_dish` | Antena parabolica | Arco virado p/ cima com 3 ondas | space | side | Prato em arco concavo sobre tripe curto emitindo ate 3 arcos de transmissao superiores acesos conforme `%`; `XX%` central baixo. |
| `nova_pulse` | Pulsar | Nucleo com dois feixes opostos | space | side | Disco central pequeno emitindo 2 raios verticais opostos (norte/sul) cujo comprimento cresce proporcionalmente a `%`; `XX%` deslocado ou em halo claro. |
| `astro_grid_bar` | Grade estelar | Barra com cruzes `+` de coordenadas | space | row | Trilha com 4 pequenas cruzes de alinhamento `+` internas em `bg_card`/`fg_muted`, preenchida com barra plana de alta precisao. |

---

## 4. Arquitetura Limpa de Seletor UX para 200 Medidores (GTK3 + Flutter)

Com 50 estilos ja comeca a ficar dificil achar um visual especifico; com **200**, renderizar uma grade plana com 200 `DrawingArea` simultaneos pesa memoria, gera rolagem infinita e causa fadiga de decisao. Abaixo esta a arquitetura recomendada para manter o seletor rapido (`< 16ms` para abrir) e elegante:

### 4.1 Estrutura Visual (Janela de Configuracoes)

```
+-----------------------------------------------------------------------+
| [Q Buscar nome, ID ou palavra-chave...  (/) ]  [Todos|44px|Linha]    |
| Aplicar em: (o) Ambos  ( ) So Tray  ( ) So Janela      [Aleat.]       |
+-----------------------------------------------------------------------+
| Atalhos: [★ Favoritos (4)] [Recentes (6)] [Recomendados (8)]          |
| Basicos: [Todos 200] [Aneis 9] [Barras 10] [Colunas 8] [Tech 8] ...   |
| Temas:   [Aviacao 13] [Racing 12] [Tempo 13] [RPG 13] [Energia 13] >  |
+-----------------------------------------------------------------------+
| [ PREVIEW AO VIVO — 1 conta simulada (ok 78% / warn 34% / crit 12%) ] |
|   Estilo em foco: "Altimetro" (aviation · 44x44px)  [★] [Aplicar]     |
+-----------------------------------------------------------------------+
|  Grade virtualizada (ex.: 4 colunas desktop / 2 colunas Android)      |
|  +---------------+  +---------------+  +---------------+  +---------  |
|  | [78%]  [34%]  |  | [78%]  [34%]  |  | [78%]  [34%]  |  | ...       |
|  | Circular   ★  |  | Altimetro  ☆  |  | Barra HP   ☆  |  |           |
|  | 44px · Aneis  |  | 44px · Aviac. |  | Linha · RPG   |  |           |
|  +---------------+  +---------------+  +---------------+  +---------  |
+-----------------------------------------------------------------------+
```

### 4.2 Principios de Engenharia & Desempenho

1. **Fonte unica de verdade (`assets/gauges_catalog.json`):**
   - Cada entrada declarativa traz:
     ```json
     {
       "id": "altimeter",
       "name": "Altimetro",
       "desc": "Mostrador de aviao com dois ponteiros",
       "category": "aviation",
       "layout": "side",
       "keywords": ["aviao", "voo", "ponteiro", "painel", "relogio"],
       "recommended": true
     }
     ```
   - Tanto Python (`constants.py` + `charts.py`) quanto Flutter (`quota_charts.dart`) leem esse JSON (ou geram tabela estatica com teste de paridade em CI garantindo `len == 200` e zero ID ausente em qualquer renderizador!).
2. **Renderizacao sob demanda (Zero travamento):**
   - **Flutter:** `GridView.builder` com `cacheExtent: 240` e `RepaintBoundary` por card (so repinta o que esta na tela).
   - **GTK3 / Cairo:** nunca instanciar 200 `Gtk.DrawingArea` vivas de uma vez! Quando uma categoria tem 12-13 itens, instanciar so os 12-13. Quando o filtro for `Todos (200)`, usar **paginacao virtual de 24 itens por vez** (botao `"Mostrar mais"` ou scroll infinito) OU cache LRU em `cairo.ImageSurface` invalidadas apenas ao trocar `theme`/`variant`.
3. **Preview ao vivo no hover / foco:**
   - A faixa superior de Preview ao Vivo exibe os **4 estados reais** (`ok 78%`, `warn 34%`, `crit 12%`, `vazio --`) usando o estilo sob o cursor ou selecionado pelo teclado, evitando que o usuario precise clicar e aplicar so para testar como o `12%` fica!
4. **Curadoria contra paralisia de escolha:**
   - **Recomendados (8)** pre-selecionados para novos usuarios (1 de cada perfil visual forte): `circular`, `horizontal`, `segmented`, `table`, `altimeter`, `hp_bevel_bar`, `swiss_rule`, `saturn_ring`.
   - **Recentes (ultimos 6)** e **Favoritos (`★`)** persistidos em `settings.json`:
     ```json
     {
       "favorite_chart_styles": ["circular", "altimeter"],
       "recent_chart_styles": ["hp_bevel_bar", "saturn_ring", "swiss_rule"],
       "chart_style_layout_filter": "all"
     }
     ```
5. **Busca inteligente (normalizada sem acento):**
   - Buscar por `"aviao"`, `"f1"`, `"liquido"`, `"retro"`, `"rpg"`, `"linha"`, `"44px"` ou ID exato filtra em `< 2ms` (array em memoria de 200 registros).
6. **Atalhos de teclado e acessibilidade:**
   - `/` foca busca, setas navegam a grade, `Enter`/`Space` aplica, `F` favorita/desfavorita, `Escape` limpa busca ou fecha o modal.
   - Borda de foco `2px` `#38bdf8` (`outline-offset: 2px`), labels `ATK`/`Semantics` completos com nome + categoria + layout.
7. **Plano seguro de rollout em lotes:**
   - Nao e necessario implementar 150 renderizadores de uma vez so em um commit gigante: agrupar em **3 ondas de 50** (Onda 1: `aviation`, `automotive`, `time`, `rpg` = 51 -> 101; Onda 2: `energy`, `retro`, `nature`, `science` = 50 -> 151; Onda 3: `editorial`, `architecture`, `audio`, `space` = 49 -> 200), ativando cada estilo no seletor assim que o par `(Cairo, Flutter)` passar no teste de snapshot visual (dark + light, `0%`, `12%`, `34%`, `78%`, `100%`, `None`).

---

## 5. Checklist de QA Visual por Estilo (Antes de Publicar)

- [ ] Nitido em `44x44px` (`side`) ou `100x15px` (`row`) sem borrar linhas finas.
- [ ] Simbolo `%` perfeitamente legivel em `100%`, `78%`, `34%`, `12%`, `0%` e `--` (`None`).
- [ ] Contraste `>= 4.5:1` testado no tema **escuro** e no tema **claro**.
- [ ] Estado `None` (`--`) nao pinta cor falsa (`ok`/`warn`/`crit`) nem trava geometria por divisao por zero.
- [ ] Paridade visual 1:1 confirmada entre Cairo GTK3 (`src/ag_quota/charts.py`) e Flutter (`flutter_app/lib/widgets/quota_charts.dart`).
- [ ] Zero glifo Unicode raro, zero emoji e zero travessao longo em strings de UI.
