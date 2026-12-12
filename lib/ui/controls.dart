import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../core/controller.dart';
import '../core/util.dart';
import 'common.dart';

/// Arrow-only skip animation (three chevrons) on the left or right third of the picture.
class SkipRipple extends StatefulWidget {
  final bool left;
  const SkipRipple({super.key, required this.left});
  @override
  State<SkipRipple> createState() => _SkipRippleState();
}

class _SkipRippleState extends State<SkipRipple> with SingleTickerProviderStateMixin {
  late final AnimationController a = AnimationController(vsync: this, duration: const Duration(milliseconds: 850))..forward();
  @override
  void dispose() {
    a.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => IgnorePointer(
        child: Align(
          alignment: widget.left ? Alignment.centerLeft : Alignment.centerRight,
          child: FractionallySizedBox(
            widthFactor: .36,
            child: Center(
              child: AnimatedBuilder(
                animation: a,
                builder: (_, __) => Transform.scale(
                  scaleX: widget.left ? -1 : 1,
                  child: Row(mainAxisSize: MainAxisSize.min, children: [
                    for (var i = 0; i < 3; i++)
                      Opacity(
                        opacity: _op(i),
                        child: const Ic('chev', s: 26, color: Colors.white, sw: 2.4),
                      ),
                  ]),
                ),
              ),
            ),
          ),
        ),
      );

  double _op(int i) {
    final t = a.value * .85 - i * .12; // seconds
    if (t <= 0) return 0;
    final x = (t / .6).clamp(0.0, 1.0);
    return math.sin(x * math.pi);
  }
}

class ProgressBar extends StatefulWidget {
  final PlayerCtl c;
  const ProgressBar({super.key, required this.c});
  @override
  State<ProgressBar> createState() => _ProgressBarState();
}

class _ProgressBarState extends State<ProgressBar> {
  double? hov;
  bool drag = false;
  double _at(double x, double w) => ((x / w).clamp(0.0, 1.0) * widget.c.dur).toDouble();

  @override
  Widget build(BuildContext context) {
    final c = widget.c;
    return LayoutBuilder(builder: (ctx, cs) {
      final w = cs.maxWidth;
      return MouseRegion(
        cursor: SystemMouseCursors.click,
        onHover: (e) => setState(() => hov = _at(e.localPosition.dx, w)),
        onExit: (_) => setState(() => hov = null),
        child: GestureDetector(
          behavior: HitTestBehavior.opaque,
          onTapDown: (d) => c.seekTo(_at(d.localPosition.dx, w)),
          onHorizontalDragStart: (d) => setState(() {
            drag = true;
            c.seekTo(_at(d.localPosition.dx, w));
          }),
          onHorizontalDragUpdate: (d) {
            c.seekTo(_at(d.localPosition.dx, w));
            setState(() => hov = _at(d.localPosition.dx, w));
          },
          onHorizontalDragEnd: (_) => setState(() => drag = false),
          child: SizedBox(
            height: 22,
            child: ValueListenableBuilder<double>(
              valueListenable: c.pos,
              builder: (_, cur, __) {
                final pct = c.dur > 0 ? (cur / c.dur).clamp(0.0, 1.0).toDouble() : 0.0;
                final big = hov != null || drag;
                return Stack(clipBehavior: Clip.none, alignment: Alignment.centerLeft, children: [
                  AnimatedContainer(
                    duration: const Duration(milliseconds: 120),
                    height: big ? 6 : 3,
                    decoration: BoxDecoration(color: const Color(0x4DFFFFFF), borderRadius: BorderRadius.circular(3)),
                    alignment: Alignment.centerLeft,
                    child: FractionallySizedBox(widthFactor: pct, child: Container(decoration: BoxDecoration(color: c.barColor, borderRadius: BorderRadius.circular(3)))),
                  ),
                  Positioned(
                    left: pct * w - 6,
                    child: AnimatedOpacity(
                      duration: const Duration(milliseconds: 120),
                      opacity: big ? 1 : 0,
                      child: Container(width: 12, height: 12, decoration: BoxDecoration(color: c.btnColor, shape: BoxShape.circle)),
                    ),
                  ),
                  if (hov != null && c.dur > 0)
                    Positioned(
                      left: (hov! / c.dur * w - 28).clamp(0.0, math.max(0.0, w - 56)).toDouble(),
                      bottom: 24,
                      child: Container(
                        width: 56,
                        padding: const EdgeInsets.symmetric(vertical: 3),
                        alignment: Alignment.center,
                        decoration: BoxDecoration(color: Tk.pn, border: Border.all(color: Tk.ln), borderRadius: BorderRadius.circular(8)),
                        child: Text(fmtPair(hov!, c.dur).$1, style: const TextStyle(fontSize: 12)),
                      ),
                    ),
                ]);
              },
            ),
          ),
        ),
      );
    });
  }
}

class BottomBar extends StatelessWidget {
  final PlayerCtl c;
  final String? panel;
  final Map<String, GlobalKey> keys;
  final void Function(String) onPanel;
  final VoidCallback onEdit, onPaste;
  const BottomBar({super.key, required this.c, required this.panel, required this.keys, required this.onPanel, required this.onEdit, required this.onPaste});

  @override
  Widget build(BuildContext context) {
    final title = c.mediaTitle ?? baseName(c.path);
    final rate = c.speed;
    final tabular = const TextStyle(fontSize: 13, color: Tk.mu, fontFeatures: [FontFeature.tabularFigures()]);
    final split = c.progLayout == 'split';
    final iconCol = c.btnColor;

    Widget time(double Function() v, {bool bold = false, bool dur = false}) => ValueListenableBuilder<double>(
        valueListenable: c.pos,
        builder: (_, cur, __) {
          final pr = fmtPair(cur, c.dur);
          return Text(dur ? pr.$2 : pr.$1, style: bold ? tabular.copyWith(color: Colors.white, fontWeight: FontWeight.w600) : tabular);
        });

    final progress = split
        ? Row(children: [time(() => 0, bold: true), const SizedBox(width: 12), Expanded(child: ProgressBar(c: c)), const SizedBox(width: 12), time(() => 0, dur: true)])
        : Row(children: [
            Expanded(child: ProgressBar(c: c)),
            const SizedBox(width: 12),
            ValueListenableBuilder<double>(
                valueListenable: c.pos,
                builder: (_, cur, __) {
                  final pr = fmtPair(cur, c.dur);
                  return Text.rich(TextSpan(children: [
                    TextSpan(text: pr.$1, style: tabular.copyWith(color: Colors.white, fontWeight: FontWeight.w600)),
                    TextSpan(text: ' / ${pr.$2}', style: tabular),
                  ]));
                }),
          ]);

    Widget sq(String key, String icon, String tip, VoidCallback f, {String? badge, bool active = false}) => IconBtn(
          tooltip: tip,
          onTap: f,
          w: 46,
          h: 46,
          radius: 23,
          active: active,
          child: Stack(alignment: Alignment.center, children: [
            Ic(icon, s: 24, color: iconCol),
            if (badge != null) Positioned(bottom: 5, right: 2, child: Text(badge, style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: Color(0xFFFFD23F)))),
          ]),
        );

    final cur = c.index + 1;
    return Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
              Row(children: [
                Flexible(
                  child: ConstrainedBox(
                    constraints: BoxConstraints(maxWidth: MediaQuery.of(context).size.width * .55),
                    child: Text(title,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 28, fontWeight: FontWeight.w800, letterSpacing: -.5, shadows: [Shadow(color: Colors.black, blurRadius: 14, offset: Offset(0, 2))])),
                  ),
                ),
                const SizedBox(width: 8),
                IconBtn(w: 32, h: 32, radius: 10, tooltip: 'Edit name${c.tip('edit')}', onTap: onEdit, child: Opacity(opacity: .7, child: Ic('edit', s: 16, color: iconCol))),
              ]),
              if (c.list.length > 1 || rate != 1)
                Padding(
                  padding: const EdgeInsets.only(top: 3),
                  child: Row(children: [
                    if (c.list.length > 1) Text('$cur of ${c.list.length}', style: const TextStyle(fontSize: 12, color: Color(0xFFD0D0D8))),
                    if (rate != 1) Padding(padding: EdgeInsets.only(left: c.list.length > 1 ? 8 : 0), child: Text('${_n(rate)}×', style: const TextStyle(fontSize: 12, color: Color(0xFFFFD23F), fontWeight: FontWeight.w800))),
                  ]),
                ),
            ]),
          ),
          if (c.cont != null) ContinueButton(c: c),
        ]),
      ),
      progress,
      const SizedBox(height: 6),
      Row(mainAxisAlignment: MainAxisAlignment.center, children: [
        KeyedSubtree(key: keys['Paste'], child: sq('Paste', 'paste', 'Add link from clipboard (Ctrl+V)', onPaste)),
        const SizedBox(width: 38),
        KeyedSubtree(key: keys['Speed'], child: sq('Speed', 'spd', 'Speed', () => onPanel('Speed'), badge: rate != 1 ? '${_n(rate)}×' : null, active: panel == 'Speed')),
        const SizedBox(width: 38),
        IconBtn(tooltip: 'Previous${c.tip('prev')}', onTap: c.goPrev, child: Gl('prev', color: iconCol)),
        const SizedBox(width: 22),
        _PlayButton(c: c),
        const SizedBox(width: 22),
        Opacity(opacity: c.hasNext ? 1 : .35, child: IconBtn(tooltip: 'Next${c.tip('next')}', onTap: c.hasNext ? c.goNext : null, child: Gl('next', color: iconCol))),
        const SizedBox(width: 38),
        KeyedSubtree(key: keys['Playlist'], child: sq('Playlist', 'list', 'Playlist${c.tip('list')}', () => onPanel('Playlist'), active: panel == 'Playlist')),
        const SizedBox(width: 38),
        KeyedSubtree(key: keys['Aspect'], child: sq('Aspect', 'asp', 'Aspect ratio', () => onPanel('Aspect'), badge: c.asp != 'Fit' ? c.asp : null, active: panel == 'Aspect')),
      ]),
    ]);
  }

  static String _n(double v) => v == v.roundToDouble() ? v.toInt().toString() : v.toStringAsFixed(2).replaceFirst(RegExp(r'0+$'), '').replaceFirst(RegExp(r'\.$'), '');
}

class _PlayButton extends StatefulWidget {
  final PlayerCtl c;
  const _PlayButton({required this.c});
  @override
  State<_PlayButton> createState() => _PlayButtonState();
}

class _PlayButtonState extends State<_PlayButton> with SingleTickerProviderStateMixin {
  bool hv = false, down = false;
  late final AnimationController spin = AnimationController(vsync: this, duration: const Duration(milliseconds: 900))..repeat();
  @override
  void dispose() {
    spin.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = widget.c;
    final fg = fgFor(c.btnColor);
    return Tooltip(
      message: 'Play / Pause${c.tip('play')}',
      waitDuration: const Duration(milliseconds: 600),
      child: MouseRegion(
        cursor: SystemMouseCursors.click,
        onEnter: (_) => setState(() => hv = true),
        onExit: (_) => setState(() => hv = false),
        child: GestureDetector(
          onTapDown: (_) => setState(() => down = true),
          onTapCancel: () => setState(() => down = false),
          onTapUp: (_) => setState(() => down = false),
          onTap: c.playPause,
          child: AnimatedScale(
            scale: down ? .94 : (hv ? 1.07 : 1),
            duration: const Duration(milliseconds: 150),
            child: Container(
              width: 56,
              height: 56,
              decoration: BoxDecoration(color: c.btnColor, borderRadius: BorderRadius.circular(16)),
              alignment: Alignment.center,
              child: Stack(alignment: Alignment.center, children: [
                if (c.buffering && c.path != null)
                  SizedBox(width: 44, height: 44, child: CircularProgressIndicator(strokeWidth: 2.5, color: fg.withValues(alpha: .6), valueColor: AlwaysStoppedAnimation(fg.withValues(alpha: .6)))),
                Gl(c.paused ? 'play' : 'pause', s: 28, color: fg),
              ]),
            ),
          ),
        ),
      ),
    );
  }
}

class ContinueButton extends StatelessWidget {
  final PlayerCtl c;
  const ContinueButton({super.key, required this.c});
  @override
  Widget build(BuildContext context) {
    final t = c.cont!.t;
    const ink = Color(0xFF1A1208);
    return AnimatedOpacity(
      duration: const Duration(milliseconds: 1200),
      opacity: c.contFade ? 0 : 1,
      child: IgnorePointer(
        ignoring: c.contFade,
        child: Tooltip(
          message: 'Jump to where you stopped',
          child: Hoverable(
            onTap: c.continueFromResume,
            builder: (hv) => ClipRRect(
              borderRadius: BorderRadius.circular(12),
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                decoration: BoxDecoration(color: hv ? Color.alphaBlend(const Color(0x14FFFFFF), c.barColor) : c.barColor, boxShadow: const [BoxShadow(color: Color(0x99000000), blurRadius: 24, offset: Offset(0, 6))]),
                child: Stack(clipBehavior: Clip.none, children: [
                  Row(mainAxisSize: MainAxisSize.min, children: [
                    const Gl('play', s: 14, color: ink),
                    const SizedBox(width: 8),
                    Text('Continue from ${fmt(t)}', style: const TextStyle(color: ink, fontWeight: FontWeight.w700, fontSize: 13)),
                  ]),
                  Positioned(
                    left: -16,
                    right: -16,
                    bottom: -10,
                    child: TweenAnimationBuilder<double>(
                      tween: Tween(begin: 1, end: 0),
                      duration: const Duration(seconds: 6),
                      builder: (_, v, __) => Align(alignment: Alignment.centerLeft, child: FractionallySizedBox(widthFactor: v, child: Container(height: 3, color: const Color(0x59000000)))),
                    ),
                  ),
                ]),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// "Skip Intro / Recap / Preview / Credits" and "Next episode" buttons.
class SkipStack extends StatelessWidget {
  final PlayerCtl c;
  final bool controlsUp, panelOpen;
  const SkipStack({super.key, required this.c, required this.controlsUp, required this.panelOpen});

  Widget _btn(BuildContext ctx, String text, VoidCallback f, {bool accent = false}) => Hoverable(
        onTap: f,
        builder: (hv) {
          final on = accent || hv;
          final fg = on ? const Color(0xFF1A1208) : Colors.white;
          return Container(
            padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 11),
            decoration: BoxDecoration(color: on ? c.barColor : const Color.fromRGBO(20, 20, 26, .88), borderRadius: BorderRadius.circular(12), border: Border.all(color: on ? c.barColor : const Color(0x59FFFFFF))),
            child: Row(mainAxisSize: MainAxisSize.min, children: [
              Text(text, style: TextStyle(color: fg, fontWeight: FontWeight.w700, fontSize: 14)),
              const SizedBox(width: 8),
              Gl('skip', s: 18, color: fg),
            ]),
          );
        },
      );

  @override
  Widget build(BuildContext context) => Positioned.fill(
        child: ValueListenableBuilder<double>(
          valueListenable: c.pos,
          builder: (ctx, cur, _) {
            final sg = c.seg(cur);
            final credits = c.inCredits(cur) && c.hasNext;
            if (sg == null && !credits) return const SizedBox.shrink();
            final bottom = controlsUp ? (c.cont != null ? 230.0 : 175.0) : 56.0;
            return Align(
              alignment: Alignment.bottomRight,
              child: AnimatedPadding(
                duration: const Duration(milliseconds: 250),
                padding: EdgeInsets.only(right: panelOpen && MediaQuery.of(ctx).size.width > 900 ? 450 : 28, bottom: bottom),
                child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.end, children: [
                  if (credits) _btn(ctx, 'Next episode', c.goNext, accent: true),
                  if (credits && sg != null) const SizedBox(height: 10),
                  if (sg != null) _btn(ctx, 'Skip ${sg.label}', c.doSkip),
                ]),
              ),
            );
          },
        ),
      );
}
