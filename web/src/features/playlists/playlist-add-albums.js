  /* ===== step 82: add whole ALBUMS to a playlist =====
     (a) Playlist page > "+" button now has two tabs, Songs and Albums (window.__plAddTab). The Albums tab lists the library's albums
         (unknown / blank album names left out), filtered by the same search box (album, artist, music director). The + on a row adds every
         playable track of the album that is not in the playlist yet (album order; for Favorites the first track ends up first); the button turns
         into a tick when the whole album is in, and a row says how many tracks were already there.
     (b) Albums page: the album detail has an "Add to playlist" button next to Play / Queue (opens the normal Add to playlist sheet for the whole album).
         Step 83: the + on every album card was removed on request. */
  const PA_ALB_MAX = 80;
  const ALB_ADD_ICON = '<svg viewBox="0 0 24 24"><line x1="4" y1="6" x2="14" y2="6"/><line x1="4" y1="12" x2="14" y2="12"/><line x1="4" y1="18" x2="10" y2="18"/><line x1="18" y1="13" x2="18" y2="21"/><line x1="14" y1="17" x2="22" y2="17"/></svg>';
  window.__plAddTab = 'songs';
  const paPlayable = a => a.songs.filter(s => s && !s.missing);
  function paAlbumsFor(q) {
    const n = String(q || '').toLowerCase().trim(), hit = x => !n || String(x || '').toLowerCase().includes(n);
    return groupAlbums().filter(a => !noAlbumName(a.name) && paPlayable(a).length && (hit(a.name) || hit(a.artist) || hit(albumMD(a))) && pfAlbumOk(a))
      .sort((x, y) => String(x.name).localeCompare(String(y.name), undefined, { sensitivity: 'base' }));
  }
  function paAlbumSub(a, t) {
    const ids = paPlayable(a).map(s => s.id), have = ids.filter(id => t.has(id)).length;
    return escapeHtml(albumMD(a) || a.artist) + ' · ' + plural(ids.length, 'track') + (have === ids.length ? ' · all added' : have ? ' · ' + have + ' already added' : '');
  }
  function paAlbumRowHTML(a, t) {
    const ids = paPlayable(a).map(s => s.id), on = ids.every(id => t.has(id));
    return `<div class="pa-row pa-alb" data-album="${escapeHtml(a.name)}"><div class="song-thumb" style="background-image:url('${a.cover}')"></div>
      <div class="song-info"><div class="song-title">${escapeHtml(a.name)}</div><div class="song-sub">${paAlbumSub(a, t)}</div></div>
      <button class="pa-add${on ? ' on' : ''}" type="button" aria-label="${on ? 'Whole album is in ' : 'Add whole album to '}${escapeHtml(t.name)}">${on ? PA_TICK : PA_PLUS}</button></div>`;
  }
  const plAddFill0 = plAddFill;
  plAddFill = function (box, t) {
    const tab = window.__plAddTab === 'albums' ? 'albums' : 'songs', q = String(subQ || '').trim(), albs = paAlbumsFor(q);
    const head = `<div class="pa-tabs" role="tablist"><button type="button" role="tab" class="pa-tab${tab === 'songs' ? ' on' : ''}" aria-selected="${tab === 'songs'}" data-pa-tab="songs">Songs</button>`
      + `<button type="button" role="tab" class="pa-tab${tab === 'albums' ? ' on' : ''}" aria-selected="${tab === 'albums'}" data-pa-tab="albums">Albums<em>${albs.length}</em></button>`
      + `<button type="button" class="pa-filter${pfActive() ? ' on' : ''}" data-pa-filter aria-label="Filter by music director, singer, lyricist"><svg viewBox="0 0 24 24"><polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/></svg>Filter${pfActive() ? ' · ' + window.__pf.sel.length : ''}</button></div>`;
    const inp = $('ssInput'); if (inp) { inp.placeholder = tab === 'albums' ? 'Search albums to add' : 'Search your music to add'; inp.setAttribute('aria-label', inp.placeholder); }
    if (tab === 'songs') { plAddFill0(box, t); box.insertAdjacentHTML('afterbegin', head); return; }
    const list = albs.slice(0, PA_ALB_MAX);
    box.innerHTML = head + `<div class="pa-hint">${q ? plural(albs.length, 'album') + ' in your music' : 'Tap + to add every track of an album to “' + escapeHtml(t.name) + '”'}</div>`
      + (list.length ? list.map(a => paAlbumRowHTML(a, t)).join('') : '<div class="pa-none">No albums ' + (pfActive() ? 'for this filter<br><button type="button" data-pa-fclear>Clear filter</button>' : 'found') + '</div>')
      + (albs.length > PA_ALB_MAX ? `<div class="pa-hint">Showing the first ${PA_ALB_MAX} of ${albs.length}. Search to narrow it down.</div>` : '');
  };
  document.addEventListener('click', e => {                /* capture: runs before the Songs handler of step 69, which only knows song rows */
    const box = e.target.closest('#plAddBox'); if (!box) return;
    const tb = e.target.closest('[data-pa-tab]');
    if (tb) {
      e.stopPropagation(); const t = plAddTarget(); if (!t || t.id !== window.__plAdd) return;
      if (window.__plAddTab === tb.dataset.paTab) return;
      buzz(6); window.__plAddTab = tb.dataset.paTab; plAddFill(box, t); return;
    }
    const r = e.target.closest('.pa-alb'); if (!r) return;        /* tap anywhere on an album row: add the whole album, tap again: remove it */
    e.stopPropagation();
    const b = r.querySelector('.pa-add'), t = plAddTarget(); if (!b || !t || t.id !== window.__plAdd) return;
    const a = groupAlbums().find(x => x.name === r.dataset.album); if (!a) return;
    const ids = paPlayable(a).map(s => s.id), all = ids.every(id => t.has(id));
    if (all) ids.forEach(id => t.del(id));
    else { const add = ids.filter(id => !t.has(id)); (t.id === 'fav' ? add.slice().reverse() : add).forEach(id => t.add(id)); }
    persistNow(); buzz(10);
    b.classList.toggle('on', !all); b.innerHTML = all ? PA_PLUS : PA_TICK; b.setAttribute('aria-label', (all ? 'Add whole album to ' : 'Whole album is in ') + t.name);
    const sub = r.querySelector('.song-sub'); if (sub) sub.innerHTML = paAlbumSub(a, t);
  }, true);

  /* (b) Albums page: the Add to playlist button on the album detail was removed in step 89 */
