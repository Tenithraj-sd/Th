import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:path/path.dart' as p;

class TorrentResult {
  final String name;
  final List<String> videos, subs;
  TorrentResult(this.name, this.videos, this.subs);
}

/// Streams magnet links / info-hashes / .torrent URLs through the bundled WebTorrent engine.
/// The engine runs as a small Node process (node.exe is shipped next to the app) and answers with local http://127.0.0.1 URLs.
class TorrentService {
  Process? _proc;
  int _next = 1;
  final Map<int, Completer<TorrentResult>> _pending = {};
  void Function(Map<String, dynamic> status)? onStatus;

  static String get _exeDir => p.dirname(Platform.resolvedExecutable);

  static String? _find(List<String> cands) {
    for (final c in cands) {
      if (File(c).existsSync()) return c;
    }
    return null;
  }

  Future<void> _start() async {
    if (_proc != null) return;
    final script = _find([
      p.join(_exeDir, 'data', 'flutter_assets', 'assets', 'torrent', 'sidecar.mjs'),
      p.join(Directory.current.path, 'assets', 'torrent', 'sidecar.mjs'),
    ]);
    if (script == null) throw 'Torrent engine files are missing from this build.';
    final node = _find([p.join(_exeDir, 'node', 'node.exe')]) ?? 'node';
    try {
      _proc = await Process.start(node, [script], workingDirectory: p.dirname(script));
    } catch (_) {
      throw 'Torrent engine (node.exe) could not start. Rebuild with the full build script so node.exe is bundled.';
    }
    _proc!.stdout.transform(utf8.decoder).transform(const LineSplitter()).listen(_line);
    _proc!.stderr.drain<void>();
    _proc!.exitCode.then((_) {
      _proc = null;
      for (final c in _pending.values) {
        if (!c.isCompleted) c.completeError('Torrent engine stopped.');
      }
      _pending.clear();
    });
  }

  void _line(String l) {
    Map<String, dynamic> m;
    try {
      m = jsonDecode(l) as Map<String, dynamic>;
    } catch (_) {
      return;
    }
    if (m['status'] is Map) {
      onStatus?.call((m['status'] as Map).cast<String, dynamic>());
      return;
    }
    final c = _pending.remove(m['id']);
    if (c == null) return;
    if (m['ok'] == true) {
      c.complete(TorrentResult(
        (m['name'] ?? '').toString(),
        ((m['videos'] ?? []) as List).map((e) => e.toString()).toList(),
        ((m['subs'] ?? []) as List).map((e) => e.toString()).toList(),
      ));
    } else {
      c.completeError((m['error'] ?? 'Torrent failed').toString());
    }
  }

  Future<TorrentResult> resolve(String target) async {
    await _start();
    final id = _next++;
    final c = Completer<TorrentResult>();
    _pending[id] = c;
    _proc!.stdin.writeln(jsonEncode({'id': id, 'cmd': 'resolve', 'target': target}));
    return c.future;
  }

  void dispose() {
    try {
      _proc?.stdin.writeln(jsonEncode({'cmd': 'quit'}));
    } catch (_) {}
    final pr = _proc;
    _proc = null;
    if (pr != null) Timer(const Duration(milliseconds: 600), () => pr.kill());
  }
}
