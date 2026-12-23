import 'package:flutter/material.dart';
import '../models/quota_models.dart';
import '../services/sync_service.dart';
import '../theme/ag_themes.dart';
import '../widgets/quota_charts.dart';
import 'settings_screen.dart';

class HomeScreen extends StatefulWidget {
  final SyncConfig config;
  final QuotaSnapshot? snapshot;
  final bool loading;
  final String? error;
  final AgPalette palette;
  final Future<void> Function() onRefresh;
  final Future<void> Function(SyncConfig) onSaveConfig;

  const HomeScreen({
    super.key,
    required this.config,
    required this.snapshot,
    required this.loading,
    required this.error,
    required this.palette,
    required this.onRefresh,
    required this.onSaveConfig,
  });

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  String _search = '';
  String _filter = 'all';

  List<AccountQuota> _filteredAccounts() {
    final snap = widget.snapshot;
    if (snap == null) return const [];
    final sorted = sortAccounts(snap.accounts, widget.config.sortBy);
    return sorted.where((a) {
      if (_filter == 'ok' && a.status != 'ok') return false;
      if (_filter == 'codex' && !a.isCodex) return false;
      if (_filter == 'relogin' && a.status != 'needs_relogin') return false;
      if (_search.isNotEmpty) {
        final hay = '${a.email} ${a.label} ${a.planName ?? ''} ${a.familyRoleLabel} ${a.familyGroup}'.toLowerCase();
        if (!hay.contains(_search)) return false;
      }
      return true;
    }).toList();
  }

  void _openDetails(AccountQuota acc) {
    final p = widget.palette;
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: p.bgCard,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(14))),
      builder: (ctx) {
        return Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(acc.email, style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700, color: p.fg)),
              const SizedBox(height: 4),
              Text(
                '${acc.planName ?? acc.shortPlan} · ${acc.statusShort}'
                '${acc.familyRoleLabel.isNotEmpty ? ' · ${acc.familyRoleLabel}' : ''}'
                '${acc.isTrial ? ' · Trial ate ${acc.trialEndsAt ?? 'N/D'}' : ''}',
                style: TextStyle(fontSize: 12, color: p.fgSec),
              ),
              const SizedBox(height: 12),
              Flexible(
                child: ListView(
                  shrinkWrap: true,
                  children: acc.models.isEmpty
                      ? [Text('Sem detalhe por modelo nesta leitura.', style: TextStyle(color: p.fgMuted))]
                      : acc.models
                          .map((m) => Padding(
                                padding: const EdgeInsets.symmetric(vertical: 3),
                                child: Row(
                                  children: [
                                    Expanded(child: Text(m.displayName, style: TextStyle(fontSize: 12.5, color: p.fg))),
                                    Text(fmtPct(m.remainingPct), style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: p.quotaColor(m.remainingPct))),
                                  ],
                                ),
                              ))
                          .toList(),
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _chip(String text, Color bg, Color fg, {Color? border}) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(6),
        border: border != null ? Border.all(color: border) : null,
      ),
      child: Text(text, style: TextStyle(fontSize: 10, fontWeight: FontWeight.w600, color: fg)),
    );
  }

  Widget _buildAccountCard(AccountQuota acc, AgPalette p) {
    final isHighlight = acc.isActiveLocal && !acc.isCodex;
    final style = widget.config.chartStyle;
    final weeklyMode = widget.config.sortBy == 'reset_weekly';
    final gem = acc.groups['gemini'];
    final c3p = acc.groups['claude_gpt'];
    final cdx = acc.groups['codex'];

    List<MetricSpec> metricsFor(QuotaGroup? g) {
      if (g == null) return const [MetricSpec(label: '5h', pct: null), MetricSpec(label: 'Sem', pct: null)];
      return [
        MetricSpec(label: '5h', pct: g.window5h?.remainingPct, resetShort: formatResetShort(g.window5h?.resetDateTime)),
        MetricSpec(label: 'Sem', pct: g.windowWeekly?.remainingPct, resetShort: formatResetShort(g.windowWeekly?.resetDateTime)),
      ];
    }

    final rst = formatResetShort(acc.earliestReset(weeklyOnly: weeklyMode, fiveHourOnly: widget.config.sortBy == 'reset_5h'));

    return InkWell(
      onTap: () => _openDetails(acc),
      borderRadius: BorderRadius.circular(10),
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: isHighlight ? p.bgBest : p.bgCard,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(
            color: isHighlight ? p.ring.withValues(alpha: 0.7) : p.border,
            width: isHighlight ? 1.4 : 1,
          ),
        ),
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
                    style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: p.fg),
                  ),
                ),
                const SizedBox(width: 6),
                if (acc.isActiveLocal) _chip('Ativa', p.ring.withValues(alpha: 0.18), p.ring, border: p.ring.withValues(alpha: 0.5)),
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
                    acc.trialDaysLeft == null ? 'Trial' : 'Trial ${acc.trialDaysLeft}d',
                    (acc.trialDaysLeft != null && acc.trialDaysLeft! <= 7) ? p.warn.withValues(alpha: 0.2) : p.bgControl,
                    (acc.trialDaysLeft != null && acc.trialDaysLeft! <= 7) ? p.warn : p.fgSec,
                  ),
                ],
                const SizedBox(width: 4),
                _chip(acc.shortPlan.isEmpty ? acc.statusShort : acc.shortPlan, p.bgControl, p.fgSec),
              ],
            ),
            const SizedBox(height: 2),
            Text(
              '${acc.statusShort}${rst.isNotEmpty ? ' · reset $rst' : ''}',
              style: TextStyle(fontSize: 10.5, color: acc.status == 'ok' ? p.ok : p.warn),
            ),
            const SizedBox(height: 10),
            if (acc.isCodex) ...[
              Text('CHATGPT / CODEX', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w700, color: p.fgMuted)),
              const SizedBox(height: 4),
              QuotaGroupCharts(style: style, metrics: metricsFor(cdx), palette: p),
            ] else
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('GEMINI', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w700, color: p.fgMuted)),
                        const SizedBox(height: 4),
                        QuotaGroupCharts(style: style, metrics: metricsFor(gem), palette: p, compact: style != 'horizontal' && style != 'segmented'),
                      ],
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('CLAUDE / GPT', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w700, color: p.fgMuted)),
                        const SizedBox(height: 4),
                        QuotaGroupCharts(style: style, metrics: metricsFor(c3p), palette: p, compact: style != 'horizontal' && style != 'segmented'),
                      ],
                    ),
                  ),
                ],
              ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.palette;
    final snap = widget.snapshot;
    final activeAcc = snap?.activeAccount;
    final list = _filteredAccounts();

    return Scaffold(
      backgroundColor: p.bgRoot,
      appBar: AppBar(
        backgroundColor: p.bgCard,
        foregroundColor: p.fg,
        elevation: 0,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Antigravity Cotas', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
            if (snap != null)
              Text(
                '${snap.okCount}/${snap.total} OK${activeAcc != null ? ' · Ativa: ${activeAcc.displayName}' : ''}',
                style: TextStyle(fontSize: 11, color: p.ring),
              ),
          ],
        ),
        actions: [
          PopupMenuButton<String>(
            tooltip: 'Ordenar',
            icon: const Icon(Icons.sort),
            initialValue: widget.config.sortBy,
            onSelected: (k) => widget.onSaveConfig(widget.config.copyWith(sortBy: k)),
            itemBuilder: (_) => kSortOptions
                .map((opt) => PopupMenuItem<String>(value: opt.$1, child: Text(opt.$2)))
                .toList(),
          ),
          IconButton(
            tooltip: 'Atualizar',
            icon: widget.loading
                ? SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: p.ring))
                : const Icon(Icons.refresh),
            onPressed: widget.loading ? null : widget.onRefresh,
          ),
          IconButton(
            tooltip: 'Configuracoes',
            icon: const Icon(Icons.settings_outlined),
            onPressed: () {
              Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => SettingsScreen(
                    config: widget.config,
                    palette: p,
                    onSave: widget.onSaveConfig,
                  ),
                ),
              );
            },
          ),
        ],
      ),
      body: Column(
        children: [
          if (widget.error != null)
            Container(
              width: double.infinity,
              color: p.warn.withValues(alpha: 0.15),
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
              child: Text(widget.error!, style: TextStyle(fontSize: 12, color: p.warn)),
            ),
          if (widget.config.url.isEmpty)
            Container(
              width: double.infinity,
              margin: const EdgeInsets.all(14),
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(color: p.bgCard, borderRadius: BorderRadius.circular(10), border: Border.all(color: p.border)),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Configure o Cloudflare Sync', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700, color: p.fg)),
                  const SizedBox(height: 4),
                  Text('Abra Configuracoes e informe a URL do seu Worker e o READ_TOKEN para sincronizar suas cotas ao vivo.', style: TextStyle(fontSize: 12, color: p.fgSec)),
                ],
              ),
            ),
          if (snap != null) ...[
            Padding(
              padding: const EdgeInsets.fromLTRB(12, 10, 12, 6),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      style: TextStyle(color: p.fg, fontSize: 13),
                      decoration: InputDecoration(
                        isDense: true,
                        hintText: 'Filtrar e-mail, plano ou familia...',
                        hintStyle: TextStyle(color: p.fgMuted, fontSize: 12.5),
                        prefixIcon: Icon(Icons.search, size: 18, color: p.fgMuted),
                        filled: true,
                        fillColor: p.bgCard,
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: BorderSide(color: p.border)),
                      ),
                      onChanged: (v) => setState(() => _search = v.trim().toLowerCase()),
                    ),
                  ),
                  const SizedBox(width: 8),
                  for (final f in const [('all', 'Todas'), ('ok', 'OK'), ('codex', 'Codex')])
                    Padding(
                      padding: const EdgeInsets.only(left: 4),
                      child: ChoiceChip(
                        label: Text(f.$2, style: const TextStyle(fontSize: 11)),
                        selected: _filter == f.$1,
                        onSelected: (_) => setState(() => _filter = f.$1),
                      ),
                    ),
                ],
              ),
            ),
            Expanded(
              child: RefreshIndicator(
                onRefresh: widget.onRefresh,
                child: LayoutBuilder(
                  builder: (ctx, constraints) {
                    final cols = constraints.maxWidth >= 1080 ? 3 : (constraints.maxWidth >= 700 ? 2 : 1);
                    if (cols == 1) {
                      return ListView.separated(
                        padding: const EdgeInsets.all(12),
                        itemCount: list.length,
                        separatorBuilder: (_, __) => const SizedBox(height: 10),
                        itemBuilder: (_, i) => _buildAccountCard(list[i], p),
                      );
                    }
                    return GridView.builder(
                      padding: const EdgeInsets.all(12),
                      gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                        crossAxisCount: cols,
                        crossAxisSpacing: 12,
                        mainAxisSpacing: 12,
                        mainAxisExtent: 158,
                      ),
                      itemCount: list.length,
                      itemBuilder: (_, i) => _buildAccountCard(list[i], p),
                    );
                  },
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
