export interface Env {
  QUOTA_SYNC_KV: KVNamespace;
  WRITE_TOKEN: string;
  READ_TOKEN?: string;
}

const KEY_QUOTAS = "quotas:latest";
const KEY_VAULT = "vault:latest";
const MAX_QUOTAS_BYTES = 512 * 1024; // 512 KB
const MAX_VAULT_BYTES = 1024 * 1024; // 1 MB

const FORBIDDEN_SECRET_KEYS = new Set([
  "access_token",
  "refresh_token",
  "client_secret",
  "id_token",
  "authorization",
]);

function corsHeaders(): Record<string, string> {
  return {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, PUT, OPTIONS",
    "Access-Control-Allow-Headers": "Authorization, Content-Type",
    "Cache-Control": "no-store",
  };
}

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      ...corsHeaders(),
    },
  });
}

function timingSafeEqual(a: string, b: string): boolean {
  const enc = new TextEncoder();
  const bufA = enc.encode(a);
  const bufB = enc.encode(b);
  if (bufA.length !== bufB.length) return false;
  let diff = 0;
  for (let i = 0; i < bufA.length; i++) {
    diff |= bufA[i] ^ bufB[i];
  }
  return diff === 0;
}

function extractBearer(req: Request): string {
  const auth = req.headers.get("Authorization") || "";
  if (!auth.toLowerCase().startsWith("bearer ")) return "";
  return auth.slice(7).trim();
}

function isWriteAuthorized(req: Request, env: Env): boolean {
  const tok = extractBearer(req);
  if (!tok || !env.WRITE_TOKEN) return false;
  return timingSafeEqual(tok, env.WRITE_TOKEN);
}

function isReadAuthorized(req: Request, env: Env): boolean {
  const tok = extractBearer(req);
  if (!tok) return false;
  if (env.WRITE_TOKEN && timingSafeEqual(tok, env.WRITE_TOKEN)) return true;
  if (env.READ_TOKEN && timingSafeEqual(tok, env.READ_TOKEN)) return true;
  return false;
}

function containsForbiddenKeys(node: unknown, depth = 0): boolean {
  if (depth > 8 || node === null || typeof node !== "object") return false;
  if (Array.isArray(node)) {
    return node.some((item) => containsForbiddenKeys(item, depth + 1));
  }
  for (const [k, v] of Object.entries(node as Record<string, unknown>)) {
    if (FORBIDDEN_SECRET_KEYS.has(k.toLowerCase())) return true;
    if (containsForbiddenKeys(v, depth + 1)) return true;
  }
  return false;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders() });
    }

    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, "") || "/";

    if (path === "/health" && request.method === "GET") {
      return jsonResponse({ ok: true, service: "antigravity-quota-sync", version: 1 });
    }

    if (path === "/v1/quotas") {
      if (request.method === "GET") {
        if (!isReadAuthorized(request, env)) {
          return jsonResponse({ error: "unauthorized" }, 401);
        }
        const raw = await env.QUOTA_SYNC_KV.get(KEY_QUOTAS);
        if (!raw) {
          return jsonResponse({ error: "not_found" }, 404);
        }
        return new Response(raw, {
          status: 200,
          headers: { "Content-Type": "application/json; charset=utf-8", ...corsHeaders() },
        });
      }

      if (request.method === "PUT") {
        if (!isWriteAuthorized(request, env)) {
          return jsonResponse({ error: "unauthorized" }, 401);
        }
        const text = await request.text();
        if (text.length > MAX_QUOTAS_BYTES) {
          return jsonResponse({ error: "payload_too_large" }, 413);
        }
        let parsed: Record<string, unknown>;
        try {
          parsed = JSON.parse(text) as Record<string, unknown>;
        } catch {
          return jsonResponse({ error: "invalid_json" }, 400);
        }
        if (!parsed || typeof parsed !== "object" || !Array.isArray(parsed.accounts)) {
          return jsonResponse({ error: "invalid_schema" }, 400);
        }
        if (containsForbiddenKeys(parsed)) {
          return jsonResponse({ error: "forbidden_secret_field" }, 400);
        }
        const stored = JSON.stringify({
          ...parsed,
          synced_at: new Date().toISOString(),
        });
        await env.QUOTA_SYNC_KV.put(KEY_QUOTAS, stored);
        return jsonResponse({ ok: true, bytes: stored.length, accounts: parsed.accounts.length });
      }
      return jsonResponse({ error: "method_not_allowed" }, 405);
    }

    if (path === "/v1/vault") {
      if (request.method === "GET") {
        if (!isReadAuthorized(request, env)) {
          return jsonResponse({ error: "unauthorized" }, 401);
        }
        const raw = await env.QUOTA_SYNC_KV.get(KEY_VAULT);
        if (!raw) {
          return jsonResponse({ error: "not_found" }, 404);
        }
        return new Response(raw, {
          status: 200,
          headers: { "Content-Type": "application/json; charset=utf-8", ...corsHeaders() },
        });
      }

      if (request.method === "PUT") {
        if (!isWriteAuthorized(request, env)) {
          return jsonResponse({ error: "unauthorized" }, 401);
        }
        const text = await request.text();
        if (text.length > MAX_VAULT_BYTES) {
          return jsonResponse({ error: "payload_too_large" }, 413);
        }
        let parsed: Record<string, unknown>;
        try {
          parsed = JSON.parse(text) as Record<string, unknown>;
        } catch {
          return jsonResponse({ error: "invalid_json" }, 400);
        }
        if (
          parsed.format !== "agvault" ||
          parsed.cipher !== "aes-256-gcm" ||
          parsed.kdf !== "scrypt" ||
          typeof parsed.ciphertext_b64 !== "string" ||
          typeof parsed.salt_b64 !== "string" ||
          typeof parsed.nonce_b64 !== "string"
        ) {
          return jsonResponse({ error: "invalid_vault_envelope" }, 400);
        }
        if (containsForbiddenKeys(parsed)) {
          return jsonResponse({ error: "forbidden_secret_field" }, 400);
        }
        await env.QUOTA_SYNC_KV.put(KEY_VAULT, JSON.stringify(parsed));
        return jsonResponse({ ok: true, bytes: text.length });
      }
      return jsonResponse({ error: "method_not_allowed" }, 405);
    }

    return jsonResponse({ error: "not_found" }, 404);
  },
};
