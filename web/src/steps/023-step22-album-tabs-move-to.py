# 22 ── albums: tabs All / Movie / Artist / Single, long-press "Move to" (stored as albumKind in user.json)
rep("    favorites: [], playlists: [], recents: [],\n    settings:", "    favorites: [], playlists: [], recents: [], albumKind: {},\n    settings:")
rep("    if (o.settings && typeof o.settings === 'object') Object.assign(store.settings, o.settings);\n  }", """    if (o.settings && typeof o.settings === 'object') Object.assign(store.settings, o.settings);
    if (o.albumKind && typeof o.albumKind === 'object') {
      const ak = {}; Object.keys(o.albumKind).forEach(k => { const v = o.albumKind[k]; if (v === 'album' || v === 'movie' || v === 'artist') ak[k] = 'album'; else if (v === 'single') ak[k] = 'single'; });
      store.albumKind = ak;
    }
  }""")
a = s.index("  function renderAlbums() {"); b = s.index("  /* ----- ARTISTS ----- */")
AL_NEW = r"""  const ALBUM_TABS = [['album', 'Album'], ['single', 'Single']];
  const ALBUM_LBL = { album: 'Album', single: 'Single' };
  let albumTab = 'album', albumHold = 0, albumQ = '';
  const noAlbumName = n => !String(n || '').trim() || /^unknown album$/i.test(String(n).trim());
  const albumMD = a => { const x = a.songs.find(z => String(z.musicDirector || '').trim()); return x ? String(x.musicDirector).trim() : ''; };
  function albumKindOf(a) {                         /* user choice first, then the rule: 2+ tracks = Album, 1 track or no album tag = Single */
    const o = store.albumKind && store.albumKind[a.name];
    if (o === 'album' || o === 'single') return o;
    return (noAlbumName(a.name) || a.songs.length < 2) ? 'single' : 'album';
  }
  function albumBuckets() {
    const b = { cards: [], singles: [], moved: [] };
    groupAlbums().forEach(a => {
      let k = albumKindOf(a); if (noAlbumName(a.name)) k = 'single';
      if (k === 'single') {
        b.singles.push(...a.songs);
        if (store.albumKind && store.albumKind[a.name] === 'single' && a.songs.length > 1) b.moved.push(a);
      } else b.cards.push(a);
    });
    b.singles.sort((x, y) => String(x.title).localeCompare(String(y.title)));
    return b;
  }
  /* Artist tab: one collection per singer and per music director, holding all of that person's tracks */
  let _pcV = -1, _pcVal = null;
  function personCollections() {
    if (_pcV === songsVer && _pcVal) return _pcVal;
    const map = new Map();
    allSongs.forEach(sg => {
      [['singer', artistsOnly(sg)], ['music', splitNames(sg.musicDirector)], ['lyricist', splitNames(sg.lyricist)]].forEach(([role, names]) => names.forEach(n => {
        const k = akey(n); if (!k) return;
        let c = map.get(k);
        if (!c) { c = { key: k, name: n.trim(), roles: new Set(), songs: [], seen: new Set(), cover: sg.art }; map.set(k, c); }
        c.roles.add(role);
        if (!c.seen.has(sg.id)) { c.seen.add(sg.id); c.songs.push(sg); }
      }));
    });
    _pcV = songsVer; return (_pcVal = [...map.values()].sort((x, y) => x.name.localeCompare(y.name)));
  }
  const personRoles = c => [c.roles.has('singer') ? 'Singer' : '', c.roles.has('lyricist') ? 'Lyricist' : '', c.roles.has('music') ? 'Music director' : ''].filter(Boolean).join(' · ');
  function openAlbumMove(a) {
    const cur = albumKindOf(a), ov = store.albumKind && store.albumKind[a.name];
    const set = k => {
      if (!store.albumKind) store.albumKind = {};
      if (k) store.albumKind[a.name] = k; else delete store.albumKind[a.name];
      persistSoon(); closeSheet(); renderAlbums();
      showToast(k ? `Moved “${a.name}” to ${ALBUM_LBL[k]}` : `“${a.name}” is sorted automatically`);
    };
    openSheet(`<div><h3 id="sheetTitle">Move to</h3><p class="sheet-sub ellipsis">${escapeHtml(a.name)}</p></div>`,
      ['album', 'single'].map(k => `<button class="sheet-action" data-k="${k}" type="button">${ICON.note}<span>${ALBUM_LBL[k]}</span><em>${cur === k ? '✓' : ''}</em></button>`).join('') +
      (ov ? `<button class="sheet-action" data-k="auto" type="button">${ICON.note}<span>Automatic</span></button>` : ''),
      body => body.querySelectorAll('[data-k]').forEach(btn => btn.addEventListener('click', () => set(btn.dataset.k === 'auto' ? null : btn.dataset.k))));
  }
  function openMovedAlbums(list) {                  /* albums the user pushed into Single: tap one to sort it automatically again */
    openSheet(`<div><h3 id="sheetTitle">Moved by you</h3><p class="sheet-sub">Tap an album to sort it automatically again</p></div>`,
      list.map(a => `<button class="sheet-action" data-n="${escapeHtml(a.name)}" type="button">${ICON.note}<span>${escapeHtml(a.name)}</span><em class="gap-sub">${plural(a.songs.length, 'track')}</em></button>`).join(''),
      body => body.querySelectorAll('[data-n]').forEach(btn => btn.addEventListener('click', () => {
        if (store.albumKind) delete store.albumKind[btn.dataset.n];
        persistSoon(); closeSheet(); renderAlbums(); buzz(8);
      })));
  }
  function renderAlbums() {
    const el = $('albumList');
    const albums = groupAlbums();
    const sel = view.album ? albums.find(a => a.name === view.album) : null;
    if (view.album && !sel) view.album = null;
    if (sel) {
      renderDetail(el, { back: 'Albums', onBack: () => openView('album', null), cover: sel.cover, title: sel.name, sub: sel.artist,
        meta: `${plural(sel.songs.length, 'song')} · ${totalMin(sel.songs)}`, songs: sel.songs, numbered: true,
        extra: libStore ? `<button class="btn-pill icon danger" id="albManage" type="button" aria-label="Remove album">${ICON.trash}</button>` : '',
        bindExtra: root => { const b = root.querySelector('#albManage'); if (b) b.onclick = () => openAlbumManage(sel); } });
      return;
    }
    if (!albums.length) { el.innerHTML = `<div class="empty"><h2>No albums</h2><p>Your library is empty.</p></div>`; return; }
    const bk = albumBuckets(), tab = albumTab;
    const aq = String(albumQ || '').toLowerCase().trim(), hit = x => !aq || String(x || '').toLowerCase().includes(aq);
    const cardList = bk.cards.filter(a => hit(a.name) || hit(albumMD(a)) || hit(a.artist));
    const singleList = bk.singles.filter(sg => hit(sg.title) || hit(sg.artist) || hit(sg.album));
    const curAlbum = playlist[idx] ? playlist[idx].album : null;
    const cards = list => list.length ? `<div class="album-grid">${list.map(a => `
        <div class="album-card${a.name === curAlbum && isPlaying ? ' playing' : ''}" data-album="${escapeHtml(a.name)}" role="button" tabindex="0">
          <div class="album-cover" style="background-image:url('${a.cover}')">
            <div class="album-acts">
              <button class="album-queue" type="button" aria-label="Queue ${escapeHtml(a.name)}">${ICON.plus}</button>
              <button class="album-play" type="button" aria-label="Play ${escapeHtml(a.name)}">${ICON.play}</button>
            </div>
          </div>
          <div class="album-name">${escapeHtml(a.name)}</div>
          <div class="album-sub">${escapeHtml(albumMD(a) || a.artist)} · ${plural(a.songs.length, 'track')}</div>
        </div>`).join('')}</div>` : '';
    const emptyTab = t => `<div class="empty" style="padding:1.5rem 0"><p>No ${t} yet.</p></div>`;
    const moved = bk.moved.length ? `<div class="action-row af-actions"><button class="btn-pill" type="button" data-moved>Moved by you · ${bk.moved.length}</button></div>` : '';
    let body = '';
    const none = t => aq ? `<div class="empty" style="padding:1.5rem 0"><p>No ${t} match “${escapeHtml(albumQ)}”.</p></div>` : emptyTab(t);
    if (tab === 'single') body = moved + (singleList.length ? `<div class="song-list">${songRowsHTML(singleList)}</div>` : none('singles'));
    else body = cards(cardList) || none('albums');
    el.innerHTML = body;
    const mv = el.querySelector('[data-moved]'); if (mv) mv.addEventListener('click', () => { buzz(8); openMovedAlbums(bk.moved); });
    el.querySelectorAll('.album-card[data-album]').forEach(node => {
      const a = albums.find(x => x.name === node.dataset.album);
      node.addEventListener('click', e => {
        if (Date.now() < albumHold) { e.preventDefault(); return; }
        if (e.target.closest('.album-queue')) { e.stopPropagation(); queueAll(a.songs); return; }
        if (e.target.closest('.album-play')) { e.stopPropagation(); playCollection(a.songs, false); return; }
        openView('album', a.name);
      });
      node.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target === node) { e.preventDefault(); node.click(); } });
      let timer = null, sx = 0, sy = 0;
      const stop = () => { clearTimeout(timer); timer = null; };
      node.addEventListener('pointerdown', e => {
        if (e.target.closest('.album-acts') || (e.button !== undefined && e.button > 0)) return;
        sx = e.clientX; sy = e.clientY; stop();
        timer = setTimeout(() => { timer = null; albumHold = Date.now() + 900; buzz(20); openAlbumMove(a); }, HOLD_MS);
      });
      node.addEventListener('pointermove', e => { if (timer && (Math.abs(e.clientX - sx) > 10 || Math.abs(e.clientY - sy) > 10)) stop(); });
      ['pointerup', 'pointercancel', 'pointerleave'].forEach(ev => node.addEventListener(ev, stop));
      node.addEventListener('contextmenu', e => e.preventDefault());
    });
    if (el.querySelector('.song-list')) { bindSongs(el, sg => playCollection(singleList, false, sg)); mountVirtualLists(el); }
  }

"""
s = s[:a] + AL_NEW + s[b:]
rep("</head>", """<style id="yo-lyric-css">
  .lyrics-view .lyrics-scroll-area p.ly-line .ly-w { transition: opacity .25s ease; }
  .lyrics-view .lyrics-scroll-area p.ly-line.ly-active .ly-w { opacity: .42; }
  .lyrics-view .lyrics-scroll-area p.ly-line.ly-active .ly-w.on { opacity: 1; }
  .lyrics-view .lyrics-scroll-area p.ly-line.ly-plain { opacity: 1; transform: none; cursor: default; }
  .tinfo-lyr .tly { margin: 0; }
  .tinfo-lyr .tly-l { font: 600 .98rem/1.5 Inter, system-ui, sans-serif; color: var(--d-text); overflow-wrap: anywhere; padding: .08rem 0; }
  .tinfo-lyr .tly-more { font: 800 1rem/1.2 Inter, system-ui, sans-serif; color: var(--d-text-sub); padding-top: .15rem; }
  .tinfo-lyr .tly-none { font: 600 .9rem/1.4 Inter, system-ui, sans-serif; color: var(--d-text-sub); }
  .album-tabs { margin: 0 0 .85rem; }
  .album-tabs button { padding: .5rem 0; }
  .album-sec { margin: 1.1rem .25rem .5rem; font-size: .8rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; color: var(--d-text-sub); }
</style>
</head>""")
