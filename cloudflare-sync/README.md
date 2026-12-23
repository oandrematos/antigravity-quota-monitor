# Cloudflare Sync (`antigravity-quota-sync`)

Backend privado single-user em **Cloudflare Worker + KV** (free tier) para sincronizar `quotas.json` (sem segredos) e o cofre E2EE `.agvault` entre **Linux**, **Windows** e **Android**.

## Endpoints
- `GET /health`: status publico do servico.
- `GET /v1/quotas`: leitura do ultimo snapshot (exige `READ_TOKEN` ou `WRITE_TOKEN` via `Authorization: Bearer`).
- `PUT /v1/quotas`: gravacao atomica do snapshot (exige `WRITE_TOKEN`). Recusa automaticamente qualquer campo de segredo (`access_token`, `refresh_token`, `client_secret`, `id_token`).
- `GET /v1/vault`: leitura do cofre criptografado `.agvault` (`READ_TOKEN` ou `WRITE_TOKEN`).
- `PUT /v1/vault`: gravacao do cofre E2EE (`WRITE_TOKEN`). Aceita apenas envelope `format: "agvault"`, `kdf: "scrypt"`, `cipher: "aes-256-gcm"`.

## Deploy rapido (3 passos)

```bash
cd cloudflare-sync
npm install
npx wrangler login

# 1. Criar namespace KV e colar o ID em wrangler.toml
npx wrangler kv namespace create QUOTA_SYNC_KV

# 2. Definir tokens separados de escrita e leitura
npx wrangler secret put WRITE_TOKEN
npx wrangler secret put READ_TOKEN

# 3. Publicar Worker
npx wrangler deploy
```

## Integracao com o app Linux

```bash
# Configure em ~/.config/antigravity-quota-monitor/settings.json (chmod 600):
#   "sync_enabled": true,
#   "sync_url": "https://<seu-worker>.workers.dev",
#   "sync_write_token": "<WRITE_TOKEN>",
#   "sync_read_token": "<READ_TOKEN>"

antigravity-quota-monitor --sync-push
```
