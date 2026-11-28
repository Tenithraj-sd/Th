# 19 ── artist filter: filter by singer / lyricist / music director, plus "add this list to queue / playlist"
rep("const artistFilter = { sel: new Set(), open: false, cleared: false, any: false };", "const artistFilter = { key: null, role: 'artist', pick: 'all', q: '' };")
rep("  function applyArtistFilter(key) {\n    closePlayer();\n    artistFilter.sel = new Set([key]); artistFilter.open = true; artistFilter.cleared = false; artistFilter.any = false;", "  function applyArtistFilter(key, role) {\n    closePlayer();\n    const known = role === 'singer' || role === 'lyricist' || role === 'music';\n    artistFilter.key = key; artistFilter.role = known ? role : 'artist'; artistFilter.pick = known ? role : 'all';")
a = s.index("  function artistFilterHTML() {"); b = s.index("  function renderArtists() {")
AF_NEW = r"""  const AF_ROLES = [['singer', 'Singer'], ['lyricist', 'Lyricist'], ['music', 'Music director']];
  const AF_TABS = [['artist', 'All']].concat(AF_ROLES);     /* Artists page tabs: Artist (cards) / Singer / Lyricist / Music director (name lists) */
  const AF_NOUN = { artist: 'artist', singer: 'singer', lyricist: 'lyricist', music: 'music director' };
  const AF_PL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="6" x2="16" y2="6"/><line x1="4" y1="12" x2="16" y2="12"/><line x1="4" y1="18" x2="10" y2="18"/><line x1="18" y1="14" x2="18" y2="22"/><line x1="14" y1="18" x2="22" y2="18"/></svg>';
  function namesByRole(s, role) {                  /* who is credited on this song in the chosen role */
    const c = s._ar || (s._ar = { singer: artistsOnly(s), lyricist: splitNames(s.lyricist), music: splitNames(s.musicDirector) });
    return c[role] || [];
  }
  let _afV = -1, _afIdx = null;
  function afIndex() {                             /* role -> Map(key -> {key, name, cover, songs[], ids}) , rebuilt only when the library changes */
    if (_afV === songsVer && _afIdx) return _afIdx;
    const idx = { singer: new Map(), lyricist: new Map(), music: new Map() };
    allSongs.forEach(sg => AF_ROLES.forEach(([role]) => {
      const seen = new Set();
      namesByRole(sg, role).forEach(n => {
        const k = akey(n); if (!k || seen.has(k)) return; seen.add(k);
        let e = idx[role].get(k);
        if (!e) { e = { key: k, name: n.trim(), cover: '', songs: [], ids: new Set() }; idx[role].set(k, e); }
        e.songs.push(sg); e.ids.add(sg.id); if (!e.cover && sg.art) e.cover = sg.art;
      });
    }));
    _afV = songsVer; return (_afIdx = idx);
  }
  const namesForRole = role => [...afIndex()[role].values()].sort((x, y) => x.name.localeCompare(y.name));
  const afRolesOf = key => AF_ROLES.filter(r => afIndex()[r[0]].has(key));
  const afRoleName = r => (AF_ROLES.find(x => x[0] === r) || ['', ''])[1];
  function afSongs(key, pick) {                    /* one role, or every role of that person together */
    const idx = afIndex();
    if (pick !== 'all' && idx[pick] && idx[pick].has(key)) return idx[pick].get(key).songs;
    const rs = afRolesOf(key).map(r => idx[r[0]].get(key));
    return allSongs.filter(sg => rs.some(e => e.ids.has(sg.id)));
  }
  function artistPageHTML() {
    const f = artistFilter;
    if (f.key) return artistResultsHTML();
    return artistCardsHTML();
  }
  function afCardList() {                          /* the cards of the chosen filter: All = every person, else the names of that role */
    const f = artistFilter;
    return f.role === 'artist' ? personCollections().map(c => ({ key: c.key, name: c.name, cover: c.cover, songs: c.songs, sub: personRoles(c) }))
      : namesForRole(f.role).map(e => ({ key: e.key, name: e.name, cover: e.cover, songs: e.songs, sub: afRoleName(f.role) }));
  }
  function artistCardsHTML() {                      /* Artist tab: one card per singer / music director (moved here from the Albums page) */
    const list = afCardList();
    if (!list.length) return `<div class="empty" style="padding:1.5rem 0"><p>No ${AF_NOUN[artistFilter.role]} names found in your songs.</p></div>`;
    return `<div class="album-grid">${list.map(c => `
        <div class="album-card" data-person="${escapeHtml(c.key)}" data-n="${escapeHtml(c.name.toLowerCase())}" role="button" tabindex="0">
          <div class="album-cover" style="background-image:url('${c.cover}')">
            <div class="album-acts">
              <button class="album-queue" type="button" aria-label="Queue ${escapeHtml(c.name)}">${ICON.plus}</button>
              <button class="album-play" type="button" aria-label="Play ${escapeHtml(c.name)}">${ICON.play}</button>
            </div>
          </div>
          <div class="album-name">${escapeHtml(c.name)}</div>
          <div class="album-sub">${escapeHtml(c.sub)} · ${plural(c.songs.length, 'track')}</div>
        </div>`).join('')}</div><p class="af-hint" id="afNone" hidden>No match</p>`;
  }
  function artistResultsHTML() {
    const f = artistFilter, idx = afIndex(), roles = afRolesOf(f.key);
    if (!roles.length) { f.key = null; return artistPageHTML(); }
    if (f.pick !== 'all' && !roles.some(r => r[0] === f.pick)) f.pick = 'all';
    afMatches = afSongs(f.key, f.pick);
    const first = idx[(roles.find(r => r[0] === f.role) || roles[0])[0]].get(f.key);
    const sw = roles.length > 1 ? `<div class="af-seg af-pick" role="tablist" aria-label="Role">${[['all', 'All', afSongs(f.key, 'all').length]].concat(roles.map(r => [r[0], r[1], idx[r[0]].get(f.key).songs.length])).map(r => `<button type="button" role="tab" data-af-pick="${r[0]}" aria-selected="${f.pick === r[0]}" class="${f.pick === r[0] ? 'on' : ''}">${r[1]}<small>${r[2]}</small></button>`).join('')}</div>` : '';
    const acts = afMatches.length ? `<div class="action-row af-actions">
        <button class="btn-pill primary" type="button" data-af-play>${ICON.play}Play this</button>
        <button class="btn-pill" type="button" data-af-queue>${ICON.plus}Queue this</button>
      </div>` : '';
    return `<div class="detail">
        <button class="back-btn" id="afBack" type="button" aria-label="Back to ${AF_NOUN[f.role]}s">${ICON.back}</button>
        <div class="detail-hero">
          <div class="detail-cover round"${first.cover ? ` style="background-image:url('${first.cover}')"` : ''}></div>
          <div class="detail-meta"><h2>${escapeHtml(first.name)}</h2><p>${escapeHtml(roles.map(r => r[1]).join(' · '))}</p><p class="muted">${plural(afMatches.length, 'song')}</p></div>
        </div>
        ${sw}${acts}
        <div class="song-list">${afMatches.length ? songRowsHTML(afMatches) : `<div class="empty" style="padding:1.5rem 0"><p>No songs here.</p></div>`}</div>
      </div>`;
  }
  function openPlaylistPickerMany(songs) {         /* add a whole list (the filter result) to a playlist */
    const ids = songs.filter(playable).map(x => x.id);
    if (!ids.length) { showToast('These songs are missing from your phone'); return; }
    const addTo = p => {
      const have = new Set(p.songs), add = ids.filter(id => !have.has(id));
      if (!add.length) { showToast('All of them are already in the playlist'); return; }
      p.songs.push(...add); persistSoon();
      showToast(`Added ${plural(add.length, 'song')} to “${p.name}”`); renderTab(currentPage);
    };
    const rows = store.playlists.map(p => {
      const n = ids.filter(id => p.songs.includes(id)).length;
      return `<button class="sheet-action" data-pl="${escapeHtml(p.id)}" type="button">${ICON.note}<span>${escapeHtml(p.name)}</span><em>${n === ids.length ? '✓' : n ? n + '/' + ids.length : ''}</em></button>`;
    }).join('');
    openSheet(`<div><h3 id="sheetTitle">Add to playlist</h3><p class="sheet-sub">${plural(ids.length, 'song')}</p></div>`,
      `<button class="sheet-action" data-new type="button">${ICON.plus}<span>New playlist</span></button>${rows}`,
      body => {
        body.querySelector('[data-new]').onclick = () => promptName('New playlist', '', 'Create', name => {
          const p = createPlaylist(name, ids); showToast(`Added ${plural(ids.length, 'song')} to “${p.name}”`); renderTab(currentPage);
        });
        body.querySelectorAll('[data-pl]').forEach(b => b.onclick = () => {
          const p = store.playlists.find(x => x.id === b.dataset.pl); if (!p) return;
          closeSheet(); addTo(p);
        });
      });
  }
  function bindArtistFilter(el) {
    const f = artistFilter;
    el.querySelectorAll('[data-af-role]').forEach(b => b.addEventListener('click', () => {
      if (f.role === b.dataset.afRole) return;
      f.role = b.dataset.afRole; f.q = ''; renderArtists(); buzz(6);
    }));
    el.querySelectorAll('[data-af-pick]').forEach(b => b.addEventListener('click', () => {
      if (f.pick === b.dataset.afPick) return;
      f.pick = b.dataset.afPick; renderArtists(); buzz(6);
    }));
    applyArtistQ();                                  /* the popup search above the tabs filters these rows */
    el.querySelectorAll('.af-name').forEach(r => {
      r.addEventListener('click', () => { f.key = r.dataset.k; f.pick = f.role === 'artist' ? 'all' : f.role; renderArtists(); buzz(8); });
      r.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target === r) { e.preventDefault(); r.click(); } });
    });
    el.querySelectorAll('.album-card[data-person]').forEach(node => {      /* Artist tab cards: tap = that person's page here; + queues, play plays */
      const c = afCardList().find(x => x.key === node.dataset.person); if (!c) return;
      node.addEventListener('click', e => {
        if (e.target.closest('.album-queue')) { e.stopPropagation(); queueAll(c.songs); return; }
        if (e.target.closest('.album-play')) { e.stopPropagation(); playCollection(c.songs, false); return; }
        f.key = c.key; f.pick = f.role === 'artist' ? 'all' : f.role; renderArtists(); buzz(8);
      });
      node.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target === node) { e.preventDefault(); node.click(); } });
    });
    const back = el.querySelector('#afBack');
    if (back) back.addEventListener('click', () => { f.key = null; renderArtists(); buzz(6); });
    const ap = el.querySelector('[data-af-play]');
    if (ap) ap.addEventListener('click', () => { buzz(8); playCollection(afMatches, false); });
    const aq = el.querySelector('[data-af-queue]');
    if (aq) aq.addEventListener('click', () => { buzz(8); queueAll(afMatches); });
    if (f.key) { bindSongs(el, s => playCollection(afMatches, false, s)); mountVirtualLists(el); }
  }
"""
s = s[:a] + AF_NEW + s[b:]
rep("    el.innerHTML = `${artistFilterHTML()}", "    el.innerHTML = artistPageHTML();\n    const _old = `${artistFilterHTML()}")
a2 = s.index("    const _old = `${artistFilterHTML()}"); b2 = s.index("    bindArtistFilter(el);", a2)
s = s[:a2] + s[b2:]
a2 = s.index("    el.querySelectorAll('.artist-row').forEach(node => {\n      node.addEventListener('click', () => openView('artist', node.dataset.artist));"); b2 = s.index("  /* ----- PLAYLISTS ----- */", a2)
s = s[:a2] + "  }\n\n" + s[b2:]
rep("</head>", """<style id="yo-nav-css">
  .af-roles { margin: 0 0 .85rem; }
  .af-roles button { white-space: nowrap; padding: .6rem .3rem; font-size: .78rem; }
  .af-pick { margin: 0 0 .85rem; }
  .af-pick button { white-space: nowrap; padding: .5rem .3rem; font-size: .76rem; }
  .af-pick button small { margin-left: .3rem; font-size: .66rem; font-weight: 700; opacity: .7; }
  .artist-row[hidden], .af-hint[hidden] { display: none; }
  .af-hint { text-align: center; color: var(--d-text-sub); font-size: .85rem; margin: 1rem 0; }
  .af-actions { margin: 0 0 .6rem; flex-wrap: wrap; }
  /* selected tab: solid, high-contrast pill (white on dark theme, dark ink on light theme) */
  .af-seg button { color: var(--d-text-sub); }
  .af-seg button.on { background: var(--yo-ink); color: var(--yo-on); font-weight: 800; box-shadow: 0 2px 8px rgba(0,0,0,.28); }
  /* album card: Queue + Play buttons */
  .album-acts { position: absolute; right: .5rem; bottom: .5rem; display: flex; gap: .4rem; align-items: center; }
  .album-acts .album-play { position: static; right: auto; bottom: auto; }
  .album-queue { width: 2.4rem; height: 2.4rem; border-radius: 50%; display: flex; align-items: center; justify-content: center; border: 1px solid rgba(255,255,255,.35); background: rgba(0,0,0,.6); color: #fff; }
  .album-queue svg { width: 1.1rem; height: 1.1rem; }
  .album-queue:active { transform: scale(.92); }
  .af-chip .af-r { font-style: normal; font-size: .6rem; font-weight: 800; letter-spacing: .05em; text-transform: uppercase; opacity: .6; margin-right: .4rem; }
  .af-search { padding: .15rem .25rem .5rem; }
  .af-search input { width: 100%; box-sizing: border-box; padding: .8rem 1rem; border-radius: .85rem; border: 1px solid var(--d-border); background: var(--d-surface-2); color: var(--d-text); font: 600 1rem Inter, system-ui, sans-serif; outline: none; }
  .af-actions .btn-pill { font-size: .8rem; padding: .6rem .5rem; }
  .af-actions .btn-pill svg { width: 1.1rem; height: 1.1rem; }
</style>
</head>""")
