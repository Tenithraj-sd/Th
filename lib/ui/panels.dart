import 'package:flutter/material.dart';
import '../core/controller.dart';
import '../core/util.dart';
import 'common.dart';

const _spd1 = [.5, .75, 1.0, 1.25, 1.5, 2.0];
const _spd2 = [.25, 1.75, 2.5, 3.0, 4.0, 8.0];
String _spl(double x) => x == 1 ? 'Normal' : '${_n(x)}×';
String _n(double v) => v == v.roundToDouble() ? v.toInt().toString() : v.toString();

class SpeedPanel extends StatelessWidget {
  final PlayerCtl c;
  final VoidCallback onClose;
  const SpeedPanel({super.key, required this.c, required this.onClose});
  @override
  Widget build(BuildContext context) => PanelCard(
        title: 'Speed',
        onClose: onClose,
        child: Padding(
          padding: const EdgeInsets.all(8),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 14),
              child: Row(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.baseline, textBaseline: TextBaseline.alphabetic, children: [
                Text(double.parse(c.speed.toStringAsFixed(2)).toString().replaceFirst(RegExp(r'\.0$'), ''), style: const TextStyle(fontSize: 54, fontWeight: FontWeight.w800)),
                const Text('×', style: TextStyle(fontSize: 22, color: Tk.mu)),
              ]),
            ),
            for (final r in [_spd1, _spd2])
              Seg(options: r.map(_spl).toList(), value: _spl(double.parse(c.speed.toStringAsFixed(2))), onPick: (l) => c.setSpeed(r.firstWhere((x) => _spl(x) == l))),
          ]),
        ),
      );
}

class AspectPanel extends StatelessWidget {
  final PlayerCtl c;
  final VoidCallback onClose;
  const AspectPanel({super.key, required this.c, required this.onClose});
  @override
  Widget build(BuildContext context) => PanelCard(
        title: 'Aspect Ratio',
        onClose: onClose,
        child: Padding(
          padding: const EdgeInsets.all(8),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Padding(padding: const EdgeInsets.symmetric(vertical: 16), child: Text(c.asp, style: const TextStyle(fontSize: 36, fontWeight: FontWeight.w800))),
            Seg(options: const ['Fit', 'Fill', 'Stretch'], value: c.asp, onPick: c.setAspect),
            Seg(options: ratioNames, value: c.asp, onPick: c.setAspect),
          ]),
        ),
      );
}

class PlaylistPanel extends StatefulWidget {
  final PlayerCtl c;
  final VoidCallback onClose, onAddFile, onAddFolder;
  const PlaylistPanel({super.key, required this.c, required this.onClose, required this.onAddFile, required this.onAddFolder});
  @override
  State<PlaylistPanel> createState() => _PlaylistPanelState();
}

class _PlaylistPanelState extends State<PlaylistPanel> {
  static const rowH = 58.0;
  late final ScrollController sc = ScrollController(initialScrollOffset: ((widget.c.index - 2) * rowH).clamp(0, double.infinity).toDouble());
  List<String> shown = []; // local copy so swipes / drags feel instant
  String _sig = '';

  @override
  void dispose() {
    sc.dispose();
    super.dispose();
  }

  Widget _row(int i, String uri, bool act) {
    final c = widget.c;
    final title = c.prefs.getString('title:$uri') ?? baseName(uri);
    return Dismissible(
      key: ValueKey('d$i-$uri'),
      direction: DismissDirection.horizontal,
      dismissThresholds: const {DismissDirection.startToEnd: .3, DismissDirection.endToStart: .3},
      background: _swipeBg(true),
      secondaryBackground: _swipeBg(false),
      onDismissed: (_) {
        setState(() => shown.removeAt(i));
        c.removeAt(i);
      },
      child: Hoverable(
        onTap: () => c.playIndex(i),
        builder: (hv) => Container(
          height: rowH - 4,
          margin: const EdgeInsets.symmetric(vertical: 2),
          padding: const EdgeInsets.fromLTRB(2, 0, 6, 0),
          decoration: BoxDecoration(color: act ? Tk.sel(c.barColor) : (hv ? const Color(0xFF25252D) : Tk.pn), borderRadius: BorderRadius.circular(12)),
          child: Row(children: [
            ReorderableDragStartListener(
              index: i,
              child: MouseRegion(
                cursor: SystemMouseCursors.grab,
                child: SizedBox(width: 30, height: 40, child: Center(child: Text('${i + 1}', style: TextStyle(fontSize: 12, color: act ? c.barColor : Tk.mu, fontWeight: act ? FontWeight.w700 : FontWeight.w400)))),
              ),
            ),
            Expanded(
              child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(title, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13)),
                if (dirLabel(uri).isNotEmpty) Text(dirLabel(uri), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11, color: Tk.mu)),
              ]),
            ),
            if (act) Padding(padding: const EdgeInsets.only(right: 4), child: Ic('ck', s: 16, color: c.barColor)),
            AnimatedOpacity(
              duration: const Duration(milliseconds: 120),
              opacity: hv || act ? 1 : 0,
              child: IconBtn(w: 28, h: 28, radius: 8, tooltip: 'Remove from playlist', onTap: () {
                setState(() => shown.removeAt(i));
                c.removeAt(i);
              }, child: const Ic('x', s: 16, color: Tk.mu)),
            ),
          ]),
        ),
      ),
    );
  }

  Widget _swipeBg(bool left) => Container(
        margin: const EdgeInsets.symmetric(vertical: 2),
        padding: const EdgeInsets.symmetric(horizontal: 18),
        alignment: left ? Alignment.centerLeft : Alignment.centerRight,
        decoration: BoxDecoration(color: const Color(0x4DFF5046), borderRadius: BorderRadius.circular(12)),
        child: Row(mainAxisSize: MainAxisSize.min, children: const [
          Ic('x', s: 18, color: Color(0xFFFFB0A5)),
          SizedBox(width: 8),
          Text('Remove', style: TextStyle(color: Color(0xFFFFB0A5), fontSize: 12, fontWeight: FontWeight.w600)),
        ]),
      );

  Widget _small(String t, VoidCallback f, {bool danger = false}) => Hoverable(
        onTap: f,
        builder: (hv) => Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
          decoration: BoxDecoration(color: hv ? (danger ? const Color(0x40FF5050) : const Color(0x29FFFFFF)) : const Color(0x14FFFFFF), borderRadius: BorderRadius.circular(8)),
          child: Text(t, style: TextStyle(fontSize: 11, color: hv && danger ? const Color(0xFFFFB0A5) : const Color(0xFFDDDDDD))),
        ),
      );

  @override
  Widget build(BuildContext context) {
    final c = widget.c;
    final src = c.list.map((m) => m.uri).toList();
    final sig = src.join('\u0001');
    if (sig != _sig) {
      _sig = sig;
      shown = src;
    }
    final maxH = (MediaQuery.of(context).size.height - 330).clamp(160.0, 340.0).toDouble();
    return PanelCard(
      title: 'Playlist',
      onClose: widget.onClose,
      child: Padding(
        padding: const EdgeInsets.all(8),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Row(children: [
            Expanded(child: _addBtn('plus', 'Add file', widget.onAddFile)),
            const SizedBox(width: 8),
            Expanded(child: _addBtn('open', 'Add folder', widget.onAddFolder)),
          ]),
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 10, 4, 8),
            child: Row(children: [
              Expanded(child: Text('${shown.length} video${shown.length == 1 ? '' : 's'}', style: const TextStyle(fontSize: 11, color: Tk.mu))),
              if (shown.length > 1) _small('Clear all', c.clearOthers, danger: true),
            ]),
          ),
          if (shown.isEmpty)
            const Padding(padding: EdgeInsets.all(18), child: Text('Playlist is empty', style: TextStyle(fontSize: 12, color: Tk.mu)))
          else
            ConstrainedBox(
              constraints: BoxConstraints(maxHeight: maxH),
              child: DarkScroll(
                controller: sc,
                child: ReorderableListView.builder(
                  scrollController: sc,
                  shrinkWrap: true,
                  buildDefaultDragHandles: false,
                  itemExtent: rowH,
                  padding: const EdgeInsets.only(right: 10),
                  proxyDecorator: (child, i, anim) => Material(color: Colors.transparent, elevation: 8, shadowColor: Colors.black, borderRadius: BorderRadius.circular(12), child: child),
                  itemCount: shown.length,
                  onReorderItem: (o, n) {
                    if (o == n) return;
                    setState(() => shown.insert(n, shown.removeAt(o)));
                    c.moveItem(o, n);
                  },
                  itemBuilder: (_, i) => KeyedSubtree(key: ValueKey('r$i-${shown[i]}'), child: ReorderableDelayedDragStartListener(index: i, child: _row(i, shown[i], i == c.index))),
                ),
              ),
            ),
        ]),
      ),
    );
  }

  Widget _addBtn(String ic, String t, VoidCallback f) => Hoverable(
        onTap: f,
        builder: (hv) => Container(
          height: 38,
          alignment: Alignment.center,
          decoration: BoxDecoration(color: hv ? Tk.white17 : const Color(0x14FFFFFF), borderRadius: BorderRadius.circular(11)),
          child: Row(mainAxisSize: MainAxisSize.min, children: [Ic(ic, s: 16, color: Colors.white), const SizedBox(width: 6), Text(t, style: const TextStyle(fontSize: 13))]),
        ),
      );
}
