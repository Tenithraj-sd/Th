# 65 ── UI + behaviour round:
#   (a) player: the star (#favBtn) is gone, a three-dot TRACK MENU (#trackMenuBtn) takes its place (Favorites, Add to playlist, Details, Go to album / artist, remove / delete)
#   (b) player "+" (#queueAddBtn): single click = Play next OR Add to queue (Settings > Playback > "+ button", settings.plusTap), double click = "Add to playlist" sub page (#plPage) inside the player
#   (c) Albums: one plain Albums page (no Single tab, no filter button, no Move to); every album in the track metadata is a card, even with a single track
#   (d) Artist + Album cards: round (+) button removed, cards a little smaller
import re as _re65

# (a) star -> three-dot track menu ------------------------------------------------------------------------------------------------------
rep("""        <button class="fav-btn" id="favBtn" type="button" aria-label="Add to Favorites" aria-pressed="false" hidden>
          <svg viewBox="0 0 24 24" aria-hidden="true"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
        </button>
""", """        <button class="trk-menu-btn" id="trackMenuBtn" type="button" aria-label="Track menu" aria-haspopup="dialog">
          <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="12" cy="5" r="1.9"/><circle cx="12" cy="12" r="1.9"/><circle cx="12" cy="19" r="1.9"/></svg>
        </button>
""")
_a = s.index("  $('favBtn').addEventListener('click', e => {"); _b = s.index("  const favRowHTML", _a)
s = s[:_a] + s[_b:]
rep("const IGNORE = '.fav-btn,.extra-actions,", "const IGNORE = '.fav-btn,.trk-menu-btn,.pl-page,.extra-actions,")

# (b) Add to playlist sub page markup (inside the player overlay, above the queue panel)
rep("""    <div class="queue-backdrop" id="queueBackdrop"></div>""", """    <div class="pl-page" id="plPage" aria-hidden="true" inert>
      <div class="pl-page-head">
        <button class="pl-back" id="plBack" type="button" aria-label="Back"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 5 8 12 15 19"/></svg></button>
        <div class="pl-page-title">Add to playlist</div>
      </div>
      <div class="pl-page-track" id="plTrack"></div>
      <div class="pl-page-list" id="plList"></div>
    </div>

    <div class="queue-backdrop" id="queueBackdrop"></div>""")

rep("</head>", """<style id="yo-r65-css">
  /* three-dot track menu: same slot (and the same centring on the art / lyrics button) the star had */
  .trk-menu-btn { flex-shrink: 0; align-self: center; width: 44px; height: 44px; padding: 0; border: 0; background: none; color: rgba(229,229,229,.78);
    display: flex; align-items: center; justify-content: center; cursor: pointer; -webkit-tap-highlight-color: transparent;
    margin-right: calc((100% + 12px - 4 * clamp(6px, 2vw, 14px)) / 12 - 28px); }
  .trk-menu-btn svg { width: 26px; height: 26px; }
  .trk-menu-btn:active { transform: scale(.9); }
  /* Add to playlist sub page (inside the player) */
  .pl-page { position: absolute; inset: 0; z-index: 110; background: #242424; color: #fff; display: flex; flex-direction: column;
    padding-top: env(safe-area-inset-top); transform: translateX(100%); visibility: hidden; transition: transform .3s var(--ease), visibility 0s .3s; touch-action: pan-y; }
  .pl-page.open { transform: none; visibility: visible; transition: transform .3s var(--ease), visibility 0s; }
  .pl-page-head { display: flex; align-items: center; gap: 6px; padding: 12px 12px 6px; flex-shrink: 0; }
  .pl-back { width: 44px; height: 44px; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: inherit; background: none; border: 0; }
  .pl-back svg { width: 24px; height: 24px; }
  .pl-back:active { background: rgba(255,255,255,.1); }
  .pl-page-title { font-size: 1.1rem; font-weight: 700; letter-spacing: -.01em; }
  .pl-page-track { display: flex; align-items: center; gap: 12px; padding: 8px 18px 14px; flex-shrink: 0; border-bottom: 1px solid rgba(255,255,255,.08); }
  .pl-page-track .pl-art { width: 48px; height: 48px; border-radius: 10px; background-size: cover; background-position: center; background-color: #333; flex-shrink: 0; }
  .pl-page-track .pl-t { font-weight: 600; font-size: .92rem; } .pl-page-track .pl-s { font-size: .78rem; color: rgba(255,255,255,.6); }
  .pl-page-track > div:last-child { min-width: 0; }
  .pl-page-list { flex: 1; overflow-y: auto; padding: 8px 10px calc(16px + env(safe-area-inset-bottom)); -webkit-overflow-scrolling: touch; }
  .pl-row { display: flex; align-items: center; gap: 14px; width: 100%; padding: .8rem .6rem; border-radius: .8rem; text-align: left; font-size: .92rem; font-weight: 600; color: inherit; background: none; border: 0; min-height: 56px; }
  .pl-row:active { background: rgba(255,255,255,.08); }
  .pl-row svg { width: 22px; height: 22px; flex-shrink: 0; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; opacity: .85; }
  .pl-row .pl-n { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .pl-row .pl-c { font-size: .75rem; font-weight: 500; color: rgba(255,255,255,.55); }
  .pl-row em { font-style: normal; font-weight: 800; color: var(--yo-ink); min-width: 1ch; }
  /* Artist + Album cards: a little smaller, no round (+) button */
  .album-grid { gap: .4rem; padding: 0 .75rem; }
  .album-card { padding: .35rem; gap: .35rem; }
  .album-card .album-cover { border-radius: .55rem; }
  .album-name { font-size: .76rem; } .album-sub { font-size: .66rem; }
  .album-acts { right: .4rem; bottom: .4rem; }
  .phone.lefty .album-acts { right: auto; left: .4rem; }
  .album-acts .album-play, .album-acts .album-play.on, .album-acts .album-play.playing, .album-card.playing .album-acts .album-play { width: 2rem; height: 2rem; }
  .album-acts .album-play svg { width: .95rem; height: .95rem; }
</style>
</head>""")

# (b) settings: "+ button" (Play next / Add to queue), Playback section
rep("    hand: 'right', filterPos: 'mid', lyricPct2: 100,", "    hand: 'right', filterPos: 'mid', plusTap: 'queue', lyricPct2: 100,")
rep("    filterPos:       ['Filter button', 'Where the round filter button sits in its row', [['left', 'Left'], ['mid', 'Mid'], ['right', 'Right']]],",
    "    filterPos:       ['Filter button', 'Where the round filter button sits in its row', [['left', 'Left'], ['mid', 'Mid'], ['right', 'Right']]],\n    plusTap:         ['+ button (single tap)', 'What the + in the player does. Double-tap opens Add to playlist', [['queue', 'Add to Queue'], ['next', 'Play Next']]],")
rep("keys: ['gapless', 'skip', 'autoplay', 'wake', 'haptics']", "keys: ['gapless', 'skip', 'plusTap', 'autoplay', 'wake', 'haptics']")
rep("        pick('skip', P.skip, 'skip interval seek seconds') +", "        pick('skip', P.skip, 'skip interval seek seconds') +\n        pick('plusTap', P.dlq, 'plus button single tap click play next add to queue double playlist') +")

# (a)+(b) logic: track menu, "+" single / double click, Add to playlist page
rep("  function openPlaylistPicker(s) {", r"""  /* ----- round 65: player track menu, "+" single / double click, Add to playlist sub page ----- */
  const plPage = $('plPage');
  const plPageOpen = () => plPage.classList.contains('open');
  function closePlPage() {
    plPage.classList.remove('open'); plPage.setAttribute('aria-hidden', 'true'); plPage.setAttribute('inert', '');
  }
  function openPlPage() {
    const s = playlist[idx];
    if (!s) { showToast('Nothing is playing'); return; }
    if (sheet.classList.contains('open')) closeSheet();
    $('plTrack').innerHTML = `<div class="pl-art" style="background-image:url('${s.art}')"></div><div><div class="pl-t ellipsis">${escapeHtml(s.title)}</div><div class="pl-s ellipsis">${escapeHtml(s.artist)}</div></div>`;
    const done = msg => { showToast(msg); closePlPage(); renderTab(currentPage); buzz(10); };
    const rows = store.playlists.map(p => `<button class="pl-row" type="button" data-pl="${escapeHtml(p.id)}">${ICON.note}<span class="pl-n">${escapeHtml(p.name)}</span><span class="pl-c">${plural(p.songs.length, 'song')}</span><em>${p.songs.includes(s.id) ? '✓' : ''}</em></button>`).join('');
    const list = $('plList');
    list.innerHTML = `<button class="pl-row" type="button" data-new>${ICON.plus}<span class="pl-n">New playlist</span></button>` +
      `<button class="pl-row" type="button" data-fav>${ICON_STAR}<span class="pl-n">Favorites</span><em>${isFav(s.id) ? '✓' : ''}</em></button>` + rows;
    list.scrollTop = 0;
    list.querySelector('[data-new]').onclick = () => promptName('New playlist', '', 'Create', name => { const p = createPlaylist(name, [s.id]); done(`Added to “${p.name}”`); });
    list.querySelector('[data-fav]').onclick = () => { if (isFav(s.id)) { showToast('Already in Favorites'); return; } toggleFav(s.id); done('Added to Favorites'); };
    list.querySelectorAll('[data-pl]').forEach(b => b.onclick = () => {
      const p = store.playlists.find(x => x.id === b.dataset.pl); if (!p) return;
      if (p.songs.includes(s.id)) { showToast('Already in playlist'); return; }
      p.songs.push(s.id); persistSoon(); done(`Added to “${p.name}”`);
    });
    plPage.removeAttribute('inert'); plPage.setAttribute('aria-hidden', 'false');
    void plPage.offsetWidth; plPage.classList.add('open');
  }
  $('plBack').addEventListener('click', () => { buzz(6); closePlPage(); });
  (() => {                                           /* swipe right on the page = back */
    let x0 = null, y0 = 0;
    plPage.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
    plPage.addEventListener('touchend', e => { if (x0 === null) return; const t = e.changedTouches[0]; if (t.clientX - x0 > 80 && Math.abs(t.clientY - y0) < 60) closePlPage(); x0 = null; }, { passive: true });
  })();
  function plusAction(s) {                           /* single click on "+": the shown track goes next or to the end of the queue (the queue may hold it twice) */
    if (!s) { showToast('Nothing is playing'); return; }
    if (blockMissing(s)) return;
    if (store.settings.plusTap === 'next') { playlist.splice(idx + 1, 0, s); showToast('Playing next'); }
    else { playlist.push(s); showToast('Added to queue'); }
    renderQueue(); renderTab(currentPage); buzz(10);
  }
  function openTrackMenu() {
    const s = playlist[idx]; if (!s) { showToast('Nothing is playing'); return; }
    const acts = [
      { k: 'fav', t: isFav(s.id) ? 'Remove from Favorites' : 'Add to Favorites', i: ICON_STAR },
      { k: 'plist', t: 'Add to playlist', i: ICON_PLIST },
      { k: 'info', t: 'Details', i: sv('<circle cx="12" cy="12" r="9"/><line x1="12" y1="11" x2="12" y2="16"/><line x1="12" y1="8" x2="12.01" y2="8"/>') },
      { k: 'album', t: 'Go to album', i: sv('<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/>') },
      { k: 'artist', t: 'Go to artist', i: sv('<circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7"/>') }
    ];
    if (libStore) { acts.push({ k: 'hide', t: 'Remove from library', danger: true, i: ICON.trash }); acts.push({ k: 'delfile', t: 'Delete from phone…', danger: true, i: ICON.trash }); }
    openSheet(
      `<div class="sheet-art" style="background-image:url('${s.art}')"></div><div style="min-width:0"><h3 class="ellipsis" id="sheetTitle">${escapeHtml(s.title)}</h3><p class="sheet-sub ellipsis">${escapeHtml(s.artist)} · ${escapeHtml(s.album)}</p></div>`,
      acts.map(a => `<button class="sheet-action${a.danger ? ' danger' : ''}" data-k="${a.k}" type="button">${a.i}<span>${a.t}</span></button>`).join(''),
      body => body.querySelectorAll('.sheet-action').forEach(b => b.addEventListener('click', () => {
        const k = b.dataset.k;
        if (k === 'plist') { closeSheet(); openPlPage(); return; }
        if (k === 'album' || k === 'artist') { closeSheet(); closePlayer(); setTimeout(() => runSongAction(k, s), 60); return; }
        runSongAction(k, s);
        if (k === 'fav') syncFavBtn(s);
      })));
  }
  $('trackMenuBtn').addEventListener('click', e => { e.stopPropagation(); buzz(8); openTrackMenu(); });
  function openPlaylistPicker(s) {""")

# the old "+" (open the queue + search to add) becomes single / double click
rep("  queueAddBtn.addEventListener('click', () => { if (!queuePanel.classList.contains('open')) openQueue(); setAddBarOpen(!(queueSearchOpen && queueSearchMode === 'add'), 'add'); buzz(8); });",
    """  let plusTimer = null;
  queueAddBtn.addEventListener('click', () => {
    if (queueSearchOpen && queueSearchMode === 'add') { setAddBarOpen(false); buzz(8); return; }      /* an open add-search bar still closes with the button */
    if (plusTimer) { clearTimeout(plusTimer); plusTimer = null; buzz(12); openPlPage(); return; }     /* double click: Add to playlist page */
    plusTimer = setTimeout(() => { plusTimer = null; plusAction(playlist[idx]); }, 280);              /* single click: Play next / Add to queue */
  });""")
rep("      else if (lyricsView.classList.contains('fullscreen')) setFullscreenLyrics(false);\n      else if (queuePanel.classList.contains('open')) closeQueue();\n      else if (playerOverlay.classList.contains('open')) closePlayer();",
    "      else if (lyricsView.classList.contains('fullscreen')) setFullscreenLyrics(false);\n      else if (plPageOpen()) closePlPage();\n      else if (queuePanel.classList.contains('open')) closeQueue();\n      else if (playerOverlay.classList.contains('open')) closePlayer();")
rep("function closePlayer() {\n    closeQueue(true);", "function closePlayer() {\n    closePlPage();\n    closeQueue(true);")

# (c) Albums: plain page, every album is a card ---------------------------------------------------------------------------------------
_a = s.index("  function albumBuckets() {"); _b = s.index("  /* Artist tab: one collection per singer", _a)
s = s[:_a] + """  function albumBuckets() {                         /* round 65: no Single bucket any more; every album (even with one track) is a card */
    return { cards: groupAlbums().slice(), singles: [], moved: [] };
  }
""" + s[_b:]
_a = s.index("  function renderAlbums() {"); _b = s.index("  /* ----- ARTISTS ----- */", _a)
s = s[:_a] + r"""  function renderAlbums() {
    const el = $('albumList');
    const albums = groupAlbums();
    const sel = view.album ? albums.find(a => a.name === view.album) : null;
    if (view.album && !sel) view.album = null;
    if (sel) {
      renderDetail(el, { back: 'Albums', onBack: () => openView('album', null), cover: sel.cover, title: sel.name, sub: sel.artist,
        meta: `${plural(sel.songs.length, 'song')} · ${totalMin(sel.songs)}`, songs: sel.songs, numbered: true });   /* step 89: no playlist / trash buttons on the album page */
      return;
    }
    if (!albums.length) { el.innerHTML = `<div class="empty"><h2>No albums</h2><p>Your library is empty.</p></div>`; return; }
    const aq = String(albumQ || '').toLowerCase().trim(), hit = x => !aq || String(x || '').toLowerCase().includes(aq);
    const list = albums.filter(a => hit(a.name) || hit(albumMD(a)) || hit(a.artist));
    const curAlbum = playlist[idx] ? playlist[idx].album : null;
    el.innerHTML = list.length ? `<div class="album-grid">${list.map(a => `
        <div class="album-card${a.name === curAlbum && isPlaying ? ' playing' : ''}" data-album="${escapeHtml(a.name)}" role="button" tabindex="0">
          <div class="album-cover" style="background-image:url('${a.cover}')">
            <div class="album-acts">
              <button class="album-play" type="button" aria-label="Play ${escapeHtml(a.name)}">${ICON.play}</button>
            </div>
          </div>
          <div class="album-name">${escapeHtml(a.name)}</div>
          <div class="album-sub">${escapeHtml(albumMD(a) || a.artist)} · ${plural(a.songs.length, 'track')}</div>
        </div>`).join('')}</div>`
      : `<div class="empty" style="padding:1.5rem 0"><p>No albums match “${escapeHtml(albumQ)}”.</p></div>`;
    el.querySelectorAll('.album-card[data-album]').forEach(node => {
      const a = albums.find(x => x.name === node.dataset.album);
      node.addEventListener('click', e => {
        if (e.target.closest('.album-play')) { e.stopPropagation(); playCollection(a.songs, false); return; }
        openView('album', a.name);
      });
      node.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target === node) { e.preventDefault(); node.click(); } });
    });
  }

""" + s[_b:]
# no Album / Single tabs, no album filter button
rep("    if (currentPage === 3 && !view.album) return { items: ALBUM_TABS, active: albumTab, set: k => { albumTab = k; renderAlbums(); } };\n", "")
rep("    if (currentPage === 3) return albumTab === 'single' ? 'Search singles' : 'Search albums';", "    if (currentPage === 3) return 'Search albums';")
rep("groupAlbums().filter(a => albumKindOf(a) === 'album' && has(a.name))", "groupAlbums().filter(a => has(a.name))")
rep("  bindFilterFan($('ssFilterA'), ALBUM_TABS.map(x => x[0]), () => albumTab, k => subTabGo(k));         /* Albums: Album / Single */\n", "")
_m = _re65.search(r'[ \t]*<button class="ss-filter" id="ssFilterA" .*?</button>[ \t]*\n?', s, _re65.S)
assert _m, 'ssFilterA button markup not found'
s = s[:_m.start()] + s[_m.end():]

# (d) Artist cards: no round (+) button
rep("""              <button class="album-queue" type="button" aria-label="Queue ${escapeHtml(c.name)}">${ICON.plus}</button>\n""", "")
rep("        if (e.target.closest('.album-queue')) { e.stopPropagation(); queueAll(c.songs); return; }\n", "")
