  /* ================================================================
     LIBRARY BRIDGE: LibraryStore (web/library-store.js) <-> this UI.
     Native app: tracks live in the store; allSongs is rebuilt in place from it after every load / delta so the
     rest of the UI keeps using the same array. UI song objects keep their identity across deltas (queue entries
     and playlists stay valid). Web demo / old plugin: libStore stays null and nothing here changes behaviour.
     ================================================================ */
  /* AURA-LIB-BRIDGE:BEGIN (unit-tested by web/test/index-bridge.test.js: keep this block self-contained) */
  let libStore = null;            /* LibraryStore, native app only */
  let userReady = false;          /* user.json loaded -> persistSoon may write it */
  let userExtra = {};             /* unknown keys of user.json, written back untouched */
  let trashCount = 0, uiReady = false, libLoadedOnce = false;
  let scanQuietUntil = 0;
  let scanBusy = false, scanNote = '', songsVer = 0, rerenderTimer = null;
  const uiById = new Map();       /* track id -> UI song (stable identity) */
  const songMap = new Map();      /* track id -> UI song, behind byId() */
  const LS_MIGRATED = 'aura.state.migrated';
  const LMP = () => (window.Capacitor && window.Capacitor.Plugins && window.Capacitor.Plugins.LocalMusic) || null;
  const byId = id => songMap.get(id);
  function reindexSongs() { songMap.clear(); for (let i = 0; i < allSongs.length; i++) songMap.set(allSongs[i].id, allSongs[i]); songsVer++; }

  const strHash = s => { let h = 0; for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0; return Math.abs(h); };
  function nativeSrc(u) {         /* content:// and file:// must go through Capacitor's local server to be playable in the WebView */
    u = String(u || '');
    if (/^(content|file):\/\//.test(u) && window.Capacitor && typeof window.Capacitor.convertFileSrc === 'function') { try { return window.Capacitor.convertFileSrc(u); } catch (e) { /* fall through */ } }
    return u;
  }
  function trackToSong(t) {
    const kind = t.lyrics && t.lyrics !== 'none' ? String(t.lyrics) : '';
    return {
      id: t.id, title: t.title || 'Untitled', artist: t.artist || 'Unknown Artist', album: t.album || 'Unknown Album',
      glow: GLOWS[strHash(String(t.albumKey || t.id)) % GLOWS.length],
      art: (libStore && libStore.coverUrl(t)) || PLACEHOLDER_ART, src: nativeSrc(t.src), duration: Number(t.duration) || 0,
      year: t.year > 0 ? String(t.year) : '', musicDirector: t.composer || '', lyricist: t.lyricist || '', format: t.format || '', size: Number(t.size) || 0, bitrate: Number(t.bitrate) || 0, missing: t.state === 'missing',
      lyrics: ['No lyrics available for this track.'], lyricsKind: kind, _ly: false, _an: null, _t: t
    };
  }
  /* rebuild allSongs from the store; returns the UI songs whose tracks are gone */
  function syncSongsFromStore() {
    if (!libStore) return [];
    const tracks = libStore.sorted('album'), next = new Array(tracks.length);
    for (let i = 0; i < tracks.length; i++) {
      const t = tracks[i]; let u = uiById.get(t.id);
      if (!u) { u = trackToSong(t); uiById.set(t.id, u); }
      else if (u._t !== t) {
        const n = trackToSong(t);
        if (n.lyricsKind === u.lyricsKind) { n.lyrics = u.lyrics; n._ly = u._ly; }
        Object.assign(u, n);
      }
      next[i] = u;
    }
    const gone = [];
    if (uiById.size !== next.length) {
      const keep = new Set(); for (let i = 0; i < next.length; i++) keep.add(next[i].id);
      for (const [id, u] of uiById) if (!keep.has(id)) { gone.push(u); uiById.delete(id); }
    }
    allSongs.length = 0; for (let i = 0; i < next.length; i++) allSongs.push(next[i]);
    reindexSongs();
    if (gone.length) dropFromQueue(gone);
    return gone;
  }
  /* songs that left the library must also leave the queue (and stop playing if one of them was current) */
  const queueUndo = new Map();    /* id -> queue slot it had when an OPTIMISTIC removal took it out; used if that removal is rolled back */
  let syncFromLocal = false;
  function dropFromQueue(gone) {
    const set = new Set(gone);
    if (!playlist.some(s => set.has(s))) return;
    if (syncFromLocal) playlist.forEach((s, i) => { if (set.has(s)) queueUndo.set(s.id, i); });
    const wasCur = set.has(playlist[idx]);
    let before = 0; for (let i = 0; i < idx && i < playlist.length; i++) if (!set.has(playlist[i])) before++;
    playlist = playlist.filter(s => !set.has(s));
    if (!playlist.length) {
      idx = 0; try { audio.pause(); } catch (e) { /* ignore */ }
      isPlaying = false; reflectPlayState(); miniPlayer.classList.remove('show'); closePlayer(); renderQueue();
      return;
    }
    if (wasCur) { idx = Math.min(before, playlist.length - 1); loadSong(idx, isPlaying); }
    else { idx = before; renderQueue(); }
  }
  /* a rolled-back removal brings the songs back into the library: put them back into the queue at their old slots too */
  function restoreToQueue() {
    if (!queueUndo.size) return;
    const back = [];
    for (const [id, slot] of queueUndo) { const u = uiById.get(id); if (u) { queueUndo.delete(id); if (playable(u) && !playlist.includes(u)) back.push({ u, slot }); } }
    if (!back.length) return;
    back.sort((a, b) => a.slot - b.slot);
    const wasEmpty = !playlist.length;
    for (const { u, slot } of back) { const at = Math.min(slot, playlist.length); playlist.splice(at, 0, u); if (!wasEmpty && at <= idx) idx++; }
    if (wasEmpty) { idx = 0; duration = playlist[0].duration; loadSong(0, false); miniPlayer.classList.add('show'); }
    else renderQueue();
  }
  function pruneUserData(ids) {
    const gone = new Set(ids); let changed = false;
    const keep = a => { const n = a.filter(x => !gone.has(x)); if (n.length !== a.length) changed = true; return n; };
    store.favorites = keep(store.favorites); store.recents = keep(store.recents);
    store.playlists.forEach(p => { p.songs = keep(p.songs); });
    if (changed) persistSoon();
  }
  function scheduleRerender() {   /* a scan can emit many deltas: draw at most ~8 times a second */
    if (!uiReady || rerenderTimer) return;
    rerenderTimer = setTimeout(() => { rerenderTimer = null; try { renderTab(currentPage); renderQueue(); if (searchQuery && searchResults.classList.contains('show')) renderSearchResults(); } catch (e) { console.warn('[library] rerender', e); } }, 120);
  }
  function onLibEvent(ev) {
    if (!ev) return;
    if (ev.type === 'load' || ev.type === 'delta' || ev.type === 'local') {
      syncFromLocal = ev.type === 'local';
      let gone; try { gone = syncSongsFromStore(); } finally { syncFromLocal = false; }
      if (ev.type === 'local') restoreToQueue();
      if (ev.type === 'delta') {                     /* prune on the CONFIRMED removal: a song hidden optimistically (libStore.hide) is already gone from uiById, so `gone` alone would miss it */
        const ids = new Set(gone.map(u => u.id)); if (Array.isArray(ev.removedIds)) ev.removedIds.forEach(id => ids.add(id));
        if (ids.size && !scanBusy && Date.now() > scanQuietUntil) pruneUserData(Array.from(ids));   /* a scan never removes favorites / playlist entries; only the user's own removal does */
        ids.forEach(id => queueUndo.delete(id));       /* the removal is confirmed: nothing to undo */
      }
      if (ev.type === 'load') queueUndo.clear();
      if (ev.type === 'load') { if (libLoadedOnce) refreshUser(); libLoadedOnce = true; }   /* a resync / restored backup may have replaced user.json too */
      if (allSongs.length && nativeState !== 'ok') nativeState = 'ok';
      try { refreshCurrentMedia(); } catch (e) { /* ignore */ }
      scheduleRerender();
    } else if (ev.type === 'scanProgress') {
      scanNote = ev.note || '';
      if (!allSongs.length) scheduleRerender();
    } else if (ev.type === 'trash') {
      trashCount = ev.count | 0;
      if (currentPage === 4) scheduleRerender();
    }
  }
  function refreshUser() {
    const LM = LMP(); if (!LM || !userReady) return Promise.resolve();
    return Promise.resolve(LM.loadUser()).then(r => { if (r && r.exists && r.data && typeof r.data === 'object') { mergeState(r.data); adoptUserExtra(r.data); scheduleRerender(); } }).catch(() => {});
  }
  /* user data (favorites / playlists / history / settings) lives in the plugin's user.json; first run on the new engine
     migrates what the old UI kept in localStorage. The old localStorage copy is left in place as a backup. */
  const KNOWN_USER_KEYS = ['favorites', 'playlists', 'recents', 'settings', 'albumKind'];
  function adoptUserExtra(d) { userExtra = {}; Object.keys(d).forEach(k => { if (KNOWN_USER_KEYS.indexOf(k) < 0) userExtra[k] = d[k]; }); }   /* unknown keys follow the data, also after a restored backup */
  function prefetchUser() { const LM = LMP(); if (!LM) return null; try { const p = Promise.resolve(LM.loadUser()); p.catch(() => {}); return p; } catch (e) { return null; } }   /* started before the library loads, so both read at the same time */
  async function loadUserNative(pre) {
    const LM = LMP(); if (!LM) return;
    try {
      const r = await (pre || LM.loadUser());
      const nd = r && r.data && typeof r.data === 'object' ? r.data : null;
      const nativeEmpty = !nd || (!(nd.favorites || []).length && !(nd.playlists || []).length);
      const localHas = (store.favorites && store.favorites.length) || (store.playlists && store.playlists.length);
      if (r && r.exists && nd && !(nativeEmpty && localHas)) {
        mergeState(nd);
        adoptUserExtra(nd);
      } else if (r && r.exists && nd) {          /* the plugin copy is empty but this phone's UI copy has data: never let the empty one win; write the UI copy back */
        adoptUserExtra(nd);
        await LM.saveUser({ data: userPayload() });
      } else {
        let had = false; try { had = !!localStorage.getItem(LS_KEY); } catch (e) { /* ignore */ }
        if (had) {
          await LM.saveUser({ data: userPayload() });
          try { localStorage.setItem(LS_MIGRATED, String(Date.now())); } catch (e) { /* ignore */ }
        }
      }
      userReady = true;
    } catch (e) { console.warn('[library] user data not available, using localStorage only', e); userReady = false; }
  }
  const userPayload = () => Object.assign({}, userExtra, JSON.parse(JSON.stringify(store)));
  let saveRetry = null;
  function saveUserNative(attempt) {          /* the plugin writes tmp -> fsync -> rename; if it fails, try again (the latest state is re-read each time) */
    if (!NATIVE || !userReady) return;
    const LM = LMP(); if (!LM) return;
    attempt = attempt | 0;
    const again = () => { if (attempt < 5) { clearTimeout(saveRetry); saveRetry = setTimeout(() => saveUserNative(attempt + 1), 400 * (attempt + 1)); } else console.warn('[library] user data could not be saved'); };
    try { Promise.resolve(LM.saveUser({ data: userPayload() })).then(r => { if (r && r.ok === false) again(); }).catch(again); } catch (e) { again(); }
  }

  async function loadNativeLibrary() {
    allSongs.length = 0; uiById.clear(); reindexSongs();       /* never show the web demo tracks on the phone */
    try {
      const LM = LMP();
      if (!LM) throw new Error('LocalMusic plugin missing');
      const a = await LM.requestAccess();
      if (!a || !a.granted) { nativeState = 'denied'; return; }
      if (typeof window.LibraryStore === 'function') {
        try {
          libStore = new window.LibraryStore({ onWarn: (m, e) => console.warn('[library]', m, e) });
          libStore.on(onLibEvent);
          const info = await libStore.attach(LM);
          trashCount = Number(info && (info.trashCount != null ? info.trashCount : info.trash)) | 0;
          syncSongsFromStore();
          nativeState = allSongs.length ? 'ok' : 'empty';
          /* library.db: scan ONCE (first launch after install); later launches only read the db. Rescan in Settings scans again. */
          if (!info || info.scanned !== true) runScan('auto', false);
          return;
        } catch (e) {
          console.warn('[library] new engine unavailable, using the old scan()', e);
          try { if (libStore) libStore.detach(); } catch (_) { /* ignore */ }
          libStore = null; allSongs.length = 0; uiById.clear(); reindexSongs();
        }
      }
      const lib = await LM.scan();                             /* old plugin without open() */
      (lib.songs || []).forEach((x, i) => { x.art = x.art || PLACEHOLDER_ART; allSongs.push(normalizeSong(x, i)); });
      reindexSongs();
      nativeState = allSongs.length ? 'ok' : 'empty';
    } catch (e) { nativeState = 'error'; }
  }
  function runScan(mode, manual) {
    if (!libStore) return Promise.resolve(null);
    if (scanBusy) { if (manual) showToast('Already scanning…'); return Promise.resolve(null); }
    scanBusy = true; scanNote = '';
    if (!allSongs.length) { nativeState = 'scanning'; scheduleRerender(); }
    if (manual && currentPage === 4) scheduleRerender();
    return libStore.scan(mode).then(r => {
      if (manual) {
        if (!r) showToast('Scan finished');
        else if (r.skipped) showToast('Library is up to date');
        else {
          const parts = []; if (r.added) parts.push(r.added + ' new'); if (r.updated) parts.push(r.updated + ' updated'); if (r.removed) parts.push(r.removed + ' removed');
          showToast(parts.length ? 'Library updated · ' + parts.join(', ') : 'Library is up to date');
        }
      }
      return r;
    }).catch(() => { if (manual) showToast('Scan failed'); if (!allSongs.length) nativeState = 'error'; return null; })
      .then(r => { scanBusy = false; scanQuietUntil = Date.now() + 1500; if (!allSongs.length && nativeState === 'scanning') nativeState = 'empty'; scheduleRerender(); return r; });
  }

  /* playback never lands on a missing file */
  const playable = s => !!s && !s.missing;
  function stepPlayable(from, dir) {                          /* queue index of the next playable song, searching in `dir`; -1 if none */
    const n = playlist.length;
    for (let k = 0; k < n; k++) { const i = (((from + dir * k) % n) + n) % n; if (playable(playlist[i])) return i; }
    return -1;
  }
  /* the player could not open the file: if it is really gone, delete it from library.db and move on */
  let audioFailBusy = false;
  function audioFailed() {
    const s = playlist[idx], LM = LMP();
    if (!NATIVE || !libStore || !s || !s.id || !LM || !LM.checkTrack || audioFailBusy) return;
    audioFailBusy = true;
    Promise.resolve(LM.checkTrack({ id: s.id })).then(r => {
      if (r && r.forgotten) { showToast('File not found. Removed from your library'); if (playlist[idx] === s || !playlist[idx]) { try { nextSong(); } catch (e) { /* ignore */ } } }
    }).catch(() => {}).then(() => { audioFailBusy = false; });
  }
  function blockMissing(s) { if (s && s.missing) { showToast('This file is missing from your phone'); return true; } return false; }

  /* lyrics are read on demand: the snapshot only says whether a song has any */
  function lyricsToLines(v) {
    if (!v || v.kind === 'none') return null;
    if (v.kind === 'lrc' && Array.isArray(v.lines)) {
      const out = v.lines.map(l => { const cs = Math.round(Math.max(0, Number(l.t) || 0) * 100), m = Math.floor(cs / 6000), s = ((cs - m * 6000) / 100).toFixed(2); return '[' + String(m).padStart(2, '0') + ':' + (s.length < 5 ? '0' : '') + s + '] ' + (l.text || ''); });
      return out.length ? out : null;
    }
    if (v.kind === 'text' && typeof v.text === 'string') { const out = v.text.split(/\r?\n/); return out.some(x => x.trim()) ? out : null; }
    return null;
  }
  function ensureLyrics(s) {                                  /* returns a promise: true once the lines are loaded */
    if (!libStore || !s || !s.lyricsKind) return Promise.resolve(false);
    if (s._ly) return s._lyP || Promise.resolve(true);
    s._ly = true;
    return (s._lyP = libStore.lyrics(s.id).then(v => {
      const lines = lyricsToLines(v);
      if (lines) { s.lyrics = lines; if (playlist[idx] === s) buildLyrics(s); }
      return !!lines;
    }).catch(() => { s._ly = false; s._lyP = null; return false; }));
  }
  /* lines for the Track details preview: already loaded, or read now; never depends on the player having opened the song */
  function loadLyricLines(s) {
    if (!s) return Promise.resolve(null);
    if ((s.lyrics || []).some(l => l && l !== 'No lyrics available for this track.')) return Promise.resolve(s.lyrics);
    if (!libStore || !s._t) return Promise.resolve(null);
    return libStore.lyrics(s.id).then(v => {
      const ls = lyricsToLines(v);
      if (ls) { s.lyrics = ls; s._ly = true; if (!s.lyricsKind && v && v.kind) s.lyricsKind = String(v.kind); }
      return ls;
    }).catch(() => null);
  }
  /* user picks a lyrics file for one song (also used by Track details) -> promise of true when lyrics were added */
  function pickLyricsFor(s) {
    const LM = LMP(); if (!libStore || !s || !LM || !LM.pickLyrics) return Promise.resolve(false);
    return Promise.resolve(LM.pickLyrics({ id: s.id })).then(r => {
      if (r && r.cancelled) return false;
      if (r && r.kind && r.kind !== 'none') { libStore.invalidateLyrics(s.id); s._ly = false; s._lyP = null; s.lyricsKind = r.kind; ensureLyrics(s); showToast('Lyrics added'); return true; }
      showToast('That file has no lyrics'); return false;
    }).catch(() => { showToast('Could not read that file'); return false; });
  }
  /* covers and lyrics are read in the background after a scan: when they arrive for the song that is playing, show them */
  function refreshCurrentMedia() {
    const s = playlist && playlist[idx]; if (!s) return;
    if (s.art && s._artSeen !== s.art) { s._artSeen = s.art; $('albumArt').src = s.art; $('miniArt').src = s.art; upgradeArt(s); }
    ensureLyrics(s);
  }
  /* a song without lyrics: offer to add its .lrc file, or to give the app the folder where the .lrc files are */
  function decorateNoLyrics(s) {
    if (!libStore || !s || s.lyricsKind) return;
    const LM = LMP(); if (!LM || !LM.pickLyrics) return;
    const box = document.createElement('div'); box.className = 'ly-actions';
    const mk = (label, fn) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = label; b.addEventListener('click', e => { e.stopPropagation(); fn(); }); box.appendChild(b); };
    mk('Add .lrc file', () => { pickLyricsFor(s); });
    mk('Choose lyrics folder', () => addFolderFlow());
    lyricsContainer.appendChild(box);
  }
  function upgradeArt(s) {                                    /* the big player cover: full size instead of the list thumbnail */
    if (!libStore || !s || !s._t || !s._t.art) return;
    libStore.fullCover(s._t, 800).then(u => { if (u && playlist[idx] === s) $('albumArt').src = u; }).catch(() => {});
  }

  /* search: token-prefix index in the store (substring scan in small libraries); old filter on the web demo */
  function searchSongs(q, limit) {
    q = String(q == null ? '' : q).trim(); if (!q) return [];
    if (libStore) return libStore.search(q, { limit: limit || 200 }).map(t => uiById.get(t.id)).filter(Boolean);
    const l = q.toLowerCase();
    return allSongs.filter(s => s.title.toLowerCase().includes(l) || s.artist.toLowerCase().includes(l) || s.album.toLowerCase().includes(l));
  }

  /* virtual list window: which rows [a, b) to keep in the DOM */
  function vWindow(scrollTop, listTop, viewH, pitch, n, over) {
    const vs = scrollTop - listTop, ve = vs + viewH;
    const a = Math.min(n, Math.max(0, Math.floor(vs / pitch) - over)), b = Math.min(n, Math.ceil(ve / pitch) + over);
    return [a, Math.max(a, b)];
  }
  /* AURA-LIB-BRIDGE:END */
