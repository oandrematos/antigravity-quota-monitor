import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../models/quota_models.dart';

class SyncConfig {
  final String url;
  final String readToken;
  final String chartStyle;
  final String sortBy;
  final String themeId;
  final String appearanceMode; // 'system' | 'light' | 'dark'
  final int refreshSeconds;
  final List<String> favoriteStyles;
  final List<String> recentStyles;

  const SyncConfig({
    this.url = '',
    this.readToken = '',
    this.chartStyle = 'circular',
    this.sortBy = 'reset_weekly',
    this.themeId = 'antigravity-slate',
    this.appearanceMode = 'system',
    this.refreshSeconds = 300,
    this.favoriteStyles = const ['circular', 'segmented', 'altimeter', 'saturn_ring'],
    this.recentStyles = const [],
  });

  SyncConfig copyWith({
    String? url,
    String? readToken,
    String? chartStyle,
    String? sortBy,
    String? themeId,
    String? appearanceMode,
    int? refreshSeconds,
    List<String>? favoriteStyles,
    List<String>? recentStyles,
  }) {
    return SyncConfig(
      url: url ?? this.url,
      readToken: readToken ?? this.readToken,
      chartStyle: chartStyle ?? this.chartStyle,
      sortBy: sortBy ?? this.sortBy,
      themeId: themeId ?? this.themeId,
      appearanceMode: appearanceMode ?? this.appearanceMode,
      refreshSeconds: refreshSeconds ?? this.refreshSeconds,
      favoriteStyles: favoriteStyles ?? this.favoriteStyles,
      recentStyles: recentStyles ?? this.recentStyles,
    );
  }
}

class SyncResult {
  final QuotaSnapshot? snapshot;
  final bool notModified;
  final int? retryAfterSec;

  const SyncResult({
    this.snapshot,
    this.notModified = false,
    this.retryAfterSec,
  });
}

class SyncService {
  static const _kDefaultUrl = String.fromEnvironment('SYNC_URL', defaultValue: '');
  static const _kDefaultReadToken = String.fromEnvironment('SYNC_READ_TOKEN', defaultValue: '');

  static const _kUrl = 'sync_url';
  static const _kToken = 'sync_read_token';
  static const _kChart = 'chart_style';
  static const _kSort = 'sort_by';
  static const _kTheme = 'theme_id';
  static const _kMode = 'appearance_mode';
  static const _kInterval = 'refresh_seconds';
  static const _kFavs = 'favorite_chart_styles';
  static const _kRecents = 'recent_chart_styles';
  static const _kCacheJson = 'cached_quotas_json';
  static const _kCacheEtag = 'cached_quotas_etag';
  static const _kCacheAtMs = 'cached_quotas_at_ms';
  static const _kBackoffUntilMs = 'sync_backoff_until_ms';

  Future<SyncConfig> loadConfig() async {
    final prefs = await SharedPreferences.getInstance();
    final savedUrl = prefs.getString(_kUrl) ?? '';
    final savedTok = prefs.getString(_kToken) ?? '';
    final savedInterval = prefs.getInt(_kInterval) ?? 300;
    return SyncConfig(
      url: savedUrl.isNotEmpty ? savedUrl : _kDefaultUrl,
      readToken: savedTok.isNotEmpty ? savedTok : _kDefaultReadToken,
      chartStyle: prefs.getString(_kChart) ?? 'circular',
      sortBy: prefs.getString(_kSort) ?? 'reset_weekly',
      themeId: prefs.getString(_kTheme) ?? 'antigravity-slate',
      appearanceMode: prefs.getString(_kMode) ?? 'system',
      refreshSeconds: savedInterval < 300 ? 300 : savedInterval,
      favoriteStyles: prefs.getStringList(_kFavs) ?? const ['circular', 'segmented', 'altimeter', 'saturn_ring'],
      recentStyles: prefs.getStringList(_kRecents) ?? const [],
    );
  }

  Future<void> saveConfig(SyncConfig cfg) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_kUrl, cfg.url.trim());
    await prefs.setString(_kToken, cfg.readToken.trim());
    await prefs.setString(_kChart, cfg.chartStyle);
    await prefs.setString(_kSort, cfg.sortBy);
    await prefs.setString(_kTheme, cfg.themeId);
    await prefs.setString(_kMode, cfg.appearanceMode);
    await prefs.setInt(_kInterval, cfg.refreshSeconds.clamp(300, 1800));
    await prefs.setStringList(_kFavs, cfg.favoriteStyles);
    await prefs.setStringList(_kRecents, cfg.recentStyles.take(6).toList());
  }

  Future<QuotaSnapshot?> loadCachedSnapshot() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_kCacheJson);
    if (raw == null || raw.isEmpty) return null;
    try {
      return QuotaSnapshot.fromJson(jsonDecode(raw) as Map<String, dynamic>);
    } catch (_) {
      return null;
    }
  }

  Future<int> loadCachedAtMs() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getInt(_kCacheAtMs) ?? 0;
  }

  Future<int> loadBackoffUntilMs() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getInt(_kBackoffUntilMs) ?? 0;
  }

  Future<SyncResult> fetchRemoteQuotas(String baseUrl, String readToken, {bool force = false}) async {
    final prefs = await SharedPreferences.getInstance();
    final nowMs = DateTime.now().millisecondsSinceEpoch;
    final backoffUntil = prefs.getInt(_kBackoffUntilMs) ?? 0;
    if (!force && nowMs < backoffUntil) {
      final remSec = ((backoffUntil - nowMs) / 1000).ceil();
      return SyncResult(snapshot: await loadCachedSnapshot(), notModified: true, retryAfterSec: remSec);
    }

    final clean = baseUrl.trim().replaceAll(RegExp(r'/+$'), '');
    final uri = Uri.parse('$clean/v1/quotas');
    final cachedEtag = force ? null : prefs.getString(_kCacheEtag);
    final resp = await http.get(
      uri,
      headers: {
        'Accept': 'application/json',
        if (readToken.trim().isNotEmpty) 'Authorization': 'Bearer ${readToken.trim()}',
        if (cachedEtag != null && cachedEtag.isNotEmpty) 'If-None-Match': cachedEtag,
      },
    ).timeout(const Duration(seconds: 15));

    if (resp.statusCode == 304) {
      await prefs.setInt(_kCacheAtMs, nowMs);
      return SyncResult(snapshot: await loadCachedSnapshot(), notModified: true);
    }

    if (resp.statusCode == 429) {
      final raHeader = resp.headers['retry-after'];
      final retrySec = (int.tryParse(raHeader ?? '') ?? 900).clamp(60, 7200);
      await prefs.setInt(_kBackoffUntilMs, nowMs + retrySec * 1000);
      throw Exception('Limite temporario (HTTP 429). Tentando novamente em ${(retrySec / 60).round()} min.');
    }

    if (resp.statusCode != 200) {
      throw Exception('HTTP ${resp.statusCode} ao consultar Cloudflare Sync.');
    }

    final data = jsonDecode(resp.body) as Map<String, dynamic>;
    final newEtag = resp.headers['etag'];
    await prefs.setString(_kCacheJson, resp.body);
    await prefs.setInt(_kCacheAtMs, nowMs);
    await prefs.setInt(_kBackoffUntilMs, 0);
    if (newEtag != null && newEtag.isNotEmpty) {
      await prefs.setString(_kCacheEtag, newEtag);
    }
    return SyncResult(snapshot: QuotaSnapshot.fromJson(data));
  }

  Future<String> fetchRemoteVaultEnvelope(String baseUrl, String readToken) async {
    final clean = baseUrl.trim().replaceAll(RegExp(r'/+$'), '');
    final uri = Uri.parse('$clean/v1/vault');
    final resp = await http.get(
      uri,
      headers: {
        'Accept': 'application/json',
        if (readToken.trim().isNotEmpty) 'Authorization': 'Bearer ${readToken.trim()}',
      },
    ).timeout(const Duration(seconds: 15));
    if (resp.statusCode != 200) {
      throw Exception('HTTP ${resp.statusCode} ao baixar cofre .agvault.');
    }
    return resp.body;
  }
}
