import 'package:ag_quota_monitor/models/quota_models.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('QuotaSnapshot parses Google + Codex and picks activeAccount', () {
    final snap = QuotaSnapshot.fromJson({
      'generated_at': '2026-12-23T22:00:00Z',
      'app_version': '1.2.2',
      'summary': {'total': 2, 'ok': 2, 'stale': 0, 'needs_relogin': 0},
      'accounts': [
        {
          'email': 'a@example.com',
          'provider': 'google',
          'plan_name': 'Google AI Pro',
          'tier': 'g1-pro-tier',
          'is_active_local': true,
          'status': 'ok',
          'best_score': 80.0,
          'groups': {
            'gemini': {
              'display_name': 'Gemini',
              'window_5h': {'bucket_id': 'gemini-5h', 'label': '5h', 'window': '5h', 'remaining_pct': 90.0, 'reset_time': '2099-01-01T05:00:00Z'},
              'window_weekly': {'bucket_id': 'gemini-weekly', 'label': 'Sem', 'window': 'weekly', 'remaining_pct': 40.0, 'reset_time': '2099-01-03T00:00:00Z'},
            },
          },
        },
        {
          'email': 'c@example.com',
          'provider': 'codex',
          'plan_name': 'ChatGPT Plus',
          'tier': 'codex-plus',
          'is_active_local': true,
          'status': 'ok',
          'best_score': 95.0,
          'groups': {
            'codex': {
              'display_name': 'ChatGPT / Codex',
              'window_5h': {'bucket_id': 'codex-5h', 'label': '5h', 'window': '5h', 'remaining_pct': 84.0, 'reset_time': '2099-01-01T01:00:00Z'},
              'window_weekly': {'bucket_id': 'codex-weekly', 'label': 'Sem', 'window': 'weekly', 'remaining_pct': 90.0, 'reset_time': '2099-01-02T00:00:00Z'},
            },
          },
        },
      ],
    });

    expect(snap.activeAccount?.email, 'a@example.com');
    final byWeekly = sortAccounts(snap.accounts, 'reset_weekly');
    expect(byWeekly.first.email, 'c@example.com');
    final by5h = sortAccounts(snap.accounts, 'reset_5h');
    expect(by5h.first.email, 'c@example.com');
  });
}
