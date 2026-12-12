import 'package:flutter/services.dart';

class Act {
  final String id, label, def, cat, flags;
  const Act(this.id, this.label, this.def, this.cat, [this.flags = '']);
  bool get global => flags.contains('g');
  bool get repeats => flags.contains('r');
}

const actGroups = <String>['Playback', 'Seek', 'Audio', 'Video & Subtitles', 'Files', 'Windows & Interface'];

const List<Act> allActs = [
  Act('play', 'Play / Pause', 'Space', 'Playback'),
  Act('next', 'Next video', 'N', 'Playback'),
  Act('prev', 'Previous video', 'P', 'Playback'),
  Act('fstep', 'Frame step forward', '.', 'Playback', 'r'),
  Act('fback', 'Frame step backward', ',', 'Playback', 'r'),
  Act('spdUp', 'Speed up (+0.25×)', ']', 'Playback', 'r'),
  Act('spdDn', 'Slow down (−0.25×)', '[', 'Playback', 'r'),
  Act('spd1', 'Normal speed', '=', 'Playback'),
  Act('rep', 'Repeat: Off / Playlist / One', 'R', 'Playback'),
  Act('skipSeg', 'Skip intro / recap / preview / credits', 'I', 'Playback'),
  Act('b10', 'Back 10 seconds', 'Left', 'Seek', 'r'),
  Act('f10', 'Forward 10 seconds', 'Right', 'Seek', 'r'),
  Act('b30', 'Back 30 seconds', 'Shift+Left', 'Seek', 'r'),
  Act('f30', 'Forward 30 seconds', 'Shift+Right', 'Seek', 'r'),
  Act('b60', 'Back 1 minute', 'Ctrl+Left', 'Seek', 'r'),
  Act('f60', 'Forward 1 minute', 'Ctrl+Right', 'Seek', 'r'),
  Act('volUp', 'Volume up (+5%)', 'Up', 'Audio', 'r'),
  Act('volDn', 'Volume down (−5%)', 'Down', 'Audio', 'r'),
  Act('mute', 'Mute / Unmute', 'M', 'Audio'),
  Act('aTrack', 'Next audio track', 'A', 'Audio'),
  Act('aDelDn', 'Audio delay −50 ms', 'Shift+Z', 'Audio', 'r'),
  Act('aDelUp', 'Audio delay +50 ms', 'Shift+X', 'Audio', 'r'),
  Act('full', 'Toggle fullscreen', 'F', 'Video & Subtitles'),
  Act('aspect', 'Next aspect ratio', 'V', 'Video & Subtitles'),
  Act('shot', 'Take screenshot', 'S', 'Video & Subtitles'),
  Act('crop', 'Crop frame', 'Shift+S', 'Video & Subtitles'),
  Act('sTrack', 'Next subtitle track', 'C', 'Video & Subtitles'),
  Act('sDelDn', 'Subtitle delay −0.1 s', 'Z', 'Video & Subtitles', 'r'),
  Act('sDelUp', 'Subtitle delay +0.1 s', 'X', 'Video & Subtitles', 'r'),
  Act('addFile', 'Add file', 'Ctrl+O', 'Files', 'g'),
  Act('addFolder', 'Add folder', 'Ctrl+F', 'Files', 'g'),
  Act('edit', 'Edit title / Rename', 'F2', 'Files'),
  Act('list', 'Playlist', 'L', 'Windows & Interface'),
  Act('top', 'Always on top', 'O', 'Windows & Interface', 'g'),
  Act('sync', 'Synchronization', '', 'Windows & Interface', 'g'),
  Act('info', 'Media information', 'Ctrl+J', 'Windows & Interface', 'g'),
  Act('keys', 'Keyboard shortcuts', 'K', 'Windows & Interface', 'g'),
];

const List<List<String>> fixedKeys = [
  ['Paste stream link / magnet', 'Ctrl+V'],
  ['Close popup / exit fullscreen', 'Esc'],
  ['Play / Pause', 'Click'],
  ['Seek 10 seconds', 'Double-click left / right'],
  ['Toggle fullscreen', 'Double-click centre'],
  ['Volume', 'Mouse wheel'],
  ['Remove playlist item', 'Swipe left / right'],
  ['Reorder playlist', 'Press & hold, then drag'],
];

final Map<String, Act> actById = {for (final a in allActs) a.id: a};
final Map<String, String> defaultKeys = {for (final a in allActs) a.id: a.def};

const reserved = {
  'Ctrl+V': 'Ctrl+V is used to paste links',
  'Escape': 'Esc always closes popups and exits fullscreen',
};

const _pretty = {'Left': '←', 'Right': '→', 'Up': '↑', 'Down': '↓', 'Escape': 'Esc'};
List<String> keyParts(String k) {
  final out = <String>[];
  final parts = k.split('+');
  for (var i = 0; i < parts.length; i++) {
    if (parts[i].isEmpty && i == parts.length - 1 && out.isNotEmpty) {
      out.add('+');
    } else if (parts[i].isNotEmpty) {
      out.add(_pretty[parts[i]] ?? parts[i]);
    }
  }
  return out;
}

String fmtKey(String k) => keyParts(k).join('+');

/// Name of the main key, or null for a pure modifier.
String? _keyName(LogicalKeyboardKey k) {
  if (k == LogicalKeyboardKey.controlLeft || k == LogicalKeyboardKey.controlRight ||
      k == LogicalKeyboardKey.shiftLeft || k == LogicalKeyboardKey.shiftRight ||
      k == LogicalKeyboardKey.altLeft || k == LogicalKeyboardKey.altRight ||
      k == LogicalKeyboardKey.metaLeft || k == LogicalKeyboardKey.metaRight ||
      k == LogicalKeyboardKey.capsLock || k == LogicalKeyboardKey.numLock ||
      k == LogicalKeyboardKey.scrollLock) {
    return null;
  }
  final map = <LogicalKeyboardKey, String>{
    LogicalKeyboardKey.space: 'Space',
    LogicalKeyboardKey.arrowLeft: 'Left',
    LogicalKeyboardKey.arrowRight: 'Right',
    LogicalKeyboardKey.arrowUp: 'Up',
    LogicalKeyboardKey.arrowDown: 'Down',
    LogicalKeyboardKey.escape: 'Escape',
    LogicalKeyboardKey.enter: 'Enter',
    LogicalKeyboardKey.numpadEnter: 'Enter',
    LogicalKeyboardKey.backspace: 'Backspace',
    LogicalKeyboardKey.delete: 'Delete',
    LogicalKeyboardKey.tab: 'Tab',
    LogicalKeyboardKey.period: '.',
    LogicalKeyboardKey.comma: ',',
    LogicalKeyboardKey.bracketLeft: '[',
    LogicalKeyboardKey.bracketRight: ']',
    LogicalKeyboardKey.equal: '=',
    LogicalKeyboardKey.minus: '-',
    LogicalKeyboardKey.slash: '/',
    LogicalKeyboardKey.backslash: '\\',
    LogicalKeyboardKey.semicolon: ';',
    LogicalKeyboardKey.quote: "'",
    LogicalKeyboardKey.backquote: '`',
    LogicalKeyboardKey.numpadAdd: 'Num+',
    LogicalKeyboardKey.numpadSubtract: 'Num-',
    LogicalKeyboardKey.numpadMultiply: 'Num*',
    LogicalKeyboardKey.numpadDivide: 'Num/',
    LogicalKeyboardKey.numpadDecimal: 'Num.',
  };
  final m = map[k];
  if (m != null) return m;
  final l = k.keyLabel;
  if (l.length == 1) return l.toUpperCase();
  if (l.isNotEmpty) return l.replaceAll(' ', '');
  return null;
}

/// KeyEvent -> "Ctrl+Alt+Shift+Key"; null while only a modifier is held.
String? comboOf(KeyEvent e) {
  final name = _keyName(e.logicalKey);
  if (name == null) return null;
  final hk = HardwareKeyboard.instance;
  return [
    if (hk.isControlPressed) 'Ctrl',
    if (hk.isAltPressed) 'Alt',
    if (hk.isShiftPressed) 'Shift',
    if (hk.isMetaPressed) 'Meta',
    name,
  ].join('+');
}
