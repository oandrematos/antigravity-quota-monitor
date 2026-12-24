# PLANO: Antigravity Quota Monitor (Skuld)

**Responsável:** Skuld (`Monitor de Cotas Antigravity (Skuld)`), 52ª Agente Oficial da Frota Nexus  
**Diretor:** André Lucas 👑 (aprovação expressa concedida em 2026-12-23 para construir, instalar no `andre-pcz` e provar funcionando sem pausas de confirmação)  
**Diretório do projeto:** `/media/andre/Projects/Projetos/antigravity-quota-monitor`  
**Escopo estrito:** Monitoramento **100% somente leitura** via API Cloud Code (`retrieveUserQuotaSummary`, `fetchAvailableModels`, `loadCodeAssist`). **Proibido** gerar conteúdo, acionar wakeups/triggers ou expor tokens/segredos em código, commits, logs ou prints.

---

## 1. Decisões de Produto e Arquitetura

1. **Stack nativa leve e zero-compilação:** Python 3.12 + GTK 3 (`python3-gi`, `gir1.2-gtk-3.0`) + Cairo + CSS dark glass, já instalados no Zorin OS 18.2. Memória estimada ~35–45 MB, boot < 0,3s, sem depender de Node/Electron.
2. **System Tray híbrido (provado no Zorin OS 18.2):**
   - **Primário (X11):** `Gtk.StatusIcon` (atendido pelo `zorin-appindicator@zorinos.com` com `legacy-tray-enabled=true`). Vantagem crítica descoberta na inspeção de `indicatorStatusIcon.js`: um **único clique esquerdo** abre diretamente a janelinha popup (enquanto `StatusNotifierItem` com menu no `zorin-appindicator` intercepta o clique esquerdo para abrir o menu D-Bus e exige duplo clique para `Activate`). Clique direito abre menu rápido de contexto.
   - **Fallback (Wayland / sem X11):** `AyatanaAppIndicator3` (`StatusNotifierItem` + `DBusMenu`) com ação "Abrir Painel de Cotas" no topo e duplo clique via `Activate`.
3. **Credenciais OAuth públicas (zero segredo no repositório):**
   - Fluxo OAuth 2.0 loopback (`127.0.0.1:<porta_aleatória>/callback`) com `state` anti-CSRF, PKCE S256, `access_type=offline`, `prompt=consent`.
   - Escopos mínimos: `https://www.googleapis.com/auth/cloud-platform`, `https://www.googleapis.com/auth/userinfo.email`, `https://www.googleapis.com/auth/userinfo.profile`.
   - Resolução dinâmica do `client_id` e `client_secret` públicos do app desktop Antigravity em runtime (nunca hardcoded em código-fonte nem commitados):
     1. Variáveis de ambiente (`ANTIGRAVITY_OAUTH_CLIENT_ID` / `ANTIGRAVITY_OAUTH_CLIENT_SECRET`);
     2. Arquivo local opcional `~/.config/antigravity-quota-monitor/oauth.json` (`chmod 600`);
     3. Extração em memória somente leitura do binário oficial instalado `/opt/Antigravity/resources/bin/language_server` (validado neste host).
4. **Suporte a conta local já logada (somente leitura):**
   - Botão **"Importar conta local"** lê o keyring do sistema (`service=gemini, username=antigravity-unified`) em memória sem modificar o keyring do Antigravity, copiando apenas para o armazenamento local do app (`chmod 600`). Isso permite validar e usar imediatamente a conta já autenticada na máquina.
5. **Coleta multi-conta (20+ sem limite prático):**
   - `ThreadPoolExecutor` (até 6 workers simultâneos) coleta todas as contas sem travar a UI.
   - Ordem de endpoints: `POST https://daily-cloudcode-pa.googleapis.com/v1internal:retrieveUserQuotaSummary` (fonte autoritativa das janelas `5h` e `weekly` por grupo: Gemini e Claude/GPT, incluindo `gemini-argon-wtu-weekly` quando presente) → fallback de host `https://cloudcode-pa.googleapis.com`; `POST /v1internal:loadCodeAssist` (plano/tier e `projectId`); `POST /v1internal:fetchAvailableModels` (fallback legado se summary indisponível e detalhe opcional por modelo).
   - Header `User-Agent: antigravity/acp/1.3.0` (testado contra a API real).
   - Intervalo configurável de 1 a 5 minutos (padrão: 2 minutos) + botão **Atualizar agora** + respeita `Retry-After` em 429.
   - Resiliência por conta: `ok`, `needs_relogin` (401 / `invalid_grant`), `no_quota` (sem assinatura/grupos vazios), `rate_limited` (429), `network_error` (mantém último dado válido marcado como `stale` + horário da leitura), `location_unsupported`.
6. **Segurança e exportação `quotas.json` para a Luna:**
   - Tokens somente em `~/.config/antigravity-quota-monitor/accounts.json` (`dir 700`, `file 600`).
   - Dados públicos (sem tokens/refresh/client_secret!) exportados atomicamente em `~/.local/share/antigravity-quota-monitor/quotas.json` (`file 600`, `schema_version: 1`) a cada coleta.
   - Logs sanitizados em `~/.local/state/antigravity-quota-monitor/app.log` com filtro regex anti-vazamento (`ya29.*`, `1//*`, `GOCSPX-*`, `Bearer *`).
7. **Interface popup (20+ contas de uma vez):**
   - Janela compacta frameless/decorada dark glass posicionada próxima ao ícone do tray (com opção de pin/fechar para tray).
   - Resumo superior (contas OK / atenção / expiradas, destaque da **melhor conta livre**, horário da última leitura e próxima coleta).
   - Busca rápida, ordenação (`Mais cota livre`, `Gemini 5h`, `Claude/GPT 5h`, `Reset mais próximo`, `E-mail A-Z`), seletor de intervalo (`1m`/`2m`/`3m`/`5m`), botões **+ Adicionar conta**, **Importar local** e **Atualizar agora**.
   - Cards com barras coloridas de `Gemini 5h`, `Gemini Semanal` (+ `Argon Wk` se existir), `Claude/GPT 5h`, `Claude/GPT Semanal`, percentual restante, horário local e contagem regressiva do reset. Expansão por clique para ver modelos individuais, relogar, editar apelido ou remover.
   - Autostart configurável no rodapé (padrão ligado).

---

## 2. Fases e Checklist Completa

### Fase 0: Bootstrap e Governança
- [x] Consultar `AGENDA_FROTA.md` e averbar Conversation ID junto à Vár ⚖️ (`skuld.json`, `FICHA_SKULD.md`, `AGENDA_FROTA.md`, `agenda.json`)
- [x] Diagnosticar ambiente `andre-pcz` (Zorin OS 18.2, X11, `zorin-appindicator`, GTK3/4, `secret-tool`, Antigravity 2.42.0, `agy` 1.6.2)
- [x] Consultar documentação pública do protocolo (`dsh-agy`, `openquotacycle`, `antigravity-usage`) e comportamento real de `zorin-appindicator`
- [x] Criar diretório `/media/andre/Projects/Projetos/antigravity-quota-monitor` e gravar `PLANO.md`

### Fase 1: Núcleo de Protocolo, Segurança e Armazenamento
- [x] Validar em memória (sem expor segredos) a extração OAuth do binário oficial `/opt/Antigravity/resources/bin/language_server` e o schema real de `retrieveUserQuotaSummary`, `loadCodeAssist` e `fetchAvailableModels`
- [x] Criar `src/ag_quota/constants.py` e `src/ag_quota/security.py` (XDG paths, `chmod 600`/`700`, escrita atômica, sanitização de logs, single-instance IPC)
- [x] Criar `src/ag_quota/oauth.py` (PKCE S256, loopback local `127.0.0.1`, refresh automático com backoff, importação somente leitura do keyring local)
- [x] Criar `src/ag_quota/cloudcode.py` (cliente estritamente somente leitura, fallback de host, UA versionado, parsing exato de buckets `5h`/`weekly`/`argon` e fallback `fetchAvailableModels`)
- [x] Criar `src/ag_quota/store.py` (persistência de 20+ contas sem limite prático, cache stale, settings e exportador atômico `quotas.json` v1 sem tokens)
- [x] Criar `src/ag_quota/collector.py` (coleta paralela em background, agendamento 1–5 min, backoff 429, gatilho manual)

### Fase 2: Identidade Visual, Tray e Popup GTK 3
- [x] Criar ícone vetorial próprio `assets/antigravity-quota-monitor.svg` + PNGs (16–256px) e ícones dinâmicos de status do tray (verde/âmbar/vermelho/sync)
- [x] Criar `src/ag_quota/tray.py` (primário `Gtk.StatusIcon` em X11 para clique único abrir popup + fallback `AyatanaAppIndicator3` para Wayland)
- [x] Criar `src/ag_quota/ui.py` e `src/ag_quota/style.css` (popup dark glass, resumo, busca, ordenação, destaque da melhor conta, barras 5h/semanal/reset, expansão de modelos, fluxo visual de login/import/relogin/remover, toggle autostart)
- [x] Criar `src/ag_quota/app.py` (CLI `--show`, `--refresh`, `--add-account`, `--import-local`, `--once`, `--demo-20`, `--minimized`, IPC de instância única)

### Fase 3: Testes Automatizados e Documentação
- [x] Criar suíte `tests/` (`unittest`) cobrindo parser summary/fallback/argon, classificação de erros por conta, ordenação, `chmod 600`, exportação `quotas.json` com 25 contas simuladas, sanitização de logs e fluxo OAuth com servidor loopback simulado
- [x] Executar todos os testes e confirmar 100% de aprovação (11/11 OK em 0,173s)
- [x] Escrever `README.md` completo (instalação, uso, passo a passo para o Diretor logar 20+ contas, segurança e especificação oficial de `quotas.json` para a Luna)
- [x] Inicializar repositório git limpo com `.gitignore` estrito (auditar que nenhum token/segredo existe em arquivo algum)

### Fase 4: Empacotamento e Instalação Limpa no `andre-pcz`
- [x] Criar `packaging/build-deb.sh`, `.desktop`, autostart e gerar `dist/antigravity-quota-monitor_1.0.0_all.deb` (77 KB)
- [x] Instalar no `andre-pcz` de forma limpa via `sudo dpkg -i` e configurar autostart global (`/etc/xdg/autostart/antigravity-quota-monitor.desktop`) com override XDG pelo app
- [x] Verificar comando `antigravity-quota-monitor`, atalho no menu de apps e autostart ativo

### Fase 5: Prova Ponta a Ponta na Tela Real + Prints
- [x] Importar somente leitura a conta local real do Antigravity e validar leitura REAL da API `daily-cloudcode-pa.googleapis.com` + geração de `~/.local/share/antigravity-quota-monitor/quotas.json` (`chmod 600`)
- [x] Iniciar app em segundo plano, provar ícone visível no tray do Zorin OS 18.2 (captura de tela)
- [x] Provar clique único esquerdo no ícone abrindo o popup com cota REAL (captura de tela)
- [x] Provar visualização de 20+ contas (modo `--demo-20` isolado, sem sujar o `quotas.json` real) mostrando scroll, ordenação e destaque da melhor conta (capturas de tela)
- [x] Auditar prints, logs e `quotas.json` garantindo zero vazamento de tokens/segredos
- [x] Entregar relatório final + passo a passo curto para o Diretor André cadastrar as demais contas conta por conta

### Fase 6: v1.1.0 (UI Dual Pixel, 6 Estilos Cairo, 16 Temas, Reset Sort, OTA & Google Drive)
- [x] Alinhar `DESIGN_V2.md` e `themes_v2.json` com o Pixel (8 paletas × claro/escuro = 16 variantes WCAG AA + modo `Seguir sistema` via XDG Desktop Portal)
- [x] Implementar `src/ag_quota/charts.py` com 6 estilos Cairo: `circular` (padrão), `horizontal`, `vertical`, `gauge`, `segmented` e `table`
- [x] Implementar duas UIs distintas em `src/ag_quota/ui.py`: Popup compacto (`460×560`, 7+ contas sem rolar) e Janela normal redimensionável (sidebar + grade responsiva 1–3 colunas + painel de detalhes + Configs com previews ao vivo)
- [x] Adicionar ordenação por reset mais próximo de **5h** (`reset_5h`), **semanal** (`reset_weekly`) e geral (`next_reset`)
- [x] Corrigir `gi.require_version('Gdk', '3.0')` em `themes.py` e `ui.py`, validar 16 variantes CSS e 15/15 testes unitários
- [x] Correções visuais pós-print: ícone de tema `28×28` sem foco azul inicial no popup, `.ag-popup-best` compatível com tema claro, mapeamento de planos `Free`/`Plus`/`Starter` (sem cortar `"Antigravit"`) e validação defensiva de `appearance_mode`
- [x] Recompilar e reinstalar `dist/antigravity-quota-monitor_1.1.0_all.deb` (SHA-256 `51547354259f35a86941587f9e12633b4c4f85ab996caca3c0668d5ee145100d`) com 13 contas reais ativas e provar via prints (popup, janela principal, configurações)
- [x] Publicar commit e tag `v1.1.0` no GitHub (`oandrematos/antigravity-quota-monitor`) para ativar canal OTA (`updater.py` + `.github/workflows/release.yml`)
- [x] Sincronizar com `GoogleDrive:Projetos/antigravity-quota-monitor` (espelho imediato + cron `*/15`)

### Fase 7: v1.2.0 Linux (Codex, Deteccao Local, Metadados Trial/Familia e Cofre E2EE `.agvault`)
- [x] Cliente somente leitura ChatGPT / Codex (`src/ag_quota/codex.py` via `GET /backend-api/wham/usage` + `~/.codex/auth.json`)
- [x] Deteccao local somente leitura (`src/ag_quota/local_detect.py`) marcando badge **`Ativa aqui`** (Antigravity + Codex)
- [x] Metadados manuais por conta (`is_trial`, `trial_ends_at`, `trial_days_left`, `family_role` `owner`/`member`, `family_group`) editaveis no painel de detalhes e exportados no `quotas.json`
- [x] Cofre E2EE `.agvault` (`src/ag_quota/vault.py`: Scrypt + AES-256-GCM, `chmod 600`) com UI e CLI (`--export-vault`, `--import-vault`)
- [x] Testes automatizados (19/19), build/install `.deb` v1.2.0, prova real com Codex + badge `Ativa aqui` + prints, release GitHub `v1.2.0` e sync Google Drive

### Fase 8: Monorepo — Sync Cloudflare Worker + KV & App Flutter (Windows + Android)
- [x] Backend Cloudflare Worker + KV (`cloudflare-sync/`): `/health`, `/v1/quotas`, `/v1/vault` com Bearer separado (`WRITE_TOKEN`/`READ_TOKEN`), comparacao constant-time, bloqueio automatico de campos de segredo e guia de deploy
- [x] Cliente sync no Linux (`src/ag_quota/sync_client.py`, `--sync-push` / `--sync-pull` e push automatico opcional apos cada coleta em `collector.py`)
- [x] App Flutter Windows + Android (`flutter_app/`): modelos `quotas.json` v1 (Google + Codex + `is_active_local` + `is_trial`/`trial_days_left` + `family_role`/`family_group`), 6 estilos de grafico (incluindo `segmented` com 10 blocos), 8 paletas x claro/escuro = 16 temas, ordenacao `reset_weekly`/`reset_5h`, cache offline e decodificador E2EE `.agvault` (Scrypt + AES-256-GCM)
- [x] Workflow CI `.github/workflows/flutter-release.yml` (build Android APK + Windows ZIP em tags `v*` ou manual)
- [x] Testes Python (`20/20 OK`), `flutter analyze --no-fatal-infos` (0 erros) e `flutter test` (`1/1 OK`)
- [x] Deploy final do Worker no Cloudflare (`https://quota.nexusdesktop2026.dpdns.org`, KV `QUOTA_SYNC_KV`), tokens `WRITE_TOKEN`/`READ_TOKEN` gravados como Secrets e em `settings.json` (`chmod 600`), sync ao vivo provado (`14/14 OK`, `65.518 bytes`) e `v1.3.0` `.deb` instalado no `andre-pcz`

---

## 3. Formato do `quotas.json` (Contrato Inicial para a Luna)

Local: `~/.local/share/antigravity-quota-monitor/quotas.json` (`chmod 600`, escrita atômica).
Nunca contém `access_token`, `refresh_token`, `client_secret` ou códigos OAuth.
Schema detalhado completo publicado em `README.md`.
