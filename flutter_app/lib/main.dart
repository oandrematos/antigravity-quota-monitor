import 'dart:async';
import 'package:flutter/material.dart';
import 'models/quota_models.dart';
import 'screens/home_screen.dart';
import 'services/ota_service.dart';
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

class _AgQuotaAppState extends State<AgQuotaApp> with WidgetsBindingObserver {
  final SyncService _sync = SyncService();
  SyncConfig _cfg = const SyncConfig();
  QuotaSnapshot? _snapshot;
  AppReleaseMeta? _availableUpdate;
  bool _loading = false;
  String? _error;
  Timer? _timer;
  bool _inForeground = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _bootstrap();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    final active = state == AppLifecycleState.resumed;
    if (active == _inForeground) return;
    _inForeground = active;
    if (active) {
      _resetTimer();
      _refreshIfStale();
    } else {
      // Zero polling / zero KV reads while Android app is in background.
      _timer?.cancel();
    }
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
      await _refreshIfStale();
      unawaited(_checkOtaSilently(cfg));
    }
  }

  Future<void> _checkOtaSilently(SyncConfig cfg) async {
    if (!OtaService.isAndroid || cfg.url.isEmpty) return;
    try {
      final res = await OtaService.checkForUpdate(cfg.url, cfg.readToken, force: false);
      if (!mounted) return;
      if (res.hasUpdate && res.latest != null) {
        setState(() => _availableUpdate = res.latest);
      }
    } catch (_) {
      // Silencioso no boot: erros aparecem se o usuario tocar em Verificar.
    }
  }

  void _resetTimer() {
    _timer?.cancel();
    if (_cfg.url.isEmpty || !_inForeground) return;
    final interval = _cfg.refreshSeconds.clamp(300, 1800);
    _timer = Timer.periodic(Duration(seconds: interval), (_) => _refresh(force: false));
  }

  Future<void> _refreshIfStale() async {
    if (_cfg.url.isEmpty) return;
    final cachedAt = await _sync.loadCachedAtMs();
    final ageMs = DateTime.now().millisecondsSinceEpoch - cachedAt;
    if (_snapshot == null || ageMs >= _cfg.refreshSeconds.clamp(300, 1800) * 1000) {
      await _refresh(force: false);
    }
  }

  Future<void> _refresh({bool force = true}) async {
    if (_cfg.url.isEmpty) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = await _sync.fetchRemoteQuotas(_cfg.url, _cfg.readToken, force: force);
      if (!mounted) return;
      setState(() {
        if (res.snapshot != null) {
          _snapshot = res.snapshot;
        }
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
      await _refresh(force: true);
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
            availableUpdate: _availableUpdate,
            loading: _loading,
            error: _error,
            palette: pal,
            onRefresh: () => _refresh(force: true),
            onSaveConfig: _saveConfig,
            onUpdateAvailable: (meta) {
              if (mounted) setState(() => _availableUpdate = meta);
            },
          );
        },
      ),
    );
  }
}
