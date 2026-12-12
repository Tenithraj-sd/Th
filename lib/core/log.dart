import 'dart:io';

/// Tiny file logger: %LOCALAPPDATA%\OfflinePlayer\log.txt (rotates at 512 KB). Never throws.
class Log {
  static File? _f;
  static String get path => _f?.path ?? '';

  static void init() {
    try {
      final base = Platform.environment['LOCALAPPDATA'] ?? Platform.environment['TEMP'] ?? Directory.systemTemp.path;
      final dir = Directory('$base${Platform.pathSeparator}OfflinePlayer');
      dir.createSync(recursive: true);
      final f = File('${dir.path}${Platform.pathSeparator}log.txt');
      if (f.existsSync() && f.lengthSync() > 512 * 1024) f.writeAsStringSync('');
      _f = f;
    } catch (_) {}
  }

  static void i(String m) => _w('INFO  $m');
  static void w(String m) => _w('WARN  $m');
  static void e(String m, Object err, [StackTrace? st]) => _w('ERROR $m: $err${st == null ? '' : '\n$st'}');

  static void _w(String s) {
    try {
      _f?.writeAsStringSync('${DateTime.now().toIso8601String()} $s\n', mode: FileMode.append, flush: true);
    } catch (_) {}
  }
}
