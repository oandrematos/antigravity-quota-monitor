"""Testes unitários do núcleo de cotas, segurança, OAuth e exportação quotas.json."""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ag_quota import cloudcode, oauth, security, store, updater  # noqa: E402


class TestSecurity(unittest.TestCase):
    def test_redact_secrets(self) -> None:
        raw = (
            "Authorization: Bearer ya29.a0AfH6SM_EXAMPLE_TOKEN "
            'refresh_token="1//0gFAKE_REFRESH" client_secret=GOCSPX-1234567890123456789012345678 '
            "code=4/0A-sample-code"
        )
        out = security.redact_secrets(raw)
        self.assertNotIn("ya29.", out)
        self.assertNotIn("1//0gFAKE", out)
        self.assertNotIn("GOCSPX-", out)
        self.assertNotIn("4/0A-sample-code", out)
        self.assertIn("<redacted>", out)

    def test_write_json_atomic_chmod_600(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sub" / "secret.json"
            security.write_json_atomic(p, {"ok": True}, mode=0o600)
            self.assertTrue(p.exists())
            mode = stat.S_IMODE(p.stat().st_mode)
            self.assertEqual(mode, 0o600)
            dir_mode = stat.S_IMODE(p.parent.stat().st_mode)
            self.assertEqual(dir_mode, 0o700)
            self.assertEqual(json.loads(p.read_text(encoding="utf-8")), {"ok": True})


class TestCloudCodeParser(unittest.TestCase):
    def test_parse_quota_summary_with_argon(self) -> None:
        payload = {
            "groups": [
                {
                    "displayName": "Gemini Models",
                    "buckets": [
                        {"bucketId": "gemini-5h", "window": "5h", "remainingFraction": 0.725, "resetTime": "2026-12-23T18:00:00Z"},
                        {"bucketId": "gemini-weekly", "window": "weekly", "remainingFraction": 0.4, "resetTime": "2026-12-28T00:00:00Z"},
                        {"bucketId": "gemini-argon-wtu-weekly", "window": "weekly", "remainingFraction": 0.9, "resetTime": "2026-12-28T00:00:00Z"},
                    ],
                },
                {
                    "displayName": "Claude and GPT models",
                    "buckets": [
                        {"bucketId": "3p-5h", "window": "5h", "remainingFraction": 0.15, "resetTime": "2026-12-23T17:30:00Z"},
                        {"bucketId": "3p-weekly", "window": "weekly", "remainingFraction": 0.55, "resetTime": "2026-12-29T00:00:00Z"},
                        # Bucket sem remainingFraction deve ser ignorado com segurança.
                        {"bucketId": "3p-unknown", "window": "5h"},
                    ],
                },
            ]
        }
        groups = cloudcode.parse_quota_summary(payload)
        self.assertEqual(groups["gemini"]["window_5h"]["remaining_pct"], 72.5)
        self.assertEqual(groups["gemini"]["window_weekly"]["remaining_pct"], 40.0)
        self.assertEqual(groups["gemini"]["argon_weekly"]["remaining_pct"], 90.0)
        self.assertEqual(groups["claude_gpt"]["window_5h"]["remaining_pct"], 15.0)
        self.assertEqual(groups["claude_gpt"]["window_weekly"]["remaining_pct"], 55.0)

    def test_parse_available_models_filters_internal_and_builds_fallback(self) -> None:
        payload = {
            "tabModelIds": ["chat_20706"],
            "defaultAgentModelId": "gemini-2.5-pro",
            "models": {
                "chat_20706": {"displayName": "Tab Internal", "quotaInfo": {"remainingFraction": 1}},
                "gemini-2.5-flash-image": {"displayName": "Image", "quotaInfo": {"remainingFraction": 1}},
                "no_display": {"quotaInfo": {"remainingFraction": 1}},
                "gemini-2.5-pro": {"displayName": "Gemini 2.5 Pro", "modelProvider": "MODEL_PROVIDER_GOOGLE", "quotaInfo": {"remainingFraction": 0.8}},
                "gemini-2.5-flash": {"displayName": "Gemini 2.5 Flash", "modelProvider": "MODEL_PROVIDER_GOOGLE", "quotaInfo": {"remainingFraction": 0.5}},
                "claude-sonnet-4-6": {"displayName": "Claude Sonnet 4.6", "modelProvider": "MODEL_PROVIDER_ANTHROPIC", "quotaInfo": {"remainingFraction": 0.3}},
            },
        }
        models, groups = cloudcode.parse_available_models(payload)
        ids = {m["model_id"] for m in models}
        self.assertEqual(ids, {"gemini-2.5-pro", "gemini-2.5-flash", "claude-sonnet-4-6"})
        self.assertEqual(groups["gemini"]["window_5h"]["remaining_pct"], 50.0)
        self.assertEqual(groups["claude_gpt"]["window_5h"]["remaining_pct"], 30.0)

    def test_fetch_account_quota_fallback_on_403_license(self) -> None:
        def fake_call(path, _token, _payload, _ua):
            if path == cloudcode.constants.PATH_LOAD_CODE_ASSIST:
                return ({"allowedTiers": [{"id": "standard-tier", "name": "Antigravity", "isDefault": True}]}, "https://daily-cloudcode-pa.googleapis.com")
            if path == cloudcode.constants.PATH_QUOTA_SUMMARY:
                raise cloudcode.CloudCodeError("no license", status_kind="no_quota", code="forbidden_license", http_status=403)
            if path == cloudcode.constants.PATH_AVAILABLE_MODELS:
                return (
                    {"models": {"gemini-2.5-pro": {"displayName": "Gemini 2.5 Pro", "modelProvider": "MODEL_PROVIDER_GOOGLE", "quotaInfo": {"remainingFraction": 0.9}}}},
                    "https://daily-cloudcode-pa.googleapis.com",
                )
            raise AssertionError(path)

        with mock.patch.object(cloudcode, "_call_with_host_fallback", side_effect=fake_call):
            res = cloudcode.fetch_account_quota("ya29.fake")
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["source"], "fetchAvailableModels")
        self.assertEqual(res["groups"]["gemini"]["window_5h"]["remaining_pct"], 90.0)

    def test_fetch_account_quota_empty_summary_is_authoritative(self) -> None:
        def fake_call(path, _token, _payload, _ua):
            if path == cloudcode.constants.PATH_LOAD_CODE_ASSIST:
                return ({"currentTier": {"id": "free-tier", "name": "Free"}}, "https://daily-cloudcode-pa.googleapis.com")
            if path == cloudcode.constants.PATH_QUOTA_SUMMARY:
                return ({"groups": []}, "https://daily-cloudcode-pa.googleapis.com")
            if path == cloudcode.constants.PATH_AVAILABLE_MODELS:
                return ({"models": {"gemini-2.5-pro": {"displayName": "Gemini 2.5 Pro", "quotaInfo": {"remainingFraction": 1.0}}}}, "https://daily-cloudcode-pa.googleapis.com")
            raise AssertionError(path)

        with mock.patch.object(cloudcode, "_call_with_host_fallback", side_effect=fake_call):
            res = cloudcode.fetch_account_quota("ya29.fake")
        self.assertEqual(res["status"], "no_quota")
        self.assertEqual(res["source"], "retrieveUserQuotaSummary")


class TestStoreAndExport25Accounts(unittest.TestCase):
    def test_25_accounts_export_no_secrets_and_stale_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            st = store.AccountStore(
                accounts_path=base / "cfg" / "accounts.json",
                settings_path=base / "cfg" / "settings.json",
                export_path=base / "data" / "quotas.json",
            )
            for i in range(1, 26):
                email = f"user{i:02d}@example.com"
                st.upsert_account(
                    email=email,
                    access_token=f"ya29.SECRET_{i}",
                    refresh_token=f"1//REFRESH_{i}",
                    expires_at=9999999999.0,
                )
                if i == 5:
                    st.record_quota_result(email, {"status": "needs_relogin", "error_code": "invalid_grant", "error_message": "relogar"})
                elif i == 10:
                    st.record_quota_result(email, {"status": "no_quota", "error_code": "empty_groups", "error_message": "sem cota"})
                else:
                    pct = 100.0 if i == 22 else float((i * 3) % 95)
                    st.record_quota_result(
                        email,
                        {
                            "status": "ok",
                            "plan_name": "Pro",
                            "tier": "g1-pro-tier",
                            "source": "retrieveUserQuotaSummary",
                            "groups": {
                                "gemini": {
                                    "window_5h": {"bucket_id": "gemini-5h", "remaining_fraction": pct / 100, "remaining_pct": pct, "reset_time": "2026-12-23T20:00:00Z"},
                                    "window_weekly": {"bucket_id": "gemini-weekly", "remaining_fraction": pct / 100, "remaining_pct": pct, "reset_time": "2026-12-29T00:00:00Z"},
                                },
                                "claude_gpt": {
                                    "window_5h": {"bucket_id": "3p-5h", "remaining_fraction": pct / 100, "remaining_pct": pct, "reset_time": "2026-12-23T20:00:00Z"},
                                },
                            },
                        },
                    )
            # Simula falha de rede na conta 22 — último dado válido precisa permanecer como stale!
            st.record_quota_result("user22@example.com", {"status": "network_error", "error_code": "network_error", "error_message": "offline"})
            exported = st.export_quotas()
            raw_export = st.export_path.read_text(encoding="utf-8")

            self.assertEqual(exported["summary"]["total"], 25)
            self.assertEqual(exported["summary"]["needs_relogin"], 1)
            self.assertEqual(exported["summary"]["no_quota"], 1)
            self.assertEqual(exported["summary"]["stale"], 1)
            # Permissões 600 em ambos os arquivos!
            self.assertEqual(stat.S_IMODE(st.accounts_path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(st.export_path.stat().st_mode), 0o600)
            # Zero vazamento de tokens no quotas.json!
            self.assertNotIn("ya29.SECRET", raw_export)
            self.assertNotIn("1//REFRESH", raw_export)
            self.assertNotIn("refresh_token", raw_export)
            self.assertNotIn("access_token", raw_export)
            # Conta 22 mantém grupos antigos marcados como is_stale=True.
            acc22 = next(a for a in exported["accounts"] if a["email"] == "user22@example.com")
            self.assertTrue(acc22["is_stale"])
            self.assertEqual(acc22["groups"]["gemini"]["window_5h"]["remaining_pct"], 100.0)
            # A conta marcada como is_best deve existir e estar no topo em best_quota.
            self.assertTrue(exported["accounts"][0]["is_best"])
            self.assertEqual(exported["best_account"], exported["accounts"][0]["email"])


class TestOAuthPKCE(unittest.TestCase):
    def test_pkce_s256_format(self) -> None:
        v, c = oauth.build_pkce_pair()
        self.assertGreaterEqual(len(v), 43)
        self.assertGreaterEqual(len(c), 43)
        self.assertNotIn("=", v)
        self.assertNotIn("=", c)
        self.assertNotEqual(v, c)

    def test_parse_iso_go_nanos(self) -> None:
        ts = store.parse_iso_timestamp("2026-12-22T16:25:11.589549626-03:00")
        self.assertIsNotNone(ts)
        self.assertGreater(ts or 0, 1_700_000_000)

    def test_error_classification_401_429_network(self) -> None:
        cases = [
            ("needs_relogin", "unauthenticated", 401),
            ("rate_limited", "rate_limited", 429),
            ("network_error", "network_error", None),
        ]
        for expected_status, code, http_status in cases:
            err = cloudcode.CloudCodeError("msg", status_kind=expected_status, code=code, http_status=http_status, retry_after_sec=90)
            with mock.patch.object(cloudcode, "_call_with_host_fallback", side_effect=err):
                res = cloudcode.fetch_account_quota("ya29.fake")
            self.assertEqual(res["status"], expected_status)
            self.assertEqual(res["error_code"], code)

    def test_loopback_oauth_flow_mocked(self) -> None:
        import threading
        import urllib.parse
        import urllib.request

        captured = {}

        def fake_open(url: str, new: int = 1) -> bool:
            parsed = urllib.parse.urlparse(url)
            qs = urllib.parse.parse_qs(parsed.query)
            captured["redirect_uri"] = qs["redirect_uri"][0]
            captured["state"] = qs["state"][0]
            captured["challenge"] = qs["code_challenge"][0]

            def _callback() -> None:
                cb = f"{captured['redirect_uri']}?code=test_code_123&state={captured['state']}"
                with urllib.request.urlopen(cb, timeout=5) as resp:
                    captured["cb_status"] = resp.status

            threading.Thread(target=_callback, daemon=True).start()
            return True

        fake_tok = {
            "access_token": "ya29.mock_access",
            "refresh_token": "1//mock_refresh",
            "expires_at": 9999999999.0,
            "oauth_client_id": "mock.apps.googleusercontent.com",
        }
        with (
            mock.patch.object(oauth, "resolve_oauth_client", return_value=("mock.apps.googleusercontent.com", "mock_sec")),
            mock.patch.object(oauth.webbrowser, "open", side_effect=fake_open),
            mock.patch.object(oauth, "exchange_code_for_tokens", return_value=fake_tok),
            mock.patch.object(oauth, "fetch_userinfo_email", return_value="teste@example.com"),
        ):
            res = oauth.start_oauth_flow(open_browser=True, timeout_sec=10)

        self.assertEqual(captured.get("cb_status"), 200)
        self.assertEqual(res["email"], "teste@example.com")
        self.assertEqual(res["source"], "oauth")


class TestUpdater(unittest.TestCase):
    def test_semver_comparison(self) -> None:
        self.assertTrue(updater.is_newer_version("v1.2.0", "1.1.0"))
        self.assertTrue(updater.is_newer_version("1.1.1", "1.1.0"))
        self.assertTrue(updater.is_newer_version("1.1.0", "1.1.0-beta"))
        self.assertFalse(updater.is_newer_version("1.1.0", "1.1.0"))
        self.assertFalse(updater.is_newer_version("v1.0.9", "1.1.0"))

    def test_parse_sha256sums(self) -> None:
        digest = "a" * 64
        txt = f"{digest}  antigravity-quota-monitor_1.2.0_all.deb\n"
        self.assertEqual(
            updater.parse_expected_sha256(txt, "antigravity-quota-monitor_1.2.0_all.deb"),
            digest,
        )
        self.assertIsNone(updater.parse_expected_sha256(txt, "other.deb"))

    def test_build_release_info(self) -> None:
        data = {
            "tag_name": "v1.2.0",
            "name": "v1.2.0",
            "body": "Notas",
            "html_url": "https://github.com/oandrematos/antigravity-quota-monitor/releases/tag/v1.2.0",
            "published_at": "2026-12-23T18:00:00Z",
            "assets": [
                {
                    "name": "antigravity-quota-monitor_1.2.0_all.deb",
                    "browser_download_url": "https://example.com/app.deb",
                    "size": 90000,
                },
                {
                    "name": "SHA256SUMS.txt",
                    "browser_download_url": "https://example.com/SHA256SUMS.txt",
                    "size": 120,
                },
            ],
        }
        info = updater._build_release_info(data, "1.1.0", "github_api")
        self.assertTrue(info.has_update)
        self.assertEqual(info.version, "1.2.0")
        self.assertEqual(info.deb_name, "antigravity-quota-monitor_1.2.0_all.deb")
        self.assertIsNotNone(info.checksums_url)

    def test_sort_by_reset_5h_and_weekly(self) -> None:
        items = [
            {
                "email": "a@example.com",
                "best_score": 80.0,
                "groups": {
                    "gemini": {
                        "window_5h": {"reset_time": "2099-01-01T05:00:00Z"},
                        "window_weekly": {"reset_time": "2099-01-02T00:00:00Z"},
                    }
                },
            },
            {
                "email": "b@example.com",
                "best_score": 60.0,
                "groups": {
                    "gemini": {
                        "window_5h": {"reset_time": "2099-01-01T01:00:00Z"},
                        "window_weekly": {"reset_time": "2099-01-08T00:00:00Z"},
                    }
                },
            },
        ]
        by_5h = store.sort_account_snapshots(items, "reset_5h")
        self.assertEqual([x["email"] for x in by_5h], ["b@example.com", "a@example.com"])
        by_wk = store.sort_account_snapshots(items, "reset_weekly")
        self.assertEqual([x["email"] for x in by_wk], ["a@example.com", "b@example.com"])

    def test_sort_weekly_ignores_claude_reset(self):
        items = [
            {
                "email": "claude_sooner@example.com",
                "provider": "google",
                "best_score": 90.0,
                "groups": {
                    "gemini": {"window_weekly": {"reset_time": "2099-01-08T00:00:00Z"}},
                    "claude_gpt": {"window_weekly": {"reset_time": "2099-01-01T12:00:00Z"}},
                },
            },
            {
                "email": "gemini_sooner@example.com",
                "provider": "google",
                "best_score": 50.0,
                "groups": {
                    "gemini": {"window_weekly": {"reset_time": "2099-01-02T00:00:00Z"}},
                    "claude_gpt": {"window_weekly": {"reset_time": "2099-01-10T00:00:00Z"}},
                },
            },
        ]
        by_wk = store.sort_account_snapshots(items, "reset_weekly")
        self.assertEqual([x["email"] for x in by_wk], ["gemini_sooner@example.com", "claude_sooner@example.com"])


class TestV12CodexVaultAndMeta(unittest.TestCase):
    def test_parse_codex_usage_real_schema(self):
        from ag_quota import codex

        payload = {
            "email": "Dev@Example.com",
            "account_id": "acct-123",
            "plan_type": "plus",
            "rate_limit": {
                "allowed": True,
                "limit_reached": False,
                "primary_window": {
                    "used_percent": 7,
                    "limit_window_seconds": 18000,
                    "reset_after_seconds": 15000,
                    "reset_at": 1798064028,
                },
                "secondary_window": {
                    "used_percent": 20,
                    "limit_window_seconds": 604800,
                    "reset_after_seconds": 380000,
                    "reset_at": 1798431750,
                },
            },
            "model_usage": {"gpt-6-astra": {"available": True, "available_at": None}},
        }
        res = codex.parse_codex_usage(payload)
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["email"], "dev@example.com")
        self.assertEqual(res["plan_name"], "ChatGPT Plus")
        cg = res["groups"]["codex"]
        self.assertEqual(cg["window_5h"]["remaining_pct"], 93.0)
        self.assertEqual(cg["window_weekly"]["remaining_pct"], 80.0)
        self.assertGreaterEqual(len(res["models"]), 1)

    def test_vault_roundtrip_and_tamper_detection(self):
        from ag_quota import vault

        records = [
            {
                "email": "owner@example.com",
                "label": "Principal",
                "provider": "google",
                "source": "oauth",
                "access_token": "ya29.FAKE_TOKEN_ABC",
                "refresh_token": "1//0gFAKE_REFRESH_XYZ",
                "is_trial": True,
                "trial_ends_at": "2027-01-15",
                "family_role": "owner",
                "family_group": "Grupo 01",
            }
        ]
        blob = vault.export_vault_bytes(records, "senha-segura-123")
        raw_txt = blob.decode("utf-8")
        self.assertNotIn("ya29.FAKE_TOKEN_ABC", raw_txt)
        self.assertNotIn("1//0gFAKE_REFRESH_XYZ", raw_txt)
        self.assertNotIn("owner@example.com", raw_txt)

        decoded = vault.import_vault_bytes(blob, "senha-segura-123")
        self.assertEqual(len(decoded["accounts"]), 1)
        a = decoded["accounts"][0]
        self.assertEqual(a["access_token"], "ya29.FAKE_TOKEN_ABC")
        self.assertTrue(a["is_trial"])
        self.assertEqual(a["family_role"], "owner")
        self.assertEqual(a["family_group"], "Grupo 01")

        with self.assertRaises(vault.VaultError):
            vault.import_vault_bytes(blob, "senha-errada")

        import json
        env = json.loads(raw_txt)
        env["ciphertext_b64"] = "AAAA" + env["ciphertext_b64"][4:]
        with self.assertRaises(vault.VaultError):
            vault.import_vault_bytes(json.dumps(env).encode("utf-8"), "senha-segura-123")

    def test_store_meta_active_local_and_codex_not_best_google(self):
        from datetime import date, timedelta

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            st = store.AccountStore(t / "accounts.json", t / "settings.json", t / "quotas.json")
            end_str = (date.today() + timedelta(days=5)).isoformat()
            st.upsert_account("g@example.com", "at1", "rt1", 9999999999, provider="google", source="oauth")
            st.record_quota_result("g@example.com", {
                "status": "ok",
                "plan_name": "Google AI Pro",
                "groups": {"gemini": {"window_5h": {"remaining_pct": 80.0}}},
            })
            st.set_account_meta("g@example.com", is_trial=True, trial_ends_at=end_str, family_role="member", family_group="Casa")

            st.upsert_account("c@example.com", "at2", "rt2", 9999999999, provider="codex", source="codex_local")
            st.record_quota_result("c@example.com", {
                "status": "ok",
                "plan_name": "ChatGPT Plus",
                "groups": {"codex": {"window_5h": {"remaining_pct": 100.0}}},
            })
            st.set_active_local({"antigravity": "g@example.com", "codex": "c@example.com"})

            exp = st.build_public_export()
            self.assertEqual(exp["best_account"], "g@example.com")
            by_em = {a["email"]: a for a in exp["accounts"]}
            self.assertTrue(by_em["g@example.com"]["is_active_local"])
            self.assertEqual(by_em["g@example.com"]["trial_days_left"], 5)
            self.assertEqual(by_em["g@example.com"]["family_role"], "member")
            self.assertEqual(by_em["g@example.com"]["family_group"], "Casa")
            self.assertTrue(by_em["c@example.com"]["is_active_local"])
            self.assertEqual(by_em["c@example.com"]["provider"], "codex")

    def test_codex_jwt_email_extraction(self):
        import base64, json
        from ag_quota import codex

        hdr = base64.urlsafe_b64encode(b'{"alg":"RS256"}').rstrip(b"=").decode()
        pay = base64.urlsafe_b64encode(json.dumps({"email": "Codex@Example.com"}).encode()).rstrip(b"=").decode()
        em = codex.extract_email_from_codex_tokens({"id_token": f"{hdr}.{pay}.sig"})
        self.assertEqual(em, "codex@example.com")

    def test_parse_available_models_uses_agent_sorts_and_deduplicates(self):
        payload = {
            "agentModelSorts": [
                {
                    "displayName": "Recommended",
                    "groups": [
                        {"modelIds": ["gemini-4-neon-high", "gemini-helium-high", "claude-sonnet-5-5-low"]}
                    ],
                }
            ],
            "commandModelIds": ["gemini-3-flash"],
            "mqueryModelIds": ["gemini-3.5-flash-lite"],
            "models": {
                "gemini-2.5-flash": {"displayName": "Gemini 3.5 Flash Lite", "quotaInfo": {"remainingFraction": 1.0}},
                "gemini-2.5-flash-lite": {"displayName": "Gemini 3.5 Flash Lite", "quotaInfo": {"remainingFraction": 1.0}},
                "gemini-3.5-flash-lite": {"displayName": "Gemini 3.5 Flash Lite", "quotaInfo": {"remainingFraction": 1.0}},
                "gemini-helium-tiered-high": {"displayName": "Gemini Helium (High)", "quotaInfo": {"remainingFraction": 1.0}},
                "gemini-helium-high": {"displayName": "Gemini Helium (High)", "quotaInfo": {"remainingFraction": 1.0}},
                "gemini-4-neon-high": {"displayName": "Gemini Neon (High)", "quotaInfo": {"remainingFraction": 1.0}},
                "claude-sonnet-5-5-low": {"displayName": "Claude Sonnet 5.5 (Low)", "quotaInfo": {"remainingFraction": 0.8}},
                "gemini-3-flash": {"displayName": "Gemini 3 Flash", "quotaInfo": {"remainingFraction": 1.0}},
            },
        }
        models, _ = cloudcode.parse_available_models(payload)
        self.assertEqual(
            [m["model_id"] for m in models],
            ["gemini-4-neon-high", "gemini-helium-high", "claude-sonnet-5-5-low"],
        )

    def test_codex_visible_models_cache(self):
        import json
        from ag_quota import codex

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "models_cache.json"
            p.write_text(json.dumps({
                "models": [
                    {"slug": "gpt-6.3-astra", "display_name": "GPT-6.3-Astra", "visibility": "list", "priority": 1},
                    {"slug": "gpt-reserve", "display_name": "GPT-Reserve", "visibility": "hide", "priority": 2},
                    {"slug": "gpt-6-luna", "display_name": "GPT-6-Luna", "visibility": "list", "priority": 5},
                ]
            }), encoding="utf-8")
            vis = codex._load_codex_visible_models(p)
            self.assertEqual([x["display_name"] for x in vis], ["GPT-6.3 Astra", "GPT-6 Luna"])

    def test_sync_canonical_hash_ignores_timestamps_and_skips_unchanged(self):
        from ag_quota import sync_client

        base = {
            "generated_at": "2026-12-25T10:00:00Z",
            "last_refresh_at": "2026-12-25T10:00:00Z",
            "refresh_interval_sec": 120,
            "accounts": [
                {
                    "email": "b@example.com",
                    "last_attempt_at": "2026-12-25T10:00:00Z",
                    "last_fetched_at": "2026-12-25T10:00:00Z",
                    "groups": {"gemini": {"window_5h": {"remaining_pct": 80.0}}},
                },
                {
                    "email": "a@example.com",
                    "last_attempt_at": "2026-12-25T10:00:00Z",
                    "groups": {"gemini": {"window_5h": {"remaining_pct": 95.0}}},
                },
            ],
        }
        same_but_newer_ts = {
            "generated_at": "2026-12-25T10:02:00Z",
            "last_refresh_at": "2026-12-25T10:02:00Z",
            "refresh_interval_sec": 300,
            "accounts": [
                {
                    "email": "a@example.com",
                    "last_attempt_at": "2026-12-25T10:02:00Z",
                    "groups": {"gemini": {"window_5h": {"remaining_pct": 95.0}}},
                },
                {
                    "email": "b@example.com",
                    "last_attempt_at": "2026-12-25T10:02:00Z",
                    "last_fetched_at": "2026-12-25T10:02:00Z",
                    "groups": {"gemini": {"window_5h": {"remaining_pct": 80.0}}},
                },
            ],
        }
        changed = {
            **same_but_newer_ts,
            "accounts": [
                same_but_newer_ts["accounts"][0],
                {
                    "email": "b@example.com",
                    "groups": {"gemini": {"window_5h": {"remaining_pct": 79.0}}},
                },
            ],
        }
        h1 = sync_client.compute_quotas_hash(base)
        h2 = sync_client.compute_quotas_hash(same_but_newer_ts)
        h3 = sync_client.compute_quotas_hash(changed)
        self.assertEqual(h1, h2)
        self.assertNotEqual(h1, h3)

        with tempfile.TemporaryDirectory() as tmp:
            state_path = Path(tmp) / "sync_state.json"
            with mock.patch.object(sync_client, "_sync_state_file", return_value=state_path):
                with mock.patch.object(sync_client, "push_quotas", return_value={"ok": True}) as mpush:
                    sync_client._save_state({"last_hash": h1, "last_push_ts": 1000.0, "backoff_until": 0.0})
                    r_skip = sync_client.push_quotas_if_needed("https://example.com", "tok", same_but_newer_ts, min_interval_sec=300, heartbeat_sec=3600)
                    self.assertTrue(r_skip.get("skipped"))
                    mpush.assert_not_called()

                    # Mudanca dentro do intervalo minimo ainda aguarda
                    r_min = sync_client.push_quotas_if_needed("https://example.com", "tok", changed, min_interval_sec=300, heartbeat_sec=3600)
                    self.assertEqual(r_min.get("reason"), "min_interval")
                    mpush.assert_not_called()

                    # Mudanca apos intervalo minimo envia
                    sync_client._save_state({"last_hash": h1, "last_push_ts": 1000.0, "backoff_until": 0.0})
                    r_send = sync_client.push_quotas_if_needed("https://example.com", "tok", changed, min_interval_sec=300, heartbeat_sec=3600)
                    self.assertTrue(r_send.get("ok"))
                    mpush.assert_called_once()


class TestV15FiftyChartStyles(unittest.TestCase):
    def test_two_hundred_unique_styles_categorized(self) -> None:
        from ag_quota import constants

        keys = [k for k, _, _ in constants.CHART_STYLES]
        self.assertEqual(len(keys), 200)
        self.assertEqual(len(set(keys)), 200)
        for legacy in ("circular", "horizontal", "vertical", "gauge", "segmented", "table"):
            self.assertIn(legacy, keys)
        valid_cats = {c for c, _ in constants.CHART_CATEGORIES if c != "all"}
        for k in keys:
            self.assertIn(constants.CHART_STYLE_CATEGORY.get(k), valid_cats)

    def test_all_two_hundred_styles_render_cairo_without_error(self) -> None:
        import cairo
        from ag_quota import charts, constants

        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 160, 80)
        cr = cairo.Context(surf)
        self.assertEqual(charts.fmt_pct(76.0), "76%")
        self.assertEqual(charts.fmt_pct(None), "--")

        for key, _, _ in constants.CHART_STYLES:
            for pct in (None, 0.0, 14.0, 34.0, 76.0, 100.0):
                for compact in (True, False):
                    if key in charts._SIDE_RENDERERS:
                        charts._SIDE_RENDERERS[key](cr, 44.0 if compact else 66.0, 44.0 if compact else 72.0, pct, "5h", "2h", compact)
                    elif key in charts._ROW_RENDERERS:
                        charts._ROW_RENDERERS[key](cr, 0.0, 0.0, 50.0 if compact else 132.0, 15.0 if compact else 11.0, pct)
                    else:
                        w = charts.build_group_widget(key, [("5h", pct, "2h", "tip")], compact=compact)
                        self.assertIsNotNone(w)

    def test_no_glib_idle_add_keyword_args_in_src(self) -> None:
        import ast

        src_dir = ROOT / "src" / "ag_quota"
        for py_file in sorted(src_dir.glob("*.py")):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "idle_add"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "GLib"
                ):
                    self.assertEqual(
                        node.keywords,
                        [],
                        f"GLib.idle_add() com kwargs em {py_file.name}:{node.lineno} (PyGObject descarta kwargs!)",
                    )

    def test_detect_local_antigravity_prefers_newest_source(self) -> None:
        import os
        import tempfile
        from ag_quota import local_detect

        with tempfile.TemporaryDirectory() as tmp:
            gdir = Path(tmp)
            ga = gdir / "google_accounts.json"
            ga.write_text('{"active": "old@example.com"}', encoding="utf-8")
            os.utime(ga, (1000, 1000))

            jetski = gdir / "jetski-standalone-oauth-token-unified"
            jetski.write_text('{"id_token_email": "new@example.com"}', encoding="utf-8")
            os.utime(jetski, (2000, 2000))

            self.assertEqual(local_detect.detect_local_antigravity_email(gdir), "new@example.com")

            # Se google_accounts.json for mais recente, ela vence.
            os.utime(ga, (3000, 3000))
            self.assertEqual(local_detect.detect_local_antigravity_email(gdir), "old@example.com")

    def test_ota_install_button_and_gallery_actually_visible(self) -> None:
        import gi
        import tempfile

        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk
        from ag_quota import themes, ui, updater

        if not Gtk.init_check()[0]:
            self.skipTest("Sem display GTK disponivel")

        tm = themes.ThemeManager(theme_id="cupertino", mode="dark", liquid_glass=True)
        noop = lambda *a, **k: None
        win = ui.MainDashboardWindow(
            on_refresh=noop,
            on_refresh_one=noop,
            on_add_account=noop,
            on_cancel_oauth=noop,
            on_import_local=noop,
            on_import_codex=noop,
            on_remove_account=noop,
            on_set_label=noop,
            on_set_account_meta=noop,
            on_export_vault=noop,
            on_import_vault=noop,
            on_settings_change=noop,
            on_open_quotas_json=noop,
            on_open_popup=noop,
            on_check_updates=noop,
            on_install_update=noop,
            on_theme_change=noop,
            on_liquid_glass_change=noop,
            on_quit=noop,
            initial_settings={"theme_id": "cupertino", "appearance_mode": "dark", "liquid_glass": True},
            export_path=Path(tempfile.gettempdir()) / "test_quotas.json",
            theme_catalog=tm.catalog,
            demo_mode=True,
        )
        win.present_page("about")
        rel = updater.ReleaseInfo(
            tag="v9.9.9",
            version="9.9.9",
            name="v9.9.9",
            published_at="2026-12-28T12:00:00Z",
            html_url="https://example.com",
            deb_url="https://example.com/app.deb",
            deb_name="app.deb",
            deb_size=163840,
            checksums_url="https://example.com/SHA256SUMS.txt",
            notes="Linha 1\\nLinha 2",
            has_update=True,
        )
        win.set_ota_status("Nova versao disponivel: v9.9.9", busy=False, release=rel)
        self.assertTrue(win._ota_install_btn.get_visible(), "Botao Baixar e instalar precisa estar visivel!")
        self.assertFalse(win._ota_install_btn.get_no_show_all(), "no_show_all precisa ser False ao exibir!")
        child = win._ota_install_btn.get_child()
        self.assertIsNotNone(child)
        self.assertTrue(child.get_visible(), "Texto do botao OTA precisa estar visivel!")
        self.assertTrue(win._ota_install_btn.get_sensitive())
        self.assertIn("\n", win._ota_notes_lbl.get_text())
        self.assertNotIn("\\n", win._ota_notes_lbl.get_text())

        # Testa abertura da galeria grande redimensionavel
        win._open_style_gallery("same")
        gal = win._gallery_win
        self.assertIsNotNone(gal)
        self.assertTrue(gal.get_resizable())
        self.assertGreaterEqual(gal.get_default_size().width, 1000)
        gal._search_entry.set_text("saturno")
        self.assertGreaterEqual(len(gal._filtered_entries()), 1)
        gal.destroy()
        win.destroy()


if __name__ == "__main__":
    unittest.main()
