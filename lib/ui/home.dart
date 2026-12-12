import 'dart:async';
import 'package:desktop_drop/desktop_drop.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:media_kit/media_kit.dart';
import 'package:media_kit_video/media_kit_video.dart';
import 'package:window_manager/window_manager.dart';

import '../core/controller.dart';
import '../core/keys.dart';
import '../core/single_instance.dart';
import '../core/util.dart';
import 'common.dart';
import 'controls.dart';
import 'dialogs.dart';
import 'frame_crop.dart';
import 'keys_dialog.dart';
import 'menubar.dart';
import 'panels.dart';

typedef _Picker = ({String title, Color value, Color? def, ValueChanged<Color> onChange});

class HomePage extends StatefulWidget {
  final PlayerCtl c;
  final List<String> startFiles;
  const HomePage({super.key, required this.c, this.startFiles = const []});
  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  PlayerCtl get c => widget.c;

  bool ui = true, inside = true, menuOn = false, overBar = false, over = false;
  bool keysOpen = false, syncOpen = false, infoOpen = false, editOpen = false;
  String? panel;
  _Picker? picker;
  ({Uint8List png, String mode})? grab;
  bool? skipLeft;
  int skipK = 0;
  double panelLeft = 20;
  Timer? uiT, menuT, tapT, skipT;
  DateTime lastTap = DateTime.fromMillisecondsSinceEpoch(0);
  bool _lastPaused = true;
  String? _lastPath;
  final urlCtl = TextEditingController();
  final Map<String, GlobalKey> keys = {for (final k in ['Paste', 'Speed', 'Playlist', 'Aspect']) k: GlobalKey()};

  @override
  void initState() {
    super.initState();
    c.addListener(_onCtl);
    c.onSkipFlash = (left) {
      setState(() {
        skipLeft = left;
        skipK++;
      });
      skipT?.cancel();
      skipT = Timer(const Duration(milliseconds: 900), () {
        if (mounted) setState(() => skipLeft = null);
      });
    };
    c.onResumeOffered = poke;
    HardwareKeyboard.instance.addHandler(_onKey);
    SingleInstance.attach((f) => handleFiles(f));
    if (widget.startFiles.isNotEmpty) WidgetsBinding.instance.addPostFrameCallback((_) => handleFiles(widget.startFiles));
  }

  @override
  void dispose() {
    HardwareKeyboard.instance.removeHandler(_onKey);
    c.removeListener(_onCtl);
    uiT?.cancel();
    menuT?.cancel();
    tapT?.cancel();
    skipT?.cancel();
    urlCtl.dispose();
    super.dispose();
  }

  void _onCtl() {
    if (!mounted) return;
    if (c.path != _lastPath) {
      _lastPath = c.path;
      if (c.path == null) panel = null;
      if (c.path != null) poke();
    }
    if (c.paused != _lastPaused) {
      _lastPaused = c.paused;
      if (c.path != null) {
        if (c.paused) {
          uiT?.cancel();
          ui = true;
        } else {
          poke();
        }
      }
    }
    setState(() {});
  }

  void poke() {
    if (!ui) setState(() => ui = true);
    uiT?.cancel();
    uiT = Timer(const Duration(seconds: 2), () {
      if (mounted) setState(() => ui = false);
    });
  }

  void _menuMove(double y) {
    menuT?.cancel();
    if (y < 64 || overBar) {
      if (!menuOn) setState(() => menuOn = true);
    } else {
      menuT = Timer(const Duration(milliseconds: 220), () {
        if (mounted && menuOn) setState(() => menuOn = false);
      });
    }
  }

  void _menuHover(bool v) {
    overBar = v;
    menuT?.cancel();
    if (v && !menuOn) setState(() => menuOn = true);
    if (!v) _menuMove(1000);
  }

  bool get _dialogOpen => keysOpen || syncOpen || infoOpen || editOpen || picker != null || grab != null;

  // ---------------------------------------------------------------- files / links
  static const _exts = ['mp4', 'mkv', 'webm', 'avi', 'mov', 'm4v', 'ts', 'm2ts', 'mts', 'wmv', 'flv', 'mpg', 'mpeg', '3gp', 'ogv', 'vob'];

  Future<void> openFiles(bool add) async {
    final r = await FilePicker.platform.pickFiles(allowMultiple: true, type: FileType.custom, allowedExtensions: _exts, dialogTitle: add ? 'Add files' : 'Open files');
    if (r == null) return;
    final f = r.paths.whereType<String>().toList();
    if (f.isNotEmpty) await c.addMedia(f, replace: !add, play: !add);
  }

  Future<void> openFolder(bool add) async {
    final d = await FilePicker.platform.getDirectoryPath(dialogTitle: add ? 'Add folder' : 'Open folder');
    if (d == null) return;
    final r = await expandPaths([d]);
    if (r.videos.isEmpty) return c.flash('No videos found in that folder');
    await c.addMedia(r.videos, replace: !add, play: !add);
  }

  Future<void> pickSub() async {
    final r = await FilePicker.platform.pickFiles(type: FileType.custom, allowedExtensions: ['srt', 'vtt', 'ass', 'ssa', 'sub'], dialogTitle: 'Add subtitle file');
    final f = r?.paths.firstOrNull;
    if (f != null) c.addSubtitle(f);
  }

  Future<void> handleFiles(List<String> paths) async {
    if (paths.isEmpty) return;
    setState(() => panel = null);
    try {
      final r = await expandPaths(paths);
      if (r.videos.isNotEmpty) {
        await c.addAndPlay(r.videos, label: r.videos.length > 1 ? 'Added ${r.videos.length} videos & playing' : 'Playing video', subs: r.subs);
      } else if (r.subs.isNotEmpty && c.path != null) {
        for (final s in r.subs) {
          c.addSubtitle(s);
        }
        c.flash('Subtitle added');
      } else {
        c.flash('No playable video found in what you dropped');
      }
    } catch (_) {
      c.flash('Could not open the dropped item');
    }
  }

  Future<void> pasteClip() async {
    try {
      final d = await Clipboard.getData(Clipboard.kTextPlain);
      final u = extractUrls(d?.text);
      if (u.isNotEmpty) {
        await c.addAndPlay(u, label: 'Playing stream');
      } else {
        c.flash('No stream link or magnet in the clipboard');
      }
    } catch (_) {
      c.flash('Could not read the clipboard');
    }
  }

  Future<void> playUrl() async {
    final u = extractUrls(urlCtl.text);
    if (u.isEmpty) return c.flash('Enter a valid stream link or magnet');
    urlCtl.clear();
    await c.addAndPlay(u, label: 'Playing stream');
  }

  // ---------------------------------------------------------------- screenshot / crop
  Future<void> openGrab(String mode) async {
    final b = await c.grabFrame();
    if (b != null && mounted) setState(() => grab = (png: b, mode: mode));
  }

  void closeGrab() {
    setState(() => grab = null);
    c.endGrab();
  }

  Future<void> saveGrab(Uint8List png, String suffix) async {
    final f = await c.saveImage(png, c.frameName() + suffix);
    c.flash(f.isEmpty ? 'Could not save the image' : 'Saved: ${f.split(RegExp(r'[\\/]')).last}');
    closeGrab();
  }

  // ---------------------------------------------------------------- panels
  void togglePanel(String name) {
    if (panel == name) {
      setState(() => panel = null);
      return;
    }
    final rb = keys[name]?.currentContext?.findRenderObject() as RenderBox?;
    final w = MediaQuery.of(context).size.width;
    final pw = (w - 40) < 410 ? (w - 40) : 410.0;
    if (rb != null && rb.attached) {
      final cx = rb.localToGlobal(Offset.zero).dx + rb.size.width / 2;
      panelLeft = (cx - pw / 2).clamp(12.0, (w - pw - 12).clamp(12.0, 4000.0).toDouble()).toDouble();
    }
    setState(() => panel = name);
    poke();
  }

  void openInfo() => setState(() {
        syncOpen = false;
        infoOpen = true;
      });
  void openSync() => setState(() {
        infoOpen = false;
        syncOpen = true;
      });
  void openPick(String title, Color value, Color def, ValueChanged<Color> onChange) => setState(() => picker = (title: title, value: value, def: def, onChange: onChange));

  // ---------------------------------------------------------------- keyboard
  bool _typing() {
    final ctx = FocusManager.instance.primaryFocus?.context;
    if (ctx == null) return false;
    return ctx.widget is EditableText || ctx.findAncestorWidgetOfExactType<EditableText>() != null;
  }

  bool _onKey(KeyEvent e) {
    if (e is KeyUpEvent) return false;
    if (keysOpen || grab != null) return false; // those dialogs handle their own keys
    final k = comboOf(e);
    if (k == null) return false;
    final typing = _typing();

    if (k == 'Ctrl+V' && !typing && !_dialogOpen) {
      pasteClip();
      return true;
    }
    if (k == 'Escape') {
      if (syncOpen || infoOpen) {
        setState(() => syncOpen = infoOpen = false);
        return true;
      }
      if (editOpen) {
        setState(() => editOpen = false);
        return true;
      }
      if (typing || c.path == null) return false;
      if (picker != null) {
        setState(() => picker = null);
        return true;
      }
      if (panel != null) {
        setState(() => panel = null);
      } else if (c.full) {
        c.exitFullscreen();
      }
      return true;
    }
    String? id;
    for (final a in allActs) {
      final kk = c.keyOf(a.id);
      if (kk.isNotEmpty && kk == k) {
        id = a.id;
        break;
      }
    }
    if (id == null) return false;
    final act = actById[id]!;
    if (typing) return false;
    if (editOpen || picker != null) return false;
    if (e is KeyRepeatEvent && !act.repeats) return true;
    if (!act.global) {
      if (c.path == null) return false;
      poke();
    }
    _run(id);
    return true;
  }

  void _run(String id) {
    final has = c.path != null;
    switch (id) {
      case 'play': c.playPause();
      case 'next': c.player.next();
      case 'prev': c.player.previous();
      case 'fstep': c.cmd(['frame-step']);
      case 'fback': c.cmd(['frame-back-step']);
      case 'spdUp': c.setSpeed(c.speed + .25);
      case 'spdDn': c.setSpeed(c.speed - .25);
      case 'spd1': c.setSpeed(1); c.flash('Normal speed');
      case 'rep': c.cycleRepeat();
      case 'skipSeg': c.doSkip();
      case 'b10': c.skip(-10);
      case 'f10': c.skip(10);
      case 'b30': c.skip(-30);
      case 'f30': c.skip(30);
      case 'b60': c.skip(-60);
      case 'f60': c.skip(60);
      case 'volUp': c.setVol(c.volume + 5);
      case 'volDn': c.setVol(c.volume - 5);
      case 'mute': c.toggleMute();
      case 'aTrack': c.cycleAudio();
      case 'aDelDn': c.setAudioDelay(c.audioDelay - .05); c.flash('Audio delay: ${((c.audioDelay - .05) * 1000).round()} ms');
      case 'aDelUp': c.setAudioDelay(c.audioDelay + .05); c.flash('Audio delay: ${((c.audioDelay + .05) * 1000).round()} ms');
      case 'full': c.toggleFullscreen();
      case 'aspect': c.cycleAspect();
      case 'shot': openGrab('shot');
      case 'crop': openGrab('crop');
      case 'sTrack': c.cycleSub();
      case 'sDelDn': c.setSubDelay(c.subDelay - .1); c.flash('Subtitle delay: ${(c.subDelay - .1).toStringAsFixed(1)} s');
      case 'sDelUp': c.setSubDelay(c.subDelay + .1); c.flash('Subtitle delay: ${(c.subDelay + .1).toStringAsFixed(1)} s');
      case 'addFile': openFiles(has);
      case 'addFolder': openFolder(has);
      case 'edit':
        if (has) setState(() { panel = null; editOpen = true; });
      case 'list': togglePanel('Playlist');
      case 'top': c.toggleTop();
      case 'sync': openSync();
      case 'info': openInfo();
      case 'keys': setState(() => keysOpen = true);
    }
  }

  // ---------------------------------------------------------------- pointer gestures
  void _tap(TapDownDetails d, double w) {
    if (panel != null) {
      setState(() => panel = null);
      return;
    }
    final now = DateTime.now();
    if (tapT != null && now.difference(lastTap).inMilliseconds < 350) {
      tapT!.cancel();
      tapT = null;
      lastTap = DateTime.fromMillisecondsSinceEpoch(0);
      final x = d.localPosition.dx / w;
      if (x < .33) {
        c.skip(-10);
      } else if (x > .67) {
        c.skip(10);
      } else {
        c.toggleFullscreen();
      }
      return;
    }
    lastTap = now;
    tapT = Timer(const Duration(milliseconds: 230), () {
      tapT = null;
      c.playPause();
    });
  }

  // ---------------------------------------------------------------- menu
  String _tn(String? title, String? lang, int i) => (title != null && title.isNotEmpty) ? title : ((lang != null && lang.isNotEmpty) ? lang : 'Track ${i + 1}');

  List<MItem> _audioTracks() => [
        MItem(label: 'Disable', radio: c.track.audio.id == 'no', onTap: () => c.player.setAudioTrack(AudioTrack.no())),
        for (var i = 0; i < c.audioTracks.length; i++) MItem(label: _tn(c.audioTracks[i].title, c.audioTracks[i].language, i), radio: c.track.audio.id == c.audioTracks[i].id, onTap: () => c.player.setAudioTrack(c.audioTracks[i])),
      ];
  List<MItem> _subTracks() => [
        MItem(label: 'Disable', radio: c.track.subtitle.id == 'no', onTap: () => c.player.setSubtitleTrack(SubtitleTrack.no())),
        for (var i = 0; i < c.subTracks.length; i++) MItem(label: _tn(c.subTracks[i].title, c.subTracks[i].language, i), radio: c.track.subtitle.id == c.subTracks[i].id, onTap: () => c.player.setSubtitleTrack(c.subTracks[i])),
      ];
  List<MItem> _videoTracks() => [
        MItem(label: 'Disable', radio: c.track.video.id == 'no', onTap: () => c.player.setVideoTrack(VideoTrack.no())),
        for (var i = 0; i < c.videoTracks.length; i++) MItem(label: _tn(c.videoTracks[i].title, c.videoTracks[i].language, i), radio: c.track.video.id == c.videoTracks[i].id, onTap: () => c.player.setVideoTrack(c.videoTracks[i])),
      ];

  Widget _swatch(Color col, String hex, VoidCallback on) => Hoverable(
        onTap: on,
        builder: (hv) => Container(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
          decoration: BoxDecoration(color: hv ? Tk.white17 : Tk.white10, borderRadius: BorderRadius.circular(99)),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            Container(width: 16, height: 16, decoration: BoxDecoration(color: col, shape: BoxShape.circle, border: Border.all(color: const Color(0x66FFFFFF)))),
            const SizedBox(width: 7),
            Text(hex.toUpperCase(), style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600)),
          ]),
        ),
      );

  Widget _label(String t) => Padding(padding: const EdgeInsets.fromLTRB(2, 10, 2, 4), child: Text(t.toUpperCase(), style: const TextStyle(fontSize: 10, letterSpacing: 1.2, color: Tk.mu, fontWeight: FontWeight.w700)));

  Widget _appearance() {
    final st = c.st;
    Widget stepRow(String t, String v, VoidCallback dn, VoidCallback up) => Padding(padding: const EdgeInsets.symmetric(horizontal: 2), child: Row(children: [Expanded(child: Text(t, style: const TextStyle(fontSize: 13))), Stepper2(value: v, dn: dn, up: up)]));
    return SizedBox(
      width: 300,
      child: Padding(
        padding: const EdgeInsets.all(8),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
          Container(
            height: 70,
            alignment: Alignment.bottomCenter,
            padding: EdgeInsets.only(bottom: 8 + (st.edge.clamp(0, 120) / 5)),
            decoration: BoxDecoration(color: const Color(0xFF0B0B0F), borderRadius: BorderRadius.circular(10)),
            child: Container(
              padding: st.box > 0 ? const EdgeInsets.symmetric(horizontal: 6, vertical: 2) : EdgeInsets.zero,
              color: st.box > 0 ? Colors.black.withValues(alpha: st.box / 100) : Colors.transparent,
              child: Text('Subtitle preview', style: TextStyle(fontSize: 14 * st.size / 100, color: st.color, shadows: st.box > 0 ? null : const [Shadow(color: Colors.black, blurRadius: 3), Shadow(color: Colors.black, offset: Offset(1, 1))])),
            ),
          ),
          _label('Size'),
          stepRow('Text size', '${st.size}%', () => c.subStyle(size: (st.size - 10).clamp(50, 250).toInt()), () => c.subStyle(size: (st.size + 10).clamp(50, 250).toInt())),
          _label('Colour'),
          Wrap(spacing: 8, runSpacing: 6, crossAxisAlignment: WrapCrossAlignment.center, children: [
            for (final h in ['#ffffff', '#ffe66d', '#7ee8fa', '#9bf6a0', '#ff9fb3'])
              Hoverable(
                onTap: () => c.subStyle(color: colorOf(h)),
                builder: (_) => Container(width: 22, height: 22, decoration: BoxDecoration(color: colorOf(h), shape: BoxShape.circle, border: Border.all(color: hexOf(st.color).toLowerCase() == h ? Colors.white : const Color(0x55000000), width: 2))),
              ),
            _swatch(st.color, hexOf(st.color), () => openPick('Pick a Color', st.color, Colors.white, (col) => c.subStyle(color: col))),
          ]),
          _label('Background'),
          Seg(options: const ['None', '50%', '75%', '100%'], value: st.box == 0 ? 'None' : '${st.box}%', onPick: (x) => c.subStyle(box: x == 'None' ? 0 : int.parse(x.replaceAll('%', '')))),
          _label('Position'),
          stepRow('From bottom edge', '${st.edge}', () => c.subStyle(edge: (st.edge - 10).clamp(0, 300).toInt()), () => c.subStyle(edge: (st.edge + 10).clamp(0, 300).toInt())),
        ]),
      ),
    );
  }

  Widget _customize() => SizedBox(
        width: 300,
        child: Padding(
          padding: const EdgeInsets.all(10),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Row(children: [const Expanded(child: Text('Icon color', style: TextStyle(fontSize: 13))), _swatch(c.btnColor, hexOf(c.btnColor), () => openPick('Pick a Color', c.btnColor, Colors.white, c.setBtnColor))]),
            const SizedBox(height: 10),
            Row(children: [const Expanded(child: Text('Progress color', style: TextStyle(fontSize: 13))), _swatch(c.barColor, hexOf(c.barColor), () => openPick('Pick a Color', c.barColor, const Color(0xFFF0A050), c.setBarColor))]),
          ]),
        ),
      );

  List<MMenu> _menus() {
    final has = c.path != null;
    String? h(String id) => c.hint(id);
    return [
      MMenu('Media', items: [
        MItem(label: 'Add File…', hint: h('addFile'), onTap: () => openFiles(has)),
        MItem(label: 'Add Folder…', hint: h('addFolder'), onTap: () => openFolder(has)),
        MItem(label: 'Add Clipboard', hint: 'Ctrl+V', onTap: pasteClip),
        const MItem.sep(),
        MItem(label: 'Add Recent Media', sub: c.recent.isEmpty ? [const MItem(label: 'No recent media', muted: true)] : [for (final f in c.recent) MItem(label: baseName(f), onTap: () => c.addAndPlay([f]))]),
      ]),
      MMenu('Audio', items: [
        MItem(label: 'Audio Track', sub: _audioTracks()),
        MItem(label: 'Audio Device', sub: c.devices.isEmpty ? [const MItem(label: 'No devices found', muted: true)] : [for (final d in c.devices) MItem(label: d.description.isNotEmpty ? d.description : d.name, radio: c.device?.name == d.name, onTap: () => c.pickDevice(d))]),
        const MItem.sep(),
        MItem(label: 'Mute', hint: h('mute'), check: c.muted, onTap: c.toggleMute),
        MItem(label: 'Volume', value: '${c.volume.round()}%', dn: () => c.setVol(c.volume - 10), up: () => c.setVol(c.volume + 10)),
      ]),
      MMenu('Video', items: [
        MItem(label: 'Video Track', sub: c.videoTracks.isEmpty ? [const MItem(label: 'No video track', muted: true)] : _videoTracks()),
        const MItem.sep(),
        MItem(label: 'Full Screen', hint: h('full'), check: c.full, onTap: c.toggleFullscreen),
        const MItem.sep(),
        MItem(label: 'Crop…', hint: h('crop'), onTap: () => openGrab('crop')),
        MItem(label: 'Take Screenshot', hint: h('shot'), onTap: () => openGrab('shot')),
      ]),
      MMenu('Subtitle', items: [
        MItem(label: 'Add Subtitle File…', onTap: pickSub),
        MItem(label: 'Sub Track', hint: h('sTrack'), sub: _subTracks()),
        const MItem.sep(),
        MItem(label: 'Appearance', sub: [MItem(custom: _appearance())]),
      ]),
      MMenu('Tool', items: [
        MItem(label: 'Media Information…', hint: h('info'), onTap: openInfo),
        MItem(label: 'Synchronization…', hint: h('sync'), onTap: openSync),
        const MItem.sep(),
        MItem(label: 'Progress Bar Layout', sub: [
          MItem(label: 'Current time · Progress · End time', radio: c.progLayout == 'split', onTap: () => c.setProgLayout('split')),
          MItem(label: 'Progress · Current / End', radio: c.progLayout == 'right', onTap: () => c.setProgLayout('right')),
        ]),
        MItem(label: 'Always on Top', hint: h('top'), check: c.onTop, onTap: c.toggleTop),
        const MItem.sep(),
        MItem(label: 'Customize Interface', sub: [MItem(custom: _customize())]),
      ]),
      MMenu('Help', items: [
        MItem(label: 'Keyboard Shortcuts', hint: h('keys'), onTap: () => setState(() => keysOpen = true)),
        const MItem.sep(),
        MItem(label: 'Check for Updates…', onTap: () => c.flash('Offline Player 1.0.0 – offline build, no updates to check')),
      ]),
      MMenu('Quit', on: c.quit),
    ];
  }

  // ---------------------------------------------------------------- build
  @override
  Widget build(BuildContext context) {
    final size = MediaQuery.of(context).size;
    final path = c.path;
    final hide = (!inside || (!ui && !c.paused)) && panel == null && !editOpen && c.cont == null && picker == null && !keysOpen && !menuOn;
    final showCtl = !hide && (ui || c.paused || panel != null || c.cont != null);
    final fit = c.asp == 'Fill' ? BoxFit.cover : (c.asp == 'Stretch' || ratioNames.contains(c.asp)) ? BoxFit.fill : BoxFit.contain;
    double? ratio;
    if (ratioNames.contains(c.asp)) {
      final p = c.asp.split(':');
      ratio = double.parse(p[0]) / double.parse(p[1]);
    }

    return Material(
      color: Colors.black,
      child: DefaultTextStyle(
        style: const TextStyle(color: Colors.white, fontSize: 14, fontFamily: 'Segoe UI'),
        child: DropTarget(
          onDragEntered: (_) => setState(() => over = true),
          onDragExited: (_) => setState(() => over = false),
          onDragDone: (d) {
            setState(() => over = false);
            handleFiles(d.files.map((f) => f.path).toList());
          },
          child: MouseRegion(
            cursor: hide && path != null ? SystemMouseCursors.none : MouseCursor.defer,
            onEnter: (_) => setState(() => inside = true),
            onHover: (e) {
              if (!inside) setState(() => inside = true);
              if (path != null) poke();
              _menuMove(e.position.dy);
            },
            onExit: (_) {
              setState(() => inside = false);
              menuT?.cancel();
              menuT = Timer(const Duration(milliseconds: 220), () {
                if (mounted) setState(() => menuOn = false);
              });
            },
            child: Listener(
              onPointerSignal: (e) {
                if (e is PointerScrollEvent && path != null && panel == null && !_dialogOpen) c.setVol(c.volume + (e.scrollDelta.dy < 0 ? 5 : -5));
              },
              child: Stack(children: [
                // ---- picture
                Positioned.fill(
                  child: path == null
                      ? const ColoredBox(color: Colors.black)
                      : Video(controller: c.video, controls: NoVideoControls, fit: fit, aspectRatio: ratio, fill: Colors.black, subtitleViewConfiguration: const SubtitleViewConfiguration(visible: false)),
                ),
                if (path == null && !c.renaming) _idle(size),
                if (path != null) ...[
                  Positioned.fill(child: LayoutBuilder(builder: (_, cs) => GestureDetector(behavior: HitTestBehavior.opaque, onTapDown: (d) => _tap(d, cs.maxWidth)))),
                  Positioned.fill(
                    child: IgnorePointer(
                      child: AnimatedOpacity(
                        duration: Duration(milliseconds: showCtl ? 250 : 1400),
                        opacity: showCtl ? 1 : 0,
                        child: const DecoratedBox(decoration: BoxDecoration(gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, stops: [0, .24, .5, 1], colors: [Color(0xBB000000), Color(0x00000000), Color(0x00000000), Color(0xDD000000)]))),
                      ),
                    ),
                  ),
                  if (skipLeft != null) Positioned.fill(child: SkipRipple(key: ValueKey('rip$skipK'), left: skipLeft!)),
                  SkipStack(c: c, controlsUp: showCtl, panelOpen: panel != null),
                  if (c.toast.isNotEmpty) _hint(c.toast, Alignment.center, dy: -.15),
                  if (c.tor != null) _hint(_torText(), Alignment.center, dy: .2, tor: true),
                  Positioned(
                    left: 28,
                    right: 28,
                    bottom: 18,
                    child: AnimatedOpacity(
                      duration: Duration(milliseconds: showCtl ? 250 : 1400),
                      opacity: showCtl ? 1 : 0,
                      child: IgnorePointer(
                        ignoring: !showCtl,
                        child: BottomBar(c: c, panel: panel, keys: keys, onPanel: togglePanel, onPaste: pasteClip, onEdit: () => setState(() {
                          panel = null;
                          editOpen = true;
                        })),
                      ),
                    ),
                  ),
                  if (c.volToast) _volume(),
                  if (panel != null)
                    Positioned(
                      left: panelLeft,
                      bottom: 112,
                      width: (size.width - 40) < 410 ? size.width - 40 : 410,
                      child: ConstrainedBox(
                        constraints: BoxConstraints(maxHeight: (size.height - 200).clamp(200.0, 480.0).toDouble()),
                        child: panel == 'Speed'
                            ? SpeedPanel(c: c, onClose: () => setState(() => panel = null))
                            : panel == 'Aspect'
                                ? AspectPanel(c: c, onClose: () => setState(() => panel = null))
                                : PlaylistPanel(c: c, onClose: () => setState(() => panel = null), onAddFile: () => openFiles(true), onAddFolder: () => openFolder(true)),
                      ),
                    ),
                ],
                if (path != null && over) _dropOverlay(),
                // ---- window drag strip (the title bar is hidden)
                if (!c.full) Positioned(top: 0, left: 0, right: 0, height: 22, child: DragToMoveArea(child: const SizedBox.expand())),
                // ---- dialogs
                if (syncOpen) Positioned.fill(child: Center(child: SyncPanel(c: c, onClose: () => setState(() => syncOpen = false)))),
                if (infoOpen) Positioned.fill(child: Center(child: InfoPanel(c: c, onClose: () => setState(() => infoOpen = false)))),
                if (editOpen) Positioned.fill(child: EditDialog(c: c, onClose: () => setState(() => editOpen = false))),
                if (picker != null)
                  Positioned.fill(child: ColorPickerDialog(title: picker!.title, value: picker!.value, def: picker!.def, onChange: picker!.onChange, onClose: () => setState(() => picker = null))),
                if (keysOpen) Positioned.fill(child: KeysDialog(c: c, onClose: () => setState(() => keysOpen = false))),
                if (grab != null) FrameCrop(png: grab!.png, mode: grab!.mode, accent: c.barColor, onSave: saveGrab, onClose: closeGrab),
                MenuBarOverlay(show: menuOn && !editOpen && picker == null && !keysOpen && grab == null, menus: _menus(), onHover: _menuHover, accent: c.barColor),
              ]),
            ),
          ),
        ),
      ),
    );
  }

  String _torText() {
    final t = c.tor!;
    if (t['fetching'] == true) return 'Fetching torrent info… ${t['peers'] ?? 0} peers';
    if (t['connecting'] == true && (t['name'] ?? '').toString().isEmpty) return 'Connecting to peers…';
    final prog = ((t['progress'] ?? 0) as num) * 100;
    final down = ((t['down'] ?? 0) as num) / 1048576;
    return '${t['name'] ?? 'Torrent'} · ${prog.round()}% · ${down.toStringAsFixed(1)} MB/s · ${t['peers'] ?? 0} peers';
  }

  Widget _hint(String text, Alignment al, {double dy = 0, bool tor = false}) => Positioned.fill(
        child: IgnorePointer(
          child: Align(
            alignment: Alignment(0, dy),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 10),
              decoration: BoxDecoration(color: Tk.pn, borderRadius: BorderRadius.circular(999), border: Border.all(color: Tk.ln)),
              child: Text(text, style: TextStyle(fontSize: 14, color: tor ? const Color(0xFF9AD0FF) : Colors.white)),
            ),
          ),
        ),
      );

  Widget _volume() => Positioned(
        top: 70,
        left: 0,
        right: 0,
        child: IgnorePointer(
          child: Center(
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 9),
              decoration: BoxDecoration(color: Tk.pn, borderRadius: BorderRadius.circular(999), border: Border.all(color: Tk.ln)),
              child: Row(mainAxisSize: MainAxisSize.min, children: [
                Ic('vol', s: 16, color: c.btnColor),
                const SizedBox(width: 10),
                SizedBox(
                  width: 110,
                  height: 3,
                  child: Stack(children: [
                    Container(decoration: BoxDecoration(color: const Color(0x40FFFFFF), borderRadius: BorderRadius.circular(3))),
                    FractionallySizedBox(widthFactor: (c.volume / 200).clamp(0.0, 1.0).toDouble(), child: Container(decoration: BoxDecoration(color: c.btnColor, borderRadius: BorderRadius.circular(3)))),
                  ]),
                ),
                const SizedBox(width: 10),
                SizedBox(width: 36, child: Text('${c.volume.round()}%', textAlign: TextAlign.right, style: const TextStyle(fontSize: 12))),
              ]),
            ),
          ),
        ),
      );

  Widget _dropOverlay() => Positioned.fill(
        child: IgnorePointer(
          child: Container(
            color: const Color(0xB80A0A0E),
            alignment: Alignment.center,
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              Ic('upl', s: 44, color: c.barColor),
              const SizedBox(height: 8),
              const Text('Drop to add & play', style: TextStyle(fontSize: 26, fontWeight: FontWeight.w800)),
              const SizedBox(height: 6),
              const Text('Videos, folders, subtitles or links are added to the playlist', style: TextStyle(color: Tk.mu)),
            ]),
          ),
        ),
      );

  Widget _idle(Size size) {
    final zoneW = (size.width * .88) < 560 ? size.width * .88 : 560.0;
    return Positioned.fill(
      child: Container(
        decoration: const BoxDecoration(gradient: RadialGradient(center: Alignment(0, -.2), radius: 1.1, colors: [Color(0xFF1A1A22), Color(0xFF08080A)])),
        child: Stack(children: [
          Center(
            child: SingleChildScrollView(
              child: AnimatedScale(
                scale: over ? 1.02 : 1,
                duration: const Duration(milliseconds: 180),
                child: CustomPaint(
                  painter: _DashedRRect(over ? c.barColor : const Color(0x33FFFFFF), 28),
                  child: Container(
                    width: zoneW,
                    padding: const EdgeInsets.fromLTRB(32, 42, 32, 34),
                    decoration: BoxDecoration(color: over ? c.barColor.withValues(alpha: .1) : const Color(0x08FFFFFF), borderRadius: BorderRadius.circular(28)),
                    child: Column(mainAxisSize: MainAxisSize.min, children: [
                      AnimatedContainer(
                        duration: const Duration(milliseconds: 180),
                        width: 72,
                        height: 72,
                        decoration: BoxDecoration(color: over ? c.barColor : const Color(0x14FFFFFF), borderRadius: BorderRadius.circular(22)),
                        alignment: Alignment.center,
                        child: Ic('upl', s: 34, color: over ? const Color(0xFF111111) : c.barColor),
                      ),
                      const SizedBox(height: 16),
                      const Text('Drag & drop', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w800)),
                      const SizedBox(height: 6),
                      const Text('Drop video files, folders, or paste a stream link / magnet (Ctrl+V)', textAlign: TextAlign.center, style: TextStyle(color: Tk.mu, height: 1.5)),
                      const SizedBox(height: 18),
                      Row(children: [
                        Expanded(child: Container(height: 1, color: Tk.ln)),
                        const Padding(padding: EdgeInsets.symmetric(horizontal: 12), child: Text('or', style: TextStyle(fontSize: 12, color: Tk.mu))),
                        Expanded(child: Container(height: 1, color: Tk.ln)),
                      ]),
                      const SizedBox(height: 16),
                      Wrap(spacing: 12, runSpacing: 10, alignment: WrapAlignment.center, children: [
                        Cta('Open file', icon: const Ic('file', s: 18), onTap: () => openFiles(false)),
                        Cta('Open folder', alt: true, icon: const Ic('open', s: 18, color: Colors.white), onTap: () => openFolder(false)),
                      ]),
                      const SizedBox(height: 14),
                      ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: 420),
                        child: Row(children: [
                          Expanded(child: TextField(controller: urlCtl, style: const TextStyle(fontSize: 13), decoration: fieldDeco(c.barColor, hint: 'Paste a stream link or magnet and press Enter'), onSubmitted: (_) => playUrl())),
                          const SizedBox(width: 8),
                          Hoverable(
                            onTap: playUrl,
                            builder: (hv) => Container(
                              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 11),
                              decoration: BoxDecoration(color: hv ? Color.alphaBlend(const Color(0x14000000), c.btnColor) : c.btnColor, borderRadius: BorderRadius.circular(11)),
                              child: Text('Play', style: TextStyle(color: fgFor(c.btnColor), fontWeight: FontWeight.w700, fontSize: 13)),
                            ),
                          ),
                        ]),
                      ),
                      if (c.toast.isNotEmpty) Padding(padding: const EdgeInsets.only(top: 10), child: Text(c.toast, textAlign: TextAlign.center, style: const TextStyle(color: Tk.danger, fontSize: 12))),
                      if (c.tor != null) Padding(padding: const EdgeInsets.only(top: 10), child: Text(_torText(), textAlign: TextAlign.center, style: const TextStyle(color: Color(0xFF9AD0FF), fontSize: 12))),
                    ]),
                  ),
                ),
              ),
            ),
          ),
          const Positioned(left: 0, right: 0, bottom: 18, child: Text('Offline Player', textAlign: TextAlign.center, style: TextStyle(color: Color(0xFF6A6A76), fontSize: 12))),
        ]),
      ),
    );
  }
}

class _DashedRRect extends CustomPainter {
  final Color color;
  final double radius;
  _DashedRRect(this.color, this.radius);
  @override
  void paint(Canvas canvas, Size size) {
    final rr = RRect.fromRectAndRadius(Offset.zero & size, Radius.circular(radius));
    final path = Path()..addRRect(rr);
    final paint = Paint()..color = color..style = PaintingStyle.stroke..strokeWidth = 2;
    for (final m in path.computeMetrics()) {
      var d = 0.0;
      while (d < m.length) {
        canvas.drawPath(m.extractPath(d, (d + 9).clamp(0, m.length).toDouble()), paint);
        d += 15;
      }
    }
  }

  @override
  bool shouldRepaint(_DashedRRect o) => o.color != color;
}
