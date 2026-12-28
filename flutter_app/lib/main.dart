import 'dart:async';
import 'package:flutter/foundation.dart' show defaultTargetPlatform;
import 'package:flutter/material.dart';
import 'package:liquid_glass_widgets/liquid_glass_widgets.dart';
import 'models/quota_models.dart';
import 'screens/home_screen.dart';
import 'services/ota_service.dart';
import 'services/sync_service.dart';
import 'theme/ag_themes.dart';

import 'widgets/motion_binding.dart';

export 'widgets/motion_binding.dart';

Future<void> main([List<String> args = const []]) async {
  final binding = QuotaWidgetsBinding();
  final fullMotion = defaultTargetPlatform == TargetPlatform.linux &&
      args.contains('--full-motion');
  if (fullMotion) binding.motionMode = 'full';
  await LiquidGlassWidgets.initialize();
  runApp(AgQuotaApp(fullMotion: fullMotion));
}

class AgQuotaApp extends StatefulWidget {
  const AgQuotaApp({super.key, this.fullMotion = false});

  final bool fullMotion;

  @override
  State<AgQuotaApp> createState() => _AgQuotaAppState();
}

class _AgQuotaAppState extends State<AgQuotaApp> with WidgetsBindingObserver {
  final SyncService _sync = SyncService();
  SyncConfig _cfg = const SyncConfig();
  late bool _fullMotion = widget.fullMotion;

  String get _motionMode => _fullMotion ? 'full' : _cfg.motionMode;

  void _applyConfig(SyncConfig next) {
    _cfg = next;
    final binding = WidgetsBinding.instance;
    if (binding is QuotaMotionBinding) binding.motionMode = _motionMode;
  }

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
      _applyConfig(cfg);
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
    setState(() {
      if (next.motionMode != _cfg.motionMode) _fullMotion = false;
      _applyConfig(next);
    });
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

  GlassThemeData _glassTheme(bool reducedMotion) {
    final interaction = reducedMotion
        ? const GlassInteractionSettings(stretch: 0, interactionScale: 1)
        : const GlassInteractionSettings(
            stretch: 0.2,
            interactionScale: 1.06,
            anchorStretch: true,
          );
    if (_cfg.reduceTransparency || _cfg.glassMode == 't0' || _cfg.glassMode == 't1') {
      return GlassThemeData.minimal(interaction: interaction);
    }
    return GlassThemeData.ios27(interaction: interaction);
  }

  double? _transitionCornerRadius() {
    switch (defaultTargetPlatform) {
      case TargetPlatform.android:
      case TargetPlatform.iOS:
        return null; // Adaptive native display corners on phones/tablets.
      default:
        return 28.0;
    }
  }

  PageTransitionsTheme _pageTransitionsTheme() {
    final builder = GlassPageTransitionsBuilder(
      transitionCornerRadius: _transitionCornerRadius(),
    );
    return PageTransitionsTheme(
      builders: {
        for (final platform in TargetPlatform.values) platform: builder,
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final lightPal = resolveAgPalette(_cfg.themeId, Brightness.light);
    final darkPal = resolveAgPalette(_cfg.themeId, Brightness.dark);
    final transitions = _pageTransitionsTheme();
    final platform = MediaQuery.of(context);
    final reducedMotion = motionReduced(
      _motionMode, platform.disableAnimations || platform.reduceMotion,
    );

    final app = LiquidGlassWidgets.wrap(
      theme: _glassTheme(reducedMotion),
      respectSystemAccessibility: true,
      brightnessResolver: Theme.maybeBrightnessOf,
      child: MaterialApp(
        title: 'Antigravity Cotas',
        debugShowCheckedModeBanner: false,
        themeMode: _themeMode(),
        theme: ThemeData(
          brightness: Brightness.light,
          colorSchemeSeed: lightPal.accent,
          scaffoldBackgroundColor: lightPal.bgRoot,
          pageTransitionsTheme: transitions,
          useMaterial3: true,
        ),
        darkTheme: ThemeData(
          brightness: Brightness.dark,
          colorSchemeSeed: darkPal.accent,
          scaffoldBackgroundColor: darkPal.bgRoot,
          pageTransitionsTheme: transitions,
          useMaterial3: true,
        ),
        builder: (ctx, child) => Material(
          type: MaterialType.transparency,
          child: child ?? const SizedBox.shrink(),
        ),
        home: GlassNavigationStack(
          effectTransition: reducedMotion || _cfg.reduceTransparency
              ? GlassEffectTransition.identity
              : GlassEffectTransition.materialize,
          transitionCornerRadius: _transitionCornerRadius(),
          root: Builder(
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
        ),
      ),
    );

    return MediaQuery(
      data: platform.copyWith(
        disableAnimations: reducedMotion,
        reduceMotion: reducedMotion,
      ),
      child: GlassAccessibilityScope(reduceMotion: reducedMotion, child: app),
    );
  }
}
