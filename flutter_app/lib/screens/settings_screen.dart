import 'package:flutter/material.dart';
import '../models/quota_models.dart';
import '../services/ota_service.dart';
import '../services/sync_service.dart';
import '../services/vault_service.dart';
import '../theme/ag_themes.dart';
import '../widgets/quota_charts.dart';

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
  late TextEditingController _urlCtrl;
  late TextEditingController _tokCtrl;
  late TextEditingController _vaultPwdCtrl;
  late TextEditingController _styleSearchCtrl;
  late SyncConfig _draft;
  String _styleCategory = 'all';
  String _styleQuery = '';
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
    _styleSearchCtrl = TextEditingController();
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

  @override
  void dispose() {
    _urlCtrl.dispose();
    _tokCtrl.dispose();
    _vaultPwdCtrl.dispose();
    _styleSearchCtrl.dispose();
    super.dispose();
  }

  List<(String, String, String)> _filteredStyles() {
    return kChartStyles.where((st) {
      if (_styleCategory != 'all' && kChartStyleCategory[st.$1] != _styleCategory) {
        return false;
      }
      if (_styleQuery.isNotEmpty) {
        final hay = '${st.$1} ${st.$2} ${st.$3} ${kChartStyleCategory[st.$1] ?? ''}'.toLowerCase();
        if (!hay.contains(_styleQuery)) return false;
      }
      return true;
    }).toList();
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
    return Scaffold(
      backgroundColor: p.bgRoot,
      appBar: AppBar(
        backgroundColor: p.bgCard,
        foregroundColor: p.fg,
        elevation: 0,
        title: const Text('Configuracoes',
            style: TextStyle(fontWeight: FontWeight.w700)),
      ),
      bottomNavigationBar: SafeArea(
        child: Container(
          padding: const EdgeInsets.fromLTRB(14, 8, 14, 10),
          decoration: BoxDecoration(
            color: p.bgCard,
            border: Border(top: BorderSide(color: p.border)),
          ),
          child: ElevatedButton(
            onPressed: _save,
            style: ElevatedButton.styleFrom(
              minimumSize: const Size.fromHeight(48),
              backgroundColor: p.accent,
              foregroundColor: p.accentFg,
              elevation: 0,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
              ),
            ),
            child: const Text(
              'Salvar configuracoes',
              style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w700),
            ),
          ),
        ),
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 940),
          child: ListView(
            padding: const EdgeInsets.all(14),
            children: [
          _sectionCard(
            p,
            'Aparencia',
            [
              SizedBox(
                width: double.infinity,
                child: SegmentedButton<String>(
                  segments: const [
                    ButtonSegment(value: 'light', label: Text('Claro')),
                    ButtonSegment(value: 'dark', label: Text('Escuro')),
                    ButtonSegment(value: 'system', label: Text('Sistema')),
                  ],
                  selected: {_draft.appearanceMode},
                  onSelectionChanged: (sel) => setState(
                    () => _draft = _draft.copyWith(appearanceMode: sel.first),
                  ),
                ),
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
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 10, vertical: 8),
                      decoration: BoxDecoration(
                        color: selected ? p.bgBest : p.bgControl,
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(
                          color: selected ? p.ring : p.border,
                          width: selected ? 1.5 : 1,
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
              Text(
                'Atual: ${chartStyleName(_draft.chartStyle)}',
                style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: p.ring),
              ),
              const SizedBox(height: 8),
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  children: kChartCategories.map((cat) {
                    final active = _styleCategory == cat.$1;
                    final cnt = cat.$1 == 'all'
                        ? kChartStyles.length
                        : kChartStyles.where((s) => kChartStyleCategory[s.$1] == cat.$1).length;
                    return Padding(
                      padding: const EdgeInsets.only(right: 6),
                      child: ChoiceChip(
                        label: Text('${cat.$2} ($cnt)', style: const TextStyle(fontSize: 11.5)),
                        selected: active,
                        onSelected: (_) => setState(() => _styleCategory = cat.$1),
                        selectedColor: p.accent,
                        backgroundColor: p.bgControl,
                        labelStyle: TextStyle(
                          color: active ? p.accentFg : p.fgSec,
                          fontWeight: FontWeight.w600,
                        ),
                        side: BorderSide(color: active ? p.ring : p.border),
                        visualDensity: VisualDensity.compact,
                      ),
                    );
                  }).toList(),
                ),
              ),
              const SizedBox(height: 8),
              TextField(
                controller: _styleSearchCtrl,
                onChanged: (v) => setState(() => _styleQuery = v.trim().toLowerCase()),
                style: TextStyle(color: p.fg, fontSize: 12.5),
                decoration: _inputDeco(p, 'Buscar estilo (ex.: bateria, ampulheta, radar...)').copyWith(
                  isDense: true,
                  prefixIcon: Icon(Icons.search_rounded, size: 18, color: p.fgMuted),
                  suffixIcon: _styleQuery.isNotEmpty
                      ? IconButton(
                          icon: Icon(Icons.close_rounded, size: 16, color: p.fgMuted),
                          onPressed: () {
                            _styleSearchCtrl.clear();
                            setState(() => _styleQuery = '');
                          },
                        )
                      : null,
                ),
              ),
              const SizedBox(height: 10),
              Builder(builder: (_) {
                final styles = _filteredStyles();
                if (styles.isEmpty) {
                  return Padding(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    child: Center(
                      child: Text(
                        'Nenhum estilo encontrado.',
                        style: TextStyle(fontSize: 12, color: p.fgMuted),
                      ),
                    ),
                  );
                }
                final grid = GridView.builder(
                  shrinkWrap: styles.length <= 12,
                  physics: styles.length <= 12
                      ? const NeverScrollableScrollPhysics()
                      : const AlwaysScrollableScrollPhysics(),
                  gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                    crossAxisCount: 2,
                    crossAxisSpacing: 8,
                    mainAxisSpacing: 8,
                    mainAxisExtent: 108,
                  ),
                  itemCount: styles.length,
                  itemBuilder: (_, idx) {
                    final st = styles[idx];
                    final selected = _draft.chartStyle == st.$1;
                    return InkWell(
                      onTap: () => setState(
                        () => _draft = _draft.copyWith(chartStyle: st.$1),
                      ),
                      borderRadius: BorderRadius.circular(12),
                      child: Container(
                        padding: const EdgeInsets.all(9),
                        decoration: BoxDecoration(
                          color: selected ? p.bgBest : p.bgControl,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                            color: selected ? p.ring : p.border,
                            width: selected ? 1.5 : 1,
                          ),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            QuotaGroupCharts(
                              style: st.$1,
                              metrics: const [
                                MetricSpec(label: '5h', pct: 76),
                                MetricSpec(label: 'Sem', pct: 34),
                              ],
                              palette: p,
                              compact: true,
                            ),
                            Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Text(
                                  st.$2,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: TextStyle(
                                    fontSize: 11.5,
                                    fontWeight: FontWeight.w700,
                                    color: p.fg,
                                  ),
                                ),
                                Text(
                                  st.$3,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: TextStyle(
                                    fontSize: 9.5,
                                    color: p.fgMuted,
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
                if (styles.length > 12) {
                  return SizedBox(height: 360, child: grid);
                }
                return grid;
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
                    child: LinearProgressIndicator(
                      value: _otaProgress,
                      minHeight: 7,
                      backgroundColor: p.track,
                      valueColor: AlwaysStoppedAnimation(p.ring),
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
    );
  }

  Widget _sectionCard(AgPalette p, String title, List<Widget> children) {
    return Container(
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
