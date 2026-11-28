# 52 ── removed on request: two-finger swipe (top search bar), pull-down search, the round filter buttons (Album/Single, All/Singer/...)
#        and the song filter button in the top search bar. Page search stays on the round search button; back-swipe on sub pages stays.
import re as _re
def _cut_button(pattern):
    global s
    m = list(_re.finditer(pattern, s, _re.S)); assert len(m) == 1, 'button not unique/missing: ' + pattern
    s = s[:m[0].start()] + s[m[0].end():]
_cut_button(r'[ \t]*<button class="sf-btn" id="btnSearchFilter".*?</button>[ \t]*\n?')
_cut_button(r'[ \t]*<button class="ss-filter" id="ssFilter" .*?</button>[ \t]*\n?')
_cut_button(r'[ \t]*<button class="ss-filter" id="ssFilterA" .*?</button>[ \t]*\n?')
rep("  bindFilterFan($('ssFilter'), AF_TABS.map(x => x[0]), () => artistFilter.role, k => subTabGo(k));\n", "")
rep("  bindFilterFan($('ssFilterA'), ALBUM_TABS.map(x => x[0]), () => albumTab, k => subTabGo(k));\n", "")
rep("  $('btnSearchFilter').addEventListener('click', () => { buzz(8); openSongFilter(); });\n", "")
_a = s.index("  (() => {\n    let a = null, dir = 0;\n    const busy = () => playerOverlay.classList.contains('open') || sheet.classList.contains('open');\n    const mid = t =>")
_b = s.index("  document.addEventListener('pointerdown', e => {\n    if (!e.target.closest('.search-bar') && !e.target.closest('.search-results')) hideSearchResults();", _a)
s = s[:_a] + s[_b:]                                   # two-finger swipe block gone
rep("const pullKind = page => { const n = +page.dataset.page; return n === currentPage ? 'psearch' : null; };", "const pullKind = page => null;   /* pull-down search removed */")
