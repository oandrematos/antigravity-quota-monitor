# DESIGN_V2.md: Antigravity Quota Monitor (Skuld) v1.1.0

Especificacao visual e tecnica para implementar as duas UIs distintas (Popup compacto do system tray + Janela normal redimensionavel) e os 6 estilos de grafico em Cairo no app nativo Linux (GTK 3 / Python 3.12 / Cairo / Zorin OS 18.2).

## Regras Base (mantidas de DESIGN.md)

- `Dial: ENERGY 1 / RHYTHM 1 / MOTION 1` (baixo ruido, leitura instantanea, zero animacao continua).
- Zero travessao longo em textos de UI. Usar dois-pontos, virgula, barra ou parenteses.
- Zero emoji decorativo na UI. Usar icones simbolicos do sistema ou vetores Cairo geometricos.
- Fonte nativa: `"Ubuntu", "Cantarell", sans-serif` (e `font-variant-numeric: tabular-nums;` / Pango `tnum` para alinhar percentuais e contagens regressivas).
- Contraste minimo WCAG AA `>= 4.5:1` em todos os textos normais e `>= 3:1` em indicadores graficos ativos.
- Raios unicos: `6px` (chips, micro-controles, trilhas), `8px` (botoes, busca, combos, banner), `10px` (cards, blocos de configuracao, painel raiz).
- Acessibilidade GTK: foco visivel `outline: 2px solid #38bdf8; outline-offset: 2px;`, `ATK` labels em botoes sem texto, fechamento/recolhimento com `Escape`.

---

## 1. Paleta e Tokens CSS Refinados (GTK 3)

Manter fidelidade total ao `DESIGN.md` atual com refinamento de densidade e elevacao:

```css
/* Superficies */
@define-color ag_bg_root      #0b1120; /* fundo principal popup e janela */
@define-color ag_bg_sidebar   #0d1526; /* rail lateral ou header/footer fixo */
@define-color ag_bg_card      #0f172a; /* card de conta e bloco de config */
@define-color ag_bg_card_hi   #111c33; /* hover de linha/card */
@define-color ag_bg_card_best #0d2137; /* destaque sutil Melhor livre */
@define-color ag_bg_control   #1e293b; /* botoes secundarios, busca, combos */
@define-color ag_bg_track     #1e293b; /* trilha vazia de graficos Cairo */

/* Bordas */
@define-color ag_border_soft  rgba(148, 163, 184, 0.14);
@define-color ag_border_std   rgba(148, 163, 184, 0.22);
@define-color ag_border_best  rgba(56, 189, 248, 0.55);

/* Texto (WCAG AA >= 4.5:1 sobre #0f172a e #0b1120) */
@define-color ag_fg_primary   #f1f5f9; /* ~15.4:1 */
@define-color ag_fg_strong    #f8fafc; /* ~16.8:1 */
@define-color ag_fg_secondary #94a3b8; /* ~6.9:1 */
@define-color ag_fg_muted     #8496ad; /* ~5.4:1 (nao descer abaixo disso!) */

/* Acento unico */
@define-color ag_accent       #0369a1; /* fundo botao primario, 5.67:1 com #f8fafc */
@define-color ag_accent_hover #075985;
@define-color ag_accent_ring  #38bdf8; /* foco, borda Melhor livre, indicador ativo */

/* Semanticas (uso exclusivo para estado e cota) */
@define-color ag_ok           #10b981; /* >= 50% e OK */
@define-color ag_ok_text      #6ee7b7;
@define-color ag_ok_bg        rgba(16, 185, 129, 0.14);
@define-color ag_warn         #f59e0b; /* 20% a 49%, cache, sem cota */
@define-color ag_warn_text    #fcd34d;
@define-color ag_warn_bg      rgba(245, 158, 11, 0.14);
@define-color ag_crit         #f43f5e; /* < 20%, relogar, erro */
@define-color ag_crit_text    #fda4af;
@define-color ag_crit_bg      rgba(244, 63, 94, 0.14);
```

### Regra de cor para graficos Cairo
- `pct >= 50`: `#10b981` (`RGB 0.063, 0.725, 0.506`)
- `20 <= pct < 50`: `#f59e0b` (`RGB 0.961, 0.620, 0.043`)
- `pct < 20`: `#f43f5e` (`RGB 0.957, 0.247, 0.369`)
- Sem dados / nulo / cache invalido: trilha `#1e293b` (`RGB 0.118, 0.161, 0.231`), texto `ag_fg_muted`, sem arco ativo.
- Trilha de fundo: `rgba(148, 163, 184, 0.18)` para barras/aneis em `#0f172a` (garante leitura mesmo em `0%`).

---

## 2. UI 1: Popup Compacto do System Tray (Clique Unico)

**Objetivo:** exibir **7 a 10 contas simultaneas sem rolar**, leitura completa de relance em menos de 2 segundos.

### Dimensoes alvo
- Largura fixa recomendada: **`460px`** (ou `440px` em telas 1366x768; nunca estourar `min(480px, monitor_w - 24)`).
- Altura maxima: **`600px`** (ou `min(620px, workarea_h - 48)`).
- Padding externo: `10px 10px 8px 10px`.
- Sem margem morta: remover o bloco grande `+ Adicionar conta / Importar local / Busca / Combo` do popup! Essas acoes ficam na **Janela Principal** (o popup mantem apenas atalhos minimos).

### Cabecalho compacto (`height: 44px`)
Uma unica linha horizontal + faixa fina de resumo (`18px` = **`62px` total**, contra `~168px` antes!):
- Esquerda: icone `20x20` + titulo **`Antigravity Cotas`** (`13px` bold, `#f8fafc`).
- Direita (botoes iconicos `28x28`, `border-radius: 6px`):
  - `Atualizar` (icone `view-refresh-symbolic`)
  - `Abrir janela` (icone `window-maximize-symbolic` / tooltip `"Abrir painel completo"`)
  - `Fechar` opcional ou clique fora / `Escape`.
- Linha de resumo abaixo (`height: 18px`, `10.5px`, `#94a3b8`):
  - Chips mini ou texto inline limpo: `7 OK · 0 cache · 14:07 · auto 2m` + atalho clicavel direita `Melhor: andrea...07`.

### Corpo (lista vertical rolavel `Gtk.ScrolledWindow`)
- **Gap entre linhas:** `4px` (em vez de `12px`).
- **Altura de 1 linha de conta:**
  - **Padrao Circular (Anel 32px):** **`56px`** -> em `~490px` uteis cabem **8 contas inteiras visiveis sem rolar**!
  - **Barras Horizontais enxutas:** **`58px`** -> cabem **7 a 8 contas**.
  - **Barras Verticais:** **`58px`** -> cabem **7 a 8 contas**.
  - **Tabela Densa / Micro-barras:** **`40px`** -> cabem **11 a 12 contas** (ideal para 20+ contas!).
- **Anatomia de 1 linha (`440px` util, `padding: 6px 10px`, `border-radius: 8px`):**
  - **Coluna 1 (Identidade, `flex / ~155px`):**
    - Linha topo: nome/apelido ou prefixo curto do e-mail em **`12px` semibold `#f1f5f9`** (elipse final `Pango.EllipsizeMode.END`), tooltip com e-mail completo. Se `Melhor livre`, **filete esquerdo `3px` `#38bdf8`** + fundo `#0d2137` + borda `rgba(56,189,248,0.45)` (sem chip largo roubando espaço!).
    - Linha base: plano + status + proximo reset curto em **`10px` `#94a3b8`**: `Pro · OK · 4h59` (ou cor semantica no status: `#6ee7b7` OK, `#fcd34d` Cache/Sem cota, `#fda4af` Relogar).
  - **Coluna 2 (Grupo GEMINI, `~122px`):**
    - Mini cabecalho opcional apenas na 1a linha ou `G` discreto (`9.5px`, `#8496ad`).
    - Medidores lado a lado: `5h` e `Sem` (se houver `Argon Wk` em conta Pro, exibir 3o mini-medidor ou chip discreto `A 82%`).
  - **Coluna 3 (Grupo CLAUDE/GPT, `~104px`):**
    - Medidores lado a lado: `5h` e `Sem`.
  - **Coluna 4 (Expansor, `20px`):** seta `10px` clicavel para expandir inline os modelos individuais e o reset exato com hora (`19:07`), sem poluir o estado fechado.

### Rodape minimo (`height: 34px`)
- Linha unica com `border-top: 1px solid rgba(148,163,184,0.14)`:
  - Esquerda: botao discreto **`+ Conta`** (`11px`, abre janela principal direto no fluxo de adicionar conta).
  - Centro: **`Configuracoes`** (abre janela principal na aba `Configuracoes`).
  - Direita: **`Painel completo`** (acento `#38bdf8`) e **`Sair`** (`#94a3b8`).

---

## 3. UI 2: Janela Normal Redimensionavel (Painel Completo)

**Objetivo:** gerir 20+ contas, explorar modelos individuais, escolher estilo de grafico com preview ao vivo, configurar intervalo/autostart e atualizar via OTA (GitHub Releases).

### Dimensoes e Breakpoints
- Tamanho inicial sugerido: **`1040 x 700px`** (minimo **`760 x 520px`**).
- **Layout estrutural:** Barra lateral esquerda fixa **`196px`** (`ag_bg_sidebar`) + area principal rolavel (`flex`).
  - **Aba 1: `Contas`** (padrao)
  - **Aba 2: `Configuracoes`**
  - **Aba 3: `Sobre e Atualizacoes`** (versao atual, status GitHub Releases OTA, botao `Verificar atualizacoes`, notas da versao e botao `Atualizar agora` quando houver release nova).
  - Rodape da sidebar: status resumido (`7 contas · 7 OK`), indicador discretissimo de nova versao OTA se disponivel (`Nova v1.2.0`), e atalho `Abrir popup`.
- **Breakpoints da grade de cards em `Contas` (`Gtk.FlowBox` ou recalculo em `size-allocate`):**
  - Largura util `< 720px`: **1 coluna** (ou tabela densa horizontal).
  - Largura util `720px a 1079px`: **2 colunas** (`gap: 12px`, `min-width: 320px`).
  - Largura util `>= 1080px`: **3 colunas** (`gap: 12px`).
  - No estilo **Tabela densa**, ignorar colunas e sempre usar **largura total 100%** com cabecalho de colunas fixo (`sticky`).

### Topo da aba `Contas`
- **Linha 1:** Titulo `Contas` (`18px` bold) + botoes direita: **`+ Adicionar conta`** (primario `#0369a1`), **`Importar local`**, **`Atualizar agora`**.
- **Linha 2 (Toolbar de filtro, `height: 36px`):**
  - Campo de busca (`Filtrar por e-mail, apelido ou plano...`)
  - Chips rapidos clicaveis (estado `active` em `#0369a1`): `Todas (7)`, `OK (7)`, `Cache`, `Sem cota`, `Relogar`
  - Combo ordenacao: `Mais cota livre`, `Proximo reset`, `Nome (A-Z)`, `Status`.
- **Faixa de destaque `Melhor livre` (altura compacta `44px`, opcional quando houver `>= 2` contas):**
  - Fundo `#0d2137`, borda `1px solid rgba(56,189,248,0.45)`, `radius: 8px`.
  - Exibe e-mail/apelido + resumo `Gemini 5h: 100% · Sem: 100% · Claude 5h: 100%` + reset mais proximo + botao `Ver modelos`.

### Detalhe de modelos individuais na Janela Normal
- **Recomendado:** **Painel lateral direito retratil (`300px`)** quando a janela tiver `>= 980px` (ou **drawer expansivel inline** abaixo do card quando `< 980px`).
- Ao clicar em qualquer conta, exibe: e-mail completo, apelido editavel, plano, ultimo erro/cache (se houver), botoes `Atualizar esta conta` / `Copiar e-mail` / `Remover`, e tabela de **todos os modelos individuais** (`Gemini`, `Argon`, `Claude`, `GPT`) com `%`, reset relativo (`em 4h59`) e horario exato (`19:07`).

### Aba `Configuracoes` (layout em secoes de `max-width: 760px`)
1. **Estilo de medidor (seletor visual com mini-preview Cairo real!):**
   - Grade 3x2 de botoes-card (`radius: 10px`), cada um renderizando o **proprio widget Cairo ao vivo** em `76%` (verde) e `34%` (ambar), com nome e descricao de 1 linha.
   - Opcao de aplicar **mesmo estilo no popup e janela** ou escolher **separado** (ex.: `Circular` no popup + `Barras horizontais` na janela).
2. **Atualizacao automatica:**
   - Combo intervalo (`1 min`, `2 min`, `5 min`, `10 min`, `Manual`).
   - Ordenacao padrao (`Mais cota livre`, `Proximo reset`, `Alfabetica`).
   - Toggle `Exibir Argon Wk em contas Pro`.
3. **Sistema:**
   - Toggle `Iniciar com o sistema` (autostart `.desktop`).
   - Toggle `Mostrar menor % no icone da bandeja` (opcional).
   - Atalho `Abrir pasta de dados` (`quotas.json`).
4. **Atualizacoes (OTA via GitHub Releases):**
   - Versao instalada (`v1.1.0`), canal (`Estavel`), toggle `Verificar ao iniciar`, botao `Verificar agora`, e barra de progresso quando baixar release nova.

---

## 4. Geometria Exata dos 6 Estilos de Grafico em Cairo

Todas as funcoes Cairo devem aceitar `(cr, w, h, pct, label, reset_short, compact=True/False)` e usar `cairo.LINE_CAP_ROUND` nos arcos e pontas, com `tnum` no texto.

### Estilo 1: `circular` (Aneis / Donuts compactos) [PADRAO NO POPUP]
Melhor equilibrio entre densidade vertical e leitura instantanea.
- **Popup (`compact=True`):**
  - Caixa por medidor: **`40 x 44px`** (2 medidores lado a lado = `84px` + gap `6px`).
  - Centro do anel: `(20, 17)`.
  - Raio (`r`): **`13px`**, espessura do traco (`line_width`): **`3.2px`**.
  - Angulo inicial: `-math.pi / 2` (12h), sentido horario (`arc`), varredura `2 * math.pi * (pct / 100)`.
  - Texto central (`%`): **`9px` bold** `#f1f5f9` (sem o simbolo `%` se apertado, ex.: `100` ou `86` em `9px` e `5h`/`Sem` em **`8.5px` `#94a3b8`** centrado em `y = 37`).
- **Janela Normal (`compact=False`):**
  - Caixa por medidor: **`62 x 74px`**.
  - Centro do anel: `(31, 28)`, raio **`22px`**, espessura **`4.5px`**.
  - Texto central: **`12px` bold** `#f8fafc` (`100%` ou `98%`).
  - Abaixo do anel: rotulo **`10px` semibold `#94a3b8`** (`5h`, `Sem`, `Argon`) em `y = 58`, e reset curto **`9.5px` `#8496ad`** (`4h59`) em `y = 69`.

### Estilo 2: `horizontal` (Barras horizontais enxutas)
Leitura classica e super precisa de proporcao, versao bem mais baixa que a v1.0.
- **Popup (`compact=True`):**
  - Cada grupo (`GEMINI` / `CLAUDE`) ocupa **`106px` de largura x `42px` de altura** com 2 linhas (`5h` e `Sem`):
    - Linha (`height: 19px`): rotulo esquerda (`5h`, `9.5px` `#94a3b8`), barra no meio (`flex`, altura **`6px`**, raio **`3px`**), percentual direita (`100%`, `10px` bold `tabular-nums`, largura fixa `32px`, alinhado a direita).
    - **Sem** linha extra para `"Sem reset"` no popup (reset curto aparece na sublinha do e-mail ou tooltip/expansao!). Isso corta **~65% da altura** da v1.0!
- **Janela Normal (`compact=False`):**
  - Largura total da coluna do grupo (`>= 135px`), altura da linha **`28px`**:
    - Topo (`13px`): rotulo (`5 horas`, `10.5px` `#94a3b8`) + `%` direita (`11px` bold `#f1f5f9`) + reset ao lado do rotulo (`4h59`, `10px` `#8496ad`).
    - Barra: altura **`7px`**, raio **`3.5px`**, preenchimento com cor semantica (e trilha `#1e293b`).

### Estilo 3: `vertical` (Barras verticais / Colunas lado a lado)
Visual de equalizador/cockpit, otimo para comparar `5h` vs `Sem` vs `Argon` de relance.
- **Popup (`compact=True`):**
  - Caixa por medidor: **`22 x 44px`** (grupo Gemini 2 ou 3 barras + gap `6px`).
  - Percentual topo: **`9px` bold** centrado em `y = 8`.
  - Trilha vertical: largura **`8px`**, altura **`22px`**, `y = 11..33`, raio **`4px`**, preenchimento subindo da base (`y = 33 - h_fill`).
  - Rotulo base: **`8.5px` `#94a3b8`** (`5h`, `S`, `A`) em `y = 41`.
- **Janela Normal (`compact=False`):**
  - Caixa por medidor: **`40 x 72px`**.
  - Percentual topo: **`11px` bold** centrado em `y = 11`.
  - Trilha vertical: largura **`12px`**, altura **`38px`**, `y = 16..54`, raio **`5px`**.
  - Rotulo base: **`9.5px` `#94a3b8`** em `y = 65`.

### Estilo 4: `gauge` (Semi-anel / Velocimetro 180 graus)
Identidade forte de telemetria OLED, aproveita largura com altura enxuta.
- **Popup (`compact=True`):**
  - Caixa por medidor: **`46 x 38px`**.
  - Centro do arco: `(23, 25)`, raio **`15px`**, espessura **`3.5px`**.
  - Varredura: `math.pi` (da esquerda `math.pi` ate direita `0` / `2*math.pi`, sentido horario no Cairo).
  - Percentual encaixado na base interna do arco: **`9.5px` bold** `#f8fafc` em `(23, 23)`.
  - Rotulo abaixo: **`8.5px` `#94a3b8`** em `y = 35`.
- **Janela Normal (`compact=False`):**
  - Caixa por medidor: **`68 x 54px`**.
  - Centro: `(34, 34)`, raio **`23px`**, espessura **`5px`**.
  - Percentual: **`12px` bold** em `(34, 32)`.
  - Rotulo + reset abaixo: `5h · 4h59` em **`9.5px` `#94a3b8`** em `y = 49`.

### Estilo 5: `segmented` (Blocos / Bateria de 10 ou 5 segmentos)
Leitura instantanea em degraus sem precisar ler numero exato (cada bloco = 20% no popup / 10% na janela).
- **Popup (`compact=True`, 5 blocos):**
  - Largura por medidor: **`48px`** (5 blocos de **`8px`**, gap **`2px`**, altura **`10px`**, raio **`2px`**).
  - Arredondamento: `cheios = round(pct / 20)`. Blocos ativos na cor semantica; ultimo bloco parcial (se desejado) em `alpha = 0.45`; vazios em `rgba(148,163,184,0.18)`.
  - Linha acima ou ao lado: `5h 80%` em `9.5px`.
- **Janela Normal (`compact=False`, 10 blocos):**
  - Largura barra: **`128px`** (10 blocos de **`11px`**, gap **`2px`**, altura **`10px`**, raio **`2.5px`**).
  - Cabecalho acima: `5 horas` esquerda + `4h59` meio (`#8496ad`) + **`82%`** direita (`tabular-nums`).

### Estilo 6: `table` (Tabela densa / Micro-barras) [MELHOR PARA 20+ CONTAS]
Maximo de contas numa tela so, estilo Linear/Bloomberg compacto.
- **Altura da linha:** **`36px` no popup** / **`40px` na janela normal**.
- **Colunas:**
  - `Conta` (`1fr`, elipse, filete azul esquerdo se `Melhor livre`)
  - `Plano` (`44px`, oculto no popup estreito)
  - `Status` (`56px`, texto colorido sem pilula pesada: `OK`, `Cache`, `0%`, `Relogar`)
  - `G 5h` | `G Sem` | `C 5h` | `C Sem` (cada celula com **`10.5px` bold `tabular-nums`** + **micro-barra `4px`** embaixo ocupando largura da celula com raio `2px`)
  - `Reset` (`52px`, `4h59`, oculto no popup estreito ou `title` hover).
- **Alternancia sutil:** fundo `#0f172a` / `#0c1324` sem borda grossa em cada celula (`border-bottom: 1px solid rgba(148,163,184,0.08)`).

---

## 5. Checklist de Qualidade antes da v1.1.0

1. Confirmar que **no popup** `460x600px` cabem **>= 7 contas reais visiveis sem rolar** no estilo `circular` (padrao) e **>= 11** no estilo `table`.
2. Verificar **legibilidade de todos os 6 estilos Cairo** em `0%`, `12%` (coral), `35%` (ambar), `78%` (esmeralda), `100%` e `None` (`--` sem dados).
3. Testar **redimensionamento da janela normal** em `760x520`, `1040x700` e `1400x860` (1 -> 2 -> 3 colunas sem corte ou overflow horizontal).
4. Conferir que **nenhum texto usa travessao longo** e **nenhum emoji decorativo** aparece na UI.
5. Conferir WCAG AA (`>= 4.5:1`) e navegacao por teclado (`Tab`, `Enter`, `Escape`) em `Contas`, `Configuracoes` e `Sobre e Atualizacoes`.

---

## 6. Sistema Multi-Tema (Claro / Escuro / Seguir Sistema + 8 Paletas = 16 Variantes)

Todos os tokens exatos estao gravados em **`themes_v2.json`** na raiz do projeto, com **contraste WCAG AA `>= 4.5:1` verificado programaticamente (`WCAG_FAILS: []`)** em `fg/card`, `fg_sec/card`, `fg_muted/card`, `accent_fg/accent` e `fg/best` nas **16 variantes**.

### Modos de aparencia
- `system` (**Seguir sistema**, padrao): le `org.freedesktop.appearance color-scheme` via D-Bus XDG Desktop Portal (`1` = dark, `2` = light, `0`/indisponivel = fallback `Gtk.Settings` / `gtk-theme-name` contendo `"dark"`). Escutar sinal `SettingChanged` para trocar ao vivo sem reiniciar o app!
- `light` (**Claro**): forca variante clara do tema escolhido.
- `dark` (**Escuro**): forca variante escura do tema escolhido.

### 8 Temas Oficiais (todos com variante Escura + Clara)
1. **`antigravity-slate`** (Padrao Skuld): escuro `#0b1120` / `#0369a1` / `#38bdf8`; claro `#f1f5f9` / `#0369a1` / `#0284c7`.
2. **`entardecer-nexus`** (Identidade oficial `coast.svg`): escuro `#0c152e` / `#2563eb` / `#fa9994`; claro `#f5f4f8` / `#1d4ed8` / `#c2536f`.
3. **`cupertino`** (Apple iOS / macOS): escuro `#000000` / `#0066cc` / `#0a84ff`; claro `#f2f2f7` / `#0066cc` / `#007aff`.
4. **`material-3`** (Android Pixel Expressive): escuro `#141218` / `#6750a4` / `#d0bcff`; claro `#fef7ff` / `#6750a4` / `#7f67be`.
5. **`linear-graphite`** (Alta densidade de dados): escuro `#08090a` / `#4e5ac7` / `#7c86e8`; claro `#f7f8fa` / `#4b56c0` / `#5e6ad2`.
6. **`claude-warm`** (Editorial quente para leitura longa): escuro `#161513` / `#b85535` / `#e08b6d`; claro `#f5f4ef` / `#b34d2e` / `#c96442`.
7. **`supabase-emerald`** (Verde tecnico limpo): escuro `#121212` / `#167a52` / `#3ecf8e`; claro `#f8f9fa` / `#0f7653` / `#10b981`.
8. **`nord-frost`** (Artico suave descansante): escuro `#242933` / `#3f6a91` / `#88c0d0`; claro `#eceff4` / `#376086` / `#4c7ea8`.

### Integracao na UI (Popup + Configuracoes + Cairo)
- **Aba `Configuracoes` -> secao `Aparencia`:**
  - Controle segmentado **`Claro` | `Escuro` | `Seguir sistema`**.
  - Grade **`4 x 2`** de mini-previews mostrando a cor de fundo, acento, `Melhor livre` e trio semantico (`ok`/`warn`/`crit`) de cada tema. Troca **instantanea** aplicando novo `Gtk.CssProvider` + `queue_draw()` nos widgets Cairo!
- **Popup compacto:** manter um **botao discreto de ciclo `Sistema -> Claro -> Escuro`** (ou icone no cabecalho ao lado de `Atualizar`) sem aumentar a altura do header.
- **Cairo:** os graficos devem ler `ok`, `warn`, `crit`, `fg`, `fg_sec`, `fg_muted` e a cor da trilha diretamente do tema ativo (no claro, usar trilha `rgba(15, 23, 42, 0.14)` em vez de cinza escuro; no escuro, `rgba(148, 163, 184, 0.20)`).
- **Persistencia:** salvar `theme_id` e `appearance_mode` em `config.json` do usuario junto com `chart_style_popup` e `chart_style_window`.

