import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../core/controller.dart';
import '../core/keys.dart';
import 'common.dart';

/// One full chart of every shortcut: click a row, press the new key combination. Backspace clears, Esc cancels.
class KeysDialog extends StatefulWidget {
  final PlayerCtl c;
  final VoidCallback onClose;
  const KeysDialog({super.key, required this.c, required this.onClose});
  @override
  State<KeysDialog> createState() => _KeysDialogState();
}

class _Conf {
  final String key;
  final Act? other;
  final String? why;
  _Conf(this.key, {this.other, this.why});
}

class _KeysDialogState extends State<KeysDialog> {
  String? rec;
  _Conf? conf;
  String q = '';
  final sc = ScrollController();
  final search = TextEditingController();

  PlayerCtl get c => widget.c;

  @override
  void initState() {
    super.initState();
    HardwareKeyboard.instance.addHandler(_onKey);
    c.addListener(_refresh);
  }

  @override
  void dispose() {
    HardwareKeyboard.instance.removeHandler(_onKey);
    c.removeListener(_refresh);
    sc.dispose();
    search.dispose();
    super.dispose();
  }

  void _refresh() {
    if (mounted) setState(() {});
  }

  void stop() => setState(() {
        rec = null;
        conf = null;
      });

  bool _onKey(KeyEvent e) {
    if (e is KeyUpEvent) return rec != null;
    if (rec == null) {
      if (e is KeyDownEvent && e.logicalKey == LogicalKeyboardKey.escape) {
        widget.onClose();
        return true;
      }
      return false; // typing in the search box keeps working
    }
    if (e is! KeyDownEvent) return true;
    if (e.logicalKey == LogicalKeyboardKey.escape) {
      stop();
      return true;
    }
    final k = comboOf(e);
    if (k == null) return true;
    if (k == 'Backspace' || k == 'Delete') {
      c.setKey(rec!, '');
      stop();
      return true;
    }
    if (reserved.containsKey(k)) {
      setState(() => conf = _Conf(k, why: reserved[k]));
      return true;
    }
    final other = allActs.where((a) => a.id != rec && c.keyOf(a.id) == k).toList();
    if (other.isNotEmpty) {
      setState(() => conf = _Conf(k, other: other.first));
      return true;
    }
    c.setKey(rec!, k);
    stop();
    return true;
  }

  bool _hit(String label, String k) {
    final n = q.trim().toLowerCase();
    return n.isEmpty || label.toLowerCase().contains(n) || k.toLowerCase().contains(n);
  }

  @override
  Widget build(BuildContext context) {
    final sz = MediaQuery.of(context).size;
    final w = sz.width * .96 < 1040 ? sz.width * .96 : 1040.0;
    final h = sz.height * .9 < 720 ? sz.height * .9 : 720.0;
    final acc = c.barColor;
    final groups = [
      for (final g in actGroups) (g, allActs.where((a) => a.cat == g && _hit(a.label, fmtKey(c.keyOf(a.id)))).toList()),
    ].where((g) => g.$2.isNotEmpty).toList();
    final fixed = fixedKeys.where((f) => _hit(f[0], f[1])).toList();
    final cols = w >= 900 ? 2 : 1;
    final cardW = (w - 20 - 14 - 12 - (cols - 1) * 14) / cols;

    return ModalShell(
      onClose: widget.onClose,
      child: Container(
        width: w,
        height: h,
        decoration: BoxDecoration(color: Tk.pn, borderRadius: BorderRadius.circular(18), border: Border.all(color: Tk.ln), boxShadow: const [BoxShadow(color: Color(0xAA000000), blurRadius: 60, offset: Offset(0, 20))]),
        clipBehavior: Clip.antiAlias,
        child: Column(children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 14, 12, 8),
            child: Row(children: [
              const Expanded(child: Text('Keyboard Shortcuts', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w600))),
              IconBtn(w: 32, h: 32, radius: 10, tooltip: 'Close (Esc)', onTap: widget.onClose, child: const Ic('x', s: 16, color: Colors.white)),
            ]),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 0, 20, 14),
            child: Row(children: [
              Expanded(
                child: SizedBox(
                  height: 38,
                  child: TextField(controller: search, style: const TextStyle(fontSize: 13), decoration: fieldDeco(acc, hint: 'Search actions or keys…'), onChanged: (v) => setState(() => q = v)),
                ),
              ),
              const SizedBox(width: 10),
              Opacity(
                opacity: c.keymap.isEmpty ? .35 : 1,
                child: Hoverable(
                  onTap: c.keymap.isEmpty ? null : () {
                    c.resetKeys();
                    stop();
                  },
                  builder: (hv) => Container(
                    height: 38,
                    padding: const EdgeInsets.symmetric(horizontal: 14),
                    alignment: Alignment.center,
                    decoration: BoxDecoration(color: hv ? Tk.white17 : const Color(0x14FFFFFF), borderRadius: BorderRadius.circular(10)),
                    child: const Text('Reset all', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                  ),
                ),
              ),
            ]),
          ),
          const Divider(height: 1, color: Tk.ln),
          Expanded(
            child: DarkScroll(
              controller: sc,
              thickness: 10,
              child: SingleChildScrollView(
                controller: sc,
                padding: const EdgeInsets.fromLTRB(20, 16, 14, 16),
                child: Wrap(spacing: 14, runSpacing: 14, children: [
                  for (final g in groups) _card(g.$1, g.$2.length, cardW, [for (final a in g.$2) ..._actRow(a)]),
                  if (fixed.isNotEmpty) _card('Mouse & fixed keys', fixed.length, cardW, [for (final f in fixed) _fixedRow(f[0], f[1])]),
                  if (groups.isEmpty && fixed.isEmpty) Padding(padding: const EdgeInsets.all(28), child: Text('No shortcut matches “$q”.', style: const TextStyle(color: Tk.mu))),
                ]),
              ),
            ),
          ),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
            decoration: const BoxDecoration(border: Border(top: BorderSide(color: Tk.ln))),
            child: const Text('Click any row, then press the new key combination. A dot marks shortcuts you changed; ↺ restores that one.', style: TextStyle(fontSize: 11, color: Tk.mu)),
          ),
        ]),
      ),
    );
  }

  Widget _card(String title, int n, double w, List<Widget> rows) => Container(
        width: w,
        padding: const EdgeInsets.fromLTRB(6, 4, 6, 8),
        decoration: BoxDecoration(color: const Color(0x09FFFFFF), border: Border.all(color: Tk.ln), borderRadius: BorderRadius.circular(14)),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Container(
            padding: const EdgeInsets.fromLTRB(8, 10, 8, 8),
            margin: const EdgeInsets.only(bottom: 2),
            decoration: const BoxDecoration(border: Border(bottom: BorderSide(color: Tk.ln))),
            child: Row(children: [
              Expanded(child: Text(title.toUpperCase(), style: TextStyle(fontSize: 11, letterSpacing: 1.3, fontWeight: FontWeight.w700, color: c.barColor))),
              Container(padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 1), decoration: BoxDecoration(color: const Color(0x14FFFFFF), borderRadius: BorderRadius.circular(9)), child: Text('$n', style: const TextStyle(fontSize: 10, color: Tk.mu))),
            ]),
          ),
          ...rows,
        ]),
      );

  Widget _fixedRow(String label, String key) => Container(
        height: 36,
        padding: const EdgeInsets.fromLTRB(8, 0, 36, 0),
        child: Row(children: [
          Expanded(child: Text(label, style: const TextStyle(fontSize: 13, color: Color(0xCCE6E6EA)))),
          Row(mainAxisSize: MainAxisSize.min, children: [for (final k in keyParts(key)) Kbd(k)]),
        ]),
      );

  List<Widget> _actRow(Act a) {
    final k = c.keyOf(a.id), modified = c.keymap.containsKey(a.id), on = rec == a.id;
    return [
      Hoverable(
        onTap: () => on ? stop() : setState(() {
          rec = a.id;
          conf = null;
        }),
        builder: (hv) => Container(
          height: 36,
          padding: const EdgeInsets.fromLTRB(8, 0, 6, 0),
          decoration: BoxDecoration(
            color: on ? c.barColor.withValues(alpha: .16) : (hv ? Tk.hover : Colors.transparent),
            borderRadius: BorderRadius.circular(9),
            border: on ? Border.all(color: c.barColor) : null,
          ),
          child: Row(children: [
            if (modified) Container(width: 6, height: 6, margin: const EdgeInsets.only(right: 8), decoration: BoxDecoration(color: c.barColor, shape: BoxShape.circle)),
            Expanded(child: Text(a.label, maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: 13, color: modified ? Colors.white : const Color(0xFFE6E6EA)))),
            if (on)
              Text.rich(TextSpan(children: [
                TextSpan(text: 'Press a key… ', style: TextStyle(color: c.barColor, fontWeight: FontWeight.w600, fontSize: 12)),
                const TextSpan(text: 'Backspace clears · Esc cancels', style: TextStyle(color: Tk.mu, fontSize: 11)),
              ]))
            else if (k.isEmpty)
              const Text('Not set', style: TextStyle(color: Tk.mu, fontSize: 12))
            else
              Row(mainAxisSize: MainAxisSize.min, children: [for (final p in keyParts(k)) Kbd(p)]),
            SizedBox(
              width: 28,
              child: modified
                  ? IconBtn(w: 24, h: 24, radius: 8, tooltip: 'Reset to default${defaultKeys[a.id]!.isEmpty ? ' (not set)' : ' (${fmtKey(defaultKeys[a.id]!)})'}', onTap: () {
                      c.setKey(a.id, defaultKeys[a.id]!);
                      if (on) stop();
                    }, child: const Text('↺', style: TextStyle(fontSize: 15, color: Tk.mu)))
                  : null,
            ),
          ]),
        ),
      ),
      if (on && conf != null) _confirm(a),
    ];
  }

  Widget _confirm(Act a) {
    final cf = conf!;
    Widget btn(String t, VoidCallback f, {bool pri = false}) => Hoverable(
          onTap: f,
          builder: (hv) => Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
            decoration: BoxDecoration(color: pri ? c.barColor : (hv ? const Color(0x38FFFFFF) : const Color(0x1FFFFFFF)), borderRadius: BorderRadius.circular(8)),
            child: Text(t, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: pri ? const Color(0xFF111111) : Colors.white)),
          ),
        );
    return Container(
      margin: const EdgeInsets.fromLTRB(6, 2, 6, 6),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(color: const Color(0x1FFF5A5A), border: Border.all(color: const Color(0x59FF6E6E)), borderRadius: BorderRadius.circular(10)),
      child: Wrap(spacing: 8, runSpacing: 6, crossAxisAlignment: WrapCrossAlignment.center, children: [
        if (cf.other != null)
          Text.rich(TextSpan(style: const TextStyle(fontSize: 12), children: [
            TextSpan(text: fmtKey(cf.key), style: const TextStyle(fontWeight: FontWeight.w800)),
            TextSpan(text: ' is already used by “${cf.other!.label}”.'),
          ]))
        else
          Text('${cf.why}.', style: const TextStyle(fontSize: 12)),
        if (cf.other != null) btn('Replace', () {
          c.setKey(cf.other!.id, '');
          c.setKey(a.id, cf.key);
          stop();
        }, pri: true),
        btn(cf.other != null ? 'Try another' : 'OK', () => setState(() => conf = null)),
      ]),
    );
  }
}
