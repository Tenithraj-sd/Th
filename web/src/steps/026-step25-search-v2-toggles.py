# 25 ── search v2: Song / Album / Artist / Playlist toggles under the search bar (top bar and queue panel); no Format row in track details
rep("      row('format', 'Format', hasFmt ? escapeHtml(ext) : 'Unknown', !hasFmt),\n", "")
SEARCHJS = r"""  /* ===== search v2: Song / Album / Artist / Playlist ===== */
  const srchTab = { main: 'song', queue: 'song' };
  const SRCH_KEY = { album: 'albums', artist: 'artists', playlist: 'playlists' };
  function srchData(qs) {
    const q = String(qs || '').toLowerCase().trim();
    const has = x => String(x || '').toLowerCase().includes(q);
    const d = { albums: [], artists: [], playlists: [] };
    if (!q) return d;
    d.albums = groupAlbums().filter(a => albumKindOf(a) === 'album' && has(a.name)).map(a => ({ id: 'a:' + a.name, kind: 'Album', name: a.name, sub: a.artist || '', cover: a.cover, songs: a.songs, nav: { page: 3, kind: 'album', val: a.name } }));
    d.artists = personCollections().filter(c => has(c.name)).map(c => ({ id: 'r:' + c.key, kind: 'Artist', name: c.name, sub: personRoles(c), cover: c.cover, songs: c.songs, nav: { page: 2, kind: 'artist', person: c.key } }));
    if (store.playlists.length) {
      d.playlists = store.playlists.filter(p => has(p.name)).map(p => { const ss = plSongs(p); return { id: 'p:' + p.id, kind: 'Playlist', name: p.name, sub: '', cover: ss[0] ? ss[0].art : '', songs: ss, nav: { page: 1, kind: 'playlist', val: p.id } }; });
      if (has('favorites') || has('favourites')) { const fs = favSongs(); d.playlists.unshift({ id: 'p:fav', kind: 'Playlist', name: 'Favorites', sub: '', cover: fs[0] ? fs[0].art : '', songs: fs, nav: { page: 1, kind: 'playlist', val: 'fav' } }); }
    }
    return d;
  }
  function srchTabsHTML(nSongs, d, tab) {
    const tabs = [['song', 'Song', nSongs], ['album', 'Album', d.albums.length], ['artist', 'Artist', d.artists.length]];
    if (store.playlists.length) tabs.push(['playlist', 'Playlist', d.playlists.length]);
    return `<div class="srch-tabs" role="tablist" aria-label="Search in">${tabs.map(x => `<button type="button" role="tab" data-st="${x[0]}" aria-selected="${tab === x[0]}" class="${tab === x[0] ? 'on' : ''}">${x[1]}<small>${x[2]}</small></button>`).join('')}</div>`;
  }
  function srchBindTabs(root, ctx, rerender) {
    root.querySelectorAll('[data-st]').forEach(b => b.addEventListener('click', e => { e.stopPropagation(); if (srchTab[ctx] === b.dataset.st) return; srchTab[ctx] = b.dataset.st; buzz(6); rerender(); }));
  }
  function collRowHTML(c) {
    return `<div class="search-result coll-row" data-cid="${escapeHtml(c.id)}" role="button" tabindex="0">
        <img class="search-result-thumb" src="${c.cover || PLACEHOLDER_ART}" alt="" draggable="false">
        <div class="search-result-info"><h4>${escapeHtml(c.name)}</h4><p>${c.kind}${c.sub ? ' · ' + escapeHtml(c.sub) : ''} · ${plural(c.songs.length, 'song')}</p>
          <div class="coll-btns"><button type="button" data-cplay>${ICON.play}Play this</button><button type="button" data-cq>${ICON.plus}Queue this</button></div></div></div>`;
  }
  function openCollection(c) {                      /* top search: tap the row -> open that album / artist album / playlist */
    const n = c.nav; if (!n) return;
    searchInput.value = ''; searchQuery = ''; searchClear.classList.remove('show');
    hideSearchBar();
    if (n.person) { artistFilter.role = 'artist'; artistFilter.key = n.person; artistFilter.pick = 'all'; view.artist = null; closeSubSearch(true); updateUI(2, true); buzz(8); return; }
    view[n.kind] = n.val; updateUI(n.page, true); buzz(8);
  }
  function collBind(root, list, ctx) {              /* ctx: 'main' top search | 'add' queue add (+) | 'play' queue search */
    root.querySelectorAll('.coll-row').forEach(row => {
      const c = list.find(x => x.id === row.dataset.cid); if (!c) return;
      const play = () => { buzz(10); if (ctx === 'main') hideSearchResults(); else setAddBarOpen(false); playCollection(c.songs, false); };
      const queue = () => { buzz(8); queueAll(c.songs); if (ctx !== 'main') renderQueueContent(); };
      row.querySelector('[data-cplay]').addEventListener('click', e => { e.stopPropagation(); play(); });
      row.querySelector('[data-cq]').addEventListener('click', e => { e.stopPropagation(); queue(); });
      row.addEventListener('click', e => { if (e.target.closest('button')) return; if (ctx === 'main') openCollection(c); else if (ctx === 'add') queue(); else play(); });
    });
  }
  function searchSongRowHTML(s) {                   /* art + title + "add to queue (play next)" icon; tap the row = play */
    const pos = playlist.indexOf(s);
    return `<div class="search-result" data-title="${escapeHtml(s.id)}">
        <img class="search-result-thumb" src="${s.art}" alt="" draggable="false">
        <div class="search-result-info"><h4>${escapeHtml(s.title)}</h4><p>${escapeHtml(s.artist)}${pos >= 0 ? ' · in queue #' + (pos + 1) : ''}</p></div>
        ${pos >= 0 ? `<div class="search-result-action in-queue"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg></div>`
          : `<button class="search-result-action add" data-add="${escapeHtml(s.id)}" type="button" aria-label="Add to queue, play next" title="Play next">${AF_PL}</button>`}
      </div>`;
  }
  function renderSearchResults() {
    const q = searchQuery.toLowerCase().trim();
    if (!q && !songFilter.ents.length) { hideSearchResults(); return; }
    const useTabs = !!q && !songFilter.ents.length;
    const songsAll = sfApply(q ? searchSongs(q, 1000) : allSongs); sfLast = songsAll;
    const d = useTabs ? srchData(searchQuery) : null, tab = useTabs ? srchTab.main : 'song';
    const none = `<div class="search-empty">No ${tab === 'song' ? 'songs' : tab + 's'} match ${q ? '"' + escapeHtml(searchQuery) + '"' : 'this filter'}</div>`;
    let html = sfHeadHTML(songsAll) + (useTabs ? srchTabsHTML(songsAll.length, d, tab) : '');
    const list = tab === 'song' ? null : d[SRCH_KEY[tab]];
    if (tab === 'song') { const rows = songsAll.slice(0, 300); html += rows.length ? rows.map(searchSongRowHTML).join('') : none; }
    else html += list.length ? list.map(collRowHTML).join('') : none;
    searchResults.innerHTML = html;
    searchResults.classList.add('show');
    sfBindHead(songsAll);
    if (useTabs) srchBindTabs(searchResults, 'main', renderSearchResults);
    if (list) collBind(searchResults, list, 'main');
    searchResults.querySelectorAll('.search-result:not(.coll-row)').forEach(el => {
      const id = el.dataset.title;
      el.addEventListener('click', e => {
        if (e.target.closest('.search-result-action.add')) return;
        const s = allSongs.find(x => x.id === id); if (s) playSong(s);
      });
    });
    searchResults.querySelectorAll('[data-add]').forEach(btn => btn.addEventListener('click', e => {
      e.stopPropagation();
      const s = allSongs.find(x => x.id === btn.dataset.add); if (!s) return;
      addNextFromLibrary(s.id);                     /* goes right after the current track */
      const pos = playlist.indexOf(s); if (pos < 0) return;
      const row = btn.closest('.search-result'), info = row && row.querySelector('.search-result-info p');
      if (info) info.textContent = `${s.artist} · in queue #${pos + 1}`;
      const act = document.createElement('div'); act.className = 'search-result-action in-queue';
      act.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>';
      btn.replaceWith(act);
    }));
  }
  function bindArtistFilter(el) {"""
rep("  function bindArtistFilter(el) {", SEARCHJS)
# drop the old top-search renderer (replaced above)
b = s.index("  function hideSearchResults() {"); a0 = s.rindex("  function renderSearchResults() {", 0, b)
assert s.count("  function renderSearchResults() {") == 2
s = s[:a0] + s[b:]
# queue panel (player + / queue search): same toggles and rows
a = s.index("    const matches = s => s.title.toLowerCase().includes(q) || s.artist.toLowerCase().includes(q) || s.album.toLowerCase().includes(q);\n    if (queueSearchMode === 'play') {")
b = s.index("  /* QUEUE GESTURES */")
s = s[:a] + r"""    const matches = s => s.title.toLowerCase().includes(q) || s.artist.toLowerCase().includes(q) || s.album.toLowerCase().includes(q);
    const mode = queueSearchMode === 'play' ? 'play' : 'add', d = srchData(queueSearchQuery), tab = srchTab.queue;
    const found = searchSongs(queueSearchQuery, 200);
    const libMatches = mode === 'play' ? found : found.filter(s => !playlist.includes(s));
    const queueMatches = mode === 'play' ? [] : playlist.map((s, i) => ({ s, i })).filter(({ s }) => matches(s));
    const none = `<div class="queue-empty">No ${tab === 'song' ? 'songs' : tab + 's'} match "${escapeHtml(queueSearchQuery)}"</div>`;
    let html = srchTabsHTML(mode === 'play' ? found.length : libMatches.length + queueMatches.length, d, tab);
    const list = tab === 'song' ? null : d[SRCH_KEY[tab]];
    if (tab === 'song') {
      if (!libMatches.length && !queueMatches.length) html += none;
      else if (mode === 'play') html += `<div class="queue-section-label">Play now <span>${libMatches.length}</span></div>` + libMatches.map(libPlayRowHTML).join('');
      else {
        if (libMatches.length) html += `<div class="queue-section-label">Add to Queue <span>${libMatches.length}</span></div>` + libMatches.map(s => libAddRowHTML(s)).join('');
        if (queueMatches.length) html += `<div class="queue-section-label">In Queue <span>${queueMatches.length}</span></div>` + queueMatches.map(({ s, i }) => queueRowHTML(s, i)).join('');
      }
    } else html += list.length ? list.map(collRowHTML).join('') : none;
    queueList.innerHTML = html;
    bindQueueInteractions();
    srchBindTabs(queueList, 'queue', renderQueueContent);
    if (list) collBind(queueList, list, mode);
  }

""" + s[b:]
rep("</head>", """<style id="yo-p38d-css">
  /* unselected tabs: light grey */
  .af-seg button:not(.on) { background: rgba(150,150,165,.24); }
  /* search toggles: Song / Album / Artist / Playlist */
  .srch-tabs { display: flex; gap: .3rem; padding: .15rem 0 .5rem; }
  .search-results .srch-tabs { position: sticky; top: 0; z-index: 2; background: var(--d-surface-2); }
  .srch-tabs button { flex: 1; padding: .45rem .15rem; border-radius: 9999px; font: 700 .74rem Inter, system-ui, sans-serif; white-space: nowrap; color: var(--d-text-sub); background: rgba(150,150,165,.24); }
  .srch-tabs button.on { background: var(--yo-ink); color: var(--yo-on); font-weight: 800; }
  .srch-tabs button small { margin-left: .3rem; font-size: .62rem; font-weight: 700; opacity: .7; }
  .search-result-action svg { width: 1.05rem; height: 1.05rem; }
  .coll-row { cursor: pointer; align-items: flex-start; }
  .coll-row .search-result-info { min-width: 0; }
  .coll-btns { display: flex; gap: .4rem; margin-top: .45rem; flex-wrap: wrap; }
  .coll-btns button { display: inline-flex; align-items: center; gap: .3rem; padding: .38rem .75rem; border-radius: 9999px; font: 700 .72rem Inter, system-ui, sans-serif; background: var(--d-surface-3); color: var(--d-text); border: 1px solid var(--d-border); }
  .coll-btns button[data-cplay] { background: var(--yo-ink); color: var(--yo-on); border-color: transparent; }
  .coll-btns svg { width: .8rem; height: .8rem; }
</style>
</head>""")
