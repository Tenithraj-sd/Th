import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:media_kit/media_kit.dart';
import 'package:media_kit_video/media_kit_video.dart';
import 'package:path/path.dart' as p;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:window_manager/window_manager.dart';

import 'keys.dart';
import 'torrent.dart';
import 'util.dart';

class SkipSeg {
  final double t, e;
  final String label;
  SkipSeg(this.t, this.e, this.label);
}

class SubStyle {
  int size = 100, box = 0, edge = 40;
  Color color = Colors.white;
}

class ResumeEntry {
  final String path;
  final double t, d;
  ResumeEntry(this.path, this.t, this.d);
}

const aspectNames = ['Fit', 'Fill', 'Stretch', '16:9', '4:3', '21:9', '1:1'];
const ratioNames = ['16:9', '4:3', '21:9', '1:1'];
const repeatNames = ['Off', 'Playlist', 'One'];

/// Everything the player does: playback (libmpv through media_kit), playlist, resume, streams / torrents, settings.
class PlayerCtl extends ChangeNotifier with WindowListener {
  PlayerCtl(this.prefs) {
    _init();
  }

  final SharedPreferences prefs;
  final Player player = Player(configuration: const PlayerConfiguration(title: 'Offline Player', bufferSize: 128 * 1024 * 1024));
  late final VideoController video = VideoController(player);
  final TorrentService torrent = TorrentService();

  // ---- live state ----
  final ValueNotifier<double> pos = ValueNotifier(0);
  double dur = 0, volume = 100, speed = 1;
  bool paused = true, buffering = false, full = false, onTop = false, renaming = false;
  List<Media> list = [];
  int index = 0;
  late Tracks tracks = player.state.tracks;
  late Track track = player.state.track;
  List<AudioDevice> devices = [];
  AudioDevice? device;
  PlaylistMode loop = PlaylistMode.none;
  String? mediaTitle;
  List<SkipSeg> chapters = [];
  int vidW = 0, vidH = 0;
  double audioDelay = 0, subDelay = 0;
  String asp = 'Fit';
  final SubStyle st = SubStyle();
  String toast = '';
  Map<String, dynamic>? tor;
  String? engineError;
  Map<String, dynamic> info = {};

  // ---- settings ----
  Color barColor = const Color(0xFFF0A050), btnColor = Colors.white;
  String progLayout = 'right';
  Map<String, String> keymap = {};

  // ---- resume / skip ----
  ({double t, double d})? cont;
  bool contFade = false;
  List<String> recent = [];
  DateTime since = DateTime.now();
  bool skipCont = false;
  ({double t, String path})? skipped;
  DateTime skipBusy = DateTime.fromMillisecondsSinceEpoch(0);
  double? _pendingSeek;
  String? _lastPath;
  Timer? _toastT, _saveT, _contT, _titleT;
  final List<StreamSubscription> _subs = [];

  /// UI hook: set by the home page so a skip animation can be shown.
  void Function(bool left)? onSkipFlash;

  // ---------------------------------------------------------------------------------
  String? get path => list.isEmpty ? null : list[index.clamp(0, list.length - 1).toInt()].uri;
  bool get hasNext => index < list.length - 1;
  bool get hasPrev => index > 0;
  String get repeat => loop == PlaylistMode.single ? 'One' : loop == PlaylistMode.loop ? 'Playlist' : 'Off';
  String keyOf(String id) => keymap.containsKey(id) ? keymap[id]! : (defaultKeys[id] ?? '');
  String? hint(String id) {
    final k = keyOf(id);
    return k.isEmpty ? null : fmtKey(k);
  }

  String tip(String id) {
    final k = keyOf(id);
    return k.isEmpty ? '' : ' (${fmtKey(k)})';
  }

  Future<void> setProp(String k, Object v) async {
    try {
      await (player.platform as dynamic).setProperty(k, v.toString());
    } catch (_) {}
  }

  Future<String> getProp(String k) async {
    try {
      return ((await (player.platform as dynamic).getProperty(k)) ?? '').toString();
    } catch (_) {
      return '';
    }
  }

  Future<void> cmd(List<String> a) async {
    try {
      await (player.platform as dynamic).command(a);
    } catch (_) {}
  }

  // ---------------------------------------------------------------------------------
  void _init() {
    // settings
    try {
      barColor = colorOf(prefs.getString('barColor') ?? '#f0a050', const Color(0xFFF0A050));
      btnColor = colorOf(prefs.getString('btnColor') ?? '#ffffff');
      progLayout = prefs.getString('progLayout') == 'split' ? 'split' : 'right';
      final km = jsonDecode(prefs.getString('keymap') ?? '{}');
      if (km is Map) keymap = km.map((k, v) => MapEntry(k.toString(), v.toString()));
      recent = prefs.getStringList('recent') ?? [];
    } catch (_) {}

    windowManager.addListener(this);
    torrent.onStatus = (s) {
      if (s['error'] != null) {
        tor = null;
        flash(s['error'].toString());
      } else {
        tor = s['done'] == true ? null : s;
      }
      notifyListeners();
    };

    setProp('volume-max', 200);
    setProp('sub-visibility', 'yes');
    setProp('sub-border-style', 'outline-and-shadow');

    final s = player.stream;
    _subs.addAll([
      s.position.listen((d) => pos.value = d.inMilliseconds / 1000.0),
      s.duration.listen((d) {
        dur = d.inMilliseconds / 1000.0;
        if (dur > 0 && _pendingSeek != null) {
          cmd(['seek', _pendingSeek!.toString(), 'absolute']);
          _pendingSeek = null;
        }
        if (dur > 0) _loadChapters();
        notifyListeners();
      }),
      s.playing.listen((v) {
        paused = !v;
        saveNow();
        notifyListeners();
      }),
      s.buffering.listen((v) {
        buffering = v;
        notifyListeners();
      }),
      s.volume.listen((v) {
        volume = v;
        notifyListeners();
      }),
      s.rate.listen((v) {
        speed = v;
        notifyListeners();
      }),
      s.playlist.listen((pl) {
        list = pl.medias;
        index = pl.index;
        _onPlaylist();
        notifyListeners();
      }),
      s.tracks.listen((t) {
        tracks = t;
        notifyListeners();
      }),
      s.track.listen((t) {
        track = t;
        notifyListeners();
      }),
      s.playlistMode.listen((m) {
        loop = m;
        notifyListeners();
      }),
      s.audioDevices.listen((d) {
        devices = d;
        notifyListeners();
      }),
      s.audioDevice.listen((d) {
        device = d;
        notifyListeners();
      }),
      s.width.listen((w) {
        vidW = w ?? 0;
        notifyListeners();
      }),
      s.height.listen((h) {
        vidH = h ?? 0;
        notifyListeners();
      }),
      s.error.listen((e) {
        if (e.isNotEmpty) flash(e);
      }),
    ]);
    _saveT = Timer.periodic(const Duration(seconds: 2), (_) => saveNow());
  }

  @override
  void onWindowEnterFullScreen() {
    full = true;
    notifyListeners();
  }

  @override
  void onWindowLeaveFullScreen() {
    full = false;
    notifyListeners();
  }

  // ---------------------------------------------------------------------------------
  void flash(String m) {
    toast = m;
    notifyListeners();
    _toastT?.cancel();
    _toastT = Timer(const Duration(milliseconds: 1600), () {
      toast = '';
      notifyListeners();
    });
  }

  void _onPlaylist() {
    final pth = path;
    if (pth == _lastPath) return;
    _lastPath = pth;
    chapters = [];
    mediaTitle = null;
    if (pth == null) {
      cont = null;
      windowManager.setTitle('Offline Player');
      return;
    }
    if (!isUrl(pth)) {
      recent = [pth, ...recent.where((x) => x != pth)].take(10).toList();
      prefs.setStringList('recent', recent);
    }
    renaming = false;
    since = DateTime.now();
    final custom = prefs.getString('title:$pth');
    setProp('force-media-title', custom ?? '');
    _titleT?.cancel();
    _titleT = Timer(const Duration(milliseconds: 500), () async {
      final t = await getProp('media-title');
      mediaTitle = t.isEmpty ? null : t;
      windowManager.setTitle(mediaTitle == null ? 'Offline Player' : '$mediaTitle — Offline Player');
      notifyListeners();
    });
    if (skipCont) {
      skipCont = false;
      cont = null;
      return;
    }
    final e = rcFind(pth);
    if (e != null && e.t > 5) {
      cont = (t: e.t, d: e.d);
      contFade = false;
      _contT?.cancel();
      _contT = Timer(const Duration(seconds: 6), () {
        contFade = true;
        notifyListeners();
        _contT = Timer(const Duration(milliseconds: 1300), () {
          cont = null;
          notifyListeners();
        });
      });
      onResumeOffered?.call();
    } else {
      cont = null;
    }
  }

  void Function()? onResumeOffered;

  Future<void> _loadChapters() async {
    final n = int.tryParse(await getProp('chapter-list/count')) ?? 0;
    if (n <= 0) {
      if (chapters.isNotEmpty) {
        chapters = [];
        notifyListeners();
      }
      return;
    }
    final raw = <(double, String)>[];
    for (var i = 0; i < n; i++) {
      final t = double.tryParse(await getProp('chapter-list/$i/time')) ?? 0;
      final title = await getProp('chapter-list/$i/title');
      raw.add((t, title));
    }
    final out = <SkipSeg>[];
    for (var i = 0; i < raw.length; i++) {
      final e = i + 1 < raw.length ? raw[i + 1].$1 : dur;
      final label = skipLabel(raw[i].$2);
      if (label != null && e > raw[i].$1) out.add(SkipSeg(raw[i].$1, e, label));
    }
    chapters = out;
    notifyListeners();
  }

  // ---- segments (Recap / Intro / Preview / Credits) ----
  SkipSeg? rawSeg(double cur) {
    for (final c in chapters) {
      if (cur >= c.t - 0.5 && cur < c.e - 1.5) return c;
    }
    return null;
  }

  SkipSeg? seg(double cur) {
    final r = rawSeg(cur);
    if (skipped != null && (r == null || r.t != skipped!.t || path != skipped!.path)) skipped = null;
    if (r != null && skipped != null && skipped!.t == r.t) return null;
    return r;
  }

  bool inCredits(double cur) {
    for (final c in chapters) {
      if (c.label == 'Credits' && c.e >= dur - 1) return cur >= c.t - 0.5;
    }
    return false;
  }

  void doSkip() {
    final sg = rawSeg(pos.value);
    if (sg == null || DateTime.now().difference(skipBusy).inMilliseconds < 600) return;
    skipBusy = DateTime.now();
    skipped = (t: sg.t, path: path ?? '');
    if (sg.e >= dur - 1 && hasNext) {
      player.next();
    } else {
      seekTo(sg.e + 0.05);
    }
    notifyListeners();
  }

  // ---- playback ----
  Future<void> playPause() => player.playOrPause();
  void seekBy(double d) => cmd(['seek', d.toString(), 'relative']);
  void seekTo(double t) => cmd(['seek', t.clamp(0, dur <= 0 ? 0 : dur).toString(), 'absolute']);
  void skip(double d) {
    onSkipFlash?.call(d < 0);
    seekBy(d);
  }

  void goNext() {
    if (hasNext) {
      skipBusy = DateTime.now();
      player.next();
    }
  }

  void goPrev() {
    if (!hasPrev || pos.value > 3) {
      seekTo(0);
      return;
    }
    skipBusy = DateTime.now();
    player.previous();
  }

  Timer? _volT;
  bool volToast = false;
  void setVol(double x) {
    x = x.clamp(0, 200).roundToDouble();
    volume = x;
    setProp('volume', x);
    volToast = true;
    notifyListeners();
    _volT?.cancel();
    _volT = Timer(const Duration(milliseconds: 1200), () {
      volToast = false;
      notifyListeners();
    });
  }

  void toggleMute() {
    cmd(['cycle', 'mute']);
    flash(_muted ? 'Unmuted' : 'Muted');
    _muted = !_muted;
    notifyListeners();
  }

  bool _muted = false;
  bool get muted => _muted;

  void setSpeed(double v) {
    v = v.clamp(0.25, 8).toDouble();
    player.setRate(double.parse(v.toStringAsFixed(2)));
  }

  void setRepeat(String m) {
    player.setPlaylistMode(m == 'One' ? PlaylistMode.single : m == 'Playlist' ? PlaylistMode.loop : PlaylistMode.none);
    flash('Repeat: $m');
  }

  void cycleRepeat() => setRepeat(repeatNames[(repeatNames.indexOf(repeat) + 1) % 3]);

  void setAspect(String a) {
    asp = a;
    flash('Aspect ratio: $a');
    notifyListeners();
  }

  void cycleAspect() => setAspect(aspectNames[(aspectNames.indexOf(asp) + 1) % aspectNames.length]);

  Future<void> setAudioDelay(double v) async {
    audioDelay = double.parse(v.toStringAsFixed(2));
    await setProp('audio-delay', audioDelay);
    notifyListeners();
  }

  Future<void> setSubDelay(double v) async {
    subDelay = double.parse(v.toStringAsFixed(1));
    await setProp('sub-delay', subDelay);
    notifyListeners();
  }

  // ---- tracks ----
  List<AudioTrack> get audioTracks => tracks.audio.where((t) => t.id != 'auto' && t.id != 'no').toList();
  List<SubtitleTrack> get subTracks => tracks.subtitle.where((t) => t.id != 'auto' && t.id != 'no').toList();
  List<VideoTrack> get videoTracks => tracks.video.where((t) => t.id != 'auto' && t.id != 'no').toList();

  void cycleAudio() {
    final a = audioTracks;
    if (a.isEmpty) return flash('No audio tracks');
    final i = a.indexWhere((t) => t.id == track.audio.id);
    player.setAudioTrack(i + 1 < a.length ? a[i + 1] : AudioTrack.no());
  }

  void cycleSub() {
    final a = subTracks;
    if (a.isEmpty) return flash('No subtitle tracks');
    final i = a.indexWhere((t) => t.id == track.subtitle.id);
    player.setSubtitleTrack(i + 1 < a.length ? a[i + 1] : SubtitleTrack.no());
  }

  void addSubtitle(String file) => player.setSubtitleTrack(SubtitleTrack.uri(file, title: p.basename(file)));

  void pickDevice(AudioDevice d) {
    player.setAudioDevice(d);
    flash('Audio device changed');
  }

  // ---- subtitle appearance ----
  void subStyle({int? size, Color? color, int? box, int? edge}) {
    if (size != null) {
      st.size = size;
      setProp('sub-scale', size / 100);
    }
    if (color != null) {
      st.color = color;
      setProp('sub-color', hexOf(color));
    }
    if (box != null) {
      st.box = box;
      final a = (box * 2.55).round().toRadixString(16).padLeft(2, '0');
      setProp('sub-back-color', '#${a}000000');
      setProp('sub-border-style', box > 0 ? 'background-box' : 'outline-and-shadow');
    }
    if (edge != null) {
      st.edge = edge;
      setProp('sub-margin-y', edge);
    }
    notifyListeners();
  }

  // ---- adding media ----
  Future<void> addMedia(List<String> files, {bool replace = false, bool play = true}) async {
    if (files.isEmpty) return;
    final medias = files.map((f) => Media(f)).toList();
    final have = player.state.playlist.medias.length;
    if (replace || have == 0) {
      await player.open(Playlist(medias, index: 0), play: true);
      return;
    }
    for (final m in medias) {
      await player.add(m);
    }
    if (play) await player.jump(have);
  }

  /// Streams links, magnets and files go through here. Torrent ids are resolved to local stream URLs first.
  Future<void> addAndPlay(List<String> items, {String? label, bool replace = false, List<String> subs = const []}) async {
    if (items.isEmpty) return;
    final subOut = <String>[...subs];
    final files = <String>[];
    for (final it in items) {
      if (!torrentIdRe.hasMatch(it.trim())) {
        files.add(it);
        continue;
      }
      try {
        tor = {'connecting': true};
        notifyListeners();
        final r = await torrent.resolve(it.trim());
        files.addAll(r.videos);
        subOut.addAll(r.subs);
      } catch (e) {
        tor = null;
        notifyListeners();
        flash(e.toString());
      }
    }
    if (files.isEmpty) {
      tor = null;
      notifyListeners();
      return;
    }
    await addMedia(files, replace: replace);
    for (final s in subOut) {
      Timer(const Duration(milliseconds: 900), () => addSubtitle(s));
    }
    if (label != null) flash(label);
  }

  Future<void> removeAt(int i) => cmd(['playlist-remove', '$i']);
  Future<void> clearOthers() => cmd(['playlist-clear']);
  Future<void> moveItem(int from, int to) async {
    if (from == to) return;
    await cmd(['playlist-move', '$from', '${from < to ? to + 1 : to}']);
  }

  Future<void> playIndex(int i) => player.jump(i);

  // ---- resume ----
  List<ResumeEntry> _rc() {
    try {
      final l = jsonDecode(prefs.getString('resume') ?? '[]') as List;
      return l.map((e) => ResumeEntry(e['path'].toString(), (e['t'] as num).toDouble(), (e['d'] as num).toDouble())).toList();
    } catch (_) {
      return [];
    }
  }

  void _rcSet(List<Map<String, dynamic>> l) => prefs.setString('resume', jsonEncode(l.take(5).toList()));
  ResumeEntry? rcFind(String f) {
    for (final e in _rc()) {
      if (e.path == f) return e;
    }
    return null;
  }

  void rcDel(String f) => _rcSet(_rc().where((e) => e.path != f).map((e) => {'path': e.path, 't': e.t, 'd': e.d}).toList());
  void rcSave(String f, double t, double d) => _rcSet([
        {'path': f, 't': t.floorToDouble(), 'd': d.floorToDouble()},
        ..._rc().where((e) => e.path != f).map((e) => {'path': e.path, 't': e.t, 'd': e.d}),
      ]);

  void saveNow() {
    final f = path;
    if (f == null || dur <= 0 || DateTime.now().difference(since).inMilliseconds < 3000 || pos.value < 5) return;
    final t = pos.value;
    if (t >= dur - 15 || t / dur > 0.95) {
      rcDel(f);
    } else {
      rcSave(f, t, dur);
    }
  }

  void continueFromResume() {
    final c = cont;
    if (c == null) return;
    cmd(['seek', c.t.toString(), 'absolute']);
    flash('Continued from ${fmt(c.t)}');
    cont = null;
    _contT?.cancel();
    notifyListeners();
  }

  // ---- title / rename ----
  String titleNow() => mediaTitle ?? baseName(path);

  void setCustomTitle(String file, String? t) {
    if (t == null || t.isEmpty) {
      prefs.remove('title:$file');
    } else {
      prefs.setString('title:$file', t);
    }
    setProp('force-media-title', t ?? '');
    mediaTitle = (t == null || t.isEmpty) ? mediaTitle : t;
    notifyListeners();
    if (t == null || t.isEmpty) {
      _titleT?.cancel();
      _titleT = Timer(const Duration(milliseconds: 300), () async {
        final m = await getProp('media-title');
        mediaTitle = m.isEmpty ? null : m;
        notifyListeners();
      });
    }
  }

  /// Renames the playing file on disk. Returns an error message, or null when it worked.
  Future<String?> renameCurrent(String newName) async {
    final f = path;
    if (f == null || isUrl(f)) return 'Nothing to rename.';
    final np = p.join(p.dirname(f), newName);
    if (np == f) return null;
    if (File(np).existsSync()) return 'A file with that name already exists.';
    final medias = player.state.playlist.medias.toList();
    final idx = index;
    final t = pos.value;
    final wasPlaying = !paused;
    renaming = true;
    skipCont = true;
    notifyListeners();
    await cmd(['stop']);
    String? err;
    try {
      await File(f).rename(np);
      medias[idx] = Media(np);
      final rc = rcFind(f);
      if (rc != null) {
        rcDel(f);
        rcSave(np, rc.t, rc.d);
      }
      final custom = prefs.getString('title:$f');
      if (custom != null) {
        prefs.remove('title:$f');
        prefs.setString('title:$np', custom);
      }
    } on FileSystemException catch (e) {
      skipCont = false;
      err = (e.osError?.errorCode == 32 || e.osError?.errorCode == 5)
          ? 'Windows says the file is in use. Close other programs using it and try again.'
          : 'Could not rename: ${e.message}';
    }
    _pendingSeek = t;
    _lastPath = null;
    await player.open(Playlist(medias, index: idx), play: wasPlaying);
    renaming = false;
    notifyListeners();
    return err;
  }

  // ---- screenshot ----
  bool _wasPlaying = false;
  Future<Uint8List?> grabFrame() async {
    if (path == null) {
      flash('Open a video first');
      return null;
    }
    _wasPlaying = !paused;
    if (_wasPlaying) await player.pause();
    Uint8List? b;
    try {
      b = await player.screenshot(format: 'image/png');
    } catch (_) {}
    if (b == null) {
      flash('Could not capture the frame');
      if (_wasPlaying) await player.play();
    }
    return b;
  }

  void endGrab() {
    if (_wasPlaying) {
      _wasPlaying = false;
      player.play();
    }
  }

  String frameName() {
    final t = fmt(pos.value).replaceAll(':', '.');
    final n = (titleNow()).replaceAll(RegExp(r'[\\/:*?"<>|]'), '_');
    return '${n.isEmpty ? 'frame' : n} $t';
  }

  Future<String> saveImage(Uint8List png, String name) async {
    try {
      final home = Platform.environment['USERPROFILE'] ?? Platform.environment['HOME'] ?? '.';
      final dir = Directory(p.join(home, 'Pictures'));
      await dir.create(recursive: true);
      final base = name.replaceAll(RegExp(r'[\\/:*?"<>|]'), '_');
      var f = p.join(dir.path, '$base.png');
      var n = 1;
      while (File(f).existsSync()) {
        f = p.join(dir.path, '$base (${n++}).png');
      }
      await File(f).writeAsBytes(png);
      return f;
    } catch (_) {
      return '';
    }
  }

  // ---- window ----
  Future<void> toggleFullscreen() async {
    full = !(await windowManager.isFullScreen());
    await windowManager.setFullScreen(full);
    notifyListeners();
  }

  Future<void> exitFullscreen() async {
    if (full) {
      full = false;
      await windowManager.setFullScreen(false);
      notifyListeners();
    }
  }

  Future<void> toggleTop() async {
    onTop = !onTop;
    await windowManager.setAlwaysOnTop(onTop);
    notifyListeners();
  }

  Future<void> quit() async {
    saveNow();
    torrent.dispose();
    try {
      await windowManager.hide();
    } catch (_) {}
    Timer(const Duration(seconds: 2), () => exit(0));
    try {
      await player.dispose().timeout(const Duration(milliseconds: 1200));
    } catch (_) {}
    exit(0);
  }

  // ---- settings persistence ----
  void setBarColor(Color c) {
    barColor = c;
    prefs.setString('barColor', hexOf(c));
    notifyListeners();
  }

  void setBtnColor(Color c) {
    btnColor = c;
    prefs.setString('btnColor', hexOf(c));
    notifyListeners();
  }

  void setProgLayout(String v) {
    progLayout = v;
    prefs.setString('progLayout', v);
    notifyListeners();
  }

  void setKey(String id, String k) {
    final n = Map<String, String>.from(keymap);
    if (k == defaultKeys[id]) {
      n.remove(id);
    } else {
      n[id] = k;
    }
    keymap = n;
    prefs.setString('keymap', jsonEncode(n));
    notifyListeners();
  }

  void resetKeys() {
    keymap = {};
    prefs.setString('keymap', '{}');
    notifyListeners();
  }

  @override
  void dispose() {
    windowManager.removeListener(this);
    for (final s in _subs) {
      s.cancel();
    }
    _saveT?.cancel();
    super.dispose();
  }
}
