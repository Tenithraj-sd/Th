  /* ===== step 80 / 81: Settings > Library > "Resume cache" (side page kind 'rc') =====
     Top row = the track loaded in the player right now ("Now playing" / "Paused"), its stopped time / full time and bar follow the playback live
     (1 s tick while the page is open; the in-memory cache entry of a playing track is refreshed on the same tick). Any older cache entry of that
     same track is not listed: the live row replaces it. Below: store.recovery (max 15, newest first), each row = cover, title, artist,
     "stopped time / full track time", a bar and an x button that removes the entry. */
  const RC_X = '<svg viewBox="0 0 24 24"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg>';
  const rcPct = (pos, dur) => (dur > 0 ? Math.max(2, Math.min(100, Math.round(pos / dur * 100))) : 0);
  function rcRowHTML(r, s, live) {
    const pct = rcPct(r.pos, r.dur);
    return `<div class="rcs-row${live ? ' rcs-live' : ''}"${live ? ` data-id="${escapeHtml(r.id)}"` : ''}><div class="song-thumb" style="${s && s.art ? `background-image:url('${s.art}')` : ''}"></div>
        <div class="rcs-info">${live ? `<div class="rcs-badge">${isPlaying ? 'Now playing' : 'Paused'}</div>` : ''}<div class="hl-t">${escapeHtml(r.title)}</div><div class="rcs-sub">${escapeHtml(r.artist)}</div>
          <div class="rcs-time"><b>${fmt(r.pos)}</b> / ${r.dur ? fmt(r.dur) : '--:--'}</div><div class="rcs-bar"><i style="width:${pct}%"></i></div></div>
        ${live ? '' : `<button type="button" class="rc-x" data-rcs-del="${escapeHtml(r.id)}" aria-label="Remove from list" title="Remove">${RC_X}</button>`}</div>`;
  }
  function rcSideHTML(ico, lab, P) {
    recPrune();
    const cur = playlist[idx], a = (store.recovery || []).filter(r => !cur || r.id !== cur.id);
    const note = `<p class="set-side-note">Tracks you stopped before the end are kept here (up to ${REC_MAX}, for 7 days). When one of them starts playing, a Resume button lets you jump back to where you stopped. <b id="rcsCount">${(store.recovery || []).length}/${REC_MAX}</b></p>`;
    const live = cur ? rcRowHTML({ id: cur.id, title: cur.title, artist: cur.artist, pos: Math.floor(currentTime || 0), dur: Math.floor(duration || cur.duration || 0) }, cur, true) : '';
    const rest = a.length ? a.map(r => rcRowHTML(r, byId(r.id), false)).join('') : (live ? '' : '<div class="rcs-empty">Nothing here yet. Stop a track in the middle and it shows up in this list.</div>');
    return note + '<div class="rcs-list">' + live + rest + '</div>';
  }
  document.addEventListener('click', e => {                /* #setSide is created later in the script, so listen on the document */
    if (window.__side !== 'rc' || !e.target.closest('#setSide')) return;
    const d = e.target.closest('[data-rcs-del]'); if (!d) return;
    e.stopPropagation(); buzz(8);
    store.recovery = (store.recovery || []).filter(r => r.id !== d.dataset.rcsDel); persistNow(); renderSettings();
  }, true);
  setInterval(() => {                                      /* live update of the top row while the page is open */
    if (window.__side !== 'rc') return;
    const row = document.querySelector('#setSide .rcs-live'), cur = playlist[idx];
    if (!cur !== !row || (cur && row.dataset.id !== cur.id)) { renderSettings(); return; }   /* another track loaded: redraw */
    if (!row) return;
    if (isPlaying) recSave();                              /* the cache entry of the playing track follows the playback (memory only; saved by the 10 s timer) */
    const pos = Math.floor(currentTime || 0), dur = Math.floor(duration || cur.duration || 0);
    row.querySelector('.rcs-time').innerHTML = '<b>' + fmt(pos) + '</b> / ' + (dur ? fmt(dur) : '--:--');
    row.querySelector('.rcs-bar i').style.width = rcPct(pos, dur) + '%';
    row.querySelector('.rcs-badge').textContent = isPlaying ? 'Now playing' : 'Paused';
    const c = document.getElementById('rcsCount'); if (c) c.textContent = (store.recovery || []).length + '/' + REC_MAX;
  }, 1000);
