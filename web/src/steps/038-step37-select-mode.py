# 37 ── (a) edit-tags feature removed; (b) HOLD a track row = select mode (professional multi-select, whole app): selected rows get a blue border,
#        top bar = ✕ (cancel) + "N selected" on the left, Add to playlist + Add to queue on the right; (c) the playing song cannot be removed from the queue
# 37a ── edit tags: remove every entry point + the edit screen
rep("""        ${libStore && s._t ? `<button class="sheet-action te-open" data-edit type="button">${ICON.note}<span>Edit tags</span></button>` : ''}
""", "")
rep("""        const _eb = body.querySelector('[data-edit]'); if (_eb) _eb.addEventListener('click', () => { buzz(8); openTagEdit(s); });
""", "")
rep("""    if (libStore && s._t) acts.push({ k: 'edit', t: 'Edit tags', i: ICON.note });
""", "")
rep("""    else if (k === 'edit') openTagEdit(s);
""", "")
_a = s.index('  /* ===== edit tags: Title, Singer(s)')
_b = s.index('  function showLyricsFor(s) {', _a)
assert 0 < _b - _a < 8000, 'edit-tags block not where expected'
s = s[:_a] + s[_b:]
# 37b ── select mode
rep("  function songRowHTML(s, o) {\n", """  /* ---- select mode: hold a track row; tap rows to add / remove; ✕ or back = cancel ---- */
  window.__sel = { on: false, ids: new Set() };
  const selSongs = () => [...window.__sel.ids].map(byId).filter(Boolean);
  function selPaint() {
    document.querySelectorAll('.song-item').forEach(r => r.classList.toggle('selected', window.__sel.ids.has(r.dataset.id)));
    $('selCount').textContent = window.__sel.ids.size + ' selected';
  }
  function selStart(s) { window.__sel.on = true; phone.classList.add('selecting'); window.__sel.ids.add(s.id); selPaint(); buzz(20); }
  function selToggle(s) {
    const ids = window.__sel.ids;
    if (ids.has(s.id)) ids.delete(s.id); else ids.add(s.id);
    buzz(6);
    if (!ids.size) selExit(); else selPaint();
  }
  function selHold(s) { if (window.__sel.on) selToggle(s); else selStart(s); }
  function selExit() {
    if (!window.__sel.on) return;
    window.__sel.on = false; window.__sel.ids.clear(); phone.classList.remove('selecting');
    document.querySelectorAll('.song-item.selected').forEach(r => r.classList.remove('selected'));
  }
  $('selX').addEventListener('click', () => { buzz(8); selExit(); });
  $('selPlaylist').addEventListener('click', () => { const l = selSongs(); if (l.length) { buzz(8); openPlaylistPickerMany(l); } });
  $('selQueue').addEventListener('click', () => { const l = selSongs(); if (!l.length) return; buzz(8); queueAll(l); selExit(); });
  function songRowHTML(s, o) {
""")
rep("""      <div class="song-item${cur ? ' current' : ''}${s.missing ? ' missing' : ''}" data-id=""", """      <div class="song-item${cur ? ' current' : ''}${s.missing ? ' missing' : ''}${window.__sel.ids.has(s.id) ? ' selected' : ''}" data-id=""")
rep("      row.addEventListener('click', e => {\n        const fav = e.target.closest('.song-fav')",
    "      row.addEventListener('click', e => {\n        if (window.__sel.on) { e.stopPropagation(); if (Date.now() >= rowHoldSuppress) selToggle(s); return; }   /* select mode: a tap selects / unselects */\n        const fav = e.target.closest('.song-fav')")
rep("rowHoldSuppress = Date.now() + 900; openTrackInfo(s); buzz(20);", "rowHoldSuppress = Date.now() + 900; selHold(s);")
rep("  function bindHold(row, s) {                                          /* hold a track row (or its art) -> track details */",
    "  function bindHold(row, s) {                                          /* hold a track row -> select mode (details: ⋮ > Details, or double-tap the album art) */")
rep("    <div class=\"queue-panel\" id=\"queuePanel\">", """    <div class="sel-bar" id="selBar">
      <button class="sel-x" id="selX" type="button" aria-label="Cancel selection"><svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>
      <span class="sel-count" id="selCount">0 selected</span>
      <button class="sel-act" id="selPlaylist" type="button" aria-label="Add to playlist" title="Add to playlist"><svg viewBox="0 0 24 24"><line x1="4" y1="6" x2="16" y2="6"/><line x1="4" y1="12" x2="16" y2="12"/><line x1="4" y1="18" x2="10" y2="18"/><line x1="18" y1="14" x2="18" y2="22"/><line x1="14" y1="18" x2="22" y2="18"/></svg></button>
      <button class="sel-act" id="selQueue" type="button" aria-label="Add to queue" title="Add to queue"><svg viewBox="0 0 24 24"><line x1="4" y1="6" x2="14" y2="6"/><line x1="4" y1="12" x2="14" y2="12"/><line x1="4" y1="18" x2="10" y2="18"/><path d="M16 14l5 3-5 3z"/></svg></button>
    </div>
    <div class="queue-panel" id="queuePanel">""")
# after a playlist add the selection ends; phone back button cancels the selection first
rep("      showToast(`Added ${plural(add.length, 'song')} to “${p.name}”`); renderTab(currentPage);", "      showToast(`Added ${plural(add.length, 'song')} to “${p.name}”`); renderTab(currentPage); selExit();")
rep("const p = createPlaylist(name, ids); showToast(`Added ${plural(ids.length, 'song')} to “${p.name}”`); renderTab(currentPage);", "const p = createPlaylist(name, ids); showToast(`Added ${plural(ids.length, 'song')} to “${p.name}”`); renderTab(currentPage); selExit();")
rep("      if (sheet.classList.contains('open')) closeSheet();\n      else if (lyricsView", "      if (sheet.classList.contains('open')) closeSheet();\n      else if (window.__sel.on) selExit();\n      else if (lyricsView")
rep("${g('Tap', 'Play the track')}${g('Hold a row · double-tap album art', 'Track details')}", "${g('Tap', 'Play the track')}${g('Hold a row', 'Select tracks (✕ to cancel)')}${g('⋮ > Details · double-tap album art', 'Track details')}")
rep("${g('Swipe ← / → on row', 'Delete the track')}", "${g('Swipe ← / → on row', 'Delete the track (not the playing one)')}")
# 37c ── queue: the playing song cannot be removed
rep("  function moveSwipe(g, dx) {\n    let x = dx;                                   /* both directions delete */",
    """  function moveSwipe(g, dx) {
    if (+g.wrapper.dataset.qidx === idx) {          /* the playing song: only a small resisted nudge, never armed */
      const nx = Math.sign(dx) * Math.min(Math.abs(dx) * 0.25, 28);
      g.dx = nx; g.item.style.transform = `translateX(${nx}px)`;
      if (!g.curToast && Math.abs(dx) > 60) { g.curToast = true; showToast("Can't remove the playing song"); buzz(12); }
      return;
    }
    let x = dx;                                   /* both directions delete */""")
rep("  function commitDelete(qIdx) {\n    if (qIdx < 0 || qIdx >= playlist.length) { renderQueue(); return; }\n",
    "  function commitDelete(qIdx) {\n    if (qIdx < 0 || qIdx >= playlist.length) { renderQueue(); return; }\n    if (qIdx === idx) { renderQueue(); showToast(\"Can't remove the playing song\"); return; }\n")
rep("</head>", """<style id="yo-select-css">
  /* select mode */
  .sel-bar { position: absolute; left: 0; right: 0; top: 0; z-index: 90; display: none; align-items: center; gap: 10px; padding: calc(10px + env(safe-area-inset-top, 0px)) 12px 10px; background: var(--surface); box-shadow: var(--shadow-float); }
  .phone.selecting .sel-bar { display: flex; }
  .sel-x, .sel-act { width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center; flex-shrink: 0; -webkit-tap-highlight-color: transparent; }
  .sel-x { background: var(--surface-3); color: var(--text); }
  .sel-act { background: var(--hi); color: var(--on-hi); }
  .sel-x:active, .sel-act:active { transform: scale(.92); }
  .sel-x svg, .sel-act svg { width: 22px; height: 22px; stroke: currentColor; fill: none; stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }
  .sel-count { flex: 1; min-width: 0; font: 800 1.05rem Inter, system-ui, sans-serif; color: var(--text); }
  .song-item.selected { box-shadow: inset 0 0 0 2px var(--addq) !important; }
</style>
</head>""")
