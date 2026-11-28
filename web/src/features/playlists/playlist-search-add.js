  /* ===== step 69b (reworked in step 83): playlist "Search & Add" =====
     Every playlist page (and Favorites) has a round-square + button at the bottom (#ssPlAdd, same look as the filter button, always at the right, directly above the nav button). It opens the inline search bar in the music library (Songs / Albums tabs, step 82), and every result has
     a + that adds it to THIS playlist (tick when it is in). The bar's X closes add mode. */
  window.__plAdd = null;                                           /* id of the playlist (or 'fav') that is in "add tracks" mode */
  function plAddTarget() {
    if (view.playlist === 'fav') return { id: 'fav', name: 'Favorites', has: id => store.favorites.includes(id), add: id => { store.favorites.unshift(id); syncFavBtn(); }, del: id => { store.favorites = store.favorites.filter(x => x !== id); syncFavBtn(); } };
    const p = store.playlists.find(x => x.id === view.playlist);
    return p ? { id: p.id, name: p.name, has: id => p.songs.includes(id), add: id => { p.songs.push(id); }, del: id => { p.songs = p.songs.filter(x => x !== id); } } : null;
  }
  const PA_PLUS = '<svg viewBox="0 0 24 24"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>';
  const PA_TICK = '<svg viewBox="0 0 24 24"><polyline points="5 12.5 10 17.5 19 7.5"/></svg>';
  const PA_SEARCH = '<svg viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5"/><line x1="20" y1="20" x2="15.3" y2="15.3"/></svg>';
  function plAddRowHTML(s, t) {
    const on = t.has(s.id);
    return `<div class="pa-row" data-id="${escapeHtml(s.id)}"><div class="song-thumb" style="background-image:url('${s.art}')"></div>
      <div class="song-info"><div class="song-title">${escapeHtml(s.title)}</div><div class="song-sub">${escapeHtml(s.artist)} · ${escapeHtml(s.album)}</div></div>
      <button class="pa-add${on ? ' on' : ''}" type="button" aria-label="${on ? 'Already in ' : 'Add to '}${escapeHtml(t.name)}">${on ? PA_TICK : PA_PLUS}</button></div>`;
  }
  function plAddFill(box, t) {
    const q = String(subQ || '').trim(), fOn = typeof pfActive === 'function' && pfActive();
    let list = q ? searchSongs(q, 400) : sortedSongs();
    list = list.filter(s => s && !s.missing);
    if (fOn) list = list.filter(pfTest);                           /* step 84: Music director / Singer / Lyricist filter */
    const total = list.length; list = list.slice(0, q || fOn ? 80 : 60);
    box.innerHTML = `<div class="pa-hint">${q || fOn ? plural(total, 'result') + (fOn ? ' for this filter' : ' in your music') : 'Search your music, then tap a row or + to add to “' + escapeHtml(t.name) + '”'}</div>` +
      (list.length ? list.map(s => plAddRowHTML(s, t)).join('') : '<div class="pa-none">No songs ' + (fOn ? 'for this filter<br><button type="button" data-pa-fclear>Clear filter</button>' : 'found') + '</div>');
  }
  function plAddInject(el) {                                       /* called after every playlist render */
    const t = plAddTarget();
    if (!t || window.__plAdd !== t.id) { window.__plAdd = null; if (typeof pfReset === 'function') pfReset(); }   /* add mode over: the filter resets */
    const detail = el.querySelector('.detail'), row = el.querySelector('.action-row'); if (!detail || !row || !t) return;
    const on = window.__plAdd === t.id;
    row.classList.add('pl-iconrow');                              /* playlist pages: Play / Queue = icon-only rounded squares */
    const pb = row.querySelector('[data-act="play"]'), qb = row.querySelector('[data-act="queueall"]');
    if (pb) { pb.innerHTML = ICON.play; pb.setAttribute('aria-label', 'Play this'); pb.title = 'Play this'; }
    if (qb) { qb.innerHTML = '<svg viewBox="0 0 24 24"><line x1="4" y1="6" x2="14" y2="6"/><line x1="4" y1="12" x2="14" y2="12"/><line x1="4" y1="18" x2="10" y2="18"/><path d="M16 14l5 3-5 3z"/></svg>'; qb.setAttribute('aria-label', 'Queue this'); qb.title = 'Queue this'; }
    if (!on) return;
    detail.classList.add('pa-mode');
    const box = document.createElement('div'); box.className = 'pa-box'; box.id = 'plAddBox';
    detail.appendChild(box); plAddFill(box, t);
    box.addEventListener('click', e => {                          /* tap anywhere on a song row: add, tap again: remove */
      const r = e.target.closest('.pa-row:not(.pa-alb)'); if (!r) return;
      const tg = plAddTarget(), b = r.querySelector('.pa-add'); if (!tg || tg.id !== window.__plAdd || !b) return;
      const was = tg.has(r.dataset.id);
      was ? tg.del(r.dataset.id) : tg.add(r.dataset.id);
      persistNow(); buzz(10);
      b.classList.toggle('on', !was); b.innerHTML = was ? PA_PLUS : PA_TICK; b.setAttribute('aria-label', (was ? 'Add to ' : 'Already in ') + tg.name);
    });
  }
  function plAddStart() {
    const t = plAddTarget(); if (!t) return;
    window.__plAdd = t.id; subQ = '';
    if (!subSearchOpen()) openSubSearch();
    const i = $('ssInput'); if (i) { i.value = ''; i.placeholder = 'Search your music to add'; i.setAttribute('aria-label', i.placeholder); setTimeout(() => i.focus(), 60); }
    renderPlaylist();
  }
  function plAddStop() {
    window.__plAdd = null; subQ = '';
    closeSubSearch(true);
    renderPlaylist();
  }
  const PA_FAB = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>';
  const plFab = document.createElement('button');
  plFab.type = 'button'; plFab.id = 'ssPlAdd'; plFab.className = 'ss-filter ss-pladd'; plFab.hidden = true;
  plFab.setAttribute('aria-label', 'Add tracks or albums'); plFab.title = 'Add tracks or albums'; plFab.innerHTML = PA_FAB;
  $('ssClose').insertAdjacentElement('beforebegin', plFab);
  plFab.addEventListener('click', () => { buzz(8); plAddStart(); });
  const syncSubSearch0 = syncSubSearch;
  syncSubSearch = function () {                                    /* the + shows on playlist pages you can add to (not Most Played) while the bar is closed */
    syncSubSearch0();
    const e = $('subSearch'), show = !!e && currentPage === 1 && !!view.playlist && !!plAddTarget();
    plFab.hidden = !show;
    e.classList.toggle('pl-add-row', show);
    if (show) e.hidden = false;
  };
  $('ssClose').addEventListener('click', () => { if (window.__plAdd) { window.__plAdd = null; renderPlaylist(); } });
  const renderPlaylist0 = renderPlaylist;
  renderPlaylist = function () { renderPlaylist0(); if (view.playlist) plAddInject($('playlistList')); syncSubSearch(); };
