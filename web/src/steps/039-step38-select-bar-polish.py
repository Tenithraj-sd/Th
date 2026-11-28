# 38 ── (a) unfilled track #636863 in dark; (b) Playlists: pull-down = New playlist (no search there); (c) select bar "N track(s)" + select in the top search results;
#        (d) queue now-playing row: swipe -> / <- = next / previous, double tap = play / pause (like the mini player); (e) Home rows: playlist / + buttons are a setting (off by default)
# 38a ── unfilled track colour (dark theme only)
rep("</head>", """<style id="yo-track-css">
  .phone:not(.light) .progress-bar, .phone:not(.light) .progress-bar.vol-mode, .phone:not(.light) .mini-player .mini-progress, .phone:not(.light) .qn-bar { background: #636863 !important; }
</style>
</head>""")
# 38b ── Playlists page: pull-down triggers the New playlist button
rep("  function openPageSearch() {                       /* pull-down on any page but Home */\n",
    "  function openPageSearch() {                       /* pull-down on any page but Home */\n    if (currentPage === 1 && !view.playlist) { const nb = $('newPlaylistBtn'); if (nb) nb.click(); return; }   /* Playlists list: pull-down = New playlist */\n")
rep("      phTx.textContent = armed ? 'Release for search' : 'Pull down for search';",
    "      const _np = currentPage === 1 && !view.playlist;\n      phTx.textContent = _np ? (armed ? 'Release for new playlist' : 'Pull down for new playlist') : (armed ? 'Release for search' : 'Pull down for search');")
# 38c ── select bar text + select mode in the top search results
rep("$('selCount').textContent = window.__sel.ids.size + ' selected';", "$('selCount').textContent = plural(window.__sel.ids.size, 'track');")
rep("document.querySelectorAll('.song-item').forEach(r => r.classList.toggle('selected', window.__sel.ids.has(r.dataset.id)));",
    "document.querySelectorAll('.song-item').forEach(r => r.classList.toggle('selected', window.__sel.ids.has(r.dataset.id)));\n    document.querySelectorAll('.search-result[data-title]:not(.coll-row)').forEach(r => r.classList.toggle('selected', window.__sel.ids.has(r.dataset.title)));")
rep("document.querySelectorAll('.song-item.selected').forEach(r => r.classList.remove('selected'));",
    "document.querySelectorAll('.song-item.selected, .search-result.selected').forEach(r => r.classList.remove('selected'));")
rep("""    return `<div class="search-result" data-title="${escapeHtml(s.id)}">""",
    """    return `<div class="search-result${window.__sel.ids.has(s.id) ? ' selected' : ''}" data-title="${escapeHtml(s.id)}">""")
rep("  function searchSongRowHTML(s) {", """  (() => {                                          /* select mode on the top search results: hold = start, tap = toggle (capture, so it runs before "play") */
    let timer = null, sx = 0, sy = 0;
    const rowOf = e => e.target.closest('.search-result[data-title]:not(.coll-row)');
    const stop = () => { clearTimeout(timer); timer = null; };
    searchResults.addEventListener('pointerdown', e => {
      const r = rowOf(e); if (!r || e.target.closest('.search-result-action') || (e.button !== undefined && e.button > 0)) return;
      sx = e.clientX; sy = e.clientY;
      timer = setTimeout(() => { timer = null; const s = byId(r.dataset.title); if (s) { rowHoldSuppress = Date.now() + 900; selHold(s); } }, HOLD_MS);
    });
    searchResults.addEventListener('pointermove', e => { if (timer && (Math.abs(e.clientX - sx) > 10 || Math.abs(e.clientY - sy) > 10)) stop(); });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(ev => searchResults.addEventListener(ev, stop));
    searchResults.addEventListener('contextmenu', e => { if (rowOf(e)) e.preventDefault(); });
    searchResults.addEventListener('click', e => {
      const r = rowOf(e); if (!r) return;
      if (Date.now() < rowHoldSuppress) { e.stopPropagation(); e.preventDefault(); return; }
      if (!window.__sel.on) return;
      e.stopPropagation(); e.preventDefault();
      const s = byId(r.dataset.title); if (s) selToggle(s);
    }, true);
    $('selBar').addEventListener('pointerdown', e => e.stopPropagation());   /* the select bar must not close the search results */
  })();
  function searchSongRowHTML(s) {""")
# 38d ── queue now-playing row: swipe / double tap
rep("  $('qnPlay').addEventListener('click', e => { e.stopPropagation(); togglePlay(); });", """  (() => {                                           /* like the mini player: swipe right = next, swipe left = previous, double tap = play / pause */
    const row = $('queueNow'); let sx = 0, sy = 0, down = false, moved = false, lastTap = 0;
    row.addEventListener('pointerdown', e => { if (e.target.closest('.qn-btn')) return; down = true; moved = false; sx = e.clientX; sy = e.clientY; });
    row.addEventListener('pointermove', e => {
      if (!down) return; const dx = e.clientX - sx;
      if (Math.abs(dx) > 8 || Math.abs(e.clientY - sy) > 8) moved = true;
      if (Math.abs(dx) > Math.abs(e.clientY - sy)) row.style.transform = `translateX(${Math.max(-60, Math.min(60, dx * .4))}px)`;
    });
    const reset = () => { row.style.transition = 'transform .2s ease'; row.style.transform = ''; setTimeout(() => { row.style.transition = ''; }, 220); };
    row.addEventListener('pointerup', e => {
      if (!down) return; down = false; reset();
      if (moved) {
        const dx = e.clientX - sx, dy = e.clientY - sy;
        if (playlist.length && Math.abs(dx) > Math.abs(dy) && Math.abs(dx) > 60) { dx > 0 ? nextSong() : prevSong(); buzz(10); }
        return;
      }
      const now = Date.now();
      if (now - lastTap < 300) { lastTap = 0; if (playlist.length) togglePlay(); } else lastTap = now;
    });
    row.addEventListener('pointercancel', () => { down = false; reset(); });
  })();
  $('qnPlay').addEventListener('click', e => { e.stopPropagation(); togglePlay(); });""")
rep("</head>", """<style id="yo-qnow-swipe-css">
  .queue-now { touch-action: pan-y; user-select: none; -webkit-user-select: none; }
</style>
</head>""")
# 38e ── Home rows: the playlist / + buttons are a setting (default off -> the row shows the duration like everywhere else)
rep("${o.home ? `<button class=\"song-hbtn\"", "${o.home && store.settings.homeRowBtns ? `<button class=\"song-hbtn\"")
rep("    crossfade: 'off', gapless: true\n", "    crossfade: 'off', gapless: true, homeRowBtns: false\n")
rep("'word highlight karaoke lyrics'), true)}", "'word highlight karaoke lyrics') +\n        tog('homeRowBtns', 'Home row buttons', 'Show Add to playlist and Add next (+) on Home track rows', P.cover, 'home row buttons add playlist queue plus') +\n        '', true)}")
rep("        if (k === 'wordHL' && playlist[idx]) {", "        if (k === 'homeRowBtns') renderHome();\n        if (k === 'wordHL' && playlist[idx]) {")
