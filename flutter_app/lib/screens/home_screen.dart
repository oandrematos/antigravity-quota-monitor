import 'dart:async';
import 'package:flutter/cupertino.dart';
import 'package:flutter/foundation.dart' show defaultTargetPlatform;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:liquid_glass_widgets/liquid_glass_widgets.dart';
import '../models/quota_models.dart';
import '../services/ota_service.dart';
import '../services/sync_service.dart';
import '../theme/ag_themes.dart';
import '../theme/liquid_glass_tokens.dart';
import '../widgets/quota_charts.dart';
import '../widgets/quota_motion.dart';
import 'settings_screen.dart';

class HomeScreen extends StatefulWidget {
  final SyncConfig config;
  final QuotaSnapshot? snapshot;
  final AppReleaseMeta? availableUpdate;
  final bool loading;
  final String? error;
  final AgPalette palette;
  final Future<void> Function() onRefresh;
  final Future<void> Function(SyncConfig) onSaveConfig;
  final void Function(AppReleaseMeta?)? onUpdateAvailable;

  const HomeScreen({
    super.key,
    required this.config,
    required this.snapshot,
    this.availableUpdate,
    required this.loading,
    required this.error,
    required this.palette,
    required this.onRefresh,
    required this.onSaveConfig,
    this.onUpdateAvailable,
  });

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen>
    with SingleTickerProviderStateMixin {
  final TextEditingController _searchCtrl = TextEditingController();
  final ScrollController _scrollCtrl = ScrollController();
  late final AnimationController _refreshAnim = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 900),
  );
  Timer? _randomTimer;
  int _randomBucket = currentRandom30MinBucket();
  bool _reducedMotion = false;
  bool _animateChartEntry = false;
  (String, int?)? _lastChartSettings;
  (List<AccountQuota>, int)? _randomKey;
  Map<String, String> _randomMap = const {};
  String _search = '';
  String _filter = 'all';

  bool get _useGlassEffects =>
      !widget.config.reduceTransparency && widget.config.glassMode != 't0';

  GlassScrollEdgeStyle get _edgeStyle =>
      _useGlassEffects ? GlassScrollEdgeStyle.blur : GlassScrollEdgeStyle.soft;

  double? _transitionCornerRadius() {
    switch (defaultTargetPlatform) {
      case TargetPlatform.android:
      case TargetPlatform.iOS:
        return null;
      default:
        return 28.0;
    }
  }

  @override
  void initState() {
    super.initState();
    _randomTimer = Timer.periodic(const Duration(seconds: 30), (_) {
      final bucket = currentRandom30MinBucket();
      if (bucket != _randomBucket && mounted) {
        setState(() => _randomBucket = bucket);
      } else if (widget.config.randomUniqueCharts && mounted) {
        setState(() {});
      }
    });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _reducedMotion = MediaQuery.disableAnimationsOf(context);
    if (_reducedMotion) {
      _refreshAnim.stop();
    } else if (widget.loading && !_refreshAnim.isAnimating) {
      _refreshAnim.repeat();
    }
  }

  @override
  void didUpdateWidget(covariant HomeScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (_reducedMotion) return;
    if (widget.loading && !oldWidget.loading) {
      _refreshAnim.repeat();
    } else if (!widget.loading && oldWidget.loading) {
      if (_refreshAnim.isAnimating) {
        _refreshAnim.animateTo(
          1.0,
          duration: const Duration(milliseconds: 220),
          curve: LiquidGlassPhysics.easeOut,
        ).then((_) {
          if (mounted && !widget.loading) _refreshAnim.value = 0.0;
        });
      }
    }
  }

  @override
  void dispose() {
    _refreshAnim.dispose();
    _randomTimer?.cancel();
    _scrollCtrl.dispose();
    _searchCtrl.dispose();
    super.dispose();
  }

  List<AccountQuota> _filteredAccounts() {
    final snap = widget.snapshot;
    if (snap == null) return const [];
    final sorted = sortAccounts(snap.accounts, widget.config.sortBy);
    return sorted.where((a) {
      if (_filter == 'ok' && a.status != 'ok') return false;
      if (_filter == 'codex' && !a.isCodex) return false;
      if (_filter == 'relogin' && a.status != 'needs_relogin') return false;
      if (_search.isNotEmpty) {
        final hay =
            '${a.email} ${a.label} ${a.planName ?? ''} ${a.familyRoleLabel} ${a.familyGroup}'
                .toLowerCase();
        if (!hay.contains(_search)) return false;
      }
      return true;
    }).toList();
  }

  void _openDetails(AccountQuota acc, {GlassMorphAnchor? morphFrom}) {
    final p = widget.palette;
    GlassModalSheet.show<void>(
      context: context,
      halfSize: 0.64,
      fullSize: 0.92,
      morphFrom: _useGlassEffects && !_reducedMotion ? morphFrom : null,
      morphSpeed: MorphSpeed.normal,
      sheetAnimationStyle: _reducedMotion
          ? AnimationStyle.noAnimation
          : const AnimationStyle(
              duration: Duration(milliseconds: 320),
              reverseDuration: Duration(milliseconds: 240),
              curve: LiquidGlassPhysics.drawer,
              reverseCurve: FlippedCurve(LiquidGlassPhysics.drawer),
            ),
      builder: (ctx) {
        final sheetScroll = ScrollControllerProvider.of(ctx);
        return InheritedGlassSurfaceStyle(
          surfaceStyle: GlassSurfaceStyle.solid,
          child: Material(
            type: MaterialType.transparency,
            child: SafeArea(
              top: false,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(18, 6, 18, 14),
                child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SelectableText(
                  acc.email,
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: p.fg,
                    letterSpacing: -0.2,
                  ),
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    if (acc.shortPlan.isNotEmpty)
                      _chip(acc.shortPlan, p.bgControl, p.fgSec),
                    _chip(
                      acc.statusShort,
                      acc.status == 'ok'
                          ? p.ok.withValues(alpha: 0.16)
                          : p.warn.withValues(alpha: 0.16),
                      acc.status == 'ok' ? p.ok : p.warn,
                    ),
                    if (acc.isActiveLocal)
                      _chip(
                        'Ativa',
                        p.ring.withValues(alpha: 0.18),
                        p.ring,
                        border: p.ring.withValues(alpha: 0.5),
                      ),
                    if (acc.isCodex)
                      _chip('Codex', p.ok.withValues(alpha: 0.16), p.ok),
                    if (acc.familyRoleLabel.isNotEmpty)
                      _chip(
                        acc.familyGroup.isNotEmpty
                            ? '${acc.familyRoleLabel}: ${acc.familyGroup}'
                            : acc.familyRoleLabel,
                        p.bgControl,
                        p.fgSec,
                      ),
                    if (acc.isTrial)
                      _chip(
                        acc.trialDaysLeft == null
                            ? 'Trial'
                            : 'Trial ${acc.trialDaysLeft}d',
                        p.warn.withValues(alpha: 0.18),
                        p.warn,
                      ),
                  ],
                ),
                const SizedBox(height: 14),
                Expanded(
                  child: ListView(
                    controller: sheetScroll?.controller,
                    physics: sheetScroll?.physics,
                    children: [
                      Text(
                        'COTAS & RESET',
                        style: TextStyle(
                          fontSize: 10,
                          fontWeight: FontWeight.w700,
                          letterSpacing: 0.5,
                          color: p.fgMuted,
                        ),
                      ),
                      const SizedBox(height: 8),
                      ..._buildDetailsQuotaGroups(acc, p),
                      const SizedBox(height: 16),
                      Text(
                        'MODELOS DISPONIVEIS (${acc.models.length})',
                        style: TextStyle(
                          fontSize: 10,
                          fontWeight: FontWeight.w700,
                          letterSpacing: 0.5,
                          color: p.fgMuted,
                        ),
                      ),
                      const SizedBox(height: 8),
                      if (acc.models.isEmpty)
                        Text(
                          'Nenhum modelo listado nesta leitura.',
                          style: TextStyle(color: p.fgMuted, fontSize: 13),
                        )
                      else
                        Wrap(
                          spacing: 6,
                          runSpacing: 6,
                          children: acc.models
                              .map(
                                (m) => Container(
                                  padding: const EdgeInsets.symmetric(
                                      horizontal: 10, vertical: 6),
                                  decoration: BoxDecoration(
                                    color: p.bgControl.withValues(alpha: 0.8),
                                    borderRadius: BorderRadius.circular(8),
                                    border: Border.all(color: p.border),
                                  ),
                                  child: Text(
                                    m.displayName,
                                    style: TextStyle(
                                      fontSize: 12,
                                      fontWeight: FontWeight.w500,
                                      color: p.fg,
                                    ),
                                  ),
                                ),
                              )
                              .toList(),
                        ),
                      const SizedBox(height: 8),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: GlassButton.custom(
                        surfaceStyle: GlassSurfaceStyle.solid,
                        size: GlassButtonSize.medium,
                        onTap: () async {
                          await Clipboard.setData(ClipboardData(text: acc.email));
                          if (ctx.mounted) {
                            ScaffoldMessenger.of(ctx).showSnackBar(
                              const SnackBar(
                                content: Text('E-mail copiado'),
                                duration: Duration(seconds: 2),
                              ),
                            );
                          }
                        },
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Icon(Icons.copy_rounded, size: 15, color: p.fg),
                            const SizedBox(width: 6),
                            Text('Copiar e-mail', style: TextStyle(color: p.fg, fontSize: 13, fontWeight: FontWeight.w600)),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: GlassButton.custom(
                        surfaceStyle: GlassSurfaceStyle.solid,
                        style: GlassButtonStyle.prominent,
                        tintColor: p.accent,
                        size: GlassButtonSize.medium,
                        onTap: () => Navigator.of(ctx).pop(),
                        child: const Text(
                          'Fechar',
                          style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                        ),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
          ),
        ),
        );
      },
    );
  }

  List<Widget> _buildDetailsQuotaGroups(AccountQuota acc, AgPalette p) {
    final entries = <(String, QuotaGroup?)>[
      if (acc.isCodex)
        ('CHATGPT / CODEX', acc.groups['codex'])
      else ...[
        ('GEMINI', acc.groups['gemini']),
        ('CLAUDE / GPT', acc.groups['claude_gpt']),
      ],
    ];
    return entries.map((entry) {
      final title = entry.$1;
      final grp = entry.$2;
      final rows = <(String, QuotaWindow?)>[
        ('5h', grp?.window5h),
        ('Semanal', grp?.windowWeekly),
        if (grp?.argonWeekly != null) ('Argon Sem.', grp!.argonWeekly),
      ];
      return Container(
        margin: const EdgeInsets.only(bottom: 10),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: p.bgRoot.withValues(alpha: 0.72),
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: p.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: TextStyle(
                fontSize: 10.5,
                fontWeight: FontWeight.w700,
                letterSpacing: 0.45,
                color: p.fgMuted,
              ),
            ),
            const SizedBox(height: 8),
            ...rows.asMap().entries.map((item) {
              final isLast = item.key == rows.length - 1;
              final label = item.value.$1;
              final win = item.value.$2;
              final pct = win?.remainingPct;
              final frac = pct == null ? 0.0 : (pct.clamp(0.0, 100.0) / 100.0);
              final col = p.quotaColor(pct);
              final rstFull = formatResetFull(win?.resetDateTime);
              return Padding(
                padding: EdgeInsets.only(bottom: isLast ? 0 : 10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Text(
                          label,
                          style: TextStyle(
                            fontSize: 12.5,
                            fontWeight: FontWeight.w600,
                            color: p.fg,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            rstFull,
                            textAlign: TextAlign.right,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              fontSize: 11.5,
                              color: p.fgSec,
                              fontFeatures: const [FontFeature.tabularFigures()],
                            ),
                          ),
                        ),
                        const SizedBox(width: 10),
                        SizedBox(
                          width: 42,
                          child: Text(
                            fmtPct(pct),
                            textAlign: TextAlign.right,
                            style: TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w700,
                              color: pct == null ? p.fgMuted : col,
                              fontFeatures: const [FontFeature.tabularFigures()],
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 5),
                    ClipRRect(
                      borderRadius: BorderRadius.circular(3),
                      child: TweenAnimationBuilder<double>(
                        tween: Tween(begin: _reducedMotion ? frac : 0.0, end: frac),
                        duration: LiquidGlassPhysics.reading,
                        curve: LiquidGlassPhysics.fillCurve,
                        builder: (_, value, __) => ExcludeSemantics(
                          child: LinearProgressIndicator(
                            value: value,
                            minHeight: 5,
                            backgroundColor: p.fg.withValues(alpha: 0.12),
                            valueColor: AlwaysStoppedAnimation(col),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              );
            }),
          ],
        ),
      );
    }).toList();
  }

  void _openSettings() {
    Navigator.of(context).push(
      quotaPageRoute<void>(
        context,
        transitionCornerRadius: _transitionCornerRadius(),
        builder: (_) => SettingsScreen(
          config: widget.config,
          palette: widget.palette,
          initialUpdate: widget.availableUpdate,
          onSave: widget.onSaveConfig,
          onUpdateAvailable: widget.onUpdateAvailable,
        ),
      ),
    );
  }

  List<Widget> _buildSortMenuItems(AgPalette p) {
    final baseFont = DefaultTextStyle.of(context).style.fontFamily;
    return [
      for (final opt in kSortOptions)
        GlassMenuItem(
          title: opt.$2,
          isSelected: widget.config.sortBy == opt.$1,
          titleStyle: TextStyle(
            fontFamily: baseFont,
            fontSize: 13.5,
            fontWeight: widget.config.sortBy == opt.$1
                ? FontWeight.w600
                : FontWeight.w500,
            color: p.fg,
            decoration: TextDecoration.none,
          ),
          trailing: widget.config.sortBy == opt.$1
              ? Icon(CupertinoIcons.checkmark, size: 15, color: p.ring)
              : null,
          onTap: () => widget.onSaveConfig(widget.config.copyWith(sortBy: opt.$1)),
        ),
    ];
  }

  Widget _chip(String text, Color bg, Color fg, {Color? border}) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(8),
        border: border != null ? Border.all(color: border) : null,
      ),
      child: Text(
        text,
        style: TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.w600,
          color: fg,
          fontFeatures: const [FontFeature.tabularFigures()],
        ),
      ),
    );
  }

  Widget _buildAccountCard(
    AccountQuota acc,
    AgPalette p, {
    Map<String, String> randomMap = const {},
  }) {
    final isHighlight = acc.isActiveLocal && !acc.isCodex;
    final fallbackStyle = widget.config.chartStyle;
    String styleFor(String groupKey) =>
        widget.config.randomUniqueCharts
            ? (randomMap['${acc.email}:$groupKey'] ?? fallbackStyle)
            : fallbackStyle;
    final gemStyle = styleFor('gemini');
    final c3pStyle = styleFor('claude_gpt');
    final cdxStyle = styleFor('codex');
    final fiveHourMode = widget.config.sortBy == 'reset_5h';
    final gem = acc.groups['gemini'];
    final c3p = acc.groups['claude_gpt'];
    final cdx = acc.groups['codex'];

    List<MetricSpec> metricsFor(QuotaGroup? g) {
      if (g == null) {
        return const [
          MetricSpec(label: '5h', pct: null),
          MetricSpec(label: 'Sem', pct: null),
        ];
      }
      return [
        MetricSpec(
          label: '5h',
          pct: g.window5h?.remainingPct,
          resetShort: formatResetShort(g.window5h?.resetDateTime),
        ),
        MetricSpec(
          label: 'Sem',
          pct: g.windowWeekly?.remainingPct,
          resetShort: formatResetShort(g.windowWeekly?.resetDateTime),
        ),
      ];
    }

    final rst = formatResetShort(
      acc.earliestReset(weeklyOnly: !fiveHourMode, fiveHourOnly: fiveHourMode),
    );
    final statusColor = acc.status == 'ok'
        ? p.ok
        : (acc.status == 'needs_relogin' ? p.crit : p.warn);

    // Apple HIG Rule 1: scrolling feed cards stay crisp solid surfaces (0 shader cost).
    // Tapping a card triggers an authentic iOS 26/27 liquid droplet morph into the sheet.
    return GlassMorphTrigger(
      key: _accountKey(acc),
      builder: (ctx, anchor) => QuotaPress(
        child: InkWell(
          hoverColor: Colors.transparent,
          splashFactory: NoSplash.splashFactory,
          onTap: () => _openDetails(acc, morphFrom: anchor),
          borderRadius: BorderRadius.circular(18),
          child: Container(
          decoration: BoxDecoration(
            color: isHighlight ? p.bgBest : p.bgCard,
            borderRadius: BorderRadius.circular(18),
            border: Border.all(
              color: isHighlight ? p.ring.withValues(alpha: 0.55) : p.border,
              width: isHighlight ? 1.4 : 1,
            ),
          ),
          clipBehavior: Clip.antiAlias,
          child: IntrinsicHeight(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (isHighlight) Container(width: 3.5, color: p.ring),
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(14, 12, 12, 12),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: Text(
                                acc.displayName,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: TextStyle(
                                  fontSize: 14.5,
                                  fontWeight: FontWeight.w700,
                                  color: p.fg,
                                  letterSpacing: -0.2,
                                ),
                              ),
                            ),
                            const SizedBox(width: 6),
                            if (acc.isActiveLocal)
                              _chip(
                                'Ativa',
                                p.ring.withValues(alpha: 0.18),
                                p.ring,
                                border: p.ring.withValues(alpha: 0.5),
                              ),
                            if (acc.isCodex) ...[
                              const SizedBox(width: 4),
                              _chip('Codex', p.ok.withValues(alpha: 0.18), p.ok),
                            ],
                            if (acc.familyRoleLabel.isNotEmpty) ...[
                              const SizedBox(width: 4),
                              _chip(acc.familyRoleLabel, p.bgControl, p.fgSec),
                            ],
                            if (acc.isTrial) ...[
                              const SizedBox(width: 4),
                              _chip(
                                acc.trialDaysLeft == null
                                    ? 'Trial'
                                    : 'Trial ${acc.trialDaysLeft}d',
                                (acc.trialDaysLeft != null &&
                                        acc.trialDaysLeft! <= 7)
                                    ? p.warn.withValues(alpha: 0.2)
                                    : p.bgControl,
                                (acc.trialDaysLeft != null &&
                                        acc.trialDaysLeft! <= 7)
                                    ? p.warn
                                    : p.fgSec,
                              ),
                            ],
                            const SizedBox(width: 4),
                            if (acc.shortPlan.isNotEmpty)
                              _chip(acc.shortPlan, p.bgControl, p.fgSec),
                          ],
                        ),
                        const SizedBox(height: 3),
                        Row(
                          children: [
                            Expanded(
                              child: Text(
                                '${acc.statusShort}${rst.isNotEmpty ? ' · reset $rst' : ''}',
                                style: TextStyle(
                                  fontSize: 11.5,
                                  fontWeight: FontWeight.w500,
                                  color: statusColor,
                                  fontFeatures: const [FontFeature.tabularFigures()],
                                ),
                              ),
                            ),
                            Icon(Icons.chevron_right_rounded, size: 16, color: p.fgMuted),
                          ],
                        ),
                        const SizedBox(height: 10),
                        if (acc.isCodex)
                          Row(
                            crossAxisAlignment: CrossAxisAlignment.center,
                            children: [
                              Expanded(
                                flex: isStackedChartStyle(cdxStyle) ? 6 : 5,
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      'CHATGPT / CODEX',
                                      style: TextStyle(
                                        fontSize: 10,
                                        fontWeight: FontWeight.w700,
                                        letterSpacing: 0.4,
                                        color: p.fgMuted,
                                      ),
                                    ),
                                    const SizedBox(height: 6),
                                    _animatedChartGroup(
                                      keyId: 'codex',
                                      style: cdxStyle,
                                      metrics: metricsFor(cdx),
                                      palette: p,
                                      compact: !isStackedChartStyle(cdxStyle),
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                flex: 5,
                                child: Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                                  decoration: BoxDecoration(
                                    color: p.bgRoot,
                                    borderRadius: BorderRadius.circular(10),
                                    border: Border.all(color: p.border),
                                  ),
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      _resetSummaryRow(
                                        '5h',
                                        formatResetShort(cdx?.window5h?.resetDateTime),
                                        p,
                                      ),
                                      const SizedBox(height: 4),
                                      _resetSummaryRow(
                                        'Sem',
                                        formatResetShort(cdx?.windowWeekly?.resetDateTime),
                                        p,
                                      ),
                                    ],
                                  ),
                                ),
                              ),
                            ],
                          )
                        else
                          Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      'GEMINI',
                                      style: TextStyle(
                                        fontSize: 10,
                                        fontWeight: FontWeight.w700,
                                        letterSpacing: 0.4,
                                        color: p.fgMuted,
                                      ),
                                    ),
                                    const SizedBox(height: 6),
                                    _animatedChartGroup(
                                      keyId: 'gemini',
                                      style: gemStyle,
                                      metrics: metricsFor(gem),
                                      palette: p,
                                      compact: !isStackedChartStyle(gemStyle),
                                    ),
                                    const SizedBox(height: 6),
                                    _compactGroupResets(gem, p),
                                  ],
                                ),
                              ),
                              const SizedBox(width: 14),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      'CLAUDE / GPT',
                                      style: TextStyle(
                                        fontSize: 10,
                                        fontWeight: FontWeight.w700,
                                        letterSpacing: 0.4,
                                        color: p.fgMuted,
                                      ),
                                    ),
                                    const SizedBox(height: 6),
                                    _animatedChartGroup(
                                      keyId: 'claude_gpt',
                                      style: c3pStyle,
                                      metrics: metricsFor(c3p),
                                      palette: p,
                                      compact: !isStackedChartStyle(c3pStyle),
                                    ),
                                    const SizedBox(height: 6),
                                    _compactGroupResets(c3p, p),
                                  ],
                                ),
                              ),
                            ],
                          ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    ),
    );
  }

  Widget _animatedChartGroup({
    required String keyId,
    required String style,
    required List<MetricSpec> metrics,
    required AgPalette palette,
    required bool compact,
  }) {
    return QuotaGroupCharts(
      key: ValueKey(keyId),
      style: style,
      metrics: metrics,
      palette: palette,
      compact: compact,
      animateOnEntry: _animateChartEntry && !_reducedMotion,
    );
  }

  Key _accountKey(AccountQuota account) =>
      ValueKey((account.provider, account.email));

  Map<String, String> _stylesFor(List<AccountQuota> accounts) {
    final seed = widget.config.randomUniqueCharts
        ? _randomBucket ^ (widget.config.randomChartsSeed * 2654435761)
        : null;
    final settings = (widget.config.chartStyle, seed);
    if (accounts.isNotEmpty && settings != _lastChartSettings) {
      _lastChartSettings = settings;
      _animateChartEntry = true;
      // Only the first layout of this style animates, never lazy scroll mounts.
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _animateChartEntry = false;
      });
    }
    if (seed == null) {
      _randomKey = null;
      _randomMap = const {};
    } else if (_randomKey != (accounts, seed)) {
      _randomKey = (accounts, seed);
      _randomMap = assignUniqueRandomStyles(accounts, seed: seed);
    }
    return _randomMap;
  }

  Widget _compactGroupResets(QuotaGroup? grp, AgPalette p) {
    final r5 = formatResetShort(grp?.window5h?.resetDateTime);
    final rw = formatResetShort(grp?.windowWeekly?.resetDateTime);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 5),
      decoration: BoxDecoration(
        color: p.bgRoot,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: p.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _resetSummaryRow('5h', r5, p, compact: true),
          const SizedBox(height: 2),
          _resetSummaryRow('Sem', rw, p, compact: true),
        ],
      ),
    );
  }

  Widget _resetSummaryRow(
    String label,
    String resetText,
    AgPalette p, {
    bool compact = false,
  }) {
    final value = resetText.isEmpty
        ? (compact ? '—' : 'N/D')
        : (compact || resetText == 'agora' ? resetText : 'reset $resetText');
    return Row(
      children: [
        Expanded(
          child: Text(
            label,
            style: TextStyle(fontSize: compact ? 10 : 10.5, color: p.fgMuted),
          ),
        ),
        Text(
          value,
          style: TextStyle(
            fontSize: compact ? 10 : 10.5,
            fontWeight: FontWeight.w600,
            color: resetText.isEmpty ? p.fgMuted : p.fgSec,
            fontFeatures: const [FontFeature.tabularFigures()],
          ),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.palette;
    final snap = widget.snapshot;
    final activeAcc = snap?.activeAccount;
    final list = _filteredAccounts();
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final totalCount = snap?.accounts.length ?? 0;
    final okCount = snap?.accounts.where((a) => a.status == 'ok').length ?? 0;
    final codexCount = snap?.accounts.where((a) => a.isCodex).length ?? 0;
    final reloginCount =
        snap?.accounts.where((a) => a.status == 'needs_relogin').length ?? 0;
    final randomMap = _stylesFor(snap?.accounts ?? const []);
    final accountIndices = {
      for (var i = 0; i < list.length; i++) _accountKey(list[i]): i,
    };
    Widget accountBuilder(BuildContext _, int i) =>
        _buildAccountCard(list[i], p, randomMap: randomMap);

    final filterKeys = <String>[
      'all',
      'ok',
      'codex',
      if (reloginCount > 0) 'relogin',
    ];
    final selectedFilterIdx = filterKeys.indexOf(_filter).clamp(0, filterKeys.length - 1);
    final filterSegments = <GlassSegment>[
      GlassSegment(label: 'Todas ($totalCount)'),
      GlassSegment(label: 'OK ($okCount)'),
      GlassSegment(label: 'Codex ($codexCount)'),
      if (reloginCount > 0) GlassSegment(label: 'Relogar ($reloginCount)'),
    ];

    final topInset = MediaQuery.paddingOf(context).top + 54;

    return GlassScaffold(
      backgroundColor: p.bgRoot,
      edgeStyle: _edgeStyle,
      maxSigma: 14.0,
      background: DecoratedBox(
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: isDark
                ? [
                    p.bgRoot,
                    Color.lerp(p.bgRoot, p.accent, 0.20)!,
                    Color.lerp(p.bgRoot, p.ok, 0.12)!,
                  ]
                : [
                    p.bgRoot,
                    Color.lerp(p.bgRoot, p.ring, 0.12)!,
                    Color.lerp(p.bgRoot, p.ok, 0.06)!,
                  ],
          ),
        ),
      ),
      appBar: GlassAppBar.pinned(
        backButton: false,
        title: const Text('Antigravity Cotas'),
        scrollController: _scrollCtrl,
        actions: [
          GlassBarItem.menu(
            id: 'sort_menu',
            icon: const Icon(Icons.sort_rounded, size: 20),
            label: 'Ordenar',
            menuWidth: 300,
            menuItems: _buildSortMenuItems(p),
          ),
          GlassBarItem.icon(
            id: 'refresh',
            icon: RotationTransition(
              turns: _reducedMotion
                  ? const AlwaysStoppedAnimation<double>(0)
                  : _refreshAnim,
              child: const Icon(Icons.refresh_rounded, size: 20),
            ),
            label: 'Atualizar',
            enabled: !widget.loading,
            onTap: widget.onRefresh,
          ),
          GlassBarItem.icon(
            id: 'settings',
            icon: const Icon(Icons.tune_rounded, size: 20),
            label: 'Configuracoes',
            onTap: _openSettings,
          ),
        ],
      ),
      body: Material(
        type: MaterialType.transparency,
        child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1580),
          child: RefreshIndicator(
            color: p.ring,
            edgeOffset: topInset,
            onRefresh: widget.onRefresh,
            child: CustomScrollView(
              controller: _scrollCtrl,
              slivers: [
                SliverPadding(
                  padding: EdgeInsets.fromLTRB(14, topInset, 14, 10),
                  sliver: SliverList(
                    delegate: SliverChildListDelegate([
                      if (snap != null)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 10),
                          child: Row(
                            children: [
                              Text(
                                '$okCount/$totalCount OK',
                                style: TextStyle(
                                  fontSize: 12.5,
                                  fontWeight: FontWeight.w600,
                                  color: okCount == totalCount ? p.ok : p.warn,
                                  fontFeatures: const [FontFeature.tabularFigures()],
                                ),
                              ),
                              if (activeAcc != null) ...[
                                Text(' · ', style: TextStyle(fontSize: 12.5, color: p.fgMuted)),
                                Expanded(
                                  child: Text(
                                    'Ativa: ${activeAcc.displayName}',
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(
                                      fontSize: 12.5,
                                      fontWeight: FontWeight.w600,
                                      color: p.ring,
                                    ),
                                  ),
                                ),
                              ],
                              if (widget.config.randomUniqueCharts) ...[
                                const SizedBox(width: 8),
                                InkWell(
                                  onTap: () => widget.onSaveConfig(
                                    widget.config.copyWith(
                                      randomChartsSeed: widget.config.randomChartsSeed + 1,
                                    ),
                                  ),
                                  borderRadius: BorderRadius.circular(8),
                                  child: Padding(
                                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                    child: Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Icon(Icons.shuffle_rounded, size: 13, color: p.fgSec),
                                        const SizedBox(width: 4),
                                        Text(
                                          'troca em ${minutesUntilNextRandomRotation()}m',
                                          style: TextStyle(
                                            fontSize: 11.5,
                                            fontWeight: FontWeight.w600,
                                            color: p.fgSec,
                                            fontFeatures: const [FontFeature.tabularFigures()],
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                ),
                              ],
                            ],
                          ),
                        ),
                      QuotaReveal(
                        visible: widget.availableUpdate != null,
                        child: widget.availableUpdate == null
                            ? const SizedBox.shrink()
                            : Padding(
                                padding: const EdgeInsets.only(bottom: 10),
                                child: InkWell(
                                  onTap: _openSettings,
                                  borderRadius: BorderRadius.circular(14),
                                  child: Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                                    decoration: BoxDecoration(
                                      color: p.ok.withValues(alpha: 0.16),
                                      borderRadius: BorderRadius.circular(14),
                                      border: Border.all(color: p.ok.withValues(alpha: 0.45)),
                                    ),
                                    child: Row(
                                      children: [
                                        Icon(Icons.system_update_rounded, size: 18, color: p.ok),
                                        const SizedBox(width: 8),
                                        Expanded(
                                          child: Text(
                                            'Nova versao v${widget.availableUpdate!.version} disponivel · Toque para atualizar',
                                            style: TextStyle(
                                              fontSize: 12.5,
                                              fontWeight: FontWeight.w600,
                                              color: p.fg,
                                            ),
                                          ),
                                        ),
                                        Icon(Icons.chevron_right_rounded, size: 18, color: p.ok),
                                      ],
                                    ),
                                  ),
                                ),
                              ),
                      ),
                      QuotaReveal(
                        visible: widget.error != null,
                        child: widget.error == null
                            ? const SizedBox.shrink()
                            : Padding(
                                padding: const EdgeInsets.only(bottom: 10),
                                child: Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                                  decoration: BoxDecoration(
                                    color: p.crit.withValues(alpha: 0.16),
                                    borderRadius: BorderRadius.circular(14),
                                    border: Border.all(color: p.crit.withValues(alpha: 0.45)),
                                  ),
                                  child: Row(
                                    children: [
                                      Icon(Icons.error_outline_rounded, size: 18, color: p.crit),
                                      const SizedBox(width: 8),
                                      Expanded(
                                        child: Text(
                                          widget.error!,
                                          style: TextStyle(fontSize: 12, color: p.fg),
                                        ),
                                      ),
                                      TextButton(
                                        onPressed: widget.onRefresh,
                                        child: Text('Tentar', style: TextStyle(color: p.crit)),
                                      ),
                                    ],
                                  ),
                                ),
                              ),
                      ),
                      if (widget.config.url.isEmpty)
                        Container(
                          padding: const EdgeInsets.all(14),
                          decoration: BoxDecoration(
                            color: p.bgCard,
                            borderRadius: BorderRadius.circular(16),
                            border: Border.all(color: p.border),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'Configure o Cloudflare Sync',
                                style: TextStyle(
                                  fontSize: 14,
                                  fontWeight: FontWeight.w700,
                                  color: p.fg,
                                ),
                              ),
                              const SizedBox(height: 4),
                              Text(
                                'Abra Configuracoes e informe a URL do Worker e o READ_TOKEN.',
                                style: TextStyle(fontSize: 12, color: p.fgSec),
                              ),
                            ],
                          ),
                        ),
                      if (snap != null) ...[
                        GlassSearchBar(
                          controller: _searchCtrl,
                          useOwnLayer: true,
                          placeholder: 'Buscar e-mail, apelido ou plano',
                          onChanged: (v) => setState(() => _search = v.trim().toLowerCase()),
                          onCancel: () {
                            _searchCtrl.clear();
                            setState(() => _search = '');
                          },
                        ),
                        const SizedBox(height: 10),
                        GlassSegmentedControl(
                          indicatorJelly: LiquidGlassPhysics.jelly,
                          useOwnLayer: true,
                          selectedIndex: selectedFilterIdx,
                          onSegmentSelected: (i) => setState(() => _filter = filterKeys[i]),
                          segments: filterSegments,
                        ),
                      ],
                    ]),
                  ),
                ),
                if (snap != null)
                  SliverLayoutBuilder(
                    builder: (ctx, constraints) {
                      final w = constraints.crossAxisExtent;
                      final cols = w >= 1460 ? 4 : (w >= 1060 ? 3 : (w >= 700 ? 2 : 1));
                      if (cols == 1) {
                        return SliverPadding(
                          padding: const EdgeInsets.fromLTRB(14, 2, 14, 28),
                          sliver: SliverList.separated(
                            itemCount: list.length,
                            separatorBuilder: (_, __) => const SizedBox(height: 10),
                            findItemIndexCallback: (key) => accountIndices[key],
                            itemBuilder: accountBuilder,
                          ),
                        );
                      }
                      return SliverPadding(
                        padding: const EdgeInsets.fromLTRB(14, 2, 14, 28),
                        sliver: SliverGrid.builder(
                          gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                            crossAxisCount: cols,
                            crossAxisSpacing: 12,
                            mainAxisSpacing: 12,
                            mainAxisExtent: 226,
                          ),
                          itemCount: list.length,
                          findChildIndexCallback: (key) => accountIndices[key],
                          itemBuilder: accountBuilder,
                        ),
                      );
                    },
                  ),
              ],
            ),
          ),
        ),
      ),
      ),
    );
  }
}
