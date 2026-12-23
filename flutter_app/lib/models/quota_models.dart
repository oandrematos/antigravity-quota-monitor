/// Modelos de dados compativeis 1:1 com quotas.json (schema_version: 1).
class QuotaWindow {
  final String bucketId;
  final String label;
  final String window;
  final double? remainingPct;
  final String? resetTime;

  const QuotaWindow({
    required this.bucketId,
    required this.label,
    required this.window,
    this.remainingPct,
    this.resetTime,
  });

  factory QuotaWindow.fromJson(Map<String, dynamic> json) {
    return QuotaWindow(
      bucketId: (json['bucket_id'] ?? '').toString(),
      label: (json['label'] ?? '').toString(),
      window: (json['window'] ?? '').toString(),
      remainingPct: json['remaining_pct'] is num ? (json['remaining_pct'] as num).toDouble() : null,
      resetTime: json['reset_time']?.toString(),
    );
  }

  DateTime? get resetDateTime {
    if (resetTime == null || resetTime!.isEmpty) return null;
    return DateTime.tryParse(resetTime!)?.toUtc();
  }
}

class QuotaGroup {
  final String displayName;
  final QuotaWindow? window5h;
  final QuotaWindow? windowWeekly;
  final QuotaWindow? argonWeekly;

  const QuotaGroup({
    required this.displayName,
    this.window5h,
    this.windowWeekly,
    this.argonWeekly,
  });

  factory QuotaGroup.fromJson(Map<String, dynamic> json) {
    return QuotaGroup(
      displayName: (json['display_name'] ?? '').toString(),
      window5h: json['window_5h'] is Map<String, dynamic>
          ? QuotaWindow.fromJson(json['window_5h'] as Map<String, dynamic>)
          : null,
      windowWeekly: json['window_weekly'] is Map<String, dynamic>
          ? QuotaWindow.fromJson(json['window_weekly'] as Map<String, dynamic>)
          : null,
      argonWeekly: json['argon_weekly'] is Map<String, dynamic>
          ? QuotaWindow.fromJson(json['argon_weekly'] as Map<String, dynamic>)
          : null,
    );
  }
}

class ModelQuotaItem {
  final String modelId;
  final String displayName;
  final double? remainingPct;
  final String? resetTime;

  const ModelQuotaItem({
    required this.modelId,
    required this.displayName,
    this.remainingPct,
    this.resetTime,
  });

  factory ModelQuotaItem.fromJson(Map<String, dynamic> json) {
    return ModelQuotaItem(
      modelId: (json['model_id'] ?? '').toString(),
      displayName: (json['display_name'] ?? json['model_id'] ?? '').toString(),
      remainingPct: json['remaining_pct'] is num ? (json['remaining_pct'] as num).toDouble() : null,
      resetTime: json['reset_time']?.toString(),
    );
  }
}

class AccountQuota {
  final String email;
  final String label;
  final String provider; // 'google' | 'codex'
  final String? planName;
  final String? tier;
  final bool isActiveLocal;
  final bool isTrial;
  final String? trialEndsAt;
  final int? trialDaysLeft;
  final String familyRole; // 'unknown' | 'owner' | 'member'
  final String familyGroup;
  final String status;
  final bool isStale;
  final String? errorMessage;
  final String? lastFetchedAt;
  final String? dataSource;
  final double bestScore;
  final bool isBest;
  final Map<String, QuotaGroup> groups;
  final List<ModelQuotaItem> models;

  const AccountQuota({
    required this.email,
    required this.label,
    required this.provider,
    this.planName,
    this.tier,
    required this.isActiveLocal,
    required this.isTrial,
    this.trialEndsAt,
    this.trialDaysLeft,
    required this.familyRole,
    required this.familyGroup,
    required this.status,
    required this.isStale,
    this.errorMessage,
    this.lastFetchedAt,
    this.dataSource,
    required this.bestScore,
    required this.isBest,
    required this.groups,
    required this.models,
  });

  bool get isCodex => provider == 'codex';

  String get displayName => label.trim().isNotEmpty ? label.trim() : email.split('@').first;

  String get shortPlan {
    final low = (planName ?? '').toLowerCase();
    final tlow = (tier ?? '').toLowerCase();
    if (isCodex || tlow.contains('codex') || low.contains('chatgpt')) {
      if (low.contains('plus') || tlow.contains('plus')) return 'Plus';
      if (low.contains('pro') || tlow.contains('pro')) return 'Pro';
      if (low.contains('team') || tlow.contains('team')) return 'Team';
      return 'Codex';
    }
    if (low.contains('ultra') || tlow.contains('ultra')) return 'Ultra';
    if (low.contains('pro') || tlow.contains('g1-pro')) return 'Pro';
    if (low.contains('plus') || tlow.contains('g1-plus')) return 'Plus';
    if (low.contains('free') || tlow.contains('free-tier')) return 'Free';
    if (low.contains('starter')) return 'Starter';
    return (planName ?? '').trim();
  }

  String get statusShort {
    switch (status) {
      case 'ok':
        return 'OK';
      case 'needs_relogin':
        return 'Relogar';
      case 'no_quota':
        return 'Sem cota';
      case 'rate_limited':
        return isStale ? 'Cache' : '429';
      case 'network_error':
        return isStale ? 'Cache' : 'Offline';
      case 'pending':
        return 'Coletando';
      default:
        return 'Erro';
    }
  }

  String get familyRoleLabel {
    if (familyRole == 'owner') return 'Titular';
    if (familyRole == 'member') return 'Familia';
    return '';
  }

  DateTime? earliestReset({bool weeklyOnly = false, bool fiveHourOnly = false}) {
    final now = DateTime.now().toUtc();
    DateTime? best;
    for (final grp in groups.values) {
      final candidates = <QuotaWindow?>[
        if (!weeklyOnly) grp.window5h,
        if (!fiveHourOnly) grp.windowWeekly,
        if (!fiveHourOnly) grp.argonWeekly,
      ];
      for (final win in candidates) {
        final dt = win?.resetDateTime;
        if (dt != null && dt.isAfter(now) && (best == null || dt.isBefore(best))) {
          best = dt;
        }
      }
    }
    return best;
  }

  factory AccountQuota.fromJson(Map<String, dynamic> json) {
    final rawGroups = (json['groups'] is Map<String, dynamic>)
        ? (json['groups'] as Map<String, dynamic>)
        : <String, dynamic>{};
    final groupsMap = <String, QuotaGroup>{};
    rawGroups.forEach((k, v) {
      if (v is Map<String, dynamic>) {
        groupsMap[k] = QuotaGroup.fromJson(v);
      }
    });
    final rawModels = (json['models'] is List) ? (json['models'] as List) : const [];
    final modelsList = rawModels
        .whereType<Map<String, dynamic>>()
        .map(ModelQuotaItem.fromJson)
        .toList();

    return AccountQuota(
      email: (json['email'] ?? '').toString(),
      label: (json['label'] ?? '').toString(),
      provider: (json['provider'] ?? 'google').toString().toLowerCase(),
      planName: json['plan_name']?.toString(),
      tier: json['tier']?.toString(),
      isActiveLocal: json['is_active_local'] == true,
      isTrial: json['is_trial'] == true,
      trialEndsAt: json['trial_ends_at']?.toString(),
      trialDaysLeft: json['trial_days_left'] is num ? (json['trial_days_left'] as num).toInt() : null,
      familyRole: (json['family_role'] ?? 'unknown').toString(),
      familyGroup: (json['family_group'] ?? '').toString(),
      status: (json['status'] ?? 'pending').toString(),
      isStale: json['is_stale'] == true,
      errorMessage: json['error_message']?.toString(),
      lastFetchedAt: json['last_fetched_at']?.toString(),
      dataSource: json['data_source']?.toString(),
      bestScore: json['best_score'] is num ? (json['best_score'] as num).toDouble() : -1.0,
      isBest: json['is_best'] == true,
      groups: groupsMap,
      models: modelsList,
    );
  }
}

class QuotaSnapshot {
  final String generatedAt;
  final String? syncedAt;
  final String? lastRefreshAt;
  final String appVersion;
  final int total;
  final int okCount;
  final int staleCount;
  final int reloginCount;
  final List<AccountQuota> accounts;

  const QuotaSnapshot({
    required this.generatedAt,
    this.syncedAt,
    this.lastRefreshAt,
    required this.appVersion,
    required this.total,
    required this.okCount,
    required this.staleCount,
    required this.reloginCount,
    required this.accounts,
  });

  AccountQuota? get activeAccount {
    for (final a in accounts) {
      if (a.isActiveLocal && !a.isCodex) return a;
    }
    for (final a in accounts) {
      if (a.isActiveLocal) return a;
    }
    return null;
  }

  factory QuotaSnapshot.fromJson(Map<String, dynamic> json) {
    final summary = (json['summary'] is Map<String, dynamic>)
        ? (json['summary'] as Map<String, dynamic>)
        : <String, dynamic>{};
    final rawAccs = (json['accounts'] is List) ? (json['accounts'] as List) : const [];
    final accs = rawAccs
        .whereType<Map<String, dynamic>>()
        .map(AccountQuota.fromJson)
        .toList();
    return QuotaSnapshot(
      generatedAt: (json['generated_at'] ?? '').toString(),
      syncedAt: json['synced_at']?.toString(),
      lastRefreshAt: json['last_refresh_at']?.toString(),
      appVersion: (json['app_version'] ?? '1.0.0').toString(),
      total: (summary['total'] is num) ? (summary['total'] as num).toInt() : accs.length,
      okCount: (summary['ok'] is num) ? (summary['ok'] as num).toInt() : accs.where((a) => a.status == 'ok').length,
      staleCount: (summary['stale'] is num) ? (summary['stale'] as num).toInt() : 0,
      reloginCount: (summary['needs_relogin'] is num) ? (summary['needs_relogin'] as num).toInt() : 0,
      accounts: accs,
    );
  }
}

String formatResetShort(DateTime? dt) {
  if (dt == null) return '';
  final diff = dt.difference(DateTime.now().toUtc());
  if (diff.isNegative || diff.inSeconds <= 0) return 'agora';
  if (diff.inHours < 1) return '${diff.inMinutes.clamp(1, 59)}m';
  if (diff.inDays < 1) {
    final m = diff.inMinutes % 60;
    return '${diff.inHours}h${m.toString().padLeft(2, '0')}';
  }
  final h = diff.inHours % 24;
  return '${diff.inDays}d${h.toString().padLeft(2, '0')}h';
}

List<AccountQuota> sortAccounts(List<AccountQuota> input, String sortBy) {
  final list = List<AccountQuota>.from(input);
  final farFuture = DateTime.utc(2999);
  int cmpReset(AccountQuota a, AccountQuota b, {bool weeklyOnly = false, bool fiveHourOnly = false}) {
    final ra = a.earliestReset(weeklyOnly: weeklyOnly, fiveHourOnly: fiveHourOnly) ?? farFuture;
    final rb = b.earliestReset(weeklyOnly: weeklyOnly, fiveHourOnly: fiveHourOnly) ?? farFuture;
    final c = ra.compareTo(rb);
    if (c != 0) return c;
    return b.bestScore.compareTo(a.bestScore);
  }

  switch (sortBy) {
    case 'reset_weekly':
      list.sort((a, b) => cmpReset(a, b, weeklyOnly: true));
      break;
    case 'reset_5h':
      list.sort((a, b) => cmpReset(a, b, fiveHourOnly: true));
      break;
    case 'next_reset':
      list.sort(cmpReset);
      break;
    case 'email':
      list.sort((a, b) => a.displayName.toLowerCase().compareTo(b.displayName.toLowerCase()));
      break;
    default:
      list.sort((a, b) => b.bestScore.compareTo(a.bestScore));
      break;
  }
  return list;
}

const kSortOptions = <(String, String)>[
  ('best_quota', 'Mais cota livre'),
  ('reset_weekly', 'Reset semanal mais proximo'),
  ('reset_5h', 'Reset 5h mais proximo'),
  ('next_reset', 'Reset mais proximo (geral)'),
  ('email', 'Nome (A-Z)'),
];

const kChartStyles = <(String, String, String)>[
  ('circular', 'Circular', 'Aneis compactos'),
  ('horizontal', 'Horizontal', 'Barras enxutas'),
  ('vertical', 'Vertical', 'Colunas equalizador'),
  ('gauge', 'Semi-anel', 'Arco de 180 graus'),
  ('segmented', 'Segmentado', '10 blocos em degraus'),
  ('table', 'Tabela densa', 'Micro-barras de 4px'),
];
