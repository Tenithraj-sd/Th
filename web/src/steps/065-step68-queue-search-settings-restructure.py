# 68 ── Queue search + Add-to-playlist + Settings restructure (files q68_bar.js, q68_content.js, q68_plpage.js, set68.js)
#   (a) player "+": single click = queue opens with the "search to add" bar; every library result has [Next] / [End] (Play next / Add to end);
#       double click = Add to playlist sub page where every row is a check box (tap again = remove the song from that playlist)
#   (b) queue search button: single click = plain search inside the queue (#queueSearchWrap, mode 'find'); double click = search the library and
#       play now (mode 'play': the pick becomes the current track). The filter row (#queueFilters) is pinned under the search bar, it does not scroll,
#       and a filter whose count is 0 folds away smoothly (.gone)
#   (c) Settings: main page (search + categories) and sub pages (side pages ap / pb / ly / sp / sl / src / dt, back stack); the storage card moved to Song Sources
def _r68(n): return read(n)

# (a)(b) markup
rep('      <div class="queue-list" id="queueList"></div>', '      <div class="queue-filters" id="queueFilters" aria-live="polite"></div>\n      <div class="queue-list" id="queueList"></div>')
rep('aria-label="Search a song to play now" title="Search &amp; play"', 'aria-label="Search in the queue (double tap: search and play now)" title="Tap: find in queue · Double tap: search &amp; play now"')
rep('id="queueAddBtn" aria-label="Add to queue" title="Add to queue"', 'id="queueAddBtn" aria-label="Search to add to the queue (double tap: add to playlist)" title="Tap: search to add · Double tap: add to playlist"')
rep('<div class="pl-page-title">Add to playlist</div>', '<div class="pl-page-title">Add to playlist</div>\n        <button class="pl-done" id="plDone" type="button">Done</button>')

# (a)(b) search bar modes + click / double click
_a = s.index("  const queueFindBtn = $('queueFindBtn');\n  function setAddBarOpen("); _b = s.index("  function queueRowHTML(song, i) {", _a)
s = s[:_a] + _r68('features/queue/queue-search-bar.js') + s[_b:]
# (a)(b) results, pinned filters, add / play / find rows
_a = s.index("  function libAddRowHTML(song) {"); _b = s.index("  queueList.addEventListener('pointerdown', e => { if (e.target.closest && e.target.closest('.queue-item[data-qidx]')) onQDown(e); });", _a)
s = s[:_a] + _r68('features/queue/queue-search-content.js') + s[_b:]
# (a) Add to playlist page: toggle rows
_a = s.index("  function openPlPage() {"); _b = s.index("  $('plBack').addEventListener('click'", _a)
s = s[:_a] + _r68('features/queue/queue-playlist-page.js') + s[_b:]

# (c) Settings
_a = s.index("  function renderSettings() {"); _b = s.index("  /* PAGER */", _a)
s = s[:_a] + _r68('features/settings/settings-pages.js') + "\n" + s[_b:]
_a = s.index("  function applySettingsFilter(el) {"); _b = s.index("  function confirmSheet(", _a)
s = s[:_a] + r"""  function applySettingsFilter(el) {                /* round 68: a search replaces the category list by the matching rows of every page */
    const q = settingsQuery.trim().toLowerCase(), main = el.querySelector('#setMain'), res = el.querySelector('#setResults');
    if (!main || !res) return;
    if (!q) { main.hidden = false; res.hidden = true; res.innerHTML = ''; return; }
    const out = SETREG.map(pg => { const rows = pg.rows.filter(r => r.s.includes(q)); return rows.length ? `<h3 class="set-side-h">${pg.title.replace('&', '&amp;')}</h3><div class="settings-group">${rows.map(r => r.html).join('')}</div>` : ''; }).join('');
    res.innerHTML = out || `<div class="settings-empty">No settings match “${escapeHtml(settingsQuery.trim())}”.</div>`;
    main.hidden = true; res.hidden = false;
  }
""" + s[_b:]
rep("    sleep:         { title: 'Sleep timer',", "    lyrics:        { title: 'Lyrics',               keys: ['lyricPct2', 'lyricsDefault', 'wordHL'], p: '<path d=\"M4 7h10M4 12h16M4 17h8\"/>' },\n    sleep:         { title: 'Sleep timer',")
rep("keys: ['light', 'hand', 'filterPos', 'lyricPct2', 'animatedCovers', 'lyricsDefault', 'wordHL']", "keys: ['light', 'hand', 'filterPos', 'animatedCovers']")
rep("  function closeSettingsSide() { window.__side = null; const d = $('setSide'); if (d) d.classList.remove('open'); }\n  window.__closeSide = () => { if (!window.__side) return false; closeSettingsSide(); return true; };\n  function openSettingsSide(kind) { window.__side = kind; renderSettings(); }",
"""  window.__sideStack = [];
  function closeSettingsSide() { window.__side = null; window.__sideStack = []; const d = $('setSide'); if (d) { d.classList.remove('open'); d._kind = null; } }   /* closes every level (page change, tour) */
  function backSettingsSide() {                     /* one level back: sub page -> its parent, parent -> the main list */
    const prev = window.__sideStack.pop();
    if (prev) { window.__sideDir = 'b'; window.__side = prev; renderSettings(); } else closeSettingsSide();
  }
  window.__closeSide = () => { if (!window.__side) return false; backSettingsSide(); return true; };
  function openSettingsSide(kind) { if (window.__side && window.__side !== kind) window.__sideStack.push(window.__side); window.__sideDir = 'f'; window.__side = kind; renderSettings(); }""")
rep("$('setSideBack').addEventListener('click', () => { buzz(6); closeSettingsSide(); });", "$('setSideBack').addEventListener('click', () => { buzz(6); backSettingsSide(); });")
rep("if (wasH && (dx > w * 0.28 || (vx > 0.45 && dx > 40))) { buzz(6); closeSettingsSide(); }", "if (wasH && (dx > w * 0.28 || (vx > 0.45 && dx > 40))) { buzz(6); backSettingsSide(); }")
rep("      /* actions */\n      const ac = e.target.closest('[data-act]');", "      /* sub page */\n      const nv = e.target.closest('[data-nav]');\n      if (nv) { buzz(6); openSettingsSide(nv.dataset.nav); if (nv.dataset.nav === 'src') srcLoad(); return; }\n      /* actions */\n      const ac = e.target.closest('[data-act]');")

rep("</head>", """<style id="yo-r68-css">
  /* queue: pinned filter row under the search bar (outside the scrolling list) */
  .queue-filters { flex-shrink: 0; padding: 0 16px; max-height: 0; opacity: 0; overflow: hidden; pointer-events: none; transition: max-height .28s ease, opacity .22s ease, padding .28s ease; }
  .queue-filters.show { max-height: 3.4rem; opacity: 1; padding: 2px 16px 6px; pointer-events: auto; }
  .qf-tabs { padding: 0; }
  .qf-tabs button { flex: 1 1 0; min-width: 0; max-width: 14rem; overflow: hidden; transition: flex-grow .28s ease, max-width .28s ease, padding .28s ease, margin .28s ease, opacity .2s ease, background .15s, color .15s; }
  .qf-tabs button.gone { flex-grow: 0; max-width: 0; padding-left: 0; padding-right: 0; margin: 0 -.15rem; opacity: 0; pointer-events: none; }
  /* [Next] [End] on library results, search button hint */
  .lib-acts { display: flex; gap: 6px; flex-shrink: 0; }
  .lib-act { display: inline-flex; align-items: center; gap: 4px; height: 34px; padding: 0 .7rem; border-radius: 9999px; background: var(--surface-3); color: var(--text-2); font: 700 .72rem Inter, system-ui, sans-serif; transition: transform .1s, background .15s, color .15s; }
  .lib-act svg { width: 14px; height: 14px; fill: none; stroke: currentColor; stroke-width: 2.3; stroke-linecap: round; stroke-linejoin: round; }
  .lib-act:active { transform: scale(.94); background: var(--hi); color: var(--on-hi); }
  .coll-btns svg { fill: none; stroke: currentColor; stroke-width: 2.3; stroke-linecap: round; stroke-linejoin: round; }
  #queueFindBtn.dbl::after { content: ''; position: absolute; right: 9px; top: 9px; width: 7px; height: 7px; border-radius: 50%; background: var(--on-hi, #fff); }
  /* Add to playlist page: check boxes */
  .pl-done { margin-left: auto; height: 38px; padding: 0 1rem; border-radius: 9999px; font: 700 .85rem Inter, system-ui, sans-serif; background: var(--surface-3); color: inherit; }
  .pl-done:active { transform: scale(.95); }
  .pl-row .pl-chk { width: 24px; height: 24px; border-radius: 50%; border: 2px solid rgba(255,255,255,.35); display: grid; place-items: center; flex-shrink: 0; transition: background .18s ease, border-color .18s ease, transform .18s ease; }
  .pl-row .pl-chk svg { width: 14px; height: 14px; opacity: 0; transform: scale(.4); transition: opacity .15s ease, transform .2s cubic-bezier(.3,1.6,.5,1); stroke-width: 3.2; }
  .pl-row.on .pl-chk { background: var(--hi, var(--yo-ink)); border-color: var(--hi, var(--yo-ink)); color: var(--on-hi, var(--yo-on)); }
  .pl-row.on .pl-chk svg { opacity: 1; transform: none; }
  .pl-row[data-new] { color: var(--yo-ink); }
  /* Settings: main list + sub pages */
  .settings-chev { font-size: 1.5rem; line-height: 1; color: var(--d-text-sub); font-weight: 400; padding-left: .25rem; }
  #settingsList .set-side-h { margin: 18px 8px 8px; }
  #settingsList .settings-search + #setMain > .set-side-h:first-child { margin-top: 4px; }
  .settings-row .settings-hint { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .set-side .settings-row .settings-hint { white-space: normal; }
  .set-reset { margin-top: 18px; }
  .set-reset .settings-title { color: var(--d-text-sub); font-weight: 600; }
  .set-side .storage-card { margin-bottom: 12px; border-bottom: 0; }
  .set-side-body.sw-f { animation: yoSideF .26s cubic-bezier(.2,.8,.2,1); }
  .set-side-body.sw-b { animation: yoSideB .26s cubic-bezier(.2,.8,.2,1); }
  @keyframes yoSideF { from { opacity: 0; transform: translateX(28px); } to { opacity: 1; transform: none; } }
  @keyframes yoSideB { from { opacity: 0; transform: translateX(-28px); } to { opacity: 1; transform: none; } }
  @media (prefers-reduced-motion: reduce) { .set-side-body.sw-f, .set-side-body.sw-b { animation: none; } .qf-tabs button, .queue-filters { transition: none; } }
</style>
</head>""")
