#!/usr/bin/env python3
"""Build web/index.html (the single file the APK loads) from web/src/.

    python3 web/build.py            regenerate index.html, then syntax-check every inline <script> (needs node)
    python3 web/build.py --no-check regenerate only

Pipeline: src/base/index.original.html  ->  src/steps/NNN-stepXX-*.py in file-name order  ->  web/index.html
Every step is a small Python file that edits the page text `s` with rep(old, new). rep() asserts that `old` occurs exactly once,
so a source that changed fails loudly instead of silently skipping an edit. JS / CSS that a step inserts lives in src/engine and
src/features and is loaded with read('<path relative to src>'). Never hand-edit web/index.html.
"""
import os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

WEB = Path(__file__).resolve().parent
SRC_DIR = WEB / 'src'
OUT = WEB / 'index.html'


def read(rel):
    """Text of a source file, path relative to web/src/."""
    return (SRC_DIR / rel).read_text(encoding='utf-8')


s = read('base/index.original.html')           # the page text every step edits
BASE_SIZE = len(s)


def rep(old, new, scope=None):
    """Replace `old` by `new`; `old` must occur exactly once (optionally only inside scope = (start_marker, end_marker))."""
    global s
    if scope:
        a = s.index(scope[0]); b = s.index(scope[1], a)
        seg = s[a:b]
        assert seg.count(old) == 1, 'anchor not unique/missing in scope: ' + old[:80]
        s = s[:a] + seg.replace(old, new) + s[b:]
    else:
        assert s.count(old) == 1, 'anchor not unique/missing (%d): %s' % (s.count(old), old[:90])
        s = s.replace(old, new)


# files that several steps use
store_js = read('engine/library-store.js')
assert '</script>' not in store_js
bridge = read('engine/library-bridge.js')
ui = read('engine/library-ui.js')
sys_js = read('features/system/system-volume.js')
np_js = read('features/system/media-notification.js')


def check_scripts(html):
    """node --check on every inline <script>; returns True when all pass (or node is missing)."""
    node = shutil.which('node')
    if not node:
        print('node not found: syntax check skipped'); return True
    ok = True
    for i, m in enumerate(re.finditer(r'<script([^>]*)>(.*?)</script>', html, re.S)):
        attrs, src = m.group(1), m.group(2).strip()
        if 'src=' in attrs or not src:
            continue
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
            f.write(src)
        r = subprocess.run([node, '--check', f.name], capture_output=True, text=True)
        os.unlink(f.name)
        if r.returncode:
            print('inline script %d FAILED\n%s' % (i, r.stderr)); ok = False
    if ok:
        print('all inline scripts OK')
    return ok


if __name__ == '__main__':
    for step in sorted((SRC_DIR / 'steps').glob('*.py')):
        try:
            exec(compile(step.read_text(encoding='utf-8'), str(step), 'exec'), globals())
        except AssertionError as e:
            sys.exit('%s: %s' % (step.name, e))
    OUT.write_text(s, encoding='utf-8')
    print('built %s: %d -> %d bytes' % (OUT.relative_to(WEB.parent), BASE_SIZE, len(s)))
    if '--no-check' not in sys.argv and not check_scripts(s):
        sys.exit(1)
