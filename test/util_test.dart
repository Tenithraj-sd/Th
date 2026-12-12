import 'package:flutter_test/flutter_test.dart';
import 'package:offline_player/core/keys.dart';
import 'package:offline_player/core/util.dart';

void main() {
  test('time format', () {
    expect(fmt(65), '1:05');
    expect(fmt(3600), '1:00:00');
    expect(fmtPair(10, 5).$1, '0:05'); // current never exceeds total
  });

  test('links and magnets', () {
    expect(isUrl('https://a.b/c.mp4'), true);
    expect(isMagnet('magnet:?xt=urn:btih:abc'), true);
    expect(extractUrls('x\nhttps://a.b/c.mp4\n"magnet:?xt=urn:btih:abc"').length, 2);
    expect(torrentIdRe.hasMatch('https://a.b/file.torrent'), true);
    expect(baseName('https://a.b/path/My%20Video.mp4'), 'My Video.mp4');
  });

  test('natural sort', () {
    final l = ['ep10.mkv', 'ep2.mkv', 'ep1.mkv']..sort(naturalCompare);
    expect(l, ['ep1.mkv', 'ep2.mkv', 'ep10.mkv']);
  });

  test('skip segment labels', () {
    expect(skipLabel('Opening'), 'Intro');
    expect(skipLabel('Ending'), 'Credits');
    expect(skipLabel('Recap'), 'Recap');
    expect(skipLabel('Chapter 3'), null);
  });

  test('shortcut table is consistent', () {
    final seen = <String>{};
    for (final a in allActs) {
      expect(actGroups.contains(a.cat), true, reason: a.id);
      if (a.def.isNotEmpty) expect(seen.add(a.def), true, reason: 'duplicate default key ${a.def}');
    }
    expect(fmtKey('Shift+Left'), 'Shift+←');
  });
}
