import 'dart:io' show Process, ProcessStartMode;
import 'package:flutter/foundation.dart' show defaultTargetPlatform;
import 'package:flutter/material.dart';
import 'package:liquid_glass_widgets/liquid_glass_widgets.dart';
import '../models/quota_models.dart';
import '../services/ota_service.dart';
import '../services/sync_service.dart';
import '../services/vault_service.dart';
import '../theme/ag_themes.dart';
import '../theme/liquid_glass_tokens.dart';
import '../widgets/quota_charts.dart';
import '../widgets/quota_motion.dart';
import 'liquid_glass_golden_screen.dart';
import 'meter_gallery_screen.dart';

class SettingsScreen extends StatefulWidget {
  final SyncConfig config;
  final AgPalette palette;
  final AppReleaseMeta? initialUpdate;
  final Future<void> Function(SyncConfig) onSave;
  final void Function(AppReleaseMeta?)? onUpdateAvailable;

  const SettingsScreen({
    super.key,
    required this.config,
    required this.palette,
    this.initialUpdate,
    required this.onSave,
    this.onUpdateAvailable,
  });

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  final ScrollController _scrollCtrl = ScrollController();
  late TextEditingController _urlCtrl;
  late TextEditingController _tokCtrl;
  late TextEditingController _vaultPwdCtrl;
  late SyncConfig _draft;

  bool get _useGlassEffects =>
      !_draft.reduceTransparency && _draft.glassMode != 't0';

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
  String? _vaultStatus;
  bool _vaultOk = false;
  InstalledAppInfo? _appInfo;
  AppReleaseMeta? _otaMeta;
  String? _otaStatus;
  bool _otaBusy = false;
  bool _otaOk = false;
  double _otaProgress = 0.0;

  @override
  void initState() {
    super.initState();
    _draft = widget.config;
    _urlCtrl = TextEditingController(text: _draft.url);
    _tokCtrl = TextEditingController(text: _draft.readToken);
    _vaultPwdCtrl = TextEditingController();
    _otaMeta = widget.initialUpdate;
    if (_otaMeta != null) {
      _otaOk = true;
      _otaStatus = 'Nova versao v${_otaMeta!.version} disponivel para instalacao.';
    }
    _loadAppInfo();
  }

  Future<void> _loadAppInfo() async {
    try {
      final info = await OtaService.getInstalledInfo();
      if (!mounted) return;
      setState(() => _appInfo = info);
    } catch (_) {}
  }

  Future<void> _checkOta() async {
    setState(() {
      _otaBusy = true;
      _otaOk = false;
      _otaProgress = 0.0;
      _otaStatus = 'Consultando Worker Cloudflare...';
    });
    try {
      final res = await OtaService.checkForUpdate(
        _urlCtrl.text.trim(),
        _tokCtrl.text.trim(),
        force: true,
      );
      if (!mounted) return;
      setState(() {
        _appInfo = res.installed;
        _otaBusy = false;
        if (res.hasUpdate && res.latest != null) {
          _otaMeta = res.latest;
          _otaOk = true;
          _otaStatus = 'Nova versao v${res.latest!.version} (build ${res.latest!.versionCode}) · ${(res.latest!.size / (1024 * 1024)).toStringAsFixed(1)} MB';
          widget.onUpdateAvailable?.call(res.latest);
        } else if (res.latest != null) {
          _otaMeta = null;
          _otaOk = true;
          _otaStatus = 'Voce ja esta na versao mais recente (v${res.installed.versionName}).';
          widget.onUpdateAvailable?.call(null);
        } else {
          _otaMeta = null;
          _otaOk = true;
          _otaStatus = 'Nenhuma release Android publicada no canal OTA ainda.';
        }
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _otaBusy = false;
        _otaOk = false;
        _otaStatus = 'Erro ao verificar OTA: $e';
      });
    }
  }

  Future<void> _installOta() async {
    final meta = _otaMeta;
    if (meta == null) return;
    setState(() {
      _otaBusy = true;
      _otaOk = false;
      _otaProgress = 0.0;
      _otaStatus = 'Preparando download seguro...';
    });
    try {
      final outcome = await OtaService.downloadAndInstall(
        _urlCtrl.text.trim(),
        _tokCtrl.text.trim(),
        meta,
        onProgress: (rec, tot, msg) {
          if (!mounted) return;
          final mbRec = (rec / (1024 * 1024)).toStringAsFixed(1);
          final mbTot = (tot / (1024 * 1024)).toStringAsFixed(1);
          setState(() {
            _otaProgress = tot > 0 ? (rec / tot).clamp(0.0, 1.0) : 0.0;
            _otaStatus = '$msg ($mbRec / $mbTot MB)';
          });
        },
      );
      if (!mounted) return;
      setState(() {
        _otaBusy = false;
        _otaOk = true;
        _otaStatus = outcome == 'permission_required'
            ? 'Autorize "Instalar apps desconhecidos" e toque em Baixar e instalar novamente.'
            : 'Instalador aberto! Confirme a atualizacao para v${meta.version}.';
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _otaBusy = false;
        _otaOk = false;
        _otaStatus = 'Falha no OTA: $e';
      });
    }
  }

  Future<void> _openMeterGallery() async {
    final picked = await Navigator.of(context).push<String>(
      quotaPageRoute<String>(
        context,
        transitionCornerRadius: _transitionCornerRadius(),
        builder: (_) => MeterGalleryScreen(
          selectedStyle: _draft.chartStyle,
          favoriteStyles: _draft.favoriteStyles,
          recentStyles: _draft.recentStyles,
          themeId: _draft.themeId,
          palette: widget.palette,
          glassMode: _draft.glassMode,
          reduceTransparency: _draft.reduceTransparency,
          onFavoritesChanged: (favs) {
            if (!mounted) return;
            setState(() => _draft = _draft.copyWith(favoriteStyles: favs));
          },
        ),
      ),
    );
    if (picked != null && mounted) {
      _selectStyle(picked);
    }
  }

  Widget _buildGlassLauncher(AgPalette p) {
    return GlassButton.custom(
      surfaceStyle: GlassSurfaceStyle.solid,
      style: GlassButtonStyle.prominent,
      tintColor: p.accent,
      size: GlassButtonSize.medium,
      onTap: _openMeterGallery,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.grid_view_rounded, size: 16),
          const SizedBox(width: 8),
          Text(
            'Abrir Galeria de Medidores (${kChartStyles.length})',
            style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
          ),
        ],
      ),
    );
  }

  @override
  void dispose() {
    _scrollCtrl.dispose();
    _urlCtrl.dispose();
    _tokCtrl.dispose();
    _vaultPwdCtrl.dispose();
    super.dispose();
  }

  void _selectStyle(String id) {
    final nextRecents = [id, ..._draft.recentStyles.where((x) => x != id)].take(6).toList();
    setState(() {
      _draft = _draft.copyWith(chartStyle: id, recentStyles: nextRecents);
    });
  }

  void _toggleFavoriteStyle(String id) {
    final list = List<String>.from(_draft.favoriteStyles);
    if (list.contains(id)) {
      list.remove(id);
    } else {
      list.insert(0, id);
    }
    setState(() {
      _draft = _draft.copyWith(favoriteStyles: list);
    });
  }

  void _pickRandomStyle() {
    if (kChartStyles.isEmpty) return;
    final idx = DateTime.now().microsecondsSinceEpoch % kChartStyles.length;
    _selectStyle(kChartStyles[idx].$1);
  }

  Future<void> _save() async {
    final updated = _draft.copyWith(
      url: _urlCtrl.text.trim(),
      readToken: _tokCtrl.text.trim(),
    );
    await widget.onSave(updated);
    if (mounted) Navigator.of(context).pop();
  }

  Future<void> _testVaultFromCloud() async {
    setState(() {
      _vaultStatus = 'Baixando e decifrando cofre E2EE...';
      _vaultOk = false;
    });
    try {
      final svc = SyncService();
      final env = await svc.fetchRemoteVaultEnvelope(
        _urlCtrl.text.trim(),
        _tokCtrl.text.trim(),
      );
      final decoded = await VaultService.decryptVault(env, _vaultPwdCtrl.text);
      final accs = (decoded['accounts'] as List?)?.length ?? 0;
      setState(() {
        _vaultOk = true;
        _vaultStatus = 'Cofre valido: $accs conta(s) decifradas localmente.';
      });
    } catch (e) {
      setState(() {
        _vaultOk = false;
        _vaultStatus = 'Erro: $e';
      });
    }
  }

  InputDecoration _inputDeco(AgPalette p, String label) {
    return InputDecoration(
      labelText: label,
      labelStyle: TextStyle(color: p.fgSec, fontSize: 12.5),
      filled: true,
      fillColor: p.bgControl,
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: BorderSide(color: p.border),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: BorderSide(color: p.ring, width: 1.5),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.palette;
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final topInset = MediaQuery.paddingOf(context).top + 56;
    const appearanceKeys = ['light', 'dark', 'system'];
    final appearanceIdx = appearanceKeys
        .indexOf(_draft.appearanceMode)
        .clamp(0, appearanceKeys.length - 1);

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
                    Color.lerp(p.bgRoot, p.accent, 0.16)!,
                    Color.lerp(p.bgRoot, p.ok, 0.10)!,
                  ]
                : [
                    p.bgRoot,
                    Color.lerp(p.bgRoot, p.ring, 0.10)!,
                    p.bgRoot,
                  ],
          ),
        ),
      ),
      appBar: GlassAppBar.pinned(
        title: const Text('Configuracoes'),
        scrollController: _scrollCtrl,
        actions: [
          GlassBarItem.text(
            id: 'save',
            title: 'Salvar',
            style: GlassBarItemStyle.prominent,
            tintColor: p.accent,
            onTap: _save,
          ),
        ],
      ),
      body: Material(
        type: MaterialType.transparency,
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 940),
            child: ListView(
              controller: _scrollCtrl,
              padding: EdgeInsets.fromLTRB(14, topInset, 14, 34),
              children: [
                _sectionCard(
                  p,
                  'Aparencia',
                  [
                    GlassSegmentedControl(
                      indicatorJelly: LiquidGlassPhysics.jelly,
                      selectedIndex: appearanceIdx,
                      onSegmentSelected: (i) => setState(
                        () => _draft = _draft.copyWith(appearanceMode: appearanceKeys[i]),
                      ),
                      segments: const [
                        GlassSegment(label: 'Claro'),
                        GlassSegment(label: 'Escuro'),
                        GlassSegment(label: 'Sistema'),
                      ],
                    ),
                    const SizedBox(height: 12),
                    GridView.builder(
                      shrinkWrap: true,
                      physics: const NeverScrollableScrollPhysics(),
                      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                        crossAxisCount: 2,
                        crossAxisSpacing: 8,
                        mainAxisSpacing: 8,
                        mainAxisExtent: 64,
                      ),
                      itemCount: kAgThemes.length,
                      itemBuilder: (_, idx) {
                        final t = kAgThemes[idx];
                        final selected = _draft.themeId == t.id;
                        final sw = _draft.appearanceMode == 'light' ? t.light : t.dark;
                        return InkWell(
                          onTap: () =>
                              setState(() => _draft = _draft.copyWith(themeId: t.id)),
                          borderRadius: BorderRadius.circular(10),
                          child: QuotaPress(
                            child: AnimatedContainer(
                              duration: LiquidGlassPhysics.selection,
                              curve: LiquidGlassPhysics.easeOut,
                              padding: const EdgeInsets.symmetric(
                                  horizontal: 10, vertical: 8),
                              decoration: BoxDecoration(
                                color: selected ? p.bgBest : p.bgControl,
                                borderRadius: BorderRadius.circular(10),
                                border: Border.all(
                                  color: selected ? p.ring : p.border,
                                  width: 1.5,
                                ),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                mainAxisAlignment: MainAxisAlignment.center,
                                children: [
                                  Row(
                                    children: [
                                      for (final c in [sw.bgRoot, sw.accent, sw.ring, sw.ok])
                                        Container(
                                          width: 12,
                                          height: 12,
                                          margin: const EdgeInsets.only(right: 4),
                                          decoration: BoxDecoration(
                                            color: c,
                                            borderRadius: BorderRadius.circular(3),
                                            border: Border.all(color: p.border),
                                          ),
                                        ),
                                    ],
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    t.name,
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(
                                      fontSize: 11.5,
                                      fontWeight: FontWeight.w600,
                                      color: p.fg,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        );
                },
              ),
            ],
          ),
          const SizedBox(height: 12),
          _sectionCard(
            p,
            'Estilo de medidor (${kChartStyles.length} opcoes)',
            [
              // Live 4-state preview strip
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: p.bgRoot,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: p.ring.withValues(alpha: 0.45)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                chartStyleName(_draft.chartStyle),
                                style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700, color: p.fg),
                              ),
                              Text(
                                '${chartStyleCategory(_draft.chartStyle)} · ${chartStyleLayout(_draft.chartStyle) == 'row' ? 'Linha' : '44px'}',
                                style: TextStyle(fontSize: 10.5, color: p.fgMuted),
                              ),
                            ],
                          ),
                        ),
                        IconButton(
                          tooltip: 'Favoritar',
                          visualDensity: VisualDensity.compact,
                          icon: Icon(
                            _draft.favoriteStyles.contains(_draft.chartStyle)
                                ? Icons.star_rounded
                                : Icons.star_border_rounded,
                            color: _draft.favoriteStyles.contains(_draft.chartStyle) ? p.warn : p.fgSec,
                            size: 20,
                          ),
                          onPressed: () => _toggleFavoriteStyle(_draft.chartStyle),
                        ),
                        TextButton.icon(
                          onPressed: _pickRandomStyle,
                          icon: const Icon(Icons.casino_outlined, size: 15),
                          label: const Text('Aleat.', style: TextStyle(fontSize: 11.5)),
                          style: TextButton.styleFrom(
                            foregroundColor: p.ring,
                            visualDensity: VisualDensity.compact,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    ConstrainedBox(
                      constraints: const BoxConstraints(minHeight: 88),
                      child: Align(
                        alignment: Alignment.centerLeft,
                        child: isStackedChartStyle(_draft.chartStyle)
                            ? QuotaGroupCharts(
                                animateOnEntry: true,
                                style: _draft.chartStyle,
                                metrics: const [
                                  MetricSpec(label: '5h', pct: 78),
                                  MetricSpec(label: 'Sem', pct: 34),
                                  MetricSpec(label: 'Crit', pct: 12),
                                  MetricSpec(label: 'Off', pct: null),
                                ],
                                palette: p,
                                compact: false,
                              )
                            : SingleChildScrollView(
                                scrollDirection: Axis.horizontal,
                                child: QuotaGroupCharts(
                                  animateOnEntry: true,
                                  style: _draft.chartStyle,
                                  metrics: const [
                                    MetricSpec(label: '78%', pct: 78),
                                    MetricSpec(label: '34%', pct: 34),
                                    MetricSpec(label: '12%', pct: 12),
                                    MetricSpec(label: 'Off', pct: null),
                                  ],
                                  palette: p,
                                  compact: false,
                                ),
                              ),
                      ),
                    ),
                    const SizedBox(height: 12),
                    _buildGlassLauncher(p),
                    const SizedBox(height: 10),
                    Divider(height: 1, color: p.border),
                    const SizedBox(height: 10),
                    Row(
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'Modo aleatorio unico (sem repetir)',
                                style: TextStyle(
                                  fontSize: 12.8,
                                  fontWeight: FontWeight.w600,
                                  color: p.fg,
                                ),
                              ),
                              Text(
                                'Cada cota recebe um mostrador diferente e todos mudam a cada 30 min.',
                                style: TextStyle(fontSize: 11.2, color: p.fgMuted),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 10),
                        GlassSwitch(
                          value: _draft.randomUniqueCharts,
                          onChanged: (v) =>
                              setState(() => _draft = _draft.copyWith(randomUniqueCharts: v)),
                        ),
                      ],
                    ),
                    QuotaReveal(
                      visible: _draft.randomUniqueCharts,
                      child: Padding(
                        padding: const EdgeInsets.only(top: 10),
                        child: GlassButton.custom(
                          surfaceStyle: GlassSurfaceStyle.solid,
                          size: GlassButtonSize.small,
                          onTap: () => setState(
                            () => _draft = _draft.copyWith(
                              randomChartsSeed: _draft.randomChartsSeed + 1,
                            ),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Icon(Icons.shuffle_rounded, size: 15, color: p.fg),
                              const SizedBox(width: 6),
                              Text(
                                'Sortear agora (proxima troca em ${minutesUntilNextRandomRotation()}m)',
                                style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: p.fg),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          _sectionCard(
            p,
            'Vidro Liquido (Piloto)',
            [
              Builder(builder: (ctx) {
                final highContrast = MediaQuery.highContrastOf(ctx);
                final system = View.of(ctx).platformDispatcher.accessibilityFeatures;
                final systemReduced = system.disableAnimations || system.reduceMotion;
                final effectiveTier = resolveLiquidGlassTier(
                  mode: _draft.glassMode,
                  reduceTransparency: _draft.reduceTransparency,
                  highContrast: highContrast,
                );
                return Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Movimento',
                      style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: p.fg),
                    ),
                    const SizedBox(height: 8),
                    GlassSegmentedControl(
                      indicatorJelly: LiquidGlassPhysics.jelly,
                      selectedIndex: SyncConfig.motionModes.indexOf(_draft.motionMode),
                      onSegmentSelected: (i) => setState(() {
                        _draft = _draft.copyWith(motionMode: SyncConfig.motionModes[i]);
                      }),
                      segments: const [
                        GlassSegment(label: 'Sistema'),
                        GlassSegment(label: 'Completo'),
                        GlassSegment(label: 'Reduzido'),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      systemReduced
                          ? 'O sistema solicita movimento reduzido.'
                          : 'O sistema permite animações completas.',
                      style: TextStyle(fontSize: 11.5, color: p.fgMuted),
                    ),
                    const SizedBox(height: 14),
                    Wrap(
                      spacing: 6,
                      runSpacing: 6,
                      children: LiquidGlassMode.values.map((m) {
                        final selected = LiquidGlassMode.parse(_draft.glassMode) == m;
                        return ChoiceChip(
                          label: Text(m.label),
                          selected: selected,
                          selectedColor: p.accent,
                          backgroundColor: p.bgControl,
                          labelStyle: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w600,
                            color: selected ? p.accentFg : p.fgSec,
                          ),
                          side: BorderSide(color: selected ? p.accent : p.border),
                          onSelected: (_) =>
                              setState(() => _draft = _draft.copyWith(glassMode: m.key)),
                        );
                      }).toList(),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      formatLiquidGlassTierStatus(
                        effectiveTier,
                        mode: _draft.glassMode,
                        reduceTransparency: _draft.reduceTransparency,
                        highContrast: highContrast,
                      ),
                      style: TextStyle(fontSize: 11.5, color: p.fgMuted),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'Reduzir transparencia',
                                style: TextStyle(fontSize: 13, fontWeight: FontWeight.w500, color: p.fg),
                              ),
                              Text(
                                'Usa modo minimal sem refracao pesada.',
                                style: TextStyle(fontSize: 11.5, color: p.fgMuted),
                              ),
                            ],
                          ),
                        ),
                        GlassSwitch(
                          value: _draft.reduceTransparency,
                          onChanged: (v) =>
                              setState(() => _draft = _draft.copyWith(reduceTransparency: v)),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    GlassButton.custom(
                      surfaceStyle: GlassSurfaceStyle.solid,
                      size: GlassButtonSize.medium,
                      onTap: () {
                        Navigator.of(context).push(
                          quotaPageRoute<void>(
                            context,
                            transitionCornerRadius: _transitionCornerRadius(),
                            builder: (_) => LiquidGlassGoldenScreen(
                              themeId: _draft.themeId,
                              initialGlassMode: _draft.glassMode,
                              initialReduceTransparency: _draft.reduceTransparency,
                            ),
                          ),
                        );
                      },
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Icon(Icons.auto_awesome_rounded, size: 16, color: p.fg),
                          const SizedBox(width: 8),
                          Text(
                            'Abrir Golden Scene (Diagnostico)',
                            style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: p.fg),
                          ),
                        ],
                      ),
                    ),
                  ],
                );
              }),
            ],
          ),
          const SizedBox(height: 12),
          _sectionCard(
            p,
            'Ordenacao',
            [
              DropdownButtonFormField<String>(
                initialValue: _draft.sortBy,
                dropdownColor: p.bgCard,
                style: TextStyle(color: p.fg, fontSize: 13),
                decoration: _inputDeco(p, 'Ordem padrao das contas'),
                items: kSortOptions
                    .map((opt) => DropdownMenuItem(
                          value: opt.$1,
                          child: Text(opt.$2),
                        ))
                    .toList(),
                onChanged: (v) {
                  if (v != null) {
                    setState(() => _draft = _draft.copyWith(sortBy: v));
                  }
                },
              ),
            ],
          ),
          const SizedBox(height: 12),
          _sectionCard(
            p,
            'Cloudflare Sync',
            [
              TextField(
                controller: _urlCtrl,
                style: TextStyle(color: p.fg, fontSize: 13),
                decoration: _inputDeco(p, 'URL do Worker (https://...)'),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: _tokCtrl,
                obscureText: true,
                style: TextStyle(color: p.fg, fontSize: 13),
                decoration: _inputDeco(p, 'READ_TOKEN'),
              ),
            ],
          ),
          const SizedBox(height: 12),
          if (defaultTargetPlatform == TargetPlatform.linux) ...[
            _sectionCard(p, 'Atualizações do Linux', [
              Text(
                'Painel Liquid Glass • v2.5.2\nNo gerenciador, abra Sobre e OTA para verificar o pacote Linux.',
                style: TextStyle(fontSize: 12.5, color: p.fgSec),
              ),
              const SizedBox(height: 10),
              GlassButton.custom(
                surfaceStyle: GlassSurfaceStyle.solid,
                onTap: () async {
                  try {
                    await Process.start('/usr/bin/antigravity-quota-monitor',
                        ['--window'], mode: ProcessStartMode.detached);
                  } on Exception {
                    if (context.mounted) {
                      setState(() => _otaStatus = 'Gerenciador Linux indisponível. Instale o pacote .deb.');
                    }
                  }
                },
                child: const Text('Abrir gerenciador de contas e OTA'),
              ),
              if (_otaStatus != null) Text(_otaStatus!, style: TextStyle(color: p.crit)),
            ]),
            const SizedBox(height: 12),
          ],
          if (OtaService.isAndroid) ...[
            _sectionCard(
              p,
              'Atualizacoes OTA (Cloudflare Protegido)',
              [
                Text(
                  _appInfo == null
                      ? 'Versao instalada: verificando...'
                      : 'Versao instalada: v${_appInfo!.versionName} (build ${_appInfo!.versionCode})',
                  style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, color: p.fgSec),
                ),
                const SizedBox(height: 4),
                Text(
                  'Download autenticado via READ_TOKEN em chunks com verificacao SHA-256 antes de instalar.',
                  style: TextStyle(fontSize: 11.5, color: p.fgMuted),
                ),
                if (_otaMeta != null && _otaMeta!.notes.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: p.bgControl,
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: p.border),
                    ),
                    child: Text(
                      _otaMeta!.notes,
                      style: TextStyle(fontSize: 11.5, color: p.fgSec),
                    ),
                  ),
                ],
                if (_otaBusy && _otaProgress > 0) ...[
                  const SizedBox(height: 10),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(4),
                    child: MotionProgress(
                      value: _otaProgress,
                      builder: (context, fraction) => LinearProgressIndicator(
                        value: fraction,
                        semanticsValue: '${(_otaProgress * 100).round()}%',
                        minHeight: 7,
                        backgroundColor: p.track,
                        valueColor: AlwaysStoppedAnimation(p.ring),
                      ),
                    ),
                  ),
                ],
                if (_otaStatus != null) ...[
                  const SizedBox(height: 8),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: (_otaOk ? p.ok : p.warn).withValues(alpha: 0.14),
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(
                        color: (_otaOk ? p.ok : p.warn).withValues(alpha: 0.4),
                      ),
                    ),
                    child: Text(
                      _otaStatus!,
                      style: TextStyle(fontSize: 12, color: p.fg),
                    ),
                  ),
                ],
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed: _otaBusy ? null : _checkOta,
                        icon: const Icon(Icons.sync_rounded, size: 16),
                        label: const Text('Verificar'),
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
                    if (_otaMeta != null) ...[
                      const SizedBox(width: 8),
                      Expanded(
                        child: ElevatedButton.icon(
                          onPressed: _otaBusy ? null : _installOta,
                          icon: const Icon(Icons.download_rounded, size: 16),
                          label: const Text('Instalar'),
                          style: ElevatedButton.styleFrom(
                            minimumSize: const Size.fromHeight(44),
                            backgroundColor: p.ok,
                            foregroundColor: const Color(0xFF06281E),
                            elevation: 0,
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(10),
                            ),
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
              ],
            ),
            const SizedBox(height: 12),
          ],
          _sectionCard(
            p,
            'Cofre E2EE (.agvault)',
            [
              TextField(
                controller: _vaultPwdCtrl,
                obscureText: true,
                style: TextStyle(color: p.fg, fontSize: 13),
                decoration: _inputDeco(p, 'Senha mestra do cofre'),
              ),
              const SizedBox(height: 10),
              OutlinedButton.icon(
                onPressed: _testVaultFromCloud,
                icon: const Icon(Icons.lock_open_rounded, size: 16),
                label: const Text('Validar cofre no Cloudflare'),
                style: OutlinedButton.styleFrom(
                  minimumSize: const Size.fromHeight(44),
                  foregroundColor: p.fg,
                  side: BorderSide(color: p.border),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(10),
                  ),
                ),
              ),
              if (_vaultStatus != null) ...[
                const SizedBox(height: 8),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: (_vaultOk ? p.ok : p.crit).withValues(alpha: 0.14),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(
                      color: (_vaultOk ? p.ok : p.crit).withValues(alpha: 0.4),
                    ),
                  ),
                  child: Text(
                    _vaultStatus!,
                    style: TextStyle(fontSize: 12, color: p.fg),
                  ),
                ),
              ],
            ],
          ),
          const SizedBox(height: 20),
            ],
          ),
        ),
      ),
      ),
    );
  }

  Widget _sectionCard(AgPalette p, String title, List<Widget> children) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: p.bgCard,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: p.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w700,
              color: p.fg,
            ),
          ),
          const SizedBox(height: 10),
          ...children,
        ],
      ),
    );
  }
}
