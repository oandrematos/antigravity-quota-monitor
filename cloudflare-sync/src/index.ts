export interface Env {
  QUOTA_SYNC_KV: KVNamespace;
  WRITE_TOKEN: string;
  READ_TOKEN?: string;
}

interface QuotaMeta {
  contentHash?: string;
  syncedAt?: string;
}

const KEY_QUOTAS = "quotas:latest";
const KEY_VAULT = "vault:latest";
const KEY_APP_META = "apk:meta";
const MAX_QUOTAS_BYTES = 512 * 1024; // 512 KB
const MAX_VAULT_BYTES = 1024 * 1024; // 1 MB
const MAX_APK_CHUNK_BYTES = 10 * 1024 * 1024; // 10 MB per KV chunk (well under 25 MB limit)
const MAX_APK_CHUNKS = 32;
const RELEASE_ID_RE = /^[a-f0-9]{12,64}$/;
const SHA256_RE = /^[a-f0-9]{64}$/;
const MEM_CACHE_TTL_MS = 60_000; // 60s in-memory cache per isolate
const KV_READ_CACHE_TTL_SEC = 60; // 60s edge cache on KV reads

const FORBIDDEN_SECRET_KEYS = new Set([
  "access_token",
  "refresh_token",
  "client_secret",
  "id_token",
  "authorization",
]);

const VOLATILE_KEYS = new Set([
  "generated_at",
  "last_refresh_at",
  "synced_at",
  "last_attempt_at",
  "last_fetched_at",
  "refresh_interval_sec",
]);

// Isolate-level cache to avoid redundant KV reads and skip unchanged KV writes.
let cachedQuotasRaw: string | null = null;
let cachedQuotasHash: string | null = null;
let cachedQuotasAt = 0;

let cachedAppMetaRaw: string | null = null;
let cachedAppMetaHash: string | null = null;
let cachedAppMetaAt = 0;

function apkChunkKey(releaseId: string, index: number): string {
  return `apk:blob:${releaseId}:${index}`;
}

function corsHeaders(extra: Record<string, string> = {}): Record<string, string> {
  return {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, PUT, OPTIONS",
    "Access-Control-Allow-Headers": "Authorization, Content-Type, If-None-Match",
    "Access-Control-Expose-Headers": "ETag, Retry-After",
    ...extra,
  };
}

function jsonResponse(body: unknown, status = 200, extraHeaders: Record<string, string> = {}): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      ...corsHeaders(extraHeaders),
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

function canonicalize(node: unknown): unknown {
  if (node === null || typeof node !== "object") {
    return node;
  }
  if (Array.isArray(node)) {
    return node.map(canonicalize);
  }
  const out: Record<string, unknown> = {};
  const keys = Object.keys(node as Record<string, unknown>).sort();
  for (const k of keys) {
    if (VOLATILE_KEYS.has(k)) continue;
    out[k] = canonicalize((node as Record<string, unknown>)[k]);
  }
  return out;
}

async function sha256Hex(input: string): Promise<string> {
  const buf = new TextEncoder().encode(input);
  const digest = await crypto.subtle.digest("SHA-256", buf);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

async function computeQuotasHash(parsed: Record<string, unknown>): Promise<string> {
  const accounts = Array.isArray(parsed.accounts) ? [...parsed.accounts] : [];
  accounts.sort((a, b) => {
    const ea = String((a as Record<string, unknown>)?.email || "").toLowerCase();
    const eb = String((b as Record<string, unknown>)?.email || "").toLowerCase();
    return ea.localeCompare(eb);
  });
  const normalized = canonicalize({ ...parsed, accounts });
  return sha256Hex(JSON.stringify(normalized));
}

function isQuotaLimitError(err: unknown): boolean {
  const msg = String(err || "").toLowerCase();
  return msg.includes("limit") || msg.includes("quota") || msg.includes("429") || msg.includes("too many");
}

function etagMatches(req: Request, etag: string): boolean {
  const inm = req.headers.get("If-None-Match");
  if (!inm) return false;
  const cleanTarget = etag.replace(/^W\//, "").replace(/^"|"$/g, "");
  return inm
    .split(",")
    .map((part) => part.trim().replace(/^W\//, "").replace(/^"|"$/g, ""))
    .some((candidate) => candidate === cleanTarget || candidate === "*");
}

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders() });
    }

    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, "") || "/";

    if (path === "/health" && request.method === "GET") {
      return jsonResponse({ ok: true, service: "antigravity-quota-sync", version: 3 });
    }

    if (path === "/v1/quotas") {
      if (request.method === "GET") {
        if (!isReadAuthorized(request, env)) {
          return jsonResponse({ error: "unauthorized" }, 401);
        }
        const now = Date.now();
        let raw = cachedQuotasRaw;
        let contentHash = cachedQuotasHash;

        if (!raw || now - cachedQuotasAt > MEM_CACHE_TTL_MS) {
          try {
            const res = await env.QUOTA_SYNC_KV.getWithMetadata<QuotaMeta>(KEY_QUOTAS, {
              type: "text",
              cacheTtl: KV_READ_CACHE_TTL_SEC,
            });
            if (!res.value) {
              return jsonResponse({ error: "not_found" }, 404);
            }
            raw = res.value;
            contentHash = res.metadata?.contentHash || (await sha256Hex(raw));
            cachedQuotasRaw = raw;
            cachedQuotasHash = contentHash;
            cachedQuotasAt = now;
          } catch (err) {
            if (isQuotaLimitError(err)) {
              if (cachedQuotasRaw) {
                const fallbackTag = cachedQuotasHash ? `"${cachedQuotasHash.slice(0, 24)}"` : undefined;
                return new Response(cachedQuotasRaw, {
                  status: 200,
                  headers: {
                    "Content-Type": "application/json; charset=utf-8",
                    "Cache-Control": "private, max-age=300",
                    ...(fallbackTag ? { ETag: fallbackTag } : {}),
                    ...corsHeaders(),
                  },
                });
              }
              return jsonResponse({ error: "kv_rate_limited" }, 429, { "Retry-After": "3600" });
            }
            throw err;
          }
        }

        const etag = contentHash ? `"${contentHash.slice(0, 24)}"` : undefined;
        if (etag && etagMatches(request, etag)) {
          return new Response(null, {
            status: 304,
            headers: {
              ETag: etag,
              "Cache-Control": "private, max-age=60",
              ...corsHeaders(),
            },
          });
        }

        return new Response(raw, {
          status: 200,
          headers: {
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": "private, max-age=60",
            ...(etag ? { ETag: etag } : {}),
            ...corsHeaders(),
          },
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

        const forceWrite = url.searchParams.get("force") === "1";
        const contentHash = await computeQuotasHash(parsed);

        if (!forceWrite) {
          let existingHash = cachedQuotasHash;
          if (!existingHash) {
            try {
              const cur = await env.QUOTA_SYNC_KV.getWithMetadata<QuotaMeta>(KEY_QUOTAS, {
                type: "text",
                cacheTtl: KV_READ_CACHE_TTL_SEC,
              });
              existingHash = cur.metadata?.contentHash || null;
              if (cur.value) {
                cachedQuotasRaw = cur.value;
                cachedQuotasHash = existingHash;
                cachedQuotasAt = Date.now();
              }
            } catch (err) {
              if (isQuotaLimitError(err)) {
                return jsonResponse({ error: "kv_rate_limited" }, 429, { "Retry-After": "3600" });
              }
            }
          }
          if (existingHash && existingHash === contentHash) {
            return jsonResponse(
              {
                ok: true,
                skipped: true,
                reason: "unchanged",
                content_hash: contentHash.slice(0, 24),
                accounts: parsed.accounts.length,
              },
              200,
              { ETag: `"${contentHash.slice(0, 24)}"` }
            );
          }
        }

        const syncedAt = new Date().toISOString();
        const stored = JSON.stringify({
          ...parsed,
          synced_at: syncedAt,
          content_hash: contentHash.slice(0, 24),
        });
        try {
          await env.QUOTA_SYNC_KV.put(KEY_QUOTAS, stored, {
            metadata: { contentHash, syncedAt },
          });
        } catch (err) {
          if (isQuotaLimitError(err)) {
            return jsonResponse({ error: "kv_rate_limited" }, 429, { "Retry-After": "3600" });
          }
          throw err;
        }
        cachedQuotasRaw = stored;
        cachedQuotasHash = contentHash;
        cachedQuotasAt = Date.now();
        return jsonResponse(
          {
            ok: true,
            skipped: false,
            bytes: stored.length,
            accounts: parsed.accounts.length,
            content_hash: contentHash.slice(0, 24),
            synced_at: syncedAt,
          },
          200,
          { ETag: `"${contentHash.slice(0, 24)}"` }
        );
      }
      return jsonResponse({ error: "method_not_allowed" }, 405);
    }

    if (path === "/v1/vault") {
      if (request.method === "GET") {
        if (!isReadAuthorized(request, env)) {
          return jsonResponse({ error: "unauthorized" }, 401);
        }
        const raw = await env.QUOTA_SYNC_KV.get(KEY_VAULT, { cacheTtl: KV_READ_CACHE_TTL_SEC });
        if (!raw) {
          return jsonResponse({ error: "not_found" }, 404);
        }
        return new Response(raw, {
          status: 200,
          headers: {
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": "no-store",
            ...corsHeaders(),
          },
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
        const vaultHash = await sha256Hex(`${parsed.salt_b64}:${parsed.nonce_b64}:${parsed.ciphertext_b64}`);
        const cur = await env.QUOTA_SYNC_KV.getWithMetadata<QuotaMeta>(KEY_VAULT, {
          type: "text",
          cacheTtl: KV_READ_CACHE_TTL_SEC,
        });
        if (cur.metadata?.contentHash === vaultHash) {
          return jsonResponse({ ok: true, skipped: true, reason: "unchanged" });
        }
        await env.QUOTA_SYNC_KV.put(KEY_VAULT, JSON.stringify(parsed), {
          metadata: { contentHash: vaultHash, syncedAt: new Date().toISOString() },
        });
        return jsonResponse({ ok: true, skipped: false, bytes: text.length });
      }
      return jsonResponse({ error: "method_not_allowed" }, 405);
    }

    if (path === "/v1/app/latest" && request.method === "GET") {
      if (!isReadAuthorized(request, env)) {
        return jsonResponse({ error: "unauthorized" }, 401);
      }
      const now = Date.now();
      let raw = cachedAppMetaRaw;
      let contentHash = cachedAppMetaHash;
      if (!raw || now - cachedAppMetaAt > MEM_CACHE_TTL_MS) {
        try {
          const res = await env.QUOTA_SYNC_KV.getWithMetadata<QuotaMeta>(KEY_APP_META, {
            type: "text",
            cacheTtl: KV_READ_CACHE_TTL_SEC,
          });
          if (!res.value) {
            return jsonResponse({ error: "not_found" }, 404);
          }
          raw = res.value;
          contentHash = res.metadata?.contentHash || (await sha256Hex(raw));
          cachedAppMetaRaw = raw;
          cachedAppMetaHash = contentHash;
          cachedAppMetaAt = now;
        } catch (err) {
          if (isQuotaLimitError(err)) {
            if (cachedAppMetaRaw) {
              return new Response(cachedAppMetaRaw, {
                status: 200,
                headers: {
                  "Content-Type": "application/json; charset=utf-8",
                  "Cache-Control": "private, max-age=300",
                  ...(cachedAppMetaHash ? { ETag: `"${cachedAppMetaHash.slice(0, 24)}"` } : {}),
                  ...corsHeaders(),
                },
              });
            }
            return jsonResponse({ error: "kv_rate_limited" }, 429, { "Retry-After": "3600" });
          }
          throw err;
        }
      }
      const etag = contentHash ? `"${contentHash.slice(0, 24)}"` : undefined;
      if (etag && etagMatches(request, etag)) {
        return new Response(null, {
          status: 304,
          headers: {
            ETag: etag,
            "Cache-Control": "private, max-age=60",
            ...corsHeaders(),
          },
        });
      }
      return new Response(raw, {
        status: 200,
        headers: {
          "Content-Type": "application/json; charset=utf-8",
          "Cache-Control": "private, max-age=60",
          ...(etag ? { ETag: etag } : {}),
          ...corsHeaders(),
        },
      });
    }

    if (path === "/v1/app/apk/meta" && request.method === "PUT") {
      if (!isWriteAuthorized(request, env)) {
        return jsonResponse({ error: "unauthorized" }, 401);
      }
      let parsed: Record<string, unknown>;
      try {
        parsed = (await request.json()) as Record<string, unknown>;
      } catch {
        return jsonResponse({ error: "invalid_json" }, 400);
      }
      const version = String(parsed.version || "").trim();
      const versionCode = Number(parsed.version_code);
      const releaseId = String(parsed.release_id || "").trim().toLowerCase();
      const size = Number(parsed.size);
      const sha256 = String(parsed.sha256 || "").trim().toLowerCase();
      const chunks = Number(parsed.chunks);
      const chunkSize = Number(parsed.chunk_size);
      const abi = String(parsed.abi || "universal").trim().slice(0, 32);
      const notes = String(parsed.notes || "").trim().slice(0, 2000);

      if (
        !version ||
        !Number.isInteger(versionCode) ||
        versionCode < 1 ||
        !RELEASE_ID_RE.test(releaseId) ||
        !SHA256_RE.test(sha256) ||
        !Number.isInteger(size) ||
        size < 1024 ||
        !Number.isInteger(chunks) ||
        chunks < 1 ||
        chunks > MAX_APK_CHUNKS ||
        !Number.isInteger(chunkSize) ||
        chunkSize < 1024 ||
        chunkSize > MAX_APK_CHUNK_BYTES
      ) {
        return jsonResponse({ error: "invalid_app_meta" }, 400);
      }

      let prevReleaseId: string | null = null;
      let prevChunks = 0;
      try {
        const prevRaw = await env.QUOTA_SYNC_KV.get(KEY_APP_META, { type: "text" });
        if (prevRaw) {
          const prev = JSON.parse(prevRaw) as Record<string, unknown>;
          const pr = String(prev.release_id || "").toLowerCase();
          if (RELEASE_ID_RE.test(pr) && pr !== releaseId) {
            prevReleaseId = pr;
            prevChunks = Math.min(MAX_APK_CHUNKS, Math.max(0, Number(prev.chunks) || 0));
          }
        }
      } catch {
        // Ignore previous meta parsing failures.
      }

      const publishedAt = new Date().toISOString();
      const metaObj = {
        version,
        version_code: versionCode,
        release_id: releaseId,
        abi,
        size,
        sha256,
        chunks,
        chunk_size: chunkSize,
        notes,
        published_at: publishedAt,
        content_type: "application/vnd.android.package-archive",
      };
      const metaRaw = JSON.stringify(metaObj);
      const contentHash = await sha256Hex(metaRaw);
      await env.QUOTA_SYNC_KV.put(KEY_APP_META, metaRaw, {
        metadata: { contentHash, syncedAt: publishedAt },
      });
      cachedAppMetaRaw = metaRaw;
      cachedAppMetaHash = contentHash;
      cachedAppMetaAt = Date.now();

      if (prevReleaseId && prevChunks > 0) {
        const cleanupRel = prevReleaseId;
        const cleanupCnt = prevChunks;
        ctx.waitUntil(
          Promise.allSettled(
            Array.from({ length: cleanupCnt }, (_, i) =>
              env.QUOTA_SYNC_KV.delete(apkChunkKey(cleanupRel, i))
            )
          )
        );
      }

      return jsonResponse({ ok: true, ...metaObj }, 200, {
        ETag: `"${contentHash.slice(0, 24)}"`,
      });
    }

    const chunkMatch = path.match(/^\/v1\/app\/apk\/chunk\/(\d+)$/);
    if (chunkMatch) {
      const idx = Number(chunkMatch[1]);
      const releaseId = String(url.searchParams.get("release") || "").trim().toLowerCase();
      if (!Number.isInteger(idx) || idx < 0 || idx >= MAX_APK_CHUNKS || !RELEASE_ID_RE.test(releaseId)) {
        return jsonResponse({ error: "invalid_chunk_params" }, 400);
      }
      const key = apkChunkKey(releaseId, idx);

      if (request.method === "PUT") {
        if (!isWriteAuthorized(request, env)) {
          return jsonResponse({ error: "unauthorized" }, 401);
        }
        const buf = await request.arrayBuffer();
        if (buf.byteLength === 0 || buf.byteLength > MAX_APK_CHUNK_BYTES) {
          return jsonResponse({ error: "invalid_chunk_size" }, 413);
        }
        await env.QUOTA_SYNC_KV.put(key, buf, {
          metadata: { releaseId, index: idx, size: buf.byteLength },
        });
        return jsonResponse({ ok: true, release_id: releaseId, index: idx, bytes: buf.byteLength });
      }

      if (request.method === "GET") {
        if (!isReadAuthorized(request, env)) {
          return jsonResponse({ error: "unauthorized" }, 401);
        }
        try {
          const data = await env.QUOTA_SYNC_KV.get(key, {
            type: "arrayBuffer",
            cacheTtl: 3600,
          });
          if (!data) {
            return jsonResponse({ error: "chunk_not_found" }, 404);
          }
          return new Response(data, {
            status: 200,
            headers: {
              "Content-Type": "application/octet-stream",
              "Content-Length": String(data.byteLength),
              "Cache-Control": "private, max-age=86400",
              ...corsHeaders(),
            },
          });
        } catch (err) {
          if (isQuotaLimitError(err)) {
            return jsonResponse({ error: "kv_rate_limited" }, 429, { "Retry-After": "3600" });
          }
          throw err;
        }
      }
      return jsonResponse({ error: "method_not_allowed" }, 405);
    }

    return jsonResponse({ error: "not_found" }, 404);
  },
};
