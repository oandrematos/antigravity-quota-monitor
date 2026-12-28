import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../models/quota_models.dart';
import '../services/ota_service.dart';
import '../services/sync_service.dart';
import '../theme/ag_themes.dart';
import '../widgets/quota_charts.dart';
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

class _HomeScreenState extends State<HomeScreen> {
  final TextEditingController _searchCtrl = TextEditingController();
  String _search = '';
  String _filter = 'all';

  @override
  void dispose() {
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

  void _openDetails(AccountQuota acc) {
    final p = widget.palette;
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      backgroundColor: p.bgCard,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) {
        return DraggableScrollableSheet(
          expand: false,
          initialChildSize: 0.62,
          minChildSize: 0.35,
          maxChildSize: 0.92,
          builder: (_, scrollCtrl) {
            return SafeArea(
              top: false,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(18, 2, 18, 14),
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
                          _chip('Ativa', p.ring.withValues(alpha: 0.18), p.ring,
                              border: p.ring.withValues(alpha: 0.5)),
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
                    Expanded(
                      child: acc.models.isEmpty
                          ? Text(
                              'Sem detalhe por modelo nesta leitura.',
                              style: TextStyle(color: p.fgMuted, fontSize: 13),
                            )
                          : ListView.separated(
                              controller: scrollCtrl,
                              itemCount: acc.models.length,
                              separatorBuilder: (_, __) =>
                                  Divider(height: 1, color: p.border),
                              itemBuilder: (_, i) {
                                final m = acc.models[i];
                                final pct = m.remainingPct;
                                final frac = pct == null
                                    ? 0.0
                                    : (pct.clamp(0, 100) / 100);
                                final col = p.quotaColor(pct);
                                final rst = formatResetShort(
                                  m.resetTime == null
                                      ? null
                                      : DateTime.tryParse(m.resetTime!)?.toUtc(),
                                );
                                return Padding(
                                  padding:
                                      const EdgeInsets.symmetric(vertical: 9),
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Row(
                                        children: [
                                          Expanded(
                                            child: Text(
                                              m.displayName,
                                              style: TextStyle(
                                                fontSize: 13,
                                                fontWeight: FontWeight.w500,
                                                color: p.fg,
                                              ),
                                            ),
                                          ),
                                          Text(
                                            fmtPct(pct),
                                            style: TextStyle(
                                              fontSize: 13,
                                              fontWeight: FontWeight.w700,
                                              color: col,
                                              fontFeatures: const [
                                                FontFeature.tabularFigures()
                                              ],
                                            ),
                                          ),
                                        ],
                                      ),
                                      const SizedBox(height: 5),
                                      ClipRRect(
                                        borderRadius: BorderRadius.circular(2),
                                        child: LinearProgressIndicator(
                                          value: frac,
                                          minHeight: 4,
                                          backgroundColor:
                                              p.fg.withValues(alpha: 0.12),
                                          valueColor:
                                              AlwaysStoppedAnimation(col),
                                        ),
                                      ),
                                      if (rst.isNotEmpty) ...[
                                        const SizedBox(height: 3),
                                        Text(
                                          'reset $rst',
                                          style: TextStyle(
                                            fontSize: 10.5,
                                            color: p.fgMuted,
                                            fontFeatures: const [
                                              FontFeature.tabularFigures()
                                            ],
                                          ),
                                        ),
                                      ],
                                    ],
                                  ),
                                );
                              },
                            ),
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton.icon(
                            onPressed: () async {
                              await Clipboard.setData(
                                  ClipboardData(text: acc.email));
                              if (ctx.mounted) {
                                ScaffoldMessenger.of(ctx).showSnackBar(
                                  const SnackBar(
                                    content: Text('E-mail copiado'),
                                    duration: Duration(seconds: 2),
                                  ),
                                );
                              }
                            },
                            icon: const Icon(Icons.copy_rounded, size: 16),
                            label: const Text('Copiar e-mail'),
                            style: OutlinedButton.styleFrom(
                              minimumSize: const Size.fromHeight(44),
                              foregroundColor: p.fg,
                              side: BorderSide(color: p.border),
                              shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(10),
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: ElevatedButton(
                            onPressed: () => Navigator.of(ctx).pop(),
                            style: ElevatedButton.styleFrom(
                              minimumSize: const Size.fromHeight(44),
                              backgroundColor: p.accent,
                              foregroundColor: p.accentFg,
                              elevation: 0,
                              shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(10),
                              ),
                            ),
                            child: const Text('Fechar'),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            );
          },
        );
      },
    );
  }

  void _openSettings() {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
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

  Widget _buildFilterChip(String key, String label, int count, AgPalette p) {
    final active = _filter == key;
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: InkWell(
        onTap: () => setState(() => _filter = key),
        borderRadius: BorderRadius.circular(10),
        child: Container(
          height: 36,
          padding: const EdgeInsets.symmetric(horizontal: 12),
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: active ? p.accent : p.bgControl,
            borderRadius: BorderRadius.circular(10),
            border: active ? null : Border.all(color: p.border),
          ),
          child: Text(
            '$label ($count)',
            style: TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: active ? p.accentFg : p.fgSec,
              fontFeatures: const [FontFeature.tabularFigures()],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildAccountCard(AccountQuota acc, AgPalette p) {
    final isHighlight = acc.isActiveLocal && !acc.isCodex;
    final style = widget.config.chartStyle;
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

    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: () => _openDetails(acc),
        borderRadius: BorderRadius.circular(14),
        child: Container(
          decoration: BoxDecoration(
            color: isHighlight ? p.bgBest : p.bgCard,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(
              color: isHighlight ? p.ring.withValues(alpha: 0.45) : p.border,
            ),
          ),
          clipBehavior: Clip.antiAlias,
          child: IntrinsicHeight(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (isHighlight)
                  Container(width: 3.5, color: p.ring),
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
                              _chip('Ativa', p.ring.withValues(alpha: 0.18),
                                  p.ring,
                                  border: p.ring.withValues(alpha: 0.5)),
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
                                  fontFeatures: const [
                                    FontFeature.tabularFigures()
                                  ],
                                ),
                              ),
                            ),
                            Icon(
                              Icons.chevron_right_rounded,
                              size: 16,
                              color: p.fgMuted,
                            ),
                          ],
                        ),
                        const SizedBox(height: 10),
                        if (acc.isCodex)
                          Row(
                            crossAxisAlignment: CrossAxisAlignment.center,
                            children: [
                              Expanded(
                                flex: isStackedChartStyle(style) ? 6 : 5,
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
                                    QuotaGroupCharts(
                                      style: style,
                                      metrics: metricsFor(cdx),
                                      palette: p,
                                      compact: !isStackedChartStyle(style),
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                flex: 5,
                                child: Container(
                                  padding: const EdgeInsets.symmetric(
                                      horizontal: 10, vertical: 8),
                                  decoration: BoxDecoration(
                                    color: p.bgRoot,
                                    borderRadius: BorderRadius.circular(10),
                                    border: Border.all(color: p.border),
                                  ),
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      _resetSummaryRow(
                                        '5h',
                                        formatResetShort(
                                            cdx?.window5h?.resetDateTime),
                                        p,
                                      ),
                                      const SizedBox(height: 4),
                                      _resetSummaryRow(
                                        'Sem',
                                        formatResetShort(
                                            cdx?.windowWeekly?.resetDateTime),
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
                                    QuotaGroupCharts(
                                      style: style,
                                      metrics: metricsFor(gem),
                                      palette: p,
                                      compact: !isStackedChartStyle(style),
                                    ),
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
                                    QuotaGroupCharts(
                                      style: style,
                                      metrics: metricsFor(c3p),
                                      palette: p,
                                      compact: !isStackedChartStyle(style),
                                    ),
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
    );
  }

  Widget _resetSummaryRow(String label, String resetText, AgPalette p) {
    return Row(
      children: [
        Expanded(
          child: Text(
            label,
            style: TextStyle(fontSize: 10.5, color: p.fgMuted),
          ),
        ),
        Text(
          resetText.isEmpty ? 'N/D' : 'reset $resetText',
          style: TextStyle(
            fontSize: 10.5,
            fontWeight: FontWeight.w600,
            color: p.fgSec,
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

    final totalCount = snap?.accounts.length ?? 0;
    final okCount = snap?.accounts.where((a) => a.status == 'ok').length ?? 0;
    final codexCount = snap?.accounts.where((a) => a.isCodex).length ?? 0;
    final reloginCount =
        snap?.accounts.where((a) => a.status == 'needs_relogin').length ?? 0;

    return Scaffold(
      backgroundColor: p.bgRoot,
      body: SafeArea(
        bottom: false,
        child: Column(
          children: [
            // Header fixo estilo Liquid Glass sutil
            Container(
              padding: const EdgeInsets.fromLTRB(16, 8, 8, 8),
              decoration: BoxDecoration(
                color: p.bgCard,
                border: Border(bottom: BorderSide(color: p.border)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        width: 28,
                        height: 28,
                        decoration: BoxDecoration(
                          borderRadius: BorderRadius.circular(8),
                          gradient: LinearGradient(
                            begin: Alignment.bottomLeft,
                            end: Alignment.topRight,
                            colors: [p.ok, p.ring],
                          ),
                        ),
                        child: const Icon(
                          Icons.hourglass_bottom_rounded,
                          size: 16,
                          color: Colors.white,
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          'Antigravity Cotas',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w700,
                            letterSpacing: -0.3,
                            color: p.fg,
                          ),
                        ),
                      ),
                      PopupMenuButton<String>(
                        tooltip: 'Ordenar',
                        icon: Icon(Icons.sort_rounded, color: p.fgSec),
                        constraints: const BoxConstraints(minWidth: 44, minHeight: 44),
                        initialValue: widget.config.sortBy,
                        onSelected: (k) =>
                            widget.onSaveConfig(widget.config.copyWith(sortBy: k)),
                        itemBuilder: (_) => kSortOptions
                            .map((opt) => PopupMenuItem<String>(
                                  value: opt.$1,
                                  child: Text(opt.$2),
                                ))
                            .toList(),
                      ),
                      IconButton(
                        tooltip: 'Atualizar',
                        constraints: const BoxConstraints(minWidth: 44, minHeight: 44),
                        icon: widget.loading
                            ? SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                  color: p.ring,
                                ),
                              )
                            : Icon(Icons.refresh_rounded, color: p.fgSec),
                        onPressed: widget.loading ? null : widget.onRefresh,
                      ),
                      IconButton(
                        tooltip: 'Configuracoes',
                        constraints: const BoxConstraints(minWidth: 44, minHeight: 44),
                        icon: Icon(Icons.tune_rounded, color: p.fgSec),
                        onPressed: _openSettings,
                      ),
                    ],
                  ),
                  if (snap != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 2),
                      child: InkWell(
                        onTap: activeAcc != null
                            ? () => _openDetails(activeAcc)
                            : null,
                        borderRadius: BorderRadius.circular(6),
                        child: Padding(
                          padding: const EdgeInsets.symmetric(vertical: 2),
                          child: Row(
                            children: [
                              Text(
                                '$okCount/$totalCount OK',
                                style: TextStyle(
                                  fontSize: 12,
                                  fontWeight: FontWeight.w600,
                                  color: okCount == totalCount ? p.ok : p.warn,
                                  fontFeatures: const [
                                    FontFeature.tabularFigures()
                                  ],
                                ),
                              ),
                              if (activeAcc != null) ...[
                                Text(' · ',
                                    style: TextStyle(
                                        fontSize: 12, color: p.fgMuted)),
                                Expanded(
                                  child: Text(
                                    'Ativa: ${activeAcc.displayName}',
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(
                                      fontSize: 12,
                                      fontWeight: FontWeight.w600,
                                      color: p.ring,
                                    ),
                                  ),
                                ),
                              ],
                            ],
                          ),
                        ),
                      ),
                    ),
                ],
              ),
            ),

            // Banner de atualizacao OTA disponivel
            if (widget.availableUpdate != null)
              InkWell(
                onTap: _openSettings,
                child: Container(
                  width: double.infinity,
                  margin: const EdgeInsets.fromLTRB(14, 10, 14, 0),
                  padding:
                      const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
                  decoration: BoxDecoration(
                    color: p.ok.withValues(alpha: 0.14),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: p.ok.withValues(alpha: 0.4)),
                  ),
                  child: Row(
                    children: [
                      Icon(Icons.system_update_rounded, size: 18, color: p.ok),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          'Nova versao v${widget.availableUpdate!.version} disponivel · Toque para atualizar',
                          style: TextStyle(
                            fontSize: 12,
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

            // Banner de erro semantico
            if (widget.error != null)
              Container(
                margin: const EdgeInsets.fromLTRB(14, 10, 14, 0),
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                decoration: BoxDecoration(
                  color: p.crit.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: p.crit.withValues(alpha: 0.4)),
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

            // Aviso inicial se nao configurado
            if (widget.config.url.isEmpty)
              Container(
                width: double.infinity,
                margin: const EdgeInsets.all(14),
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: p.bgCard,
                  borderRadius: BorderRadius.circular(14),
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

            // Busca e filtros em 2 linhas (sem truncar!)
            if (snap != null) ...[
              Padding(
                padding: const EdgeInsets.fromLTRB(14, 10, 14, 10),
                child: Column(
                  children: [
                    SizedBox(
                      height: 44,
                      child: TextField(
                        controller: _searchCtrl,
                        style: TextStyle(color: p.fg, fontSize: 13.5),
                        decoration: InputDecoration(
                          isDense: true,
                          hintText: 'Buscar e-mail, apelido ou plano',
                          hintStyle: TextStyle(color: p.fgMuted, fontSize: 13),
                          prefixIcon: Icon(Icons.search_rounded,
                              size: 20, color: p.fgMuted),
                          suffixIcon: _search.isNotEmpty
                              ? IconButton(
                                  icon: Icon(Icons.close_rounded,
                                      size: 18, color: p.fgMuted),
                                  onPressed: () {
                                    _searchCtrl.clear();
                                    setState(() => _search = '');
                                  },
                                )
                              : null,
                          filled: true,
                          fillColor: p.bgControl,
                          contentPadding:
                              const EdgeInsets.symmetric(vertical: 10),
                          enabledBorder: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(12),
                            borderSide: BorderSide(color: p.border),
                          ),
                          focusedBorder: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(12),
                            borderSide: BorderSide(color: p.ring, width: 1.5),
                          ),
                        ),
                        onChanged: (v) =>
                            setState(() => _search = v.trim().toLowerCase()),
                      ),
                    ),
                    const SizedBox(height: 8),
                    SizedBox(
                      height: 36,
                      child: ListView(
                        scrollDirection: Axis.horizontal,
                        children: [
                          _buildFilterChip('all', 'Todas', totalCount, p),
                          _buildFilterChip('ok', 'OK', okCount, p),
                          _buildFilterChip('codex', 'Codex', codexCount, p),
                          if (reloginCount > 0)
                            _buildFilterChip(
                                'relogin', 'Relogar', reloginCount, p),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: RefreshIndicator(
                  color: p.ring,
                  onRefresh: widget.onRefresh,
                  child: Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 1580),
                      child: LayoutBuilder(
                        builder: (ctx, constraints) {
                          final w = constraints.maxWidth;
                          final cols = w >= 1460
                              ? 4
                              : (w >= 1060 ? 3 : (w >= 700 ? 2 : 1));
                          if (cols == 1) {
                            return ListView.separated(
                              padding: const EdgeInsets.fromLTRB(14, 0, 14, 24),
                              itemCount: list.length,
                              separatorBuilder: (_, __) =>
                                  const SizedBox(height: 10),
                              itemBuilder: (_, i) => _buildAccountCard(list[i], p),
                            );
                          }
                          return GridView.builder(
                            padding: const EdgeInsets.fromLTRB(14, 0, 14, 24),
                            gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                              crossAxisCount: cols,
                              crossAxisSpacing: 12,
                              mainAxisSpacing: 12,
                              mainAxisExtent: 174,
                            ),
                            itemCount: list.length,
                            itemBuilder: (_, i) => _buildAccountCard(list[i], p),
                          );
                        },
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
