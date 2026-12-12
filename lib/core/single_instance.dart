import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:window_manager/window_manager.dart';

/// Only one Offline Player runs at a time. A second launch hands its files to the running window and exits.
class SingleInstance {
  static const int port = 47931;
  static void Function(List<String> files)? onFiles;
  static final List<List<String>> _early = [];
  static ServerSocket? _server;

  /// true = this process is the main instance. false = another one is running and was given [files]; the caller should exit.
  static Future<bool> acquire(List<String> files) async {
    try {
      _server = await ServerSocket.bind(InternetAddress.loopbackIPv4, port);
    } on SocketException {
      try {
        final s = await Socket.connect(InternetAddress.loopbackIPv4, port, timeout: const Duration(seconds: 2));
        s.writeln(jsonEncode(files));
        await s.flush();
        // the running window answers "ok"; a frozen / stale process never does -> then we just start normally
        final reply = await s.cast<List<int>>().transform(utf8.decoder).join().timeout(const Duration(milliseconds: 1500), onTimeout: () => '');
        s.destroy();
        return !reply.contains('ok');
      } catch (_) {
        return true; // port taken by something else: just run
      }
    }
    _server!.listen((sock) {
      sock.writeln('ok');
      sock.flush().then((_) => sock.close(), onError: (_) {});
      sock.cast<List<int>>().transform(utf8.decoder).transform(const LineSplitter()).listen((line) async {
        List<String> f = [];
        try {
          f = (jsonDecode(line) as List).map((e) => e.toString()).toList();
        } catch (_) {}
        try {
          if (await windowManager.isMinimized()) await windowManager.restore();
          await windowManager.show();
          await windowManager.focus();
        } catch (_) {}
        if (f.isEmpty) return;
        if (onFiles != null) {
          onFiles!(f);
        } else {
          _early.add(f);
        }
      });
    });
    return true;
  }

  static void attach(void Function(List<String>) cb) {
    onFiles = cb;
    for (final f in _early) {
      cb(f);
    }
    _early.clear();
  }
}
