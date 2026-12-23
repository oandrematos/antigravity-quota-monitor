import 'dart:async';
import 'package:flutter/material.dart';
import 'models/quota_models.dart';
import 'screens/home_screen.dart';
import 'services/sync_service.dart';
import 'theme/ag_themes.dart';

void main() {
  runApp(const AgQuotaApp());
}

class AgQuotaApp extends StatefulWidget {
  const AgQuotaApp({super.key});

  @override
  State<AgQuotaApp> createState() => _AgQuotaAppState();
}

class _AgQuotaAppState extends State<AgQuotaApp> {
  final SyncService _sync = SyncService();
  SyncConfig _cfg = const SyncConfig();
  QuotaSnapshot? _snapshot;
  bool _loading = false;
  String? _error;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _bootstrap();
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _bootstrap() async {
    final cfg = await _sync.loadConfig();
    final cached = await _sync.loadCachedSnapshot();
    if (!mounted) return;
    setState(() {
      _cfg = cfg;
      _snapshot = cached;
    });
    _resetTimer();
    if (cfg.url.isNotEmpty) {
      await _refresh();
    }
  }

  void _resetTimer() {
    _timer?.cancel();
    if (_cfg.url.isEmpty) return;
    _timer = Timer.periodic(Duration(seconds: _cfg.refreshSeconds.clamp(60, 300)), (_) => _refresh());
  }

  Future<void> _refresh() async {
    if (_cfg.url.isEmpty) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final snap = await _sync.fetchRemoteQuotas(_cfg.url, _cfg.readToken);
      if (!mounted) return;
      setState(() {
        _snapshot = snap;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = 'Falha ao sincronizar: $e';
      });
    }
  }

  Future<void> _saveConfig(SyncConfig next) async {
    await _sync.saveConfig(next);
    if (!mounted) return;
    setState(() => _cfg = next);
    _resetTimer();
    if (next.url.isNotEmpty) {
      await _refresh();
    }
  }

  ThemeMode _themeMode() {
    if (_cfg.appearanceMode == 'light') return ThemeMode.light;
    if (_cfg.appearanceMode == 'dark') return ThemeMode.dark;
    return ThemeMode.system;
  }

  @override
  Widget build(BuildContext context) {
    final lightPal = resolveAgPalette(_cfg.themeId, Brightness.light);
    final darkPal = resolveAgPalette(_cfg.themeId, Brightness.dark);

    return MaterialApp(
      title: 'Antigravity Cotas',
      debugShowCheckedModeBanner: false,
      themeMode: _themeMode(),
      theme: ThemeData(
        brightness: Brightness.light,
        colorSchemeSeed: lightPal.accent,
        scaffoldBackgroundColor: lightPal.bgRoot,
        useMaterial3: true,
      ),
      darkTheme: ThemeData(
        brightness: Brightness.dark,
        colorSchemeSeed: darkPal.accent,
        scaffoldBackgroundColor: darkPal.bgRoot,
        useMaterial3: true,
      ),
      home: Builder(
        builder: (ctx) {
          final b = Theme.of(ctx).brightness;
          final pal = resolveAgPalette(_cfg.themeId, b);
          return HomeScreen(
            config: _cfg,
            snapshot: _snapshot,
            loading: _loading,
            error: _error,
            palette: pal,
            onRefresh: _refresh,
            onSaveConfig: _saveConfig,
          );
        },
      ),
    );
  }
}
