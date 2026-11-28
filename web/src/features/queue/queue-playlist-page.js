  function openPlPage() {
    const s = playlist[idx];
    if (!s) { showToast('Nothing is playing'); return; }
    if (sheet.classList.contains('open')) closeSheet();
    plPage._song = s.id; plPage._tab = 'all';
    $('plTrack').innerHTML = `<div class="pl-art" style="background-image:url('${s.art}')"></div><div><div class="pl-t ellipsis">${escapeHtml(s.title)}</div><div class="pl-s ellipsis">${escapeHtml(s.artist)}</div></div>`;
    plListRender(true);
    plPage.removeAttribute('inert'); plPage.setAttribute('aria-hidden', 'false');
    void plPage.offsetWidth; plPage.classList.add('open');
  }
  /* round 68: every row is a check box. Tap = add, tap again = take the song out of that playlist again. The page stays open until Back / Done. */
  const PL_CHK = '<span class="pl-chk" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="5 12.5 10 17.5 19 7.5"/></svg></span>';
  function plListRender(top) {
    const sid = plPage._song, list = $('plList'), st = list.scrollTop, inFav = isFav(sid), tab = plPage._tab === 'added' ? 'added' : 'all';
    const addedN = store.playlists.filter(p => p.songs.includes(sid)).length + (inFav ? 1 : 0), allN = store.playlists.length + 1;
    const tabs = `<div class="pa-tabs pl-tabs" role="tablist"><button type="button" role="tab" class="pa-tab${tab === 'all' ? ' on' : ''}" aria-selected="${tab === 'all'}" data-pl-tab="all">All<em>${allN}</em></button><button type="button" role="tab" class="pa-tab${tab === 'added' ? ' on' : ''}" aria-selected="${tab === 'added'}" data-pl-tab="added">Added<em>${addedN}</em></button></div>`;
    const rows = store.playlists.filter(p => tab === 'all' || p.songs.includes(sid)).map(p => { const on = p.songs.includes(sid);
      return `<button class="pl-row${on ? ' on' : ''}" type="button" role="checkbox" aria-checked="${on}" data-pl="${escapeHtml(p.id)}">${ICON.note}<span class="pl-n">${escapeHtml(p.name)}</span><span class="pl-c">${plural(p.songs.length, 'song')}</span>${PL_CHK}</button>`; }).join('');
    list.innerHTML = tabs + `<button class="pl-row" type="button" data-new>${ICON.plus}<span class="pl-n">New playlist</span></button>` +
      (tab === 'all' || inFav ? `<button class="pl-row${inFav ? ' on' : ''}" type="button" role="checkbox" aria-checked="${inFav}" data-fav>${ICON_STAR}<span class="pl-n">Favorites</span><span class="pl-c">${plural(store.favorites.length, 'song')}</span>${PL_CHK}</button>` : '') + (rows || (tab === 'added' && !inFav ? '<div class="pa-none">Not in any playlist yet</div>' : ''));
    list.scrollTop = top ? 0 : st;
  }
  $('plList').addEventListener('click', e => {
    const tb = e.target.closest('[data-pl-tab]');
    if (tb) { if (plPage._tab !== tb.dataset.plTab) { buzz(6); plPage._tab = tb.dataset.plTab; plListRender(true); } return; }
    const b = e.target.closest('.pl-row'); if (!b) return;
    const sid = plPage._song; if (!sid || !byId(sid)) return;
    if (b.hasAttribute('data-new')) {
      promptName('New playlist', '', 'Create', name => { const p = createPlaylist(name, [sid]); showToast(`Added to “${p.name}”`); buzz(10); plListRender(false); renderTab(currentPage); });
      return;
    }
    let on, count;
    if (b.hasAttribute('data-fav')) {
      on = toggleFav(sid); count = store.favorites.length;
      showToast(on ? 'Added to Favorites' : 'Removed from Favorites');
    } else {
      const p = store.playlists.find(x => x.id === b.dataset.pl); if (!p) return;
      on = !p.songs.includes(sid);
      if (on) p.songs.push(sid); else p.songs = p.songs.filter(x => x !== sid);
      persistSoon(); count = p.songs.length;
      showToast(on ? `Added to “${p.name}”` : `Removed from “${p.name}”`);
    }
    b.classList.toggle('on', on); b.setAttribute('aria-checked', on);
    const c = b.querySelector('.pl-c'); if (c) c.textContent = plural(count, 'song');
    buzz(on ? 10 : 6); renderTab(currentPage);
  });
  $('plDone').addEventListener('click', () => { buzz(6); closePlPage(); });
