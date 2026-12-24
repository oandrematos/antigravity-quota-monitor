import 'package:flutter/material.dart';
import '../models/quota_models.dart';
import '../services/sync_service.dart';
import '../services/vault_service.dart';
import '../theme/ag_themes.dart';
import '../widgets/quota_charts.dart';

class SettingsScreen extends StatefulWidget {
  final SyncConfig config;
  final AgPalette palette;
  final Future<void> Function(SyncConfig) onSave;

  const SettingsScreen({
    super.key,
    required this.config,
    required this.palette,
    required this.onSave,
  });

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late TextEditingController _urlCtrl;
  late TextEditingController _tokCtrl;
  late TextEditingController _vaultPwdCtrl;
  late SyncConfig _draft;
  String? _vaultStatus;
  bool _vaultOk = false;

  @override
  void initState() {
    super.initState();
    _draft = widget.config;
    _urlCtrl = TextEditingController(text: _draft.url);
    _tokCtrl = TextEditingController(text: _draft.readToken);
    _vaultPwdCtrl = TextEditingController();
  }

  @override
  void dispose() {
    _urlCtrl.dispose();
    _tokCtrl.dispose();
    _vaultPwdCtrl.dispose();
    super.dispose();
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
      body: ListView(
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
            'Estilo de graficos',
            [
              GridView.builder(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: 2,
                  crossAxisSpacing: 8,
                  mainAxisSpacing: 8,
                  mainAxisExtent: 108,
                ),
                itemCount: kChartStyles.length,
                itemBuilder: (_, idx) {
                  final st = kChartStyles[idx];
                  final selected = _draft.chartStyle == st.$1;
                  return InkWell(
                    onTap: () => setState(
                      () => _draft = _draft.copyWith(chartStyle: st.$1),
                    ),
                    borderRadius: BorderRadius.circular(12),
                    child: Container(
                      padding: const EdgeInsets.all(10),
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
                              MetricSpec(label: '5h', pct: 82),
                              MetricSpec(label: 'Sem', pct: 36),
                            ],
                            palette: p,
                            compact: true,
                          ),
                          Text(
                            st.$2,
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w700,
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
