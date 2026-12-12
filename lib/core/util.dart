import 'dart:io';
import 'package:flutter/material.dart';
import 'package:path/path.dart' as p;

final RegExp videoExt = RegExp(r'\.(mp4|mkv|webm|avi|mov|m4v|ts|m2ts|mts|wmv|flv|mpg|mpeg|3gp|ogv|vob)$', caseSensitive: false);
final RegExp subExt = RegExp(r'\.(srt|vtt|ass|ssa|sub)$', caseSensitive: false);
final RegExp _urlRe = RegExp(r'^(https?|rtsp|rtmp|rtp|udp|mms|srt)://\S+', caseSensitive: false);
final RegExp _magnetRe = RegExp(r'^(magnet:\?\S+|[a-fA-F0-9]{40})$');
final RegExp torrentIdRe = RegExp(r'^(magnet:\?\S+|[a-fA-F0-9]{40}|[A-Z2-7]{32}|https?://\S+\.torrent(\?\S*)?)$', caseSensitive: false);

bool isUrl(String? s) => _urlRe.hasMatch((s ?? '').trim());
bool isMagnet(String? s) => _magnetRe.hasMatch((s ?? '').trim());
bool isStream(String? s) => isUrl(s) || isMagnet(s);

List<String> extractUrls(String? text) => (text ?? '')
    .split(RegExp(r'\r?\n'))
    .map((s) => s.trim().replaceAll(RegExp('^["\']|["\']\$'), ''))
    .where(isStream)
    .toList();

/// m:ss or h:mm:ss
String fmt(num t) {
  final s0 = t.isNaN || t < 0 ? 0 : t.floor();
  final h = s0 ~/ 3600, m = (s0 % 3600) ~/ 60, s = s0 % 60;
  String two(int n) => n.toString().padLeft(2, '0');
  return h > 0 ? '$h:${two(m)}:${two(s)}' : '$m:${two(s)}';
}

(String, String) fmtPair(double c, double d) {
  d = d < 0 ? 0 : d.floorToDouble();
  c = c < 0 ? 0 : c.floorToDouble();
  if (d > 0 && c > d) c = d;
  return (fmt(c), fmt(d));
}

String baseName(String? path) {
  if (path == null || path.isEmpty) return '';
  if (isUrl(path)) {
    final u = Uri.tryParse(path);
    if (u != null) {
      final seg = u.pathSegments.where((e) => e.isNotEmpty).toList();
      return seg.isNotEmpty ? Uri.decodeComponent(seg.last) : u.host;
    }
  }
  return p.basename(path);
}

String dirLabel(String? path) {
  if (path == null || path.isEmpty) return '';
  if (isUrl(path)) return Uri.tryParse(path)?.host ?? '';
  final d = p.dirname(path);
  return p.basename(d);
}

Color fgFor(Color c) {
  final l = (0.299 * c.r + 0.587 * c.g + 0.114 * c.b);
  return l > 0.5 ? const Color(0xFF111111) : Colors.white;
}

String hexOf(Color c) => '#${c.toARGB32().toRadixString(16).padLeft(8, '0').substring(2)}';
Color colorOf(String hex, [Color fallback = Colors.white]) {
  final m = RegExp(r'^#?([0-9a-fA-F]{6})$').firstMatch(hex.trim());
  return m == null ? fallback : Color(int.parse('FF${m.group(1)}', radix: 16));
}

int naturalCompare(String a, String b) {
  final ra = RegExp(r'(\d+|\D+)').allMatches(a.toLowerCase()).map((m) => m.group(0)!).toList();
  final rb = RegExp(r'(\d+|\D+)').allMatches(b.toLowerCase()).map((m) => m.group(0)!).toList();
  for (var i = 0; i < ra.length && i < rb.length; i++) {
    final x = ra[i], y = rb[i];
    final nx = int.tryParse(x), ny = int.tryParse(y);
    final c = (nx != null && ny != null) ? nx.compareTo(ny) : x.compareTo(y);
    if (c != 0) return c;
  }
  return ra.length.compareTo(rb.length);
}

class Expanded2 {
  final List<String> videos = [];
  final List<String> subs = [];
}

/// Files and folders -> videos and subtitles. Folders are scanned (sub-folders too, naturally sorted).
Future<Expanded2> expandPaths(Iterable<String> paths) async {
  final r = Expanded2();
  for (final path in paths) {
    try {
      final type = await FileSystemEntity.type(path);
      if (type == FileSystemEntityType.directory) {
        final found = <String>[];
        await for (final e in Directory(path).list(recursive: true, followLinks: false)) {
          if (e is File && videoExt.hasMatch(e.path)) found.add(e.path);
        }
        found.sort(naturalCompare);
        r.videos.addAll(found);
      } else if (type == FileSystemEntityType.file) {
        if (subExt.hasMatch(path)) {
          r.subs.add(path);
        } else {
          r.videos.add(path);
        }
      }
    } catch (_) {}
  }
  return r;
}

// --- skip segments (chapter titles) ---
const skipOrder = ['Recap', 'Preview', 'Credits', 'Intro'];
final Map<String, RegExp> _skipRe = {
  'Recap': RegExp(r'recap|previously|last time|story so far', caseSensitive: false),
  'Preview': RegExp(r'preview|next (time|episode|ep\b)|coming up|trailer', caseSensitive: false),
  'Credits': RegExp(r'^(ed|ending|outro|credits?|end credits?)\s*\d*$|\bending\b|\bcredits?\b|closing', caseSensitive: false),
  'Intro': RegExp(r'^(op|opening|intro|introduction|title|titles)\s*\d*$|\bopening\b|\bintro\b|theme song|cold open', caseSensitive: false),
};
String? skipLabel(String? title) {
  final t = (title ?? '').trim();
  for (final k in skipOrder) {
    if (_skipRe[k]!.hasMatch(t)) return k;
  }
  return null;
}
