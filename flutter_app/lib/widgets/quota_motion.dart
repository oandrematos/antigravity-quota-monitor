import 'dart:math' as math;

import 'package:flutter/gestures.dart';
import 'package:flutter/widgets.dart';
import 'package:liquid_glass_widgets/liquid_glass_widgets.dart'
    show GlassPageRoute;

import '../theme/motion_tokens.dart';

PageRoute<T> quotaPageRoute<T>(
  BuildContext context, {
  required WidgetBuilder builder,
  double? transitionCornerRadius,
}) {
  if (!MediaQuery.disableAnimationsOf(context)) {
    return GlassPageRoute<T>(
      transitionCornerRadius: transitionCornerRadius,
      builder: builder,
    );
  }
  return PageRouteBuilder<T>(
    transitionDuration: LiquidGlassPhysics.reducedMotionCrossFade,
    reverseTransitionDuration: LiquidGlassPhysics.reducedMotionCrossFade,
    pageBuilder: (ctx, _, __) => builder(ctx),
    transitionsBuilder: (_, animation, __, child) =>
        FadeTransition(opacity: animation, child: child),
  );
}

class QuotaPress extends StatefulWidget {
  const QuotaPress({super.key, required this.child});

  final Widget child;

  @override
  State<QuotaPress> createState() => _QuotaPressState();
}

class _QuotaPressState extends State<QuotaPress>
    with SingleTickerProviderStateMixin {
  static final _returnSpring = SpringDescription.withDampingRatio(
    mass: 1,
    stiffness: math
        .pow(2 * math.pi / LiquidGlassPhysics.responseMomentumMinSeconds, 2)
        .toDouble(),
    ratio: LiquidGlassPhysics.dampingMomentum,
  );

  AnimationController? _progress;
  static const _idle = AlwaysStoppedAnimation<double>(0);
  PointerDownEvent? _press;

  void _down(PointerDownEvent event) {
    if (_press != null || event.buttons != kPrimaryButton) return;
    _press = event;
    if (_progress == null) {
      setState(() => _progress = AnimationController.unbounded(vsync: this));
    }
    _progress!.animateTo(1,
        duration: LiquidGlassPhysics.press, curve: LiquidGlassPhysics.easeOut);
  }

  void _move(PointerMoveEvent event) {
    final press = _press;
    if (press != null &&
        (event.position - press.position).distance > kTouchSlop) {
      _release(event);
    }
  }

  void _release(PointerEvent event) {
    if (event.pointer != _press?.pointer) return;
    _press = null;
    final progress = _progress!;
    progress.animateWith(ScrollSpringSimulation(
      _returnSpring,
      progress.value,
      0,
      progress.velocity.clamp(-6.0, 6.0),
    ));
  }

  @override
  void dispose() {
    _progress?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final reduced = MediaQuery.disableAnimationsOf(context);
    final progress = _progress ?? _idle;
    return Listener(
      onPointerDown: _down,
      onPointerMove: _move,
      onPointerUp: _release,
      onPointerCancel: _release,
      child: AnimatedBuilder(
        animation: progress,
        child: widget.child,
        builder: (context, child) => reduced
            ? Opacity(
                opacity: 1 - 0.1 * progress.value.clamp(0.0, 1.0), child: child)
            : Transform.scale(scale: 1 - 0.03 * progress.value, child: child),
      ),
    );
  }
}

class QuotaReveal extends StatefulWidget {
  const QuotaReveal({super.key, required this.visible, required this.child});

  final bool visible;
  final Widget child;

  @override
  State<QuotaReveal> createState() => _QuotaRevealState();
}

class _QuotaRevealState extends State<QuotaReveal>
    with SingleTickerProviderStateMixin {
  late final _controller = AnimationController(
    vsync: this,
    duration: LiquidGlassPhysics.reducedMotionCrossFade,
    animationBehavior: AnimationBehavior.preserve,
  );
  Widget? _outgoing;

  @override
  void initState() {
    super.initState();
    _controller.value = widget.visible ? 1 : 0;
  }

  @override
  void didUpdateWidget(QuotaReveal oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.visible == oldWidget.visible) return;
    if (widget.visible) {
      _outgoing = null;
      _controller.animateTo(1, curve: LiquidGlassPhysics.easeOut);
    } else {
      _outgoing = oldWidget.child;
      _controller.animateBack(0, curve: LiquidGlassPhysics.easeOut).then((_) {
        if (mounted && !widget.visible) setState(() => _outgoing = null);
      });
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final child = widget.visible ? widget.child : _outgoing;
    if (child == null) return const SizedBox.shrink();
    final fade = FadeTransition(
      opacity: _controller,
      child: IgnorePointer(
        ignoring: !widget.visible,
        child: ExcludeSemantics(excluding: !widget.visible, child: child),
      ),
    );
    return MediaQuery.disableAnimationsOf(context)
        ? fade
        : SizeTransition(
            sizeFactor: _controller,
            alignment: Alignment.topCenter,
            child: fade);
  }
}

/// Interpolates the visual fraction only. Keep labels bound to the live value.
class MotionProgress extends StatelessWidget {
  const MotionProgress({super.key, required this.value, required this.builder});

  final double value;
  final Widget Function(BuildContext context, double fraction) builder;

  @override
  Widget build(BuildContext context) {
    final target = value.clamp(0.0, 1.0);
    if (MediaQuery.disableAnimationsOf(context) || target == 0 || target == 1) {
      return builder(context, target);
    }
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: target, end: target),
      duration: LiquidGlassPhysics.selection,
      curve: LiquidGlassPhysics.easeOut,
      builder: (context, fraction, _) => builder(context, fraction),
    );
  }
}
