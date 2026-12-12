import 'dart:io';
import 'package:flutter/material.dart';
import 'package:media_kit/media_kit.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:window_manager/window_manager.dart';

import 'core/controller.dart';
import 'core/single_instance.dart';
import 'ui/home.dart';

Future<void> main(List<String> args) async {
  WidgetsFlutterBinding.ensureInitialized();
  final files = args.where((a) => File(a).existsSync() || Directory(a).existsSync()).toList();
  if (!await SingleInstance.acquire(files)) exit(0);

  MediaKit.ensureInitialized();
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
  });

  final prefs = await SharedPreferences.getInstance();
  final ctl = PlayerCtl(prefs);
  runApp(OfflinePlayerApp(ctl: ctl, startFiles: files));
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
