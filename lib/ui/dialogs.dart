import 'package:flutter/material.dart';
import '../core/controller.dart';
import '../core/util.dart';
import 'common.dart';

// ------------------------------------------------------------------ Edit name
class EditDialog extends StatefulWidget {
  final PlayerCtl c;
  final VoidCallback onClose;
  const EditDialog({super.key, required this.c, required this.onClose});
  @override
  State<EditDialog> createState() => _EditDialogState();
}

class _EditDialogState extends State<EditDialog> {
  late final String file = widget.c.path ?? '';
  late final bool url = isUrl(file);
  late final String ext;
  late final TextEditingController title, name;
  late final String title0;
  String err = '';
  bool busy = false;

  @override
  void initState() {
    super.initState();
    final b = baseName(file);
    final i = url ? -1 : b.lastIndexOf('.');
    ext = i > 0 ? b.substring(i) : '';
    title0 = widget.c.titleNow();
    title = TextEditingController(text: title0);
    name = TextEditingController(text: i > 0 ? b.substring(0, i) : b);
  }

  @override
  void dispose() {
    title.dispose();
    name.dispose();
    super.dispose();
  }

  Future<void> save() async {
    final c = widget.c;
    final nm = name.text.trim();
    if (!url && nm.isEmpty) return setState(() => err = 'File name can’t be empty.');
    setState(() {
      busy = true;
      err = '';
    });
    var np = file;
    if (!url && nm + ext != baseName(file)) {
      final r = await c.renameCurrent(nm + ext);
      if (!mounted) return;
      if (r != null) return setState(() {
            busy = false;
            err = r;
          });
      np = c.path ?? file;
    }
    final t = title.text.trim();
    final had = c.prefs.getString('title:$file');
    final keep = t != title0 ? (t.isEmpty ? null : t) : had;
    if (np != file) c.prefs.remove('title:$file');
    c.setCustomTitle(np, keep);
    c.flash('Saved');
    widget.onClose();
  }

  @override
  Widget build(BuildContext context) {
    final acc = widget.c.barColor;
    Widget label(String t, String s) => Padding(
        padding: const EdgeInsets.only(top: 10, bottom: 5),
        child: Row(crossAxisAlignment: CrossAxisAlignment.baseline, textBaseline: TextBaseline.alphabetic, children: [Text(t, style: const TextStyle(fontSize: 12, color: Color(0xFFE6E6EA))), const SizedBox(width: 8), Text(s, style: const TextStyle(fontSize: 11, color: Tk.mu))]));
    return ModalShell(
      onClose: () {
        if (!busy) widget.onClose();
      },
      child: DlgBox(
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('Edit name', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
          label('Title', 'shown in the player and window title'),
          TextField(controller: title, autofocus: true, style: const TextStyle(fontSize: 14), decoration: fieldDeco(acc), onSubmitted: (_) => save()),
          if (!url) ...[
            label('File name', 'renames the file on disk'),
            Row(children: [
              Expanded(child: TextField(controller: name, style: const TextStyle(fontSize: 14), decoration: fieldDeco(acc), onChanged: (_) => setState(() => err = ''), onSubmitted: (_) => save())),
              const SizedBox(width: 8),
              Text(ext, style: const TextStyle(color: Tk.mu, fontSize: 13)),
            ]),
          ],
          if (err.isNotEmpty) Padding(padding: const EdgeInsets.only(top: 6), child: Text(err, style: const TextStyle(color: Tk.danger, fontSize: 12))),
          const SizedBox(height: 16),
          Row(children: [
            Hoverable(onTap: () => setState(() => title.text = ''), builder: (hv) => Text('Reset title', style: TextStyle(fontSize: 12, color: hv ? Colors.white : Tk.mu))),
            const Spacer(),
            Cta('Cancel', alt: true, onTap: busy ? null : widget.onClose),
            const SizedBox(width: 10),
            Cta(busy ? 'Saving…' : 'Save', onTap: busy ? null : save),
          ]),
        ]),
      ),
    );
  }
}

// ------------------------------------------------------------------ Colour picker
class ColorPickerDialog extends StatefulWidget {
  final String title;
  final Color value;
  final Color? def;
  final ValueChanged<Color> onChange;
  final VoidCallback onClose;
  const ColorPickerDialog({super.key, required this.title, required this.value, this.def, required this.onChange, required this.onClose});
  @override
  State<ColorPickerDialog> createState() => _ColorPickerDialogState();
}

class _ColorPickerDialogState extends State<ColorPickerDialog> {
  late HSVColor hsv = HSVColor.fromColor(widget.value);
  late final TextEditingController hex = TextEditingController(text: hexOf(widget.value));
  static const double svW = 300, svH = 190;

  @override
  void dispose() {
    hex.dispose();
    super.dispose();
  }

  void apply(HSVColor n) {
    setState(() => hsv = n);
    final c = n.toColor();
    hex.text = hexOf(c);
    widget.onChange(c);
  }

  void pickSv(Offset p) => apply(HSVColor.fromAHSV(1, hsv.hue, (p.dx / svW).clamp(0.0, 1.0).toDouble(), (1 - (p.dy / svH).clamp(0.0, 1.0)).toDouble()));
  void pickHue(Offset p) => apply(HSVColor.fromAHSV(1, ((1 - (p.dy / svH).clamp(0.0, 1.0)) * 360).clamp(0.0, 360.0).toDouble(), hsv.saturation, hsv.value));

  @override
  Widget build(BuildContext context) {
    final cur = hsv.toColor();
    final acc = widget.value;
    return ModalShell(
      onClose: widget.onClose,
      child: DlgBox(
        width: 380,
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            Expanded(child: Text(widget.title, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700))),
            IconBtn(w: 30, h: 30, radius: 9, onTap: widget.onClose, tooltip: 'Close', child: const Ic('x', s: 16, color: Colors.white)),
          ]),
          const SizedBox(height: 14),
          Row(mainAxisAlignment: MainAxisAlignment.center, children: [
            GestureDetector(
              onPanDown: (d) => pickSv(d.localPosition),
              onPanUpdate: (d) => pickSv(d.localPosition),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(10),
                child: SizedBox(
                  width: svW,
                  height: svH,
                  child: Stack(children: [
                    Positioned.fill(child: ColoredBox(color: HSVColor.fromAHSV(1, hsv.hue, 1, 1).toColor())),
                    const Positioned.fill(child: DecoratedBox(decoration: BoxDecoration(gradient: LinearGradient(colors: [Colors.white, Color(0x00FFFFFF)])))),
                    const Positioned.fill(child: DecoratedBox(decoration: BoxDecoration(gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: [Color(0x00000000), Colors.black])))),
                    Positioned(left: hsv.saturation * svW - 8, top: (1 - hsv.value) * svH - 8, child: IgnorePointer(child: Container(width: 16, height: 16, decoration: BoxDecoration(shape: BoxShape.circle, border: Border.all(color: Colors.white, width: 2), boxShadow: const [BoxShadow(color: Color(0x99000000), blurRadius: 3)])))),
                  ]),
                ),
              ),
            ),
            const SizedBox(width: 14),
            GestureDetector(
              onPanDown: (d) => pickHue(d.localPosition),
              onPanUpdate: (d) => pickHue(d.localPosition),
              child: SizedBox(
                width: 22,
                height: svH,
                child: Stack(clipBehavior: Clip.none, children: [
                  Positioned.fill(
                    child: DecoratedBox(
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(11),
                        gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: [for (final h in [360, 300, 240, 180, 120, 60, 0]) HSVColor.fromAHSV(1, h == 360 ? 359.99 : h.toDouble(), 1, 1).toColor()]),
                      ),
                    ),
                  ),
                  Positioned(left: -2, right: -2, top: (1 - hsv.hue / 360) * svH - 5, child: IgnorePointer(child: Container(height: 10, decoration: BoxDecoration(border: Border.all(color: Colors.white, width: 2), borderRadius: BorderRadius.circular(5), boxShadow: const [BoxShadow(color: Color(0x99000000), blurRadius: 3)])))),
                ]),
              ),
            ),
          ]),
          const SizedBox(height: 14),
          Container(height: 30, decoration: BoxDecoration(color: cur, borderRadius: BorderRadius.circular(9), border: Border.all(color: Tk.ln))),
          const SizedBox(height: 12),
          Row(children: [
            Expanded(
              child: TextField(
                controller: hex,
                maxLength: 7,
                style: const TextStyle(fontSize: 14, fontFeatures: [FontFeature.tabularFigures()]),
                decoration: fieldDeco(acc).copyWith(counterText: ''),
                onChanged: (v) {
                  if (RegExp(r'^#[0-9a-fA-F]{6}$').hasMatch(v)) {
                    setState(() => hsv = HSVColor.fromColor(colorOf(v)));
                    widget.onChange(colorOf(v));
                  }
                },
              ),
            ),
            if (widget.def != null) ...[
              const SizedBox(width: 10),
              Hoverable(onTap: () => apply(HSVColor.fromColor(widget.def!)), builder: (hv) => Text('Reset', style: TextStyle(fontSize: 12, color: hv ? Colors.white : Tk.mu))),
            ],
            const SizedBox(width: 12),
            Cta('Done', onTap: widget.onClose),
          ]),
        ]),
      ),
    );
  }
}

// ------------------------------------------------------------------ Synchronization
class SyncPanel extends StatelessWidget {
  final PlayerCtl c;
  final VoidCallback onClose;
  const SyncPanel({super.key, required this.c, required this.onClose});
  @override
  Widget build(BuildContext context) {
    final ad = c.audioDelay, sd = c.subDelay;
    return PanelCard(
      title: 'Synchronization',
      width: 440,
      onClose: onClose,
      child: Padding(
        padding: const EdgeInsets.all(8),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          LineRow(
            title: 'Audio track synchronization',
            sub: '+ plays the sound later',
            trailing: Stepper2(value: ad == 0 ? 'In sync' : '${ad > 0 ? '+' : ''}${(ad * 1000).round()} ms', dn: () => c.setAudioDelay(ad - .05), up: () => c.setAudioDelay(ad + .05)),
          ),
          LineRow(
            title: 'Subtitle track synchronization',
            sub: '+ shows the text later',
            trailing: Stepper2(value: sd == 0 ? 'In sync' : '${sd > 0 ? '+' : ''}${sd.toStringAsFixed(1)} s', dn: () => c.setSubDelay(sd - .1), up: () => c.setSubDelay(sd + .1)),
          ),
          Padding(padding: const EdgeInsets.fromLTRB(12, 6, 12, 8), child: Align(alignment: Alignment.centerRight, child: Cta('Reset', alt: true, onTap: () {
            c.setAudioDelay(0);
            c.setSubDelay(0);
          }))),
        ]),
      ),
    );
  }
}

// ------------------------------------------------------------------ Media information
class InfoPanel extends StatelessWidget {
  final PlayerCtl c;
  final VoidCallback onClose;
  const InfoPanel({super.key, required this.c, required this.onClose});
  @override
  Widget build(BuildContext context) {
    final rows = <(String, String)>[
      ('Title', c.titleNow()),
      ('Location', c.path ?? ''),
      ('Duration', c.dur > 0 ? fmt(c.dur) : ''),
      ('Resolution', c.vidW > 0 ? '${c.vidW} × ${c.vidH}' : ''),
      ('Playlist', c.list.isEmpty ? '' : '${c.index + 1} of ${c.list.length}'),
      ('Audio tracks', c.audioTracks.isEmpty ? '' : '${c.audioTracks.length}'),
      ('Subtitle tracks', c.subTracks.isEmpty ? '' : '${c.subTracks.length}'),
    ].where((r) => r.$2.isNotEmpty).toList();
    return PanelCard(
      title: 'Media Information',
      width: 520,
      onClose: onClose,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          for (final r in rows)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 6),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                SizedBox(width: 120, child: Text(r.$1, style: const TextStyle(color: Tk.mu, fontSize: 12))),
                Expanded(child: SelectableText(r.$2, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600))),
              ]),
            ),
          if (rows.isEmpty) const Padding(padding: EdgeInsets.all(12), child: Text('Nothing is playing', style: TextStyle(color: Tk.mu))),
        ]),
      ),
    );
  }
}
