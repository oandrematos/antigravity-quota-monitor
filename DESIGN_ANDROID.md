# DESIGN_ANDROID.md: Antigravity Quota Monitor (Flutter / Android)

Especificacao objetiva de redesign para o app Android (`flutter_app/`) no Samsung Galaxy S26+ e demais dispositivos Android, mantendo paridade de marca com o desktop Linux (`DESIGN_V2.md` e `themes_v2.json`).

## Diretrizes Inegociaveis

- Linguagem: Material 3 refinado com toques sutis Liquid Glass no header e sheets (sem blur pesado em listas).
- Zero travessao longo em textos de UI. Usar ponto medio, dois-pontos ou parenteses.
- Zero emoji decorativo na UI. Usar apenas icones `Icons.*_rounded` ou vetores customizados.
- Contraste minimo WCAG AA `>= 4.5:1` em todos os textos (usando diretamente `AgPalette` de `themes_v2.json`).
- Numeros tabulares obrigatorios em todas as `%`, resets e contadores: `fontFeatures: [FontFeature.tabularFigures()]`.
- Alvos de toque: minimo `44x44dp` (preferencial `48x48dp`) em icon buttons, chips e linhas tocaveis.

---

## 1. Tokens e Hierarquia Visual (`AgPalette`)

- **Superficies:** `bgRoot` (fundo do `Scaffold`), `bgCard` (cards de conta com `BorderRadius.circular(14)` e borda `1px` `border`), `bgBest` (destaque da conta ativa local), `bgControl` (campo de busca, chips inativos, botoes secundarios).
- **Raios unificados:** `8dp` (chips e botoes pequenos), `12dp` (campo de busca e banners), `14dp` (cards de conta e secoes de configuracao), `20dp` (top corners do Bottom Sheet).
- **Elevacao:** flat por padrao; destaque por borda e contraste tonal, evitando sombras difusas pesadas em listas OLED.

---

## 2. Cabecalho e Resumo (`HomeScreen`)

Substituir a barra solta atual por um **`SliverAppBar` fixo (`pinned: true`)** (ou container superior fixo com borda inferior `1px` sutil):

- **Linha 1 (`56dp`):**
  - Esquerda: mini logo Skuld (`24x24dp`) + titulo **`Antigravity Cotas`** (`18sp` bold, `letterSpacing: -0.3`, `p.fg`).
  - Direita (cada `IconButton` com `constraints: minWidth 44, minHeight 44`):
    1. Ordenacao (`Icons.sort_rounded`) com tooltip e menu modal/sheet curto (`Mais cota livre`, `Reset semanal`, `Reset 5h`, `Nome`).
    2. Atualizar (`Icons.refresh_rounded`, exibe `CircularProgressIndicator` fino `18dp` durante `loading`).
    3. Configuracoes (`Icons.tune_rounded`).
- **Faixa de status (compacta, `24dp` abaixo do titulo):**
  - Texto limpo com `tabularFigures`: **`14/14 OK`** (cor semantica `p.ok` / `p.warn` / `p.crit`) + ` · ` + **`Ativa: oandrematos09`** (clicavel para rolar/abrir detalhes da conta ativa).
  - Se houver `error`, exibir banner compacto `12dp` radius com fundo `critBg` e botao `Tentar novamente`.

---

## 3. Busca e Filtros (Corrigindo truncamento do print atual)

No print atual (`s26_v132_fixed.png`), busca + chips dividem a mesma linha e truncam `Filtrar e-mail, plan...` alem de esconder `Relogar`.

**Novo layout em 2 linhas compactas (`padding: 0 14 10`):**
1. **Linha 1 (largura `100%`, altura `44dp`):**
   - `TextField` em `p.bgControl`, `BorderRadius.circular(12)`, borda `1px` `p.border`, foco `1.5px` `p.ring`.
   - Placeholder completo sem truncar: **`Buscar e-mail, apelido ou plano`**.
   - Botao limpar (`Icons.close_rounded`) quando `_search.isNotEmpty`.
2. **Linha 2 (`height: 36dp`, `SingleChildScrollView` horizontal):**
   - Chips com contadores reais em `tabularFigures`:
     - **`Todas (14)`**
     - **`OK (14)`**
     - **`Codex (1)`**
     - **`Relogar (0)`** *(exibir apenas se `> 0` ou sempre com contagem apagada)*
   - Chip ativo: fundo `p.accent`, texto `p.accentFg`, sem borda pesada. Chip inativo: `p.bgControl` + borda `p.border`.

---

## 4. Anatomia Polida dos Cards Mobile (`_buildAccountCard`)

### A. Card Google (Gemini + Claude/GPT)
- **Container:** `margin: bottom 10`, `padding: 12 14`, `radius: 14`.
  - Se `isActiveLocal`: fundo `p.bgBest`, **filete esquerdo `3.5dp` em `p.ring`**, borda `1px` `p.ring.withValues(alpha: 0.45)`.
  - Normal: fundo `p.bgCard`, borda `1px` `p.border`.
- **Envolver com `InkWell`** (`borderRadius: 14`) com ripple discreto abrindo `_openDetails(acc)`.
- **Cabecalho do card:**
  - Esquerda: nome curto ou prefixo de e-mail (`14.5sp` bold `p.fg`, `maxLines: 1`, `overflow: ellipsis`).
  - Direita: chips compactos (`Ativa`, `Pro` / `Free`, `borderRadius: 6`, `fontSize: 10sp` semibold).
  - Sublinha (`11.5sp`, `tabularFigures`): status colorido + reset curto (`OK · reset 1d13h`), mais chevron discreto `Icons.chevron_right_rounded` (`16dp`, `p.fgMuted`) à direita indicando que o card abre detalhes.
- **Corpo de graficos (`padding top 10`):**
  - 2 colunas iguais (`Expanded`) com gap `14dp`: **`GEMINI`** | **`CLAUDE / GPT`**.
  - Rotulo do grupo em `10sp` bold `letterSpacing: 0.4` `p.fgMuted`.
  - Em `circular` / `gauge` / `vertical`, manter `%` com `tabularFigures` centralizado e rotulo `5h`/`Sem` (`10sp` `p.fgSec`).

### B. Card ChatGPT / Codex (Corrigindo espaco vazio à direita)
No print atual (`andressamascarenhas`), os 2 anéis Codex ficam soltos à esquerda com metade direita vazia.
- **Novo layout em `Row` balanceada:**
  - Esquerda: grupo **`CHATGPT / CODEX`** com os 2 graficos (`5h` e `Sem`).
  - Direita (`Expanded` alinhado ao centro-vertical): **painel resumo compacto** (`bgRoot` / `borderRadius: 10`, `padding: 8 10`) com 2 linhas claras em `tabularFigures`:
    - `Janela 5h`: **`reset 1h22`**
    - `Janela sem`: **`reset 4d02h`**
  - Isso elimina o buraco visual e entrega leitura imediata de ambos os resets sem sobrecarregar o card!

---

## 5. Bottom Sheet de Detalhes (`_openDetails`)

- Fundo `p.bgCard`, `isScrollControlled: true`, `showDragHandle: true` (`dragHandleColor: p.fgMuted`), cantos superiores `20dp`.
- **Header:**
  - E-mail completo (`16sp` bold, `SelectableText` para copiar facil).
  - Linha de chips: `Plano` (`Pro`/`Free`/`Plus`), `Status`, `Ativa` (se local), `Familia` (se existir), `Trial` (se existir).
- **Lista de modelos individuais:**
  - Cada modelo em linha de altura `~48dp` com:
    - Topo: nome do modelo (`13sp` medium `p.fg`) + `%` direita (`13sp` bold `tabularFigures` na cor semantica).
    - Base: **barra horizontal fina `4dp`** (`borderRadius: 2`, cor semantica sobre trilha `p.fg.withValues(alpha: 0.12)`) + texto opcional de reset (`reset 4h59`).
- **Rodape com acoes (`SafeArea`):**
  - Botao secundario `Copiar e-mail` (`Clipboard.setData` + SnackBar curto `"E-mail copiado"`).
  - Botao primario `Fechar`.

---

## 6. Tela de Configuracoes (`SettingsScreen`)

Reorganizar em cards de secao (`radius: 14`, `padding: 14`, `gap: 12`) com `SafeArea` e botao `Salvar` fixo (`bottomNavigationBar` ou no topo `AppBar` com estado dirty):

1. **Secao `Aparencia`:**
   - `SegmentedButton` (`Claro`, `Escuro`, `Sistema`).
   - Grade **`2 colunas x 4 linhas`** (ou `4x2` em tablet) de cards dos 8 temas oficiais de `themes_v2.json`, exibindo swatch (`bgRoot`, `accent`, `ring`, `ok`) + nome do tema + borda `1.5px p.ring` no selecionado.
2. **Secao `Estilo de graficos`:**
   - Grade **`2 colunas x 3 linhas`** com **mini-preview real** dos 6 estilos (`QuotaGroupCharts` em `82%` verde e `36%` ambar!) + nome + selecao imediata.
3. **Secao `Ordenacao e exibicao`:**
   - Dropdown/radio claro (`Mais cota livre`, `Reset semanal (Gemini)`, `Reset 5h`, `Alfabetica`).
   - Toggle `Exibir Argon Wk em contas Pro`.
4. **Secao `Cloudflare Sync` e `Cofre E2EE`:**
   - Inputs estilizados com `filled: true`, `fillColor: p.bgControl`, `OutlineInputBorder(borderRadius: 10)`.
   - Feedback do teste do cofre E2EE em banner semantico (`okBg`/`critBg`) em vez de texto solto.
   - Botao de salvar destacado em `p.accent` (`height: 48dp`, `radius: 12`).
