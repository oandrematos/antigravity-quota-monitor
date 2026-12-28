import 'dart:async';
import 'dart:math' as math;
import 'package:flutter/gestures.dart' show kDoubleTapSlop, kDoubleTapTimeout;
import 'package:flutter/material.dart';
import 'package:liquid_glass_widgets/liquid_glass_widgets.dart';
import '../models/quota_models.dart';
import '../theme/ag_themes.dart';
import '../theme/liquid_glass_tokens.dart';
import '../widgets/quota_charts.dart';
import '../widgets/quota_motion.dart';

/// Galeria de 500 medidores usando `liquid_glass_widgets` (iOS 27 Liquid Glass real).
/// Cards em superficie solida (regra Apple HIG) + chrome flutuante em vidro real,
/// sem brilho seguindo o mouse e sem hover scale/wobble.
class MeterGalleryScreen extends StatefulWidget {
  final String selectedStyle;
  final List<String> favoriteStyles;
  final List<String> recentStyles;
  final String themeId;
  final AgPalette palette;
  final String glassMode;
  final bool reduceTransparency;
  final ValueChanged<List<String>> onFavoritesChanged;

  const MeterGalleryScreen({
    super.key,
    required this.selectedStyle,
    required this.favoriteStyles,
    required this.recentStyles,
    required this.themeId,
    required this.palette,
    required this.glassMode,
    required this.reduceTransparency,
    required this.onFavoritesChanged,
  });

  @override
  State<MeterGalleryScreen> createState() => _MeterGalleryScreenState();
}

class _MeterGalleryScreenState extends State<MeterGalleryScreen> {
  static final _categoryCounts = kChartStyleCategory.values.fold(
    <String, int>{},
    (counts, id) {
      counts[id] = (counts[id] ?? 0) + 1;
      return counts;
    },
  );
  static const _dockBreakpoint = 760.0;
  static const _previewHeight = 88.0;
  static const _dockPadding = EdgeInsets.fromLTRB(14, 6, 14, 10);
  static const _contentPadding = EdgeInsets.symmetric(horizontal: 14, vertical: 10);

  final TextEditingController _searchCtrl = TextEditingController();
  late final _selection = ValueNotifier(widget.selectedStyle);
  String get _selected => _selection.value;
  // Only the previous and next cards need to rebuild on a tap.
  final _activeTiles = <String, ValueNotifier<bool>>{};
  static final _searchIndex = <String, String>{
    for (final st in kChartStyles)
      st.$1: _norm('${st.$1} ${st.$2} ${st.$3} ${kChartStyleCategory[st.$1] ?? ''}'),
  };
  late final List<String> _favs = List<String>.from(widget.favoriteStyles);
  String _category = 'all';
  int _layoutIdx = 0; // 0 = all, 1 = side, 2 = row
  String _query = '';
  Timer? _tapWindow;
  Offset? _tapPosition;
  (String, Offset)? _previousTap;
  bool _animateSelection = false;

  void _selectStyle(String id) {
    if (_selected == id) return;
    _animateSelection = true;
    _activeTiles[_selected]?.value = false;
    _selection.value = id;
    _activeTiles[id]?.value = true;
    // A tile remounted later by scrolling or filtering should stay still.
    WidgetsBinding.instance.addPostFrameCallback((_) => _animateSelection = false);
  }

  void _tapStyle(String id) {
    final position = _tapPosition;
    final previous = _previousTap;
    _tapPosition = null;
    _previousTap = null;
    _tapWindow?.cancel();
    if (position != null) {
      if (previous != null && previous.$1 == id && _selected == id &&
          (position - previous.$2).distance <= kDoubleTapSlop) {
        Navigator.of(context).pop(id);
        return;
      }
      // Track confirmed taps only. A competing double-tap recognizer would
      // delay selection until the entire double-tap window had elapsed.
      _previousTap = (id, position);
      _tapWindow = Timer(kDoubleTapTimeout, () => _previousTap = null);
    }
    _selectStyle(id);
  }

  String get _layoutKey => const ['all', 'side', 'row'][_layoutIdx];

  @override
  void dispose() {
    _tapWindow?.cancel();
    _selection.dispose();
    for (final tile in _activeTiles.values) {
      tile.dispose();
    }
    _searchCtrl.dispose();
    super.dispose();
  }

  static String _norm(String s) {
    return s
        .toLowerCase()
        .replaceAll(RegExp(r'[áàâãä]'), 'a')
        .replaceAll(RegExp(r'[éèêë]'), 'e')
        .replaceAll(RegExp(r'[íìîï]'), 'i')
        .replaceAll(RegExp(r'[óòôõö]'), 'o')
        .replaceAll(RegExp(r'[úùûü]'), 'u')
        .replaceAll('ç', 'c');
  }

  List<(String, String, String)> _filtered() {
    if (_category == 'all' && _layoutIdx == 0 && _query.isEmpty) {
      return kChartStyles;
    }
    final q = _norm(_query);
    final favs = _favs.toSet();
    final recs = widget.recentStyles.toSet();
    final recmd = kRecommendedChartStyles.toSet();
    return kChartStyles.where((st) {
      final id = st.$1;
      if (_category == 'fav' && !favs.contains(id)) return false;
      if (_category == 'recent' && !recs.contains(id)) return false;
      if (_category == 'recommended' && !recmd.contains(id)) return false;
      if (_category != 'all' &&
          _category != 'fav' &&
          _category != 'recent' &&
          _category != 'recommended' &&
          kChartStyleCategory[id] != _category) {
        return false;
      }
      if (_layoutKey != 'all' && chartStyleLayout(id) != _layoutKey) return false;
      if (q.isNotEmpty && !_searchIndex[id]!.contains(q)) return false;
      return true;
    }).toList();
  }

  void _toggleFav(String id) {
    setState(() {
      if (_favs.contains(id)) {
        _favs.remove(id);
      } else {
        _favs.insert(0, id);
      }
    });
    widget.onFavoritesChanged(List<String>.from(_favs));
  }

  void _pickRandom() {
    final list = _filtered();
    if (list.isEmpty) return;
    _selectStyle(list[math.Random().nextInt(list.length)].$1);
  }

  int _categoryCount(String id) {
    if (id == 'all') return kChartStyles.length;
    if (id == 'recommended') return kRecommendedChartStyles.length;
    if (id == 'fav') return _favs.length;
    if (id == 'recent') return widget.recentStyles.length;
    return _categoryCounts[id] ?? 0;
  }

  String _categoryLabel(String id) {
    for (final c in kChartCategories) {
      if (c.$1 == id) return c.$2;
    }
    return id;
  }

  Widget _buildSidebar(AgPalette p) {
    Widget item(String id, String label) {
      final active = _category == id;
      return InkWell(
          hoverColor: Colors.transparent,
          borderRadius: BorderRadius.circular(10),
          onTap: () => setState(() => _category = id),
          child: AnimatedContainer(
            duration: LiquidGlassPhysics.selection,
            curve: LiquidGlassPhysics.easeOut,
            margin: const EdgeInsets.only(bottom: 2),
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
            decoration: BoxDecoration(
              color: active ? p.ring.withValues(alpha: 0.16) : Colors.transparent,
              borderRadius: BorderRadius.circular(10),
            ),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 12.2,
                      fontWeight: active ? FontWeight.w700 : FontWeight.w500,
                      color: active ? p.fg : p.fgSec,
                    ),
                  ),
                ),
                Text(
                  '${_categoryCount(id)}',
                  style: TextStyle(
                    fontSize: 10.5,
                    color: active ? p.ring : p.fgMuted,
                    fontFeatures: const [FontFeature.tabularFigures()],
                  ),
                ),
              ],
            ),
          ),
      );
    }

    return Container(
      width: 224,
      decoration: BoxDecoration(
        color: p.bgCard.withValues(alpha: 0.88),
        border: Border(right: BorderSide(color: p.border)),
      ),
      padding: const EdgeInsets.fromLTRB(10, 12, 10, 10),
      child: ListView(
        scrollCacheExtent: const ScrollCacheExtent.pixels(0),
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(10, 0, 8, 6),
            child: Text(
              'COLECOES',
              style: TextStyle(
                fontSize: 9.5,
                fontWeight: FontWeight.w700,
                letterSpacing: 0.6,
                color: p.fgMuted,
              ),
            ),
          ),
          item('all', 'Todos'),
          item('recommended', 'Recomendados'),
          item('fav', 'Favoritos'),
          item('recent', 'Recentes'),
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Divider(height: 1, color: p.border),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(10, 0, 8, 6),
            child: Text(
              'CATEGORIAS',
              style: TextStyle(
                fontSize: 9.5,
                fontWeight: FontWeight.w700,
                letterSpacing: 0.6,
                color: p.fgMuted,
              ),
            ),
          ),
          ...kChartCategories.where((c) => c.$1 != 'all').map((c) => item(c.$1, c.$2)),
        ],
      ),
    );
  }

  Widget _buildDock(AgPalette p, bool wide) {
    final entry = kChartStyles.firstWhere(
      (s) => s.$1 == _selected,
      orElse: () => kChartStyles.first,
    );
    final isFav = _favs.contains(entry.$1);
    final cat = _categoryLabel(kChartStyleCategory[entry.$1] ?? '');
    final lay = chartStyleLayout(entry.$1) == 'row' ? 'Linha' : 'Compacto 44px';

    return SafeArea(
      top: false,
      child: Padding(
        padding: _dockPadding,
        child: Stack(
          children: [
            Positioned.fill(
              child: IgnorePointer(
                child: GlassContainer(
                  useOwnLayer: true,
                  quality: GlassQuality.standard,
                  shape: const LiquidRoundedSuperellipse(borderRadius: 24),
                  child: const SizedBox.expand(),
                ),
              ),
            ),
            Padding(
              padding: _contentPadding,
              child: Material(
                type: MaterialType.transparency,
                child: Row(
                  children: [
                if (wide) ...[
                  SizedBox(
                    width: 280,
                    height: _previewHeight,
                    child: FittedBox(
                      fit: BoxFit.scaleDown,
                      child: SizedBox(
                        width: 280,
                        child: QuotaGroupCharts(
                          key: ValueKey('dock-preview:${entry.$1}'),
                          animateOnEntry: true,
                          style: entry.$1,
                          metrics: const [
                            MetricSpec(label: '5h', pct: 78, resetShort: '2h14'),
                            MetricSpec(label: 'Sem', pct: 34, resetShort: '3d05'),
                            MetricSpec(label: 'Crit', pct: 12, resetShort: '18m'),
                            MetricSpec(label: 'Off', pct: null),
                          ],
                          palette: p,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 18),
                ],
                Expanded(
                  child: Column(
                    key: ValueKey('dock-meta:${entry.$1}'),
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        entry.$2,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700, color: p.fg),
                      ),
                      Text(
                        '${entry.$3} · $cat · $lay',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(fontSize: 11, color: p.fgSec),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                GlassIconButton(
                  icon: AnimatedScale(
                    duration: LiquidGlassPhysics.selection,
                    curve: LiquidGlassPhysics.easeOut,
                    scale: isFav && !MediaQuery.disableAnimationsOf(context) ? 1.12 : 1,
                    child: Icon(
                      isFav ? Icons.star_rounded : Icons.star_border_rounded,
                      color: isFav ? p.warn : p.fgSec,
                    ),
                  ),
                  surfaceStyle: GlassSurfaceStyle.solid,
                  onPressed: () => _toggleFav(entry.$1),
                ),
                const SizedBox(width: 8),
                GlassButton.custom(
                  surfaceStyle: GlassSurfaceStyle.solid,
                  style: GlassButtonStyle.prominent,
                  tintColor: p.accent,
                  size: GlassButtonSize.medium,
                  onTap: () => Navigator.of(context).pop(_selected),
                  child: const Text(
                    'Aplicar estilo',
                    style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                  ),
                ),
              ],
            ),
          ),
        ),
        ],
      ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.palette;
    final list = _filtered();
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return GlassScaffold(
      backgroundColor: p.bgRoot,
      // Avoid filtering the scrolling grid twice. The floating dock retains glass.
      edgeStyle: GlassScrollEdgeStyle.soft,
      background: DecoratedBox(
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: isDark
                ? [p.bgRoot, Color.lerp(p.bgRoot, p.accent, 0.16)!, Color.lerp(p.bgRoot, p.ok, 0.10)!]
                : [p.bgRoot, Color.lerp(p.bgRoot, p.ring, 0.10)!, p.bgRoot],
          ),
        ),
      ),
      appBar: GlassAppBar.pinned(
        title: Text('Galeria de Medidores (${list.length})'),
        actions: [
          GlassBarItem.icon(
            id: 'random_style',
            icon: const Icon(Icons.shuffle_rounded, size: 20),
            label: 'Aleatorio',
            onTap: _pickRandom,
          ),
        ],
      ),
      bottomBarHeight: 92.0,
      bottomBar: LayoutBuilder(
        builder: (_, c) => ValueListenableBuilder<String>(
          valueListenable: _selection,
          builder: (_, id, child) => _buildDock(p, c.maxWidth >= _dockBreakpoint),
        ),
      ),
      body: Material(
        type: MaterialType.transparency,
        child: LayoutBuilder(
        builder: (ctx, constraints) {
          final wide = constraints.maxWidth >= 820;
          final gridCols = wide
              ? ((constraints.maxWidth - 252) ~/ 218).clamp(2, 6)
              : (constraints.maxWidth >= 520 ? 3 : 2);
          final topInset = MediaQuery.paddingOf(ctx).top + 54;
          final dockHeight = constraints.maxWidth >= _dockBreakpoint
              ? _previewHeight + _dockPadding.vertical + _contentPadding.vertical
              : 92.0;
          final botInset = MediaQuery.paddingOf(ctx).bottom + dockHeight + 2;

          return Row(
            children: [
              if (wide) Padding(padding: EdgeInsets.only(top: topInset - 8), child: _buildSidebar(p)),
              Expanded(
                child: Column(
                  children: [
                    Padding(
                      padding: EdgeInsets.fromLTRB(14, topInset, 14, 8),
                      child: Row(
                        children: [
                          Expanded(
                            child: GlassSearchBar(
                              controller: _searchCtrl,
                              useOwnLayer: true,
                              placeholder: 'Buscar entre ${kChartStyles.length} medidores...',
                              onChanged: (v) => setState(() => _query = v.trim()),
                              onCancel: () {
                                _searchCtrl.clear();
                                setState(() => _query = '');
                              },
                            ),
                          ),
                          if (wide) ...[
                            const SizedBox(width: 10),
                            SizedBox(
                              width: 280,
                              child: GlassSegmentedControl(
                                useOwnLayer: true,
                                indicatorJelly: LiquidGlassPhysics.jelly,
                                selectedIndex: _layoutIdx,
                                onSegmentSelected: (i) => setState(() => _layoutIdx = i),
                                segments: const [
                                  GlassSegment(label: 'Todos'),
                                  GlassSegment(label: '44px'),
                                  GlassSegment(label: 'Linha'),
                                ],
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                    if (!wide)
                      SizedBox(
                        height: 40,
                        child: ListView(
                          scrollDirection: Axis.horizontal,
                          padding: const EdgeInsets.symmetric(horizontal: 14),
                          children: [
                            for (final c in <(String, String)>[
                              ('all', 'Todos'),
                              ('recommended', 'Recomendados'),
                              ('fav', 'Favoritos'),
                              ('recent', 'Recentes'),
                              ...kChartCategories.where((x) => x.$1 != 'all'),
                            ])
                              Padding(
                                padding: const EdgeInsets.only(right: 6),
                                child: ChoiceChip(
                                  label: Text(
                                    '${c.$2} (${_categoryCount(c.$1)})',
                                    style: const TextStyle(fontSize: 11),
                                  ),
                                  selected: _category == c.$1,
                                  selectedColor: p.accent,
                                  backgroundColor: p.bgCard,
                                  labelStyle: TextStyle(
                                    color: _category == c.$1 ? p.accentFg : p.fgSec,
                                    fontWeight: FontWeight.w600,
                                  ),
                                  side: BorderSide(
                                    color: _category == c.$1 ? p.ring : p.border,
                                  ),
                                  visualDensity: VisualDensity.compact,
                                  onSelected: (_) => setState(() => _category = c.$1),
                                ),
                              ),
                          ],
                        ),
                      ),
                    Expanded(
                      child: list.isEmpty
                          ? Center(
                              child: Text(
                                'Nenhum medidor encontrado.',
                                style: TextStyle(color: p.fgMuted, fontSize: 13),
                              ),
                            )
                          : GridView.builder(
                              scrollCacheExtent: const ScrollCacheExtent.pixels(0),
                              addRepaintBoundaries: false,
                              padding: EdgeInsets.fromLTRB(14, 8, 14, botInset),
                              gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                                crossAxisCount: gridCols,
                                crossAxisSpacing: 10,
                                mainAxisSpacing: 10,
                                mainAxisExtent: 140,
                              ),
                              itemCount: list.length,
                              itemBuilder: (_, i) {
                                final st = list[i];
                                final activeTile = _activeTiles.putIfAbsent(
                                  st.$1, () => ValueNotifier(st.$1 == _selected),
                                );
                                final isFav = _favs.contains(st.$1);
                                return RepaintBoundary(
                                  key: ValueKey('tile:${st.$1}'),
                                  child: ValueListenableBuilder<bool>(
                                    valueListenable: activeTile,
                                    builder: (context, active, child) => InkWell(
                                      hoverColor: Colors.transparent,
                                      splashFactory: NoSplash.splashFactory,
                                      borderRadius: BorderRadius.circular(14),
                                      onTapUp: (details) => _tapPosition = details.globalPosition,
                                      onTap: () => _tapStyle(st.$1),
                                      child: QuotaPress(
                                        child: AnimatedContainer(
                                          duration: LiquidGlassPhysics.selection,
                                          curve: LiquidGlassPhysics.easeOut,
                                          padding: const EdgeInsets.all(10),
                                          decoration: BoxDecoration(
                                            color: active ? p.bgBest : p.bgCard,
                                            borderRadius: BorderRadius.circular(14),
                                            border: Border.all(
                                              color: active ? p.ring : p.border,
                                              width: 1.5,
                                            ),
                                          ),
                                          child: Column(
                                            crossAxisAlignment: CrossAxisAlignment.stretch,
                                            children: [
                                              Expanded(
                                                child: Container(
                                                  alignment: Alignment.center,
                                                  decoration: BoxDecoration(
                                                    color: p.bgRoot,
                                                    borderRadius: BorderRadius.circular(9),
                                                    border: Border.all(color: p.border),
                                                  ),
                                                  child: QuotaGroupCharts(
                                                    key: ValueKey(active),
                                                    animateOnEntry: active && _animateSelection,
                                                    animateReadings: active,
                                                    style: st.$1,
                                                    metrics: const [
                                                      MetricSpec(label: '5h', pct: 76),
                                                      MetricSpec(label: 'Sem', pct: 34),
                                                    ],
                                                    palette: p,
                                                    compact: true,
                                                  ),
                                                ),
                                              ),
                                              const SizedBox(height: 8),
                                              Row(
                                                children: [
                                                  Expanded(
                                                    child: Text(
                                                      st.$2,
                                                      maxLines: 1,
                                                      overflow: TextOverflow.ellipsis,
                                                      style: TextStyle(
                                                        fontSize: 12,
                                                        fontWeight: FontWeight.w700,
                                                        color: p.fg,
                                                      ),
                                                    ),
                                                  ),
                                                  AnimatedOpacity(
                                                    duration: MediaQuery.disableAnimationsOf(context)
                                                        ? Duration.zero
                                                        : LiquidGlassPhysics.selection,
                                                    curve: LiquidGlassPhysics.easeOut,
                                                    opacity: isFav ? 1 : 0,
                                                    child: Icon(Icons.star_rounded, size: 14, color: p.warn,
                                                        semanticLabel: isFav ? 'Favorito' : null),
                                                  ),
                                                ],
                                              ),
                                              Text(
                                                st.$3,
                                                maxLines: 1,
                                                overflow: TextOverflow.ellipsis,
                                                style: TextStyle(fontSize: 10.2, color: p.fgMuted),
                                              ),
                                            ],
                                          ),
                                        ),
                                      ),
                                    ),
                                  ),
                                );
                              },
                            ),
                    ),
                  ],
                ),
              ),
            ],
          );
        },
      ),
      ),
    );
  }
}
