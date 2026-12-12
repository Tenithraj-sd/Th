import 'dart:async';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'common.dart';

/// Frozen-frame editor: drag on the captured frame to select an area (move / resize like an image crop),
/// then save the selection or the whole frame. Enter saves, Esc closes.
class FrameCrop extends StatefulWidget {
  final Uint8List png;
  final String mode; // 'shot' or 'crop'
  final Color accent;
  final Future<void> Function(Uint8List png, String suffix) onSave;
  final VoidCallback onClose;
  const FrameCrop({super.key, required this.png, required this.mode, required this.accent, required this.onSave, required this.onClose});
  @override
  State<FrameCrop> createState() => _FrameCropState();
}

class _FrameCropState extends State<FrameCrop> {
  ui.Image? img;
  Rect? sel;
  String drag = ''; // n new, m move, or a handle name
  Offset q0 = Offset.zero;
  Rect o0 = Rect.zero;
  bool saving = false;
  static const hs = ['nw', 'n', 'ne', 'e', 'se', 's', 'sw', 'w'];

  @override
  void initState() {
    super.initState();
    ui.instantiateImageCodec(widget.png).then((c) => c.getNextFrame()).then((f) {
      if (mounted) setState(() => img = f.image);
    });
    HardwareKeyboard.instance.addHandler(_key);
  }

  @override
  void dispose() {
    HardwareKeyboard.instance.removeHandler(_key);
    img?.dispose();
    super.dispose();
  }

  bool _key(KeyEvent e) {
    if (e is! KeyDownEvent) return false;
    if (e.logicalKey == LogicalKeyboardKey.escape) {
      widget.onClose();
      return true;
    }
    if (e.logicalKey == LogicalKeyboardKey.enter || e.logicalKey == LogicalKeyboardKey.numpadEnter) {
      _out(sel != null);
      return true;
    }
    return false;
  }

  Offset _handlePos(String h, Rect r) {
    final x = h.contains('w') ? r.left : h.contains('e') ? r.right : r.center.dx;
    final y = h.contains('n') ? r.top : h.contains('s') ? r.bottom : r.center.dy;
    return Offset(x, y);
  }

  Offset _cl(Offset p, Size s) => Offset(p.dx.clamp(0.0, s.width).toDouble(), p.dy.clamp(0.0, s.height).toDouble());

  void _down(Offset p0, Size s) {
    if (img == null) return;
    final p = _cl(p0, s);
    if (sel != null) {
      for (final h in hs) {
        if ((_handlePos(h, sel!) - p).distance < 12) {
          drag = h;
          o0 = sel!;
          q0 = p;
          return;
        }
      }
      if (sel!.contains(p)) {
        drag = 'm';
        o0 = sel!;
        q0 = p;
        return;
      }
    }
    drag = 'n';
    q0 = p;
    setState(() => sel = null);
  }

  void _move(Offset p0, Size s) {
    if (drag.isEmpty) return;
    final p = _cl(p0, s);
    setState(() {
      if (drag == 'n') {
        sel = Rect.fromPoints(q0, p);
      } else if (drag == 'm') {
        final d = p - q0;
        final double l = (o0.left + d.dx).clamp(0.0, s.width - o0.width).toDouble();
        final double t = (o0.top + d.dy).clamp(0.0, s.height - o0.height).toDouble();
        sel = Rect.fromLTWH(l, t, o0.width, o0.height);
      } else {
        var x1 = o0.left, y1 = o0.top, x2 = o0.right, y2 = o0.bottom;
        if (drag.contains('w')) x1 = p.dx;
        if (drag.contains('e')) x2 = p.dx;
        if (drag.contains('n')) y1 = p.dy;
        if (drag.contains('s')) y2 = p.dy;
        sel = Rect.fromLTRB(x1 < x2 ? x1 : x2, y1 < y2 ? y1 : y2, x1 < x2 ? x2 : x1, y1 < y2 ? y2 : y1);
      }
    });
  }

  void _up() {
    drag = '';
    if (sel != null && (sel!.width < 8 || sel!.height < 8)) setState(() => sel = null);
  }

  Future<void> _out(bool crop) async {
    final im = img;
    if (im == null || saving) return;
    saving = true;
    // scale between the on-screen frame and the real image
    Uint8List bytes = widget.png;
    String suffix = '';
    if (crop && sel != null && _scale > 0) {
      var sx = (sel!.left / _scale).round(), sy = (sel!.top / _scale).round();
      var sw = (sel!.width / _scale).round(), sh = (sel!.height / _scale).round();
      sw = sw.clamp(1, im.width - sx).toInt();
      sh = sh.clamp(1, im.height - sy).toInt();
      final rec = ui.PictureRecorder();
      final canvas = Canvas(rec);
      canvas.drawImageRect(im, Rect.fromLTWH(sx.toDouble(), sy.toDouble(), sw.toDouble(), sh.toDouble()), Rect.fromLTWH(0, 0, sw.toDouble(), sh.toDouble()), Paint()..filterQuality = FilterQuality.high);
      final out = await rec.endRecording().toImage(sw, sh);
      final bd = await out.toByteData(format: ui.ImageByteFormat.png);
      out.dispose();
      if (bd != null) {
        bytes = bd.buffer.asUint8List();
        suffix = '-crop';
      }
    }
    await widget.onSave(bytes, suffix);
    saving = false;
  }

  double _scale = 1;

  @override
  Widget build(BuildContext context) {
    final sz = MediaQuery.of(context).size;
    final im = img;
    double W = 0, H = 0;
    if (im != null) {
      _scale = ((sz.width - 48) / im.width).clamp(0.0, (sz.height - 150) / im.height).toDouble();
      W = im.width * _scale;
      H = im.height * _scale;
    }
    final hint = sel != null ? 'Drag the box to move it, drag its handles to resize' : widget.mode == 'crop' ? 'Drag on the frame to select the area to crop' : 'Frame captured – save it, or drag to select and save only a part';
    final nw = sel == null ? 0 : (sel!.width / _scale).round(), nh = sel == null ? 0 : (sel!.height / _scale).round();
    return Positioned.fill(
      child: Container(
        color: const Color(0xF2050507),
        child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
          Padding(padding: const EdgeInsets.only(bottom: 14), child: Text(hint, style: const TextStyle(color: Tk.mu, fontSize: 13))),
          if (im == null)
            const SizedBox(height: 60, child: Center(child: CircularProgressIndicator(strokeWidth: 2)))
          else
            MouseRegion(
              cursor: SystemMouseCursors.precise,
              child: GestureDetector(
                onPanDown: (d) => _down(d.localPosition, Size(W, H)),
                onPanUpdate: (d) => _move(d.localPosition, Size(W, H)),
                onPanEnd: (_) => _up(),
                onPanCancel: _up,
                child: SizedBox(
                  width: W,
                  height: H,
                  child: Stack(clipBehavior: Clip.none, children: [
                    Positioned.fill(child: RawImage(image: im, fit: BoxFit.fill, filterQuality: FilterQuality.medium)),
                    if (sel != null) Positioned.fill(child: CustomPaint(painter: _SelPainter(sel!, widget.accent))),
                    if (sel != null)
                      for (final h in hs)
                        Positioned(
                          left: _handlePos(h, sel!).dx - 5,
                          top: _handlePos(h, sel!).dy - 5,
                          child: IgnorePointer(child: Container(width: 10, height: 10, decoration: BoxDecoration(color: Colors.white, border: Border.all(color: widget.accent, width: 2), borderRadius: BorderRadius.circular(2)))),
                        ),
                    if (sel != null)
                      Positioned(
                        left: sel!.left,
                        top: sel!.top > 26 ? sel!.top - 24 : sel!.top + 4,
                        child: IgnorePointer(child: Container(padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2), decoration: BoxDecoration(color: const Color(0xCC000000), borderRadius: BorderRadius.circular(6)), child: Text('$nw × $nh', style: const TextStyle(fontSize: 11)))),
                      ),
                  ]),
                ),
              ),
            ),
          Padding(
            padding: const EdgeInsets.only(top: 16),
            child: Wrap(spacing: 10, runSpacing: 8, alignment: WrapAlignment.center, children: [
              Cta('Save selection', onTap: sel == null ? null : () => _out(true), kbd: sel != null ? 'Enter' : null),
              Cta('Save full frame', alt: true, onTap: () => _out(false), kbd: sel == null ? 'Enter' : null),
              if (sel != null) Cta('Clear selection', alt: true, onTap: () => setState(() => sel = null)),
              Cta('Close', alt: true, onTap: widget.onClose, kbd: 'Esc'),
            ]),
          ),
        ]),
      ),
    );
  }
}

class _SelPainter extends CustomPainter {
  final Rect r;
  final Color accent;
  _SelPainter(this.r, this.accent);
  @override
  void paint(Canvas canvas, Size size) {
    final dim = Paint()..color = const Color(0x99000000);
    final full = Offset.zero & size;
    final path = Path()
      ..addRect(full)
      ..addRect(r)
      ..fillType = PathFillType.evenOdd;
    canvas.drawPath(path, dim);
    canvas.drawRect(r, Paint()..color = accent..style = PaintingStyle.stroke..strokeWidth = 1.5);
    final g = Paint()..color = const Color(0x40FFFFFF)..strokeWidth = 1;
    for (var i = 1; i < 3; i++) {
      canvas.drawLine(Offset(r.left + r.width * i / 3, r.top), Offset(r.left + r.width * i / 3, r.bottom), g);
      canvas.drawLine(Offset(r.left, r.top + r.height * i / 3), Offset(r.right, r.top + r.height * i / 3), g);
    }
  }

  @override
  bool shouldRepaint(_SelPainter o) => o.r != r || o.accent != accent;
}
