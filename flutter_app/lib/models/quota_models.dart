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
    // Padrao: reset semanal do Gemini (ou Codex para contas Codex), sem misturar Claude.
    final grp = isCodex ? groups['codex'] : groups['gemini'];
    if (grp == null) return null;
    final win = fiveHourOnly ? grp.window5h : grp.windowWeekly;
    final dt = win?.resetDateTime;
    if (dt != null && dt.isAfter(DateTime.now().toUtc())) return dt;
    return null;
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

const kChartCategories = <(String, String)>[
  ('all', 'Todos'),
  ('rings', 'Aneis e Arcos'),
  ('bars', 'Barras e Trilhas'),
  ('columns', 'Colunas e Ondas'),
  ('tech', 'Hardware e Tech'),
  ('geo', 'Geometricos'),
  ('minimal', 'Minimal e Dados'),
];

const kChartStyles = <(String, String, String)>[
  // Aneis e Arcos (9)
  ('circular', 'Circular', 'Aneis compactos'),
  ('gauge', 'Semi-anel', 'Arco de 180 graus'),
  ('arc_270', 'Arco 270', 'Arco aberto estilo painel'),
  ('ring_dashed', 'Anel tracejado', '12 segmentos em anel'),
  ('ring_thick', 'Anel grosso', 'Donut de alto contraste'),
  ('ring_double', 'Anel duplo', 'Anel fino concentrico'),
  ('ring_ticks', 'Mostrador ticks', 'Arco com marcacoes radiais'),
  ('pie_fill', 'Pizza', 'Setor solido preenchido'),
  ('compass_arc', 'Bussola', 'Arco 220 graus com ponteiro'),
  // Barras e Trilhas (10)
  ('horizontal', 'Horizontal', 'Barras enxutas'),
  ('segmented', 'Segmentado', '10 blocos em degraus'),
  ('table', 'Tabela densa', 'Micro-barras de 4px'),
  ('slim_line', 'Linha fina', 'Trilha fina com ponto'),
  ('pill_bar', 'Pilula', 'Capsula espessa interna'),
  ('chevron_bar', 'Setas', '8 chevrons sequenciais'),
  ('stripe_bar', 'Listrada', 'Barra com hachura diagonal'),
  ('gradient_bar', 'Gradiente', 'Barra critico a ok'),
  ('ruler_bar', 'Regua', 'Barra graduada com ticks'),
  ('split_bar', 'Bipartida', 'Dupla trilha espelhada'),
  // Colunas e Ondas (8)
  ('vertical', 'Vertical', 'Colunas equalizador'),
  ('eq_stack', 'Equalizador', 'Torre vertical 8 LEDs'),
  ('eq_mirror', 'Espectro', '5 barras simetricas'),
  ('capsule_vert', 'Termometro', 'Bulbo e tubo graduado'),
  ('waterfall_cols', 'Escada', '6 colunas ascendentes'),
  ('signal_bars', 'Sinal mobile', '5 torres estilo 5G'),
  ('cylinder_3d', 'Cilindro', 'Tubo 3D com brilho'),
  ('wave_bars', 'Onda', '7 barras senoidais'),
  // Hardware e Tech (8)
  ('battery_h', 'Bateria H', 'Bateria horizontal'),
  ('battery_v', 'Bateria V', 'Bateria vertical mobile'),
  ('dot_matrix', 'Matriz LED', 'Grade 5x2 de pontos'),
  ('pixel_bar', 'Pixel 8-bit', '10 blocos retos retro'),
  ('vu_meter', 'VU Meter', 'Escala analogica e agulha'),
  ('hex_cells', 'Colmeia', '5 hexagonos em linha'),
  ('radar_sweep', 'Radar', 'Aneis e varredura angular'),
  ('chip_die', 'Microchip', 'Moldura IC/CPU com carga'),
  // Geometricos e Criativos (8)
  ('liquid_orb', 'Esfera liquida', 'Orbe com onda liquida'),
  ('diamond_fill', 'Diamante', 'Losango preenchido'),
  ('shield_fill', 'Escudo', 'Escudo proporcional'),
  ('hex_gauge', 'Hexagono', 'Perimetro hexagonal'),
  ('square_gauge', 'Squircle', 'Borda quadrada progressiva'),
  ('triangle_fill', 'Piramide', 'Triangulo em niveis'),
  ('hourglass_fill', 'Ampulheta', 'Ampulheta Skuld'),
  ('star_5', 'Estrelas', '5 estrelas proporcionais'),
  // Minimalistas e Dados (7)
  ('numeric_badge', 'Badge numerico', 'Chip alto contraste'),
  ('numeric_mono', 'Typo minimal', 'Numero com sublinhado'),
  ('dots_row', 'Bolinhas', '5 bolinhas indicadoras'),
  ('spark_area', 'Area curva', 'Mini grafico de area'),
  ('bracket_bar', 'Terminal', 'Colchetes ASCII'),
  ('progress_pin', 'Pin de nivel', 'Trilha com pin triangular'),
  ('rings_nested', 'Orbital', 'Arco orbital com ponto'),
];

const kChartStyleCategory = <String, String>{
  'circular': 'rings', 'gauge': 'rings', 'arc_270': 'rings', 'ring_dashed': 'rings',
  'ring_thick': 'rings', 'ring_double': 'rings', 'ring_ticks': 'rings', 'pie_fill': 'rings',
  'compass_arc': 'rings',
  'horizontal': 'bars', 'segmented': 'bars', 'table': 'bars', 'slim_line': 'bars',
  'pill_bar': 'bars', 'chevron_bar': 'bars', 'stripe_bar': 'bars', 'gradient_bar': 'bars',
  'ruler_bar': 'bars', 'split_bar': 'bars',
  'vertical': 'columns', 'eq_stack': 'columns', 'eq_mirror': 'columns', 'capsule_vert': 'columns',
  'waterfall_cols': 'columns', 'signal_bars': 'columns', 'cylinder_3d': 'columns', 'wave_bars': 'columns',
  'battery_h': 'tech', 'battery_v': 'tech', 'dot_matrix': 'tech', 'pixel_bar': 'tech',
  'vu_meter': 'tech', 'hex_cells': 'tech', 'radar_sweep': 'tech', 'chip_die': 'tech',
  'liquid_orb': 'geo', 'diamond_fill': 'geo', 'shield_fill': 'geo', 'hex_gauge': 'geo',
  'square_gauge': 'geo', 'triangle_fill': 'geo', 'hourglass_fill': 'geo', 'star_5': 'geo',
  'numeric_badge': 'minimal', 'numeric_mono': 'minimal', 'dots_row': 'minimal', 'spark_area': 'minimal',
  'bracket_bar': 'minimal', 'progress_pin': 'minimal', 'rings_nested': 'minimal',
};

const kStackChartStyles = <String>{
  'horizontal', 'segmented', 'slim_line', 'pill_bar', 'chevron_bar',
  'stripe_bar', 'gradient_bar', 'ruler_bar', 'split_bar',
  'battery_h', 'dot_matrix', 'pixel_bar', 'hex_cells', 'star_5',
  'dots_row', 'spark_area', 'bracket_bar', 'progress_pin',
};

bool isStackedChartStyle(String style) => kStackChartStyles.contains(style);

String chartStyleName(String style) {
  for (final s in kChartStyles) {
    if (s.$1 == style) return s.$2;
  }
  return style;
}
