import 'dart:async';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import '../core/keys.dart';
import 'common.dart';

class MItem {
  final String? label, hint, value;
  final VoidCallback? onTap, dn, up;
  final bool check, radio, muted, sep;
  final List<MItem>? sub;
  final Widget? custom;
  const MItem({this.label, this.hint, this.value, this.onTap, this.dn, this.up, this.check = false, this.radio = false, this.muted = false, this.sep = false, this.sub, this.custom});
  const MItem.sep() : this(sep: true);
  bool get isStep => dn != null && up != null;
  double get height => sep ? 9 : (isStep ? 38 : 34);
}

class MMenu {
  final String k;
  final VoidCallback? on;
  final List<MItem>? items;
  const MMenu(this.k, {this.on, this.items});
}

/// Hidden top menu: slides in when the pointer reaches the top of the player, hides when it leaves.
class MenuBarOverlay extends StatefulWidget {
  final bool show;
  final List<MMenu> menus;
  final void Function(bool) onHover;
  final Color accent;
  const MenuBarOverlay({super.key, required this.show, required this.menus, required this.onHover, required this.accent});
  @override
  State<MenuBarOverlay> createState() => _MenuBarOverlayState();
}

class _MenuBarOverlayState extends State<MenuBarOverlay> {
  int? open;
  List<int> path = [];
  double ulX = 0;
  bool ulOn = false;
  Timer? leaveT;
  late List<GlobalKey> keys = List.generate(widget.menus.length, (_) => GlobalKey());
  final GlobalKey pillKey = GlobalKey();

  @override
  void didUpdateWidget(MenuBarOverlay o) {
    super.didUpdateWidget(o);
    if (keys.length != widget.menus.length) keys = List.generate(widget.menus.length, (_) => GlobalKey());
    if (!widget.show && (open != null || ulOn)) {
      open = null;
      path = [];
      ulOn = false;
    }
  }

  @override
  void dispose() {
    leaveT?.cancel();
    super.dispose();
  }

  void _enter() {
    leaveT?.cancel();
    widget.onHover(true);
  }

  void _leave() {
    leaveT?.cancel();
    leaveT = Timer(const Duration(milliseconds: 160), () {
      if (!mounted) return;
      setState(() {
        open = null;
        path = [];
        ulOn = false;
      });
      widget.onHover(false);
    });
  }

  void _follow(PointerEvent e) {
    final rb = pillKey.currentContext?.findRenderObject() as RenderBox?;
    if (rb == null) return;
    final local = rb.globalToLocal(e.position);
    setState(() {
      ulOn = true;
      ulX = (local.dx - 23).clamp(4.0, (rb.size.width - 50).clamp(4.0, 4000.0).toDouble()).toDouble();
    });
  }

  List<MItem> _levelItems(int level) {
    var items = widget.menus[open!].items ?? const <MItem>[];
    for (var l = 0; l < level; l++) {
      items = items[path[l]].sub ?? const <MItem>[];
    }
    return items;
  }

  Widget _column(int level, double minW) {
    final items = _levelItems(level);
    final sel = level < path.length ? path[level] : -1;
    return Container(
      constraints: BoxConstraints(minWidth: minW, maxHeight: level == 0 ? 520 : 360),
      padding: const EdgeInsets.all(5),
      decoration: BoxDecoration(color: level == 0 ? Tk.pn : Tk.pn2, borderRadius: BorderRadius.circular(14), border: Border.all(color: Tk.ln), boxShadow: const [BoxShadow(color: Color(0xAA000000), blurRadius: 60, offset: Offset(0, 20))]),
      child: _Scrollable(
        child: IntrinsicWidth(
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, mainAxisSize: MainAxisSize.min, children: [
            for (var i = 0; i < items.length; i++) _row(level, i, items[i], i == sel),
          ]),
        ),
      ),
    );
  }

  Widget _row(int level, int i, MItem it, bool opened) {
    if (it.sep) return Container(height: 9, alignment: Alignment.center, child: Container(height: 1, color: Tk.ln));
    if (it.custom != null && it.sub == null) return it.custom!;
    void hoverIn() {
      final np = path.length > level ? path.sublist(0, level) : List<int>.from(path);
      if (it.sub != null) np.add(i);
      if (!listEquals(np, path)) setState(() => path = np);
    }

    if (it.isStep) {
      return MouseRegion(
        onEnter: (_) => hoverIn(),
        child: SizedBox(
          height: 38,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 10),
            child: Row(children: [
              const SizedBox(width: 20),
              Expanded(child: Text(it.label ?? '', style: const TextStyle(fontSize: 13))),
              const SizedBox(width: 16),
              Stepper2(value: it.value ?? '', dn: it.dn!, up: it.up!),
            ]),
          ),
        ),
      );
    }
    final dim = it.muted;
    return MouseRegion(
      onEnter: (_) => hoverIn(),
      child: GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: dim || it.sub != null
            ? null
            : () {
                it.onTap?.call();
                setState(() {
                  open = null;
                  path = [];
                });
              },
        child: Container(
          height: 34,
          padding: const EdgeInsets.symmetric(horizontal: 10),
          decoration: BoxDecoration(color: opened ? Tk.hover2 : Colors.transparent, borderRadius: BorderRadius.circular(9)),
          child: Opacity(
            opacity: dim ? .5 : 1,
            child: Row(children: [
              SizedBox(
                width: 20,
                child: it.check
                    ? Ic('ck', s: 14, color: widget.accent)
                    : it.radio
                        ? Center(child: Container(width: 7, height: 7, decoration: BoxDecoration(color: widget.accent, shape: BoxShape.circle)))
                        : null,
              ),
              Expanded(child: Text(it.label ?? '', softWrap: false, style: const TextStyle(fontSize: 13))),
              const SizedBox(width: 18),
              if (it.hint != null) Row(mainAxisSize: MainAxisSize.min, children: [for (final k in keyParts(it.hint!.replaceAll('←', 'Left').replaceAll('→', 'Right'))) Kbd(k)]),
              if (it.sub != null) const Text('›', style: TextStyle(fontSize: 16, color: Tk.mu)),
            ]),
          ),
        ),
      ),
    );
  }

  double _offsetOf(int level) {
    double y = 5;
    var items = widget.menus[open!].items ?? const <MItem>[];
    for (var l = 0; l < level; l++) {
      for (var i = 0; i < path[l]; i++) {
        y += items[i].height;
      }
      items = items[path[l]].sub ?? const <MItem>[];
    }
    return y;
  }

  @override
  Widget build(BuildContext context) {
    final w = MediaQuery.of(context).size.width;
    final menus = widget.menus;
    double dx = 0;
    if (open != null) {
      final rb = keys[open!].currentContext?.findRenderObject() as RenderBox?;
      if (rb != null && rb.attached) dx = rb.localToGlobal(Offset.zero).dx;
    }
    final levels = open == null ? 0 : 1 + path.length;
    final flip = open != null && dx + 270 + (levels - 1) * 290 > w - 12;
    final double left = (open == 0 ? (dx - 6).clamp(8.0, w) : (dx - 120).clamp(8.0, w)).toDouble();

    final pill = MouseRegion(
      onEnter: (_) => _enter(),
      onExit: (_) => _leave(),
      child: Listener(
        onPointerHover: _follow,
        child: Container(
          key: pillKey,
          padding: const EdgeInsets.all(2),
          decoration: BoxDecoration(color: Tk.pn, borderRadius: BorderRadius.circular(12), border: Border.all(color: Tk.ln), boxShadow: const [BoxShadow(color: Color(0x8C000000), blurRadius: 30, offset: Offset(0, 10))]),
          child: Stack(children: [
            Row(mainAxisSize: MainAxisSize.min, children: [
              for (var i = 0; i < menus.length; i++)
                MouseRegion(
                  onEnter: (_) => setState(() {
                    open = menus[i].items != null ? i : null;
                    path = [];
                  }),
                  child: GestureDetector(
                    key: keys[i],
                    behavior: HitTestBehavior.opaque,
                    onTap: () {
                      if (menus[i].items == null) {
                        menus[i].on?.call();
                        setState(() => open = null);
                      }
                    },
                    child: Container(
                      height: 34,
                      padding: const EdgeInsets.symmetric(horizontal: 16),
                      alignment: Alignment.center,
                      decoration: BoxDecoration(color: open == i ? Tk.hover2 : Colors.transparent, borderRadius: BorderRadius.circular(9)),
                      child: Text(menus[i].k, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500)),
                    ),
                  ),
                ),
            ]),
            AnimatedPositioned(
              duration: const Duration(milliseconds: 90),
              left: ulX,
              bottom: 1,
              child: AnimatedOpacity(duration: const Duration(milliseconds: 150), opacity: ulOn ? 1 : 0, child: Container(width: 46, height: 2, decoration: BoxDecoration(color: widget.accent, borderRadius: BorderRadius.circular(2)))),
            ),
          ]),
        ),
      ),
    );

    return Positioned.fill(
      child: Stack(children: [
        Positioned(
          top: 12,
          left: 0,
          right: 0,
          child: IgnorePointer(
            ignoring: !widget.show,
            child: AnimatedSlide(
              duration: const Duration(milliseconds: 320),
              curve: Curves.easeOutCubic,
              offset: widget.show ? Offset.zero : const Offset(0, -1.4),
              child: AnimatedOpacity(duration: const Duration(milliseconds: 220), opacity: widget.show ? 1 : 0, child: Center(child: pill)),
            ),
          ),
        ),
        if (open != null && widget.show)
          Positioned(
            top: 58,
            left: flip ? null : left,
            right: flip ? (w - (dx + 280)).clamp(8.0, w).toDouble() : null,
            child: MouseRegion(
              onEnter: (_) => _enter(),
              onExit: (_) => _leave(),
              child: Row(
                textDirection: flip ? TextDirection.rtl : TextDirection.ltr,
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  for (var l = 0; l < levels; l++)
                    Padding(
                      padding: EdgeInsets.only(top: l == 0 ? 0 : _offsetOf(l) - 5, left: !flip && l > 0 ? 6 : 0, right: flip && l < levels - 1 ? 6 : 0),
                      child: _column(l, l == 0 ? 270 : 230),
                    ),
                ],
              ),
            ),
          ),
      ]),
    );
  }
}

class _Scrollable extends StatefulWidget {
  final Widget child;
  const _Scrollable({required this.child});
  @override
  State<_Scrollable> createState() => _ScrollableState();
}

class _ScrollableState extends State<_Scrollable> {
  final sc = ScrollController();
  @override
  void dispose() {
    sc.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ScrollbarTheme(
        data: ScrollbarThemeData(thumbColor: WidgetStateProperty.all(const Color(0x33FFFFFF)), radius: const Radius.circular(6), thickness: WidgetStateProperty.all(6)),
        child: Scrollbar(controller: sc, child: SingleChildScrollView(controller: sc, child: widget.child)),
      );
}
