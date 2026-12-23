# DESIGN.md: Antigravity Quota Monitor (Skuld)

Direção visual deste utilitário nativo Linux (GTK 3 / Zorin OS 18.2).

## Dial

`Dial: ENERGY 1 / RHYTHM 1 / MOTION 1`

Utilitário de monitoramento de cota voltado a consulta rápida e leitura confiável de 20+ contas ao mesmo tempo. Baixo ruído visual, ritmo previsível entre cards e sem animações contínuas.

## Paleta

Superfícies escuras sólidas para integrar com o painel escuro padrão do Zorin OS 18.2 sem competir com o texto dos cards:

- Fundo principal (`ag-popup` / `ag-root`): `#0b1120` / `#0f172a`
- Superfície de card (`ag-card`): `#0f172a` com borda `rgba(148, 163, 184, 0.16)`
- Superfície elevada / controles (`ag-btn`): `#1e293b`
- Texto primário: `#f1f5f9` / `#f8fafc`
- Texto secundário: `#94a3b8` (contraste >= 6.9:1 sobre `#0f172a`)
- Acento único (ação principal e destaque da melhor conta): `#0369a1` (fundo botão, 5.67:1 com `#f8fafc`), hover `#075985`, foco/borda `#38bdf8`
- Cores estritamente semânticas (status e barras de cota):
  - Saudável (>= 50%): `#10b981` / `#6ee7b7`
  - Atenção (20% a 49%, cache, sem cota): `#f59e0b` / `#fcd34d`
  - Crítico (< 20%, relogar, erro): `#f43f5e` / `#fda4af`

## Tipografia

- Família: `"Ubuntu", "Cantarell", sans-serif` (fontes nativas do Zorin OS / GNOME para integração com o sistema e renderização nítida sem depender de download externo).
- Escala compacta para exibir várias contas simultaneamente:
  - Título do popup: `15px` bold
  - Botões / busca / e-mail: `12px` a `12.5px`
  - Rótulos, metadados e chips: `10.5px` a `11px`

## Raios (escala única)

- `6px`: chips de status, botões pequenos e trilha das barras de progresso
- `8px`: botões principais, campo de busca, combos e banner de status
- `10px`: cards de conta, painel raiz e estado vazio

## Acessibilidade

- Todos os pares texto/fundo atendem WCAG AA (>= 4.5:1 para texto normal).
- Foco de teclado visível (`outline: 2px solid #38bdf8; outline-offset: 2px;`) em botões, busca, combos e checkbox.
- Botões sem texto descritivo possuem nome acessível ATK explícito (`get_accessible().set_name(...)`).
- A janela fecha/recolhe com `Escape`.
