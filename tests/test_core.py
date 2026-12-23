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


if __name__ == "__main__":
    unittest.main()
