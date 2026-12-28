#!/usr/bin/env python3
"""Publica um APK Android no canal OTA protegido do Cloudflare Worker (KV chunked).

Le sync_url e sync_write_token de ~/.config/antigravity-quota-monitor/settings.json
sem jamais imprimir tokens.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ag_quota import constants  # noqa: E402


def _http_put(url: str, token: str, body: bytes, content_type: str) -> dict:
    req = urllib.request.Request(
        url,
        data=body,
        method="PUT",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": content_type,
            "User-Agent": f"{constants.APP_ID}/ota-publisher",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise SystemExit(f"HTTP {exc.code} em {url.split('?')[0]}: {detail}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Publica APK OTA no Worker Cloudflare.")
    parser.add_argument("--apk", required=True, help="Caminho do arquivo .apk release")
    parser.add_argument("--version", required=True, help="versionName (ex.: 1.6.0)")
    parser.add_argument("--version-code", required=True, type=int, help="versionCode inteiro (ex.: 8)")
    parser.add_argument("--abi", default="universal", help="ABI do APK (universal, arm64-v8a)")
    parser.add_argument("--notes", default="", help="Notas curtas da release")
    parser.add_argument("--chunk-mb", default=8, type=int, help="Tamanho de cada chunk em MB (max 10)")
    args = parser.parse_args()

    apk_path = Path(args.apk).expanduser().resolve()
    if not apk_path.is_file():
        raise SystemExit(f"APK nao encontrado: {apk_path}")

    settings_path = constants.settings_file()
    if not settings_path.is_file():
        raise SystemExit(f"settings.json nao encontrado: {settings_path}")
    cfg = json.loads(settings_path.read_text(encoding="utf-8"))
    base_url = str(cfg.get("sync_url") or "").strip().rstrip("/")
    write_tok = str(cfg.get("sync_write_token") or "").strip()
    if not base_url or not write_tok:
        raise SystemExit("sync_url ou sync_write_token ausentes em settings.json.")

    data = apk_path.read_bytes()
    size = len(data)
    sha256_hex = hashlib.sha256(data).hexdigest()
    release_id = sha256_hex[:12]
    chunk_size = max(1, min(10, args.chunk_mb)) * 1024 * 1024
    chunks = math.ceil(size / chunk_size)

    print(f"Publicando v{args.version} (code {args.version_code}, {args.abi}): {size / (1024*1024):.1f} MB em {chunks} chunks (sha256 {release_id}...)")
    for i in range(chunks):
        part = data[i * chunk_size : (i + 1) * chunk_size]
        _http_put(
            f"{base_url}/v1/app/apk/chunk/{i}?release={release_id}",
            write_tok,
            part,
            "application/octet-stream",
        )
        print(f"  chunk {i+1}/{chunks} OK ({len(part) / (1024*1024):.2f} MB)")

    meta_payload = json.dumps(
        {
            "version": args.version.strip().lstrip("vV"),
            "version_code": args.version_code,
            "release_id": release_id,
            "abi": args.abi,
            "size": size,
            "sha256": sha256_hex,
            "chunks": chunks,
            "chunk_size": chunk_size,
            "notes": args.notes.strip(),
        }
    ).encode("utf-8")
    res = _http_put(f"{base_url}/v1/app/apk/meta", write_tok, meta_payload, "application/json")
    print(f"OTA PUBLICADA: v{res.get('version')} (code {res.get('version_code')}, release {release_id})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
