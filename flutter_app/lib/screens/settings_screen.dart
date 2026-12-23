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
    final updated = _draft.copyWith(url: _urlCtrl.text.trim(), readToken: _tokCtrl.text.trim());
    await widget.onSave(updated);
    if (mounted) Navigator.of(context).pop();
  }

  Future<void> _testVaultFromCloud() async {
    setState(() => _vaultStatus = 'Baixando e decifrando cofre E2EE...');
    try {
      final svc = SyncService();
      final env = await svc.fetchRemoteVaultEnvelope(_urlCtrl.text.trim(), _tokCtrl.text.trim());
      final decoded = await VaultService.decryptVault(env, _vaultPwdCtrl.text);
      final accs = (decoded['accounts'] as List?)?.length ?? 0;
      setState(() => _vaultStatus = 'Cofre valido: $accs conta(s) decifradas localmente.');
    } catch (e) {
      setState(() => _vaultStatus = 'Erro: $e');
    }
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
        title: const Text('Configuracoes'),
        actions: [
          TextButton(onPressed: _save, child: Text('Salvar', style: TextStyle(color: p.ring, fontWeight: FontWeight.w700))),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          _sectionCard(
            p,
            'Cloudflare Sync',
            [
              TextField(
                controller: _urlCtrl,
                style: TextStyle(color: p.fg, fontSize: 13),
                decoration: const InputDecoration(labelText: 'URL do Worker (https://...)'),
              ),
              const SizedBox(height: 8),
              TextField(
                controller: _tokCtrl,
                obscureText: true,
                style: TextStyle(color: p.fg, fontSize: 13),
                decoration: const InputDecoration(labelText: 'READ_TOKEN'),
              ),
            ],
          ),
          const SizedBox(height: 12),
          _sectionCard(
            p,
            'Aparencia e tema',
            [
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'light', label: Text('Claro')),
                  ButtonSegment(value: 'dark', label: Text('Escuro')),
                  ButtonSegment(value: 'system', label: Text('Sistema')),
                ],
                selected: {_draft.appearanceMode},
                onSelectionChanged: (sel) => setState(() => _draft = _draft.copyWith(appearanceMode: sel.first)),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: kAgThemes.map((t) {
                  final selected = _draft.themeId == t.id;
                  return ChoiceChip(
                    label: Text(t.name, style: const TextStyle(fontSize: 11.5)),
                    selected: selected,
                    onSelected: (_) => setState(() => _draft = _draft.copyWith(themeId: t.id)),
                  );
                }).toList(),
              ),
            ],
          ),
          const SizedBox(height: 12),
          _sectionCard(
            p,
            'Estilo de medidor (preview ao vivo)',
            [
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: kChartStyles.map((st) {
                  final selected = _draft.chartStyle == st.$1;
                  return InkWell(
                    onTap: () => setState(() => _draft = _draft.copyWith(chartStyle: st.$1)),
                    borderRadius: BorderRadius.circular(10),
                    child: Container(
                      width: 160,
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: selected ? p.bgBest : p.bgControl.withValues(alpha: 0.4),
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: selected ? p.ring : p.border),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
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
                          const SizedBox(height: 6),
                          Text(st.$2, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: p.fg)),
                          Text(st.$3, style: TextStyle(fontSize: 10, color: p.fgMuted)),
                        ],
                      ),
                    ),
                  );
                }).toList(),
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
                decoration: const InputDecoration(labelText: 'Senha mestra do cofre'),
              ),
              const SizedBox(height: 8),
              ElevatedButton.icon(
                onPressed: _testVaultFromCloud,
                icon: const Icon(Icons.lock_open, size: 16),
                label: const Text('Validar cofre no Cloudflare'),
              ),
              if (_vaultStatus != null) ...[
                const SizedBox(height: 6),
                Text(_vaultStatus!, style: TextStyle(fontSize: 11.5, color: p.fgSec)),
              ],
            ],
          ),
        ],
      ),
    );
  }

  Widget _sectionCard(AgPalette p, String title, List<Widget> children) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: p.bgCard,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: p.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700, color: p.fg)),
          const SizedBox(height: 10),
          ...children,
        ],
      ),
    );
  }
}
