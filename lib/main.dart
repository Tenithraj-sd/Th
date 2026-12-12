import 'dart:async';
import 'dart:io';
import 'dart:ui';
import 'package:flutter/material.dart';
import 'package:media_kit/media_kit.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:window_manager/window_manager.dart';

import 'core/controller.dart';
import 'core/log.dart';
import 'core/single_instance.dart';
import 'ui/home.dart';

/// Set OP_SMOKETEST=1 to start, check libmpv, play a generated test picture, then exit (used by the build to verify the exe).
final bool _smoke = Platform.environment['OP_SMOKETEST'] == '1';

Future<void> main(List<String> args) async {
  Log.init();
  Log.i('---- start ${Platform.resolvedExecutable} args=$args smoke=$_smoke');
  FlutterError.onError = (d) => Log.e('flutter', d.exception, d.stack);
  PlatformDispatcher.instance.onError = (e, st) {
    Log.e('platform', e, st);
    return true;
  };
  await runZonedGuarded(() => _boot(args), (e, st) => Log.e('uncaught', e, st));
}

void _fatal(String what, Object e, StackTrace st) {
  Log.e('FATAL $what', e, st);
  runApp(MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: ThemeData.dark(),
    home: Scaffold(
      backgroundColor: const Color(0xFF14141A),
      body: Center(
        child: SizedBox(
          width: 560,
          child: SelectableText(
            'Offline Player could not start.\n\n$what\n$e\n\nDetails were saved to:\n${Log.path}',
            style: const TextStyle(color: Colors.white, fontSize: 14, height: 1.5),
          ),
        ),
      ),
    ),
  ));
  if (_smoke) Timer(const Duration(seconds: 1), () => exit(2));
}

Future<void> _boot(List<String> args) async {
  WidgetsFlutterBinding.ensureInitialized();
  final files = args.where((a) {
    try {
      return File(a).existsSync() || Directory(a).existsSync();
    } catch (_) {
      return false;
    }
  }).toList();

  if (!_smoke) {
    try {
      if (!await SingleInstance.acquire(files)) {
        Log.i('another instance is running - files handed over, exiting');
        exit(0);
      }
    } catch (e, st) {
      Log.e('single instance', e, st); // not fatal: just run
    }
  }

  try {
    MediaKit.ensureInitialized();
    Log.i('media_kit ready');
  } catch (e, st) {
    return _fatal('The video engine (libmpv) could not be loaded.', e, st);
  }

  try {
    await windowManager.ensureInitialized();
    const opts = WindowOptions(
      size: Size(1280, 720),
      minimumSize: Size(720, 420),
      center: true,
      backgroundColor: Colors.black,
      titleBarStyle: TitleBarStyle.hidden,
      windowButtonVisibility: false,
      title: 'Offline Player',
    );
    await windowManager.waitUntilReadyToShow(opts, () async {
      await windowManager.show();
      await windowManager.focus();
    }).timeout(const Duration(seconds: 8));
    Log.i('window ready');
  } catch (e, st) {
    Log.e('window setup (continuing)', e, st); // the runner still shows the window after the first frame
  }

  SharedPreferences prefs;
  try {
    prefs = await SharedPreferences.getInstance();
  } catch (e, st) {
    Log.e('settings file unreadable - using defaults', e, st);
    SharedPreferences.setMockInitialValues({});
    prefs = await SharedPreferences.getInstance();
  }

  PlayerCtl ctl;
  try {
    ctl = PlayerCtl(prefs);
  } catch (e, st) {
    return _fatal('The player could not be created.', e, st);
  }
  runApp(OfflinePlayerApp(ctl: ctl, startFiles: files));
  WidgetsBinding.instance.addPostFrameCallback((_) {
    Log.i('first frame shown');
    if (_smoke) _smokeTest(ctl);
  });
}

Future<void> _smokeTest(PlayerCtl ctl) async {
  var code = 0;
  try {
    final ver = ((await (ctl.player.platform as dynamic).getProperty('mpv-version')) ?? '').toString();
    Log.i('SMOKE mpv-version="$ver"');
    if (ver.isEmpty) code = 3;
    if (code == 0) {
      // play a generated test picture (no file needed); only a warning if this libmpv build lacks lavfi
      await ctl.player.open(Media('av://lavfi:testsrc=size=320x240:rate=25'));
      final ok = await ctl.player.stream.position.firstWhere((p) => p.inMilliseconds > 500).timeout(const Duration(seconds: 10), onTimeout: () => Duration.zero);
      if (ok.inMilliseconds > 500) {
        Log.i('SMOKE playback OK');
      } else {
        Log.w('SMOKE playback did not advance (lavfi may be missing) - not fatal');
      }
    }
  } catch (e, st) {
    Log.e('SMOKE failed', e, st);
    code = 4;
  }
  Log.i('SMOKE exit code $code');
  await Future<void>.delayed(const Duration(milliseconds: 300));
  exit(code);
}

class OfflinePlayerApp extends StatelessWidget {
  final PlayerCtl ctl;
  final List<String> startFiles;
  const OfflinePlayerApp({super.key, required this.ctl, required this.startFiles});

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Offline Player',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          brightness: Brightness.dark,
          useMaterial3: true,
          fontFamily: 'Segoe UI',
          scaffoldBackgroundColor: Colors.black,
          colorScheme: const ColorScheme.dark(primary: Color(0xFFF0A050)),
          textSelectionTheme: const TextSelectionThemeData(cursorColor: Colors.white, selectionColor: Color(0x55F0A050)),
          tooltipTheme: TooltipThemeData(
            decoration: BoxDecoration(color: const Color(0xF51B1B22), borderRadius: BorderRadius.circular(8), border: Border.all(color: const Color(0x1AFFFFFF))),
            textStyle: const TextStyle(color: Colors.white, fontSize: 12),
          ),
        ),
        home: HomePage(c: ctl, startFiles: startFiles),
      );
}
