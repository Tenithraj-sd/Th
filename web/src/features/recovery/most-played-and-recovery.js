  /* ===== step 71a: Most Played playlist (automatic, never saved in store.playlists) =====
     Card on the Playlists page (pinned after Favorites), page = top 50 tracks of store.history by play count (tie: listened time, then last played).
     No Search & Add Tracks and no add / remove: it fills itself from listening. */
  const MOST_N = 50;
  const MOST_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 17 9 11 13 15 21 7"/><polyline points="15 7 21 7 21 13"/></svg>';
  function mostSongs() { return hlRecs().sort((x, y) => y.count - x.count || y.totalSec - x.totalSec || y.last - x.last).slice(0, MOST_N).map(r => byId(r.id)).filter(Boolean); }
  function mostCardHTML() {
    const n = mostSongs().length;
    return `<button class="playlist-card plain most-card" data-open="most" type="button"><div class="playlist-cover most">${MOST_ICON}</div><div><div class="playlist-name ellipsis">Most Played</div><div class="playlist-meta">${plural(n, 'song')}</div></div></button>`;
  }
  const renderPlaylistAuto = renderPlaylist;
  renderPlaylist = function () {
    if (view.playlist !== 'most') { renderPlaylistAuto(); return; }
    const el = $('playlistList'), ss = mostSongs();
    renderDetail(el, { back: 'Playlists', onBack: () => openView('playlist', null), cls: 'fav-cover', coverInner: MOST_ICON, title: 'Most Played', sub: 'Your top tracks, updated as you listen',
      meta: `${plural(ss.length, 'song')} · ${totalMin(ss)}`, songs: ss, emptyText: 'Play some music. The songs you listen to most collect here by themselves.' });
    const row = el.querySelector('.action-row'); if (row) {
      row.classList.add('pl-iconrow');
      const pb = row.querySelector('[data-act="play"]'), qb = row.querySelector('[data-act="queueall"]');
      if (pb) { pb.innerHTML = ICON.play; pb.setAttribute('aria-label', 'Play this'); pb.title = 'Play this'; }
      if (qb) { qb.innerHTML = '<svg viewBox="0 0 24 24"><line x1="4" y1="6" x2="14" y2="6"/><line x1="4" y1="12" x2="14" y2="12"/><line x1="4" y1="18" x2="10" y2="18"/><path d="M16 14l5 3-5 3z"/></svg>'; qb.setAttribute('aria-label', 'Queue this'); qb.title = 'Queue this'; }
    }
  };

  /* ===== step 71b: uncompleted track recovery cache =====
     store.recovery = [{ id, title, artist, album, pos, dur, t }]  newest first, max 15, entries older than 7 days are dropped (on load, on every save,
     and when the list is shown). A track is cached when it is stopped between 5 s and 95 % (pause, another track, app hidden / closed, 10 s timer
     while playing, so a killed app or a shut-down phone loses at most ~10 s). A track that ends or passes 95 % is removed. Home > "Continue listening"
     resumes from the saved position. */
  const REC_MAX = 15, REC_TTL = 7 * 864e5;
  function recPrune() { const now = Date.now(); store.recovery = (store.recovery || []).filter(r => r && now - r.t < REC_TTL).slice(0, REC_MAX); }
  function recSave() {
    const s = playlist[idx]; if (!s || !s.id || !isFinite(currentTime)) return;
    const pos = currentTime, dur = duration || 0, done = dur > 0 && pos >= dur * 0.95;
    if (done) store.recovery = (store.recovery || []).filter(r => r.id !== s.id);
    else if (pos >= 5) {
      store.recovery = [{ id: s.id, title: s.title, artist: s.artist, album: s.album, pos: Math.floor(pos), dur: Math.floor(dur), t: Date.now() }, ...(store.recovery || []).filter(r => r.id !== s.id)];
    }
    recPrune();
  }
  const recFlush = () => { recSave(); persistNow(); };
  const loadSongRec = loadSong;
  loadSong = function (i, autoplay, dir) { recSave(); return loadSongRec.apply(this, arguments); };       /* the track we leave is cached if unfinished */
  const pausePlaybackRec = pausePlayback;
  pausePlayback = function () { recSave(); const r = pausePlaybackRec.apply(this, arguments); persistNow(); return r; };
  audio.addEventListener('ended', () => { const s = playlist[idx]; if (s) { store.recovery = (store.recovery || []).filter(r => r.id !== s.id); persistSoon(); } });
  setInterval(() => { if (isPlaying) { recSave(); persistNow(); } }, 10000);
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') recFlush(); });
  window.addEventListener('pagehide', recFlush);
  window.addEventListener('blur', () => { if (isPlaying) recFlush(); });
  setTimeout(() => { recPrune(); const r = store.recovery.find(x => byId(x.id)); if (r && !isPlaying) showToast('Resume “' + r.title + '” from ' + fmt(r.pos) + ' · Home › Continue listening'); }, 5000);

  function recResume(id) {
    const r = (store.recovery || []).find(x => x.id === id), s = byId(id); if (!r || !s) return;
    let q = playlist.indexOf(s); if (q < 0) { playlist.push(s); q = playlist.length - 1; }
    const pos = r.pos;
    audio.addEventListener('loadedmetadata', () => seekTo(pos), { once: true });
    loadSong(q, true);
    seekTo(pos);
    openPlayer();
  }
  const REC_SHOW = 3;
  let recAll = false;
  const recAgo = t => { const m = Math.round((Date.now() - t) / 60000); return m < 1 ? 'just now' : m < 60 ? m + ' min ago' : m < 1440 ? Math.round(m / 60) + ' h ago' : Math.round(m / 1440) + ' d ago'; };
  function recHomeHTML() {
    recPrune();
    const a = store.recovery.filter(r => byId(r.id)); if (!a.length) return '';
    const shown = recAll ? a : a.slice(0, REC_SHOW);
    return `<div class="hl rc" id="recBox"><div class="section-head"><h2>Continue listening</h2></div><div class="hl-list">` + shown.map(r => { const s = byId(r.id); return `<div class="hl-row rc-row" data-rc-play="${escapeHtml(r.id)}" role="button" tabindex="0"><div class="song-thumb" style="background-image:url('${s.art}')"></div><div class="hl-info"><div class="hl-t">${escapeHtml(r.title)}</div><div class="hl-s">${escapeHtml(r.artist)}</div><div class="hl-s">Resume from ${fmt(r.pos)}${r.dur ? ' of ' + fmt(r.dur) : ''} · ${recAgo(r.t)}</div></div><button type="button" class="rc-x" data-rc-del="${escapeHtml(r.id)}" aria-label="Remove from list" title="Remove"><svg viewBox="0 0 24 24"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg></button></div>`; }).join('')
      + (a.length > REC_SHOW ? `<button type="button" class="hl-more" data-rc-all>${recAll ? 'Show less' : 'Show all ' + a.length}</button>` : '') + '</div></div>';
  }
  function recHomeBind(el) {
    const box = el.querySelector('#recBox'); if (!box) return;
    box.addEventListener('click', e => {
      const del = e.target.closest('[data-rc-del]');
      if (del) { e.stopPropagation(); store.recovery = store.recovery.filter(r => r.id !== del.dataset.rcDel); persistNow(); renderHome(); return; }
      if (e.target.closest('[data-rc-all]')) { recAll = !recAll; renderHome(); return; }
      const row = e.target.closest('[data-rc-play]'); if (row) recResume(row.dataset.rcPlay);
    });
  }
