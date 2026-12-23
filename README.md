# Antigravity Quota Monitor (Skuld ⏳)

Aplicativo Linux nativo de bandeja do sistema (*system tray*) para monitorar, em **modo 100% somente leitura**, as cotas de **20+ contas Google** no Antigravity (sem limite prático).

Desenvolvido para **Zorin OS 18.2 (GNOME / X11 & Wayland)**, com:
- Ícone dinâmico na bandeja do sistema (anel verde / âmbar / coral / azul refletindo a saúde da frota de contas).
- Em X11 (`zorin-appindicator` com `legacy-tray-enabled=true`), **um único clique esquerdo** abre diretamente o popup com todas as contas; clique direito abre menu rápido. Em Wayland, usa fallback `AyatanaAppIndicator3`.
- Cadastro fácil de contas Google via OAuth 2.0 loopback local (PKCE S256) no navegador.
- Importação opcional **somente leitura** da conta já logada no Antigravity da máquina (`service=gemini, username=antigravity-unified` no keyring).
- Destaque automático da **melhor conta livre**, busca, ordenação, barras de progresso **5h** e **Semanal** (grupos **Gemini**, incluindo `Argon Wk` quando presente, e **Claude / GPT**), horário local e contagem regressiva para reset.
- Atualização automática configurável (`1`, `2`, `3` ou `5` min) + botão **Atualizar**.
- Tratamento isolado de falhas por conta (token expirado pede relogin sem derrubar o app; falha de rede mantém último dado marcado como `cache/stale`; conta sem assinatura aparece como `Sem cota`).
- Exportação atômica **`quotas.json`** (zero tokens/segredos) pronta para integração com a **Luna**.
- Autostart configurável (`~/.config/autostart/antigravity-quota-monitor.desktop`).

---

## Segurança e Privacidade

- **Somente leitura:** o app chama exclusivamente `POST /v1internal:loadCodeAssist`, `POST /v1internal:retrieveUserQuotaSummary` e `POST /v1internal:fetchAvailableModels`. Nunca realiza geração de conteúdo, triggers ou wakeups de modelos.
- **Zero segredos no código:** o `client_id` público do Antigravity e o `client_secret` associado são resolvidos em runtime a partir da instalação oficial `/opt/Antigravity/resources/bin/language_server` (ou, se preferir override, de variáveis de ambiente `ANTIGRAVITY_OAUTH_CLIENT_ID` / `ANTIGRAVITY_OAUTH_CLIENT_SECRET` ou `~/.config/antigravity-quota-monitor/oauth.json` com `chmod 600`).
- **Armazenamento local restrito:**
  - Tokens OAuth: `~/.config/antigravity-quota-monitor/accounts.json` (diretório `700`, arquivo `600`).
  - Configurações: `~/.config/antigravity-quota-monitor/settings.json` (`600`).
  - Exportação para a Luna (sem tokens): `~/.local/share/antigravity-quota-monitor/quotas.json` (`600`).
  - Logs sanitizados (filtro regex anti-vazamento): `~/.local/state/antigravity-quota-monitor/app.log` (`600`).

---

## Instalação (Zorin OS / Ubuntu / Debian)

```bash
# Construir o pacote .deb (usa apenas dpkg-deb e Python 3)
./packaging/build-deb.sh

# Instalar
sudo dpkg -i dist/antigravity-quota-monitor_1.2.0_all.deb
```

Dependências de runtime (já presentes no Zorin OS 18.2): `python3`, `python3-gi`, `python3-cairo`, `gir1.2-gtk-3.0`, `gir1.2-ayatanaappindicator3-0.1`, `libsecret-tools`.

---

## Uso

```bash
antigravity-quota-monitor                # Inicia e abre o popup compacto
antigravity-quota-monitor --minimized    # Inicia apenas na bandeja (autostart)
antigravity-quota-monitor --popup        # Abre/fecha o popup compacto do tray
antigravity-quota-monitor --window       # Abre a janela normal redimensionavel
antigravity-quota-monitor --settings     # Abre direto na aba Configuracoes
antigravity-quota-monitor --refresh      # Forca atualizacao imediata
antigravity-quota-monitor --import-codex # Importa cota ChatGPT / Codex (~/.codex/auth.json)
antigravity-quota-monitor --export-vault backup.agvault # Exporta cofre E2EE (Scrypt + AES-256-GCM)
antigravity-quota-monitor --import-vault backup.agvault # Importa cofre E2EE
antigravity-quota-monitor --sync-push # Envia quotas.json para o Cloudflare Worker configurado
antigravity-quota-monitor --sync-pull # Consulta resumo do ultimo snapshot remoto
antigravity-quota-monitor --check-update # Verifica releases OTA no GitHub
antigravity-quota-monitor --once         # Coleta unica em CLI e atualiza quotas.json
antigravity-quota-monitor --demo-20      # Demonstracao isolada com 24 contas sinteticas
```

## Novidades da v1.1.0

- **Duas UIs distintas (especificacao `DESIGN_V2.md`):**
  - **Popup compacto (`460 x 560px`):** clique unico esquerdo no icone do system tray, exibe 7 a 12 contas sem rolar, destaque da `Melhor livre` com filete esquerdo ciano e atalho para o painel completo.
  - **Janela normal redimensionavel (`1040 x 700px`, minimo `760 x 520px`):** sidebar fixa (`Contas`, `Configuracoes`, `Sobre e OTA`), grade responsiva de 1 a 3 colunas e painel lateral de detalhes (`300px`) com todos os modelos individuais.
- **6 estilos de medidor em Cairo (preview ao vivo nas Configuracoes):** `circular` (padrao), `horizontal`, `vertical`, `gauge` (semi-anel 180 graus), `segmented` (blocos em degraus) e `table` (tabela densa com micro-barras de 4px), podendo escolher o mesmo estilo ou estilos separados para popup e janela.
- **Atualizacao OTA via GitHub Releases:** verifica `oandrematos/antigravity-quota-monitor/releases/latest`, baixa o pacote `.deb`, valida `SHA256SUMS.txt` quando publicado e instala via `pkexec dpkg -i` (ou `sudo -n dpkg -i`).
- **Sincronizacao Google Drive:** espelhado em `GoogleDrive:Projetos/antigravity-quota-monitor` (excluindo `.git`, `dist`, `build`, tokens e logs locais).

### Passo a passo para cadastrar suas contas Google (20+)

1. Clique no ícone da **ampulheta circular** na bandeja do sistema (canto inferior direito).
2. Clique em **`+ Adicionar conta`**.
3. O navegador padrão abrirá a tela oficial do Google. Escolha a conta desejada e clique em **Permitir**.
4. Ao aparecer **"Conta conectada!"** no navegador, feche a aba. O popup confirmará e buscará a cota imediatamente.
5. Repita para cada conta (opcional: clique na setinha `▾` de uma conta e em **`Apelido`** para dar um rótulo fácil, ex.: `"Conta 03: Ultra"`).
6. Para também acompanhar a conta já logada no app Antigravity desta máquina, clique em **`Importar local`**.

---

## Contrato do `quotas.json` (Documentação para a Luna)

**Caminho:** `~/.local/share/antigravity-quota-monitor/quotas.json`  
**Permissão:** `0600` (escrita atômica via arquivo temporário + `fsync` + `os.replace`, portanto nunca é lido pela metade).  
**Frequência:** atualizado ao final de cada coleta automática (1–5 min, padrão 2 min) ou manual, e também quando contas são adicionadas, removidas ou renomeadas.  
**Garantia:** **jamais** contém `access_token`, `refresh_token`, `client_secret` ou códigos OAuth.

### Campos de nível superior (`schema_version: 1`)

| Campo | Tipo | Descrição |
|---|---|---|
| `schema_version` | `int` | Versão do contrato (`1`). |
| `app` | `string` | Identificador `"antigravity-quota-monitor"`. |
| `app_version` | `string` | Versão do aplicativo (ex.: `"1.1.0"`). |
| `generated_at` | `string (ISO 8601 UTC)` | Momento em que o arquivo foi gravado. |
| `last_refresh_at` | `string \| null` | Último ciclo de coleta concluído. |
| `refresh_interval_sec` | `int` | Intervalo atual configurado (60..300s). |
| `best_account` | `string \| null` | E-mail da conta com maior pontuação de cota livre (`best_score`). |
| `summary` | `object` | Contagens agregadas: `total`, `ok`, `stale`, `needs_relogin`, `no_quota`, `rate_limited`, `error`. |
| `accounts` | `array` | Lista de contas já ordenada conforme `sort_by` do app. |

### Campos de cada item em `accounts[]`

| Campo | Tipo | Descrição |
|---|---|---|
| `email` | `string` | E-mail da conta (minúsculo). |
| `label` | `string` | Apelido definido pelo usuário (ou `""`). |
| `auth_source` | `string` | `"oauth"`, `"local_keyring"` ou `"demo"`. |
| `plan_name` | `string \| null` | Nome do plano/tier quando retornado por `loadCodeAssist` (ex.: `"Pro"`, `"Ultra"`, `"Free"`, `"Antigravity"`). |
| `tier` | `string \| null` | ID técnico do tier (`g1-pro-tier`, `standard-tier`, etc.). |
| `status` | `string` | `"ok"`, `"pending"`, `"needs_relogin"`, `"no_quota"`, `"rate_limited"`, `"network_error"`, `"server_error"`, `"location_unsupported"`, `"error"`. |
| `is_stale` | `bool` | `true` quando a última tentativa falhou (rede/429/5xx), mas `groups` preserva o último dado válido. |
| `error_code` | `string \| null` | Código curto do erro/aviso (ex.: `"invalid_grant"`, `"empty_groups"`, `"summary_unavailable"`). |
| `error_message` | `string \| null` | Mensagem amigável sanitizada. |
| `last_fetched_at` | `string \| null` | Horário UTC da última leitura bem-sucedida dos dados em `groups`/`models`. |
| `last_attempt_at` | `string \| null` | Horário UTC da última tentativa de consulta. |
| `data_source` | `string \| null` | `"retrieveUserQuotaSummary"` (autoritativo 5h + semanal) ou `"fetchAvailableModels"` (fallback por modelo). |
| `best_score` | `float` | Pontuação 0..100 de cota livre (70% janelas 5h + 30% janelas semanais; `-1` se indisponível). |
| `is_best` | `bool` | `true` na única conta destacada como melhor opção livre. |
| `groups` | `object` | Chaves opcionais `"gemini"` e `"claude_gpt"`. |
| `models` | `array` | Lista resumida de modelos de `fetchAvailableModels` (`model_id`, `display_name`, `remaining_pct`, `remaining_fraction`, `reset_time`, `provider`). |

### Estrutura de `groups.<chave>`

Cada grupo (`gemini` / `claude_gpt`) contém:
- `display_name`: nome retornado pela API (ex.: `"Gemini Models"`, `"Claude and GPT models"`).
- `window_5h` *(opcional)*: `{ bucket_id, label, window, remaining_fraction, remaining_pct, reset_time }` (`remaining_fraction` em `0.0..1.0`, `remaining_pct` em `0.0..100.0`, `reset_time` ISO 8601 UTC ou `null`).
- `window_weekly` *(opcional)*: mesmo formato.
- `argon_weekly` *(opcional, apenas em `gemini` para contas Pro com pool Argon separado)*: mesmo formato.

### Exemplo real (sintético)

```json
{
  "schema_version": 1,
  "app": "antigravity-quota-monitor",
  "app_version": "1.1.0",
  "generated_at": "2026-12-23T16:45:00Z",
  "last_refresh_at": "2026-12-23T16:45:00Z",
  "refresh_interval_sec": 120,
  "best_account": "conta.01@example.com",
  "summary": {
    "total": 2,
    "ok": 2,
    "stale": 0,
    "needs_relogin": 0,
    "no_quota": 0,
    "rate_limited": 0,
    "error": 0
  },
  "accounts": [
    {
      "email": "conta.01@example.com",
      "label": "Principal",
      "auth_source": "oauth",
      "plan_name": "Pro",
      "tier": "g1-pro-tier",
      "status": "ok",
      "is_stale": false,
      "error_code": null,
      "error_message": null,
      "last_fetched_at": "2026-12-23T16:45:00Z",
      "last_attempt_at": "2026-12-23T16:45:00Z",
      "data_source": "retrieveUserQuotaSummary",
      "best_score": 88.2,
      "is_best": true,
      "groups": {
        "gemini": {
          "display_name": "Gemini Models",
          "window_5h": {
            "bucket_id": "gemini-5h",
            "label": "Gemini 5h",
            "window": "5h",
            "remaining_fraction": 0.94,
            "remaining_pct": 94.0,
            "reset_time": "2026-12-23T20:15:00Z"
          },
          "window_weekly": {
            "bucket_id": "gemini-weekly",
            "label": "Gemini Semanal",
            "window": "weekly",
            "remaining_fraction": 0.81,
            "remaining_pct": 81.0,
            "reset_time": "2026-12-29T00:00:00Z"
          }
        },
        "claude_gpt": {
          "display_name": "Claude and GPT models",
          "window_5h": {
            "bucket_id": "3p-5h",
            "label": "Claude / GPT 5h",
            "window": "5h",
            "remaining_fraction": 0.88,
            "remaining_pct": 88.0,
            "reset_time": "2026-12-23T20:15:00Z"
          },
          "window_weekly": {
            "bucket_id": "3p-weekly",
            "label": "Claude / GPT Semanal",
            "window": "weekly",
            "remaining_fraction": 0.76,
            "remaining_pct": 76.0,
            "reset_time": "2026-12-29T00:00:00Z"
          }
        }
      },
      "models": []
    }
  ]
}
```

---

## Testes

```bash
python3 -m unittest discover -s tests -v
```
