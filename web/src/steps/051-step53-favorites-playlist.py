# 53 ── Favorites as a playlist + star button in the player (one tap, Instagram-like).
#        Storage is unchanged (`store.favorites`, saved in user.json). New: `#favBtn` in the player title row (right end, centred on the
#        art / lyrics round button, above the seek bar), a pinned "Favorites" card on the Playlists page, Favorites row in both playlist pickers,
#        "Remove from Favorites" in the Favorites page row menu. Names: favBtn, syncFavBtn, ICON_STAR, favCardHTML, favRowHTML.
rep("""        <button class="track-options-btn" id="queueOpenBtn" aria-label="Open queue">""",
    """        <button class="fav-btn" id="favBtn" type="button" aria-label="Add to Favorites" aria-pressed="false" hidden>
          <svg viewBox="0 0 24 24" aria-hidden="true"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
        </button>
        <button class="track-options-btn" id="queueOpenBtn" aria-label="Open queue">""")

rep("</head>", """<style id="yo-fav-css">
  /* player star: plain button, no circle (like an Instagram like). Its centre sits on the centre of the art / lyrics round button:
     that button is the middle of the last .controls column, so the margin below is the same grid maths in CSS (no JS, follows resizes). */
  .fav-btn { flex-shrink: 0; align-self: center; width: 44px; height: 44px; padding: 0; border: 0; background: none; color: rgba(229,229,229,.78);
    display: flex; align-items: center; justify-content: center; cursor: pointer; -webkit-tap-highlight-color: transparent;
    margin-right: calc((100% + 12px - 4 * clamp(6px, 2vw, 14px)) / 12 - 28px); }
  .fav-btn[hidden] { display: none; }
  .fav-btn svg { width: 30px; height: 30px; fill: none; stroke: currentColor; stroke-width: 1.9; stroke-linejoin: round; stroke-linecap: round; transition: fill .18s ease, stroke .18s ease; }
  .fav-btn.on { color: var(--hi, #949191); }   /* same colour as the played part of the seek bar (.progress-fill uses var(--hi)) */
  .fav-btn.on svg { fill: currentColor; }
  .fav-btn.pop svg { animation: favPop .5s cubic-bezier(.2,1.4,.3,1); }
  @keyframes favPop { 0% { transform: scale(.55) rotate(-18deg); } 45% { transform: scale(1.38) rotate(8deg); } 100% { transform: scale(1) rotate(0); } }
  @media (prefers-reduced-motion: reduce) { .fav-btn.pop svg { animation: none; } }
  /* Favorites playlist card + cover: star in the seek-bar colour instead of the old red heart */
  .playlist-cover.fav, .detail-cover.fav-cover { background-image: none; background-color: var(--hi, #949191); color: var(--on-hi, #121412); }
  .playlist-cover.fav svg, .detail-cover.fav-cover svg { color: var(--on-hi, #121412); fill: currentColor; }
  .pl-empty.with-fav { min-height: 40vh; min-height: 40dvh; }
</style>
</head>""")

# star icon + button logic, placed before openPlaylistPicker (all helpers it needs exist by the time they run)
rep("  function openPlaylistPicker(s) {", """  /* ----- Favorites: star button in the player + helpers ----- */
  const ICON_STAR = sv('<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>');
  function syncFavBtn(s, pop) {                       /* s = song shown in the player (default: the playing one) */
    const b = $('favBtn'); if (!b) return;
    s = s || playlist[idx] || null;
    b.hidden = !s;
    const on = !!s && isFav(s.id);
    b.classList.toggle('on', on);
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    b.setAttribute('aria-label', on ? 'Remove from Favorites' : 'Add to Favorites');
    if (pop) { b.classList.remove('pop'); void b.offsetWidth; b.classList.add('pop'); }
  }
  $('favBtn').addEventListener('click', e => {
    e.stopPropagation();
    const s = playlist[idx]; if (!s) return;
    const on = toggleFav(s.id);                       /* toggleFav calls syncFavBtn() */
    syncFavBtn(s, true); buzz(on ? 12 : 6);
    if (currentPage === 1) renderTab(1);              /* Playlists page behind the player: counts / Favorites list stay right */
  });
  const favRowHTML = mark => `<button class="sheet-action" data-fav type="button">${ICON_STAR}<span>Favorites</span><em>${mark || ''}</em></button>`;
  const favCardHTML = () => { const n = favSongs().length; return `
      <button class="playlist-card plain fav-card" data-open="fav" type="button">
        <div class="playlist-cover fav">${ICON_STAR}</div>
        <div><div class="playlist-name ellipsis">Favorites</div><div class="playlist-meta">${plural(n, 'song')}</div></div>
      </button>`; };
  function openPlaylistPicker(s) {""")

# keep the star in step with the shown song and with every toggle
rep("    setupMarquee(marqueeSub, subText);\n", "    setupMarquee(marqueeSub, subText);\n    syncFavBtn(s);\n")
rep("    if (i < 0) store.favorites.unshift(id); else store.favorites.splice(i, 1);\n    persistSoon();\n    return i < 0;",
    "    if (i < 0) store.favorites.unshift(id); else store.favorites.splice(i, 1);\n    persistSoon();\n    syncFavBtn();\n    return i < 0;")

# taps on the star never start a player gesture
rep("const IGNORE = '.extra-actions,", "const IGNORE = '.fav-btn,.extra-actions,")

# Playlists page: Favorites card (always there, pinned under the New playlist button)
rep("""    el.innerHTML = !store.playlists.length ? `<div class="pl-empty">""",
    """    el.innerHTML = !store.playlists.length ? `${favCardHTML()}<div class="pl-empty with-fav">""")
rep("""<span>New playlist</span></button></div>
      ${store.playlists.map(p => { const ss = plSongs(p); return `""",
    """<span>New playlist</span></button></div>
      ${favCardHTML()}
      ${store.playlists.map(p => { const ss = plSongs(p); return `""")
rep("coverInner: ICON.heart, title: 'Favorites',", "coverInner: ICON_STAR, title: 'Favorites',")
rep("songs: fs, emptyText: 'Tap the heart on any song to save it here.' }", "songs: fs, plId: 'fav', emptyText: 'Tap the star in the player to save songs here.' }")

# Favorites page row menu: Remove from Favorites
rep("if (plId) acts.push({ k: 'remove', t: 'Remove from playlist',", "if (plId) acts.push({ k: 'remove', t: plId === 'fav' ? 'Remove from Favorites' : 'Remove from playlist',")
rep("""      const p = store.playlists.find(x => x.id === plId);
      if (p) { p.songs = p.songs.filter(x => x !== s.id); persistSoon(); renderTab(currentPage); showToast('Removed from playlist'); }""",
    """      const p = store.playlists.find(x => x.id === plId);
      if (plId === 'fav') { if (isFav(s.id)) toggleFav(s.id); renderTab(currentPage); showToast('Removed from Favorites'); }
      else if (p) { p.songs = p.songs.filter(x => x !== s.id); persistSoon(); renderTab(currentPage); showToast('Removed from playlist'); }""")

# playlist pickers: Favorites row (single song)
rep("""      `<button class="sheet-action" data-new type="button">${ICON.plus}<span>New playlist</span></button>${rows}`,
      body => {
        body.querySelector('[data-new]').onclick = () => promptName('New playlist', '', 'Create', name => {
          const p = createPlaylist(name, [s.id]);""",
    """      `<button class="sheet-action" data-new type="button">${ICON.plus}<span>New playlist</span></button>${favRowHTML(isFav(s.id) ? '✓' : '')}${rows}`,
      body => {
        body.querySelector('[data-fav]').onclick = () => { closeSheet(); if (isFav(s.id)) { showToast('Already in Favorites'); return; } toggleFav(s.id); showToast('Added to Favorites'); renderTab(currentPage); };
        body.querySelector('[data-new]').onclick = () => promptName('New playlist', '', 'Create', name => {
          const p = createPlaylist(name, [s.id]);""")
# ... and for a selection / the queue
rep("""<p class="sheet-sub">${plural(ids.length, 'song')}</p></div>`,
      `<button class="sheet-action" data-new type="button">${ICON.plus}<span>New playlist</span></button>${rows}`,
      body => {""",
    """<p class="sheet-sub">${plural(ids.length, 'song')}</p></div>`,
      `<button class="sheet-action" data-new type="button">${ICON.plus}<span>New playlist</span></button>${favRowHTML((() => { const n = ids.filter(isFav).length; return n === ids.length ? '✓' : n ? n + '/' + ids.length : ''; })())}${rows}`,
      body => {
        body.querySelector('[data-fav]').onclick = () => {
          closeSheet(); const add = ids.filter(id => !isFav(id));
          if (!add.length) { showToast('All of them are already in Favorites'); return; }
          add.slice().reverse().forEach(id => store.favorites.unshift(id)); persistSoon(); syncFavBtn();
          showToast(`Added ${plural(add.length, 'song')} to Favorites`); renderTab(currentPage); selExit();
        };""")
