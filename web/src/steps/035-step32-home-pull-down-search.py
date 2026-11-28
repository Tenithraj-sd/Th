# 32 ── Home: pull-down search (inline, filters the Home list in place) + rows = art, title, Add to playlist, Add next (+), three-dot
# 32a ── rows: o.home draws [playlist][+][more] instead of the duration
rep("  function songRowHTML(s, o) {\n", r"""  const ICON_PLIST = sv('<line x1="4" y1="6" x2="16" y2="6"/><line x1="4" y1="12" x2="16" y2="12"/><line x1="4" y1="18" x2="10" y2="18"/><line x1="18" y1="14" x2="18" y2="22"/><line x1="14" y1="18" x2="22" y2="18"/>');
  function homeAddNext(s) {                          /* Home "+": the song becomes the NEXT one in the queue (moved there if it is already queued) */
    if (playlist[idx] === s) { showToast('Already playing'); return; }
    const p = playlist.indexOf(s);
    if (p < 0) { addNextFromLibrary(s.id); return; }
    playlist.splice(p, 1); if (p < idx) idx--; playlist.splice(idx + 1, 0, s);
    renderQueue(); renderTab(currentPage); showToast('Added next'); buzz(10);
  }
  function homeRowAction(k, s) { if (k === 'pl') openPlaylistPicker(s); else if (k === 'next') homeAddNext(s); }
  let _hqRaf = 0;
  function redrawHome() {                            /* typed text in the pull-down bar -> Home list, once per frame */
    cancelAnimationFrame(_hqRaf);
    _hqRaf = requestAnimationFrame(() => { renderHome(); const pg = pagerTrack.children[0]; if (pg) pg.scrollTop = 0; });
  }
  function songRowHTML(s, o) {
""")
rep("""        <div class="song-duration">${end}</div>
        <button class="song-more" type="button" aria-label="More options">${ICON.more}</button>""",
"""        ${o.home ? `<button class="song-hbtn" data-h="pl" type="button" aria-label="Add to playlist" title="Add to playlist">${ICON_PLIST}</button><button class="song-hbtn" data-h="next" type="button" aria-label="Add next" title="Add next">${ICON.plus}</button>` : `<div class="song-duration">${end}</div>`}
        <button class="song-more" type="button" aria-label="More options">${ICON.more}</button>""")
rep("        const fav = e.target.closest('.song-fav'), more = e.target.closest('.song-more');",
    "        const fav = e.target.closest('.song-fav'), more = e.target.closest('.song-more');\n        const hb = e.target.closest('.song-hbtn'); if (hb) { e.stopPropagation(); buzz(8); homeRowAction(hb.dataset.h, s); return; }")
rep("if (e.target.closest('.song-more') || (e.button !== undefined && e.button > 0)) return;",
    "if (e.target.closest('.song-more, .song-hbtn') || (e.button !== undefined && e.button > 0)) return;")
# 32b ── renderHome: filter by window.__homeQ (same matcher as the main search), result mode hides hero / Play all / Recents
rep("    const songs = sortedSongs();\n    el.innerHTML = `\n      <div class=\"home-head\">",
    "    const hq = String(window.__homeQ || '').trim();\n    let songs = sortedSongs();\n    if (hq) { const hit = new Set(searchSongs(hq, allSongs.length + 1).map(x => x.id)); songs = songs.filter(x => hit.has(x.id)); }\n    el.innerHTML = `\n      <div class=\"home-head\">")
rep("      <div class=\"home-head\"><h1>${greeting()}</h1><p>${plural(allSongs.length, 'song')} in your library</p></div>\n      ${cur ? `",
    "      ${hq ? '' : `<div class=\"home-head\"><h1>${greeting()}</h1><p>${plural(allSongs.length, 'song')} in your library</p></div>`}\n      ${cur && !hq ? `")
rep("""      <div class="action-row">
        <button class="btn-pill primary" data-act="playall" type="button">${ICON.play}Play all</button>
      </div>
      ${recents.length ? `""", """      ${hq ? '' : `<div class="action-row">
        <button class="btn-pill primary" data-act="playall" type="button">${ICON.play}Play all</button>
      </div>`}
      ${recents.length && !hq ? `""")
rep("<h2>All songs</h2><button class=\"sort-pill\"", "<h2>${hq ? plural(songs.length, 'result') : 'All songs'}</h2><button class=\"sort-pill\"")
rep("      <div class=\"song-list\">${songRowsHTML(songs)}</div>`;\n    if (cur) {",
    "      <div class=\"song-list\">${songs.length ? songRowsHTML(songs, { home: true }) : `<div class=\"empty\" style=\"padding:1.5rem 0\"><p>No songs match “${escapeHtml(hq)}”</p></div>`}</div>`;\n    if (cur && !hq) {")
rep("    el.querySelector('[data-act=\"playall\"]').onclick = () => playCollection(songs, false);",
    "    { const pa = el.querySelector('[data-act=\"playall\"]'); if (pa) pa.onclick = () => playCollection(songs, false); }")
# 32c ── pull-down on Home opens the same inline bar as Artists / Albums / Playlists (no card, no overlay)
rep("return n !== 0 && n === currentPage ? 'psearch' : null; };   /* no pull-down on Home; every other page: that page's own search */",
    "return n === currentPage ? 'psearch' : null; };   /* every page, Home included: that page's own inline search */")
rep("    if (currentPage === 0) { showSearchBar(true); return; }\n", "")
rep("  const ctxQ = () => currentPage === 3 &&", "  const ctxQ = () => currentPage === 0 ? (window.__homeQ || '') : currentPage === 3 &&")
rep("  function ctxPlaceholder() {\n", "  function ctxPlaceholder() {\n    if (currentPage === 0) return 'Search all songs';\n")
rep("    else if (inDetail()) { subQ = v; redrawDetail(); }\n", "    else if (currentPage === 0) { window.__homeQ = v; redrawHome(); }\n    else if (inDetail()) { subQ = v; redrawDetail(); }\n")
rep("wasDetail = !!subQ && inDetail();", "wasDetail = !!subQ && inDetail(), wasHome = !!window.__homeQ;")
rep("      if (wasDetail) redrawDetail();\n", "      if (wasDetail) redrawDetail();\n      if (wasHome) { window.__homeQ = ''; renderHome(); }\n")
rep("</head>", """<style id="yo-home-css">
  /* Home rows: art | title | playlist | + | more */
  .song-hbtn { width: 2rem; height: 2rem; border-radius: 50%; flex-shrink: 0; display: inline-flex; align-items: center; justify-content: center; color: var(--d-text-sub); transition: background .15s, color .15s; -webkit-tap-highlight-color: transparent; }
  .song-hbtn:active { background: var(--d-surface-3); }
  .song-hbtn svg { width: 1.05rem; height: 1.05rem; }
  .song-item.current .song-hbtn { color: var(--on-hi); }
  .page[data-page="0"] .page-content { padding-bottom: calc(150px + var(--safe-bot)); }
</style>
</head>""")
