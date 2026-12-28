import 'package:ag_quota_monitor/models/quota_models.dart';
import 'package:ag_quota_monitor/services/ota_service.dart';
import 'package:ag_quota_monitor/theme/ag_themes.dart';
import 'package:ag_quota_monitor/widgets/quota_charts.dart';
import 'package:flutter/material.dart';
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

  test('200 unique chart styles are registered and categorized', () {
    final ids = kChartStyles.map((e) => e.$1).toList();
    expect(ids.length, 200);
    expect(ids.toSet().length, 200);
    final validCats = kChartCategories.map((e) => e.$1).where((c) => c != 'all').toSet();
    for (final id in ids) {
      expect(validCats.contains(kChartStyleCategory[id]), isTrue, reason: 'Missing category for $id');
    }
    expect(fmtPct(76), '76%');
    expect(fmtPct(null), '--');
  });

  testWidgets('All 200 chart styles render cleanly with zero exceptions or overflows', (tester) async {
    final pal = kAgThemes.first.dark;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: Column(
              children: [
                for (final st in kChartStyles)
                  SizedBox(
                    width: 140,
                    child: QuotaGroupCharts(
                      style: st.$1,
                      metrics: const [
                        MetricSpec(label: '5h', pct: 76, resetShort: '2h'),
                        MetricSpec(label: 'Sem', pct: 34, resetShort: '3d'),
                      ],
                      palette: pal,
                      compact: true,
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
    await tester.pump();
    expect(tester.takeException(), isNull);
  });

  test('AppReleaseMeta roundtrips Cloudflare OTA metadata', () {
    final raw = {
      'version': '1.6.0',
      'version_code': 8,
      'release_id': 'abcdef123456',
      'abi': 'universal',
      'size': 52000000,
      'sha256': ''.padRight(64, 'a'),
      'chunks': 7,
      'chunk_size': 8388608,
      'notes': 'OTA Android protegida via Worker',
      'published_at': '2026-12-28T02:00:00Z',
    };
    final meta = AppReleaseMeta.fromJson(raw);
    expect(meta.version, '1.6.0');
    expect(meta.versionCode, 8);
    expect(meta.chunks, 7);
    expect(meta.toJson()['release_id'], 'abcdef123456');
  });
}
