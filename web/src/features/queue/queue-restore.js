  /* ===== step 89: the queue survives a crash / swipe-close / phone switched off =====
     store.queueSnap = { ids: [song ids in queue order], idx, t } is rewritten whenever the queue or the current track changes (checked every 2.5 s and on
     play / pause / ended / hide / pagehide) and written to user.json + localStorage. At launch the same queue is rebuilt with the same track current.
     The queue never expires. The Resume pop-up (store.recovery, 7 days) is shown at start for that track when it has an entry. */
  let qsOn = false, qsLast = '', qsIdx = 0;
  function qsSave(now) {
    if (!qsOn || !playlist.length) return;
    const sig = idx + '|' + playlist.length + '|' + playlist.map(s => s.id).join(',');
    if (sig === qsLast) { if (now) persistNow(); return; }
    qsLast = sig;
    store.queueSnap = { ids: playlist.map(s => s.id), idx: idx, t: Date.now() };
    if (now) persistNow(); else persistSoon();
  }
  function qsRestore() {
    const q = store.queueSnap;
    if (!q || !Array.isArray(q.ids) || !q.ids.length) return false;
    const list = []; let ni = -1, before = 0;
    q.ids.forEach((id, i) => { const s = byId(id); if (s && playable(s)) { if (i === q.idx) ni = list.length; if (i < q.idx) before++; list.push(s); } });
    if (!list.length) return false;
    if (ni < 0) ni = Math.min(before, list.length - 1);      /* the current song is gone: continue with the next one that is left */
    playlist = list; qsIdx = ni;
    return true;
  }
  function qsStartResume() {                                    /* app opened again: offer Resume for the song that was playing (within 7 days) */
    recPrune();
    const s = playlist[idx];
    if (s && (store.recovery || []).some(x => x.id === s.id && x.pos >= 5)) setTimeout(() => { if (!isPlaying) rsShow(s, true); }, 500);
  }
  setInterval(() => qsSave(false), 2500);
  ['play', 'pause', 'ended'].forEach(ev => audio.addEventListener(ev, () => qsSave(ev !== 'play')));
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') qsSave(true); });
  window.addEventListener('pagehide', () => qsSave(true));
