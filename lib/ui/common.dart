import 'package:flutter/material.dart';
import 'package:path_drawing/path_drawing.dart';

/// Design tokens copied from the original UI.
class Tk {
  static const pn = Color(0xF514141A); // rgba(20,20,26,.96)
  static const pn2 = Color(0xFF1B1B22);
  static const ln = Color(0x1AFFFFFF);
  static const mu = Color(0xFF9A9AA6);
  static const hover = Color(0x12FFFFFF);
  static const hover2 = Color(0x24FFFFFF);
  static const white10 = Color(0x1AFFFFFF);
  static const white17 = Color(0x2BFFFFFF);
  static const danger = Color(0xFFFF8A7A);
  static Color sel(Color accent) => Color.alphaBlend(accent.withValues(alpha: .24), const Color(0xFF14141A));
}

const Map<String, String> iconPaths = {
  'file': 'M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8zM14 3v5h5',
  'open': 'M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2z',
  'list': 'M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01',
  'asp': 'M3 5h18v14H3zM7 9v6M17 9v6',
  'chev': 'M9 6l6 6-6 6',
  'ck': 'M5 12.5l4.5 4.5L19 7',
  'min': 'M6 12h12',
  'plus': 'M12 5v14M5 12h14',
  'x': 'M6 6l12 12M18 6L6 18',
  'edit': 'M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4',
  'upl': 'M12 16V4M7 9l5-5 5 5M5 20h14',
  'paste': 'M9 3h6a1 1 0 011 1v2H8V4a1 1 0 011-1zM8 5H6.5A1.5 1.5 0 005 6.5v13A1.5 1.5 0 006.5 21h11a1.5 1.5 0 001.5-1.5v-13A1.5 1.5 0 0017.5 5H16M8.5 12.5h7M8.5 16.5h4.5',
  'spd': 'M4.5 18a8.5 8.5 0 1115 0M12 13.5l3.5-4M12 6v1.5M5.6 9.4l1 .9M18.4 9.4l-1 .9',
  'vol': 'M4 9v6h4l5 4V5L8 9zM16.5 9a4 4 0 010 6',
};

const _filled = <String, String>{
  'play': 'M7 4l13 8-13 8z',
  'pause': 'M6 4h4v16H6zM14 4h4v16h-4z',
  'prevBar': 'M5.6 5h1.4a1 1 0 011 1v12a1 1 0 01-1 1H5.6a1 1 0 01-1-1V6a1 1 0 011-1z',
  'prevTri': 'M19 5.2v13.6a.6.6 0 01-.95.5L9.2 12.5a.6.6 0 010-1l8.85-6.8a.6.6 0 01.95.5z',
  'nextBar': 'M17.4 5h1.4a1 1 0 011 1v12a1 1 0 01-1 1h-1.4a1 1 0 01-1-1V6a1 1 0 011-1z',
  'nextTri': 'M5 5.2v13.6a.6.6 0 00.95.5l8.85-6.8a.6.6 0 000-1L5.95 4.7a.6.6 0 00-.95.5z',
  'skip': 'M5 5l9 7-9 7zM15 5h3v14h-3z',
};

final Map<String, Path> _cache = {};
Path _path(String d) => _cache.putIfAbsent(d, () => parseSvgPathData(d));

class _IcPainter extends CustomPainter {
  final String d;
  final Color color;
  final bool fill;
  final double sw;
  _IcPainter(this.d, this.color, this.fill, this.sw);
  @override
  void paint(Canvas canvas, Size size) {
    final k = size.width / 24;
    canvas.save();
    canvas.scale(k, k);
    final paint = Paint()
      ..color = color
      ..style = fill ? PaintingStyle.fill : PaintingStyle.stroke
      ..strokeWidth = sw
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round
      ..isAntiAlias = true;
    canvas.drawPath(_path(d), paint);
    canvas.restore();
  }

  @override
  bool shouldRepaint(_IcPainter o) => o.d != d || o.color != color || o.fill != fill || o.sw != sw;
}

/// Stroke icon from the original icon set.
class Ic extends StatelessWidget {
  final String n;
  final double s;
  final Color? color;
  final double sw;
  const Ic(this.n, {this.s = 20, this.color, this.sw = 1.8});
  @override
  Widget build(BuildContext context) {
    final c = color ?? DefaultTextStyle.of(context).style.color ?? Colors.white;
    return SizedBox(width: s, height: s, child: CustomPaint(painter: _IcPainter(iconPaths[n]!, c, false, sw)));
  }
}

/// Filled glyphs (play, pause, prev, next, skip).
class Gl extends StatelessWidget {
  final String n;
  final double s;
  final Color? color;
  const Gl(this.n, {this.s = 24, this.color});
  @override
  Widget build(BuildContext context) {
    final c = color ?? DefaultTextStyle.of(context).style.color ?? Colors.white;
    final parts = n == 'prev' ? ['prevBar', 'prevTri'] : n == 'next' ? ['nextBar', 'nextTri'] : [n];
    return SizedBox(
        width: s,
        height: s,
        child: Stack(children: [for (final p in parts) Positioned.fill(child: CustomPaint(painter: _IcPainter(_filled[p]!, c, true, 0)))]));
  }
}

class Hoverable extends StatefulWidget {
  final Widget Function(bool hover) builder;
  final VoidCallback? onTap;
  final MouseCursor cursor;
  const Hoverable({required this.builder, this.onTap, this.cursor = SystemMouseCursors.click});
  @override
  State<Hoverable> createState() => _HoverableState();
}

class _HoverableState extends State<Hoverable> {
  bool h = false;
  @override
  Widget build(BuildContext context) => MouseRegion(
        cursor: widget.onTap == null ? SystemMouseCursors.basic : widget.cursor,
        onEnter: (_) => setState(() => h = true),
        onExit: (_) => setState(() => h = false),
        child: GestureDetector(behavior: HitTestBehavior.opaque, onTap: widget.onTap, child: widget.builder(h)),
      );
}

/// Round / rounded icon button with hover background.
class IconBtn extends StatelessWidget {
  final Widget child;
  final VoidCallback? onTap;
  final double w, h, radius;
  final String? tooltip;
  final bool active;
  const IconBtn({required this.child, this.onTap, this.w = 46, this.h = 46, this.radius = 23, this.tooltip, this.active = false});
  @override
  Widget build(BuildContext context) {
    Widget b = Hoverable(
      onTap: onTap,
      builder: (hv) => AnimatedContainer(
        duration: const Duration(milliseconds: 120),
        width: w,
        height: h,
        alignment: Alignment.center,
        decoration: BoxDecoration(color: hv || active ? Tk.hover2 : Colors.transparent, borderRadius: BorderRadius.circular(radius)),
        child: child,
      ),
    );
    if (tooltip != null) b = Tooltip(message: tooltip!, waitDuration: const Duration(milliseconds: 600), child: b);
    return b;
  }
}

class Cta extends StatelessWidget {
  final String text;
  final VoidCallback? onTap;
  final bool alt;
  final Widget? icon;
  final String? kbd;
  final Color? bg, fg;
  const Cta(this.text, {this.onTap, this.alt = false, this.icon, this.kbd, this.bg, this.fg});
  @override
  Widget build(BuildContext context) {
    final off = onTap == null;
    final base = bg ?? (alt ? Tk.white10 : Colors.white);
    final tc = fg ?? (alt ? Colors.white : const Color(0xFF111111));
    return Opacity(
      opacity: off ? .5 : 1,
      child: Hoverable(
        onTap: onTap,
        builder: (hv) => Container(
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 11),
          decoration: BoxDecoration(color: hv && !off ? Color.alphaBlend(alt ? Tk.hover : const Color(0x14000000), base) : base, borderRadius: BorderRadius.circular(13)),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            if (icon != null) ...[IconTheme(data: IconThemeData(color: tc), child: DefaultTextStyle(style: TextStyle(color: tc), child: icon!)), const SizedBox(width: 8)],
            Text(text, style: TextStyle(color: tc, fontWeight: FontWeight.w700, fontSize: 14)),
            if (kbd != null) ...[
              const SizedBox(width: 8),
              Container(
                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                  decoration: BoxDecoration(color: tc.withValues(alpha: .18), borderRadius: BorderRadius.circular(5)),
                  child: Text(kbd!, style: TextStyle(color: tc.withValues(alpha: .85), fontSize: 10, fontWeight: FontWeight.w600))),
            ],
          ]),
        ),
      ),
    );
  }
}

/// Segmented switch (Off / Playlist / One, speeds, ratios ...).
class Seg extends StatelessWidget {
  final List<String> options;
  final String value;
  final ValueChanged<String> onPick;
  const Seg({required this.options, required this.value, required this.onPick});
  @override
  Widget build(BuildContext context) => Container(
        margin: const EdgeInsets.all(4),
        padding: const EdgeInsets.all(3),
        decoration: BoxDecoration(color: const Color(0x12FFFFFF), borderRadius: BorderRadius.circular(11)),
        child: Row(children: [
          for (final o in options)
            Expanded(
              child: Hoverable(
                onTap: () => onPick(o),
                builder: (hv) => Container(
                  height: 32,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(color: o == value ? Tk.white17 : (hv ? Tk.hover : Colors.transparent), borderRadius: BorderRadius.circular(8)),
                  child: Text(o, style: TextStyle(fontSize: 12, color: o == value ? Colors.white : const Color(0xFFCCCCCC), fontWeight: o == value ? FontWeight.w600 : FontWeight.w400)),
                ),
              ),
            ),
        ]),
      );
}

class Stepper2 extends StatelessWidget {
  final String value;
  final VoidCallback dn, up;
  const Stepper2({required this.value, required this.dn, required this.up});
  @override
  Widget build(BuildContext context) {
    Widget b(String ic, VoidCallback f) => Hoverable(
        onTap: f,
        builder: (hv) => Container(
            width: 30, height: 30, alignment: Alignment.center, decoration: BoxDecoration(color: hv ? const Color(0x33FFFFFF) : const Color(0x1AFFFFFF), shape: BoxShape.circle), child: Ic(ic, s: 14, color: Colors.white)));
    return Row(mainAxisSize: MainAxisSize.min, children: [
      b('min', dn),
      SizedBox(width: 72, child: Text(value, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12))),
      b('plus', up),
    ]);
  }
}

/// Non-clickable settings row: title (+ small subtitle) and a trailing widget.
class LineRow extends StatelessWidget {
  final String title;
  final String? sub;
  final Widget trailing;
  const LineRow({required this.title, this.sub, required this.trailing});
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        child: Row(children: [
          Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(title, style: const TextStyle(fontSize: 13)),
            if (sub != null) Padding(padding: const EdgeInsets.only(top: 2), child: Text(sub!, style: const TextStyle(color: Tk.mu, fontSize: 11))),
          ])),
          trailing,
        ]),
      );
}

/// Floating card with a header (title + close) — used by Speed / Aspect / Playlist / Sync / Info.
class PanelCard extends StatelessWidget {
  final String title;
  final VoidCallback onClose;
  final Widget child;
  final double? width;
  const PanelCard({required this.title, required this.onClose, required this.child, this.width});
  @override
  Widget build(BuildContext context) => Container(
        width: width,
        decoration: BoxDecoration(color: Tk.pn, borderRadius: BorderRadius.circular(20), border: Border.all(color: Tk.ln), boxShadow: const [BoxShadow(color: Color(0xAA000000), blurRadius: 60, offset: Offset(0, 20))]),
        clipBehavior: Clip.antiAlias,
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Container(
            padding: const EdgeInsets.fromLTRB(18, 10, 10, 8),
            decoration: const BoxDecoration(border: Border(bottom: BorderSide(color: Tk.ln))),
            child: Row(children: [
              Expanded(child: Text(title, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14))),
              IconBtn(w: 32, h: 32, radius: 10, onTap: onClose, tooltip: 'Close (Esc)', child: const Ic('x', s: 16, color: Colors.white)),
            ]),
          ),
          Flexible(child: child),
        ]),
      );
}

/// Dark, thin scrollbar used by every scrolling area.
class DarkScroll extends StatelessWidget {
  final ScrollController controller;
  final Widget child;
  final double thickness;
  const DarkScroll({required this.controller, required this.child, this.thickness = 8});
  @override
  Widget build(BuildContext context) => ScrollbarTheme(
        data: ScrollbarThemeData(
          thumbColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.hovered) || s.contains(WidgetState.dragged) ? const Color(0x66FFFFFF) : const Color(0x2EFFFFFF)),
          trackColor: WidgetStateProperty.all(Colors.transparent),
          trackBorderColor: WidgetStateProperty.all(Colors.transparent),
          radius: const Radius.circular(8),
          thickness: WidgetStateProperty.all(thickness),
          thumbVisibility: WidgetStateProperty.all(true),
          crossAxisMargin: 2,
        ),
        child: Scrollbar(controller: controller, interactive: true, child: child),
      );
}

class Kbd extends StatelessWidget {
  final String text;
  final Color? accent;
  const Kbd(this.text, {this.accent});
  @override
  Widget build(BuildContext context) => Container(
        margin: const EdgeInsets.only(left: 4),
        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
        constraints: const BoxConstraints(minWidth: 24),
        alignment: Alignment.center,
        decoration: BoxDecoration(color: const Color(0x1FFFFFFF), borderRadius: BorderRadius.circular(6), border: Border.all(color: const Color(0x26FFFFFF)), boxShadow: const [BoxShadow(color: Color(0x66000000), offset: Offset(0, 1))]),
        child: Text(text, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: Color(0xFFEDEDF2))),
      );
}

class ModalShell extends StatelessWidget {
  final Widget child;
  final VoidCallback onClose;
  const ModalShell({required this.child, required this.onClose});
  @override
  Widget build(BuildContext context) => GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: onClose,
        child: Container(color: const Color(0x99000000), alignment: Alignment.center, child: GestureDetector(onTap: () {}, child: child)),
      );
}

class DlgBox extends StatelessWidget {
  final Widget child;
  final double width;
  const DlgBox({required this.child, this.width = 480});
  @override
  Widget build(BuildContext context) => Container(
        width: width,
        padding: const EdgeInsets.all(22),
        decoration: BoxDecoration(color: Tk.pn, borderRadius: BorderRadius.circular(20), border: Border.all(color: Tk.ln), boxShadow: const [BoxShadow(color: Color(0xAA000000), blurRadius: 60, offset: Offset(0, 20))]),
        child: child,
      );
}

InputDecoration fieldDeco(Color accent, {String? hint}) => InputDecoration(
      hintText: hint,
      hintStyle: const TextStyle(color: Color(0x80FFFFFF), fontSize: 13),
      isDense: true,
      filled: true,
      fillColor: const Color(0x0FFFFFFF),
      contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 11),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: Tk.ln)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: accent)),
    );
