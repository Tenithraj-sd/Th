# 56 ── (a) "Play this" looks exactly like "Queue this" (Artist / Album pages, collection rows);
#        (b) Playlist page: a Select button + Delete in the select bar (removes the chosen songs from THAT playlist only, saved at once).
rep("""    $('selCount').textContent = plural(window.__sel.ids.size, 'track');
  }""", """    $('selCount').textContent = plural(window.__sel.ids.size, 'track');
    const dl = $('selDelete'); if (dl) { dl.hidden = !(currentPage === 1 && view.playlist); dl.disabled = !window.__sel.ids.size; dl.style.opacity = window.__sel.ids.size ? '' : '.4'; }
  }""")
rep("    if (!ids.size) selExit(); else selPaint();", "    if (!ids.size && !window.__sel.manual) selExit(); else selPaint();")
rep("    window.__sel.on = false; window.__sel.ids.clear(); phone.classList.remove('selecting');",
    "    window.__sel.on = false; window.__sel.manual = false; window.__sel.ids.clear(); phone.classList.remove('selecting');")
rep("""      <button class="sel-act" id="selQueue" type="button" aria-label="Add to queue" title="Add to queue">""",
    """      <button class="sel-act sel-del" id="selDelete" type="button" hidden aria-label="Delete from playlist" title="Delete from playlist"><svg viewBox="0 0 24 24"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg></button>
      <button class="sel-act" id="selQueue" type="button" aria-label="Add to queue" title="Add to queue">""")
rep("  $('selQueue').addEventListener('click',", """  $('selDelete').addEventListener('click', () => {
    const ids = [...window.__sel.ids]; if (!ids.length || !(currentPage === 1 && view.playlist)) return;
    const gone = new Set(ids); let name = 'playlist';
    if (view.playlist === 'fav') { store.favorites = store.favorites.filter(x => !gone.has(x)); name = 'Favorites'; syncFavBtn(); }
    else { const p = store.playlists.find(x => x.id === view.playlist); if (!p) return; p.songs = p.songs.filter(x => !gone.has(x)); name = p.name; }
    persistNow(); buzz(10); selExit(); renderTab(currentPage);
    showToast(plural(ids.length, 'song') + ' removed from ' + name);
  });
  $('selQueue').addEventListener('click',""")
rep("""          extra: `<button class="btn-pill icon" id="plRename" type="button" aria-label="Rename playlist">""",
    """          extra: `<button class="btn-pill icon" id="plRename" type="button" aria-label="Rename playlist">""")
rep("""sub: 'Songs you love', meta: `${plural(fs.length, 'song')} · ${totalMin(fs)}`, songs: fs, plId: 'fav', emptyText: 'Tap the star in the player to save songs here.' });""",
    """sub: 'Songs you love', meta: `${plural(fs.length, 'song')} · ${totalMin(fs)}`, songs: fs, plId: 'fav', emptyText: 'Tap the star in the player to save songs here. Hold a song to select and delete.' });""")
rep("</head>", """<style id="yo-p56-css">
  /* Play this = Queue this (same fill, shape, size, icon) */
  .action-row [data-act="play"], .af-actions [data-af-play], .coll-btns [data-cplay] { background: var(--ctl) !important; color: var(--text) !important; border: 0 !important; box-shadow: none !important; }
  .action-row .btn-pill[data-act="play"], .af-actions .btn-pill[data-af-play] { padding: .7rem 1rem; font-size: .82rem; border-radius: 9999px !important; }
  .af-actions .btn-pill[data-af-play] { font-size: .8rem; padding: .6rem .5rem; }
  .coll-btns button[data-cplay] { background: var(--d-surface-3) !important; color: var(--d-text) !important; border: 1px solid var(--d-border) !important; }
  /* Albums / Artists cards: the round play button looks exactly like the round + (queue) button next to it */
  .album-acts .album-play, .album-acts .album-play.on, .album-acts .album-play.playing, .album-card.playing .album-acts .album-play {
    width: 2.4rem; height: 2.4rem; border-radius: 50% !important; background: var(--ctl) !important; color: var(--text-2) !important; border: 0 !important; box-shadow: none !important; transition: transform .12s; }
  .album-acts .album-play svg { width: 1.1rem; height: 1.1rem; }
  .album-acts .album-play:active { transform: scale(.92); }
  .sel-act[hidden] { display: none !important; }
  .sel-act.sel-del { background: var(--tint-red); color: var(--danger); }
</style>
</head>""")
