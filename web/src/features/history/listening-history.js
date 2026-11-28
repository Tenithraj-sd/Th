  /* ===== step 70: listening history + statistics (Home "Listening" section) =====
     store.history = { [trackId]: { id, title, artist, musicDirector, album, count, totalSec, last } }  (snapshots, so a rescan cannot lose them)
     Counting rule: a play counts once the track has really played >= 30 s or >= 50 % of its length (the smaller one). totalSec = real listened time
     (1 s ticks while playing; seeking adds nothing). Saved with the other user data; flushed on pause-free ticks every 15 s and on pagehide / blur. */
  const HIST_CAP = 5000;
  let hT = { id: null, acc: 0, counted: false, last: Date.now() }, hDirtyAt = 0;
  function histRec(s) {
    let r = store.history[s.id];
    if (!r) r = store.history[s.id] = { id: s.id, title: '', artist: '', musicDirector: '', album: '', count: 0, totalSec: 0, last: 0 };
    r.title = s.title; r.artist = s.artist; r.musicDirector = s.musicDirector || ''; r.album = s.album;
    return r;
  }
  function histTrim() {
    const k = Object.keys(store.history); if (k.length <= HIST_CAP) return;
    k.sort((a, b) => store.history[a].last - store.history[b].last).slice(0, k.length - HIST_CAP).forEach(id => delete store.history[id]);
  }
  setInterval(() => {
    const now = Date.now(), dt = Math.min(2, (now - hT.last) / 1000), s = playlist[idx];
    if (!s) { hT.last = now; return; }
    if (hT.id !== s.id) { hT = { id: s.id, acc: 0, counted: false, last: now }; return; }
    hT.last = now;
    if (!isPlaying || dt <= 0) return;
    hT.acc += dt;
    const r = histRec(s); r.totalSec += dt; dailyAdd(now, dt);
    if (!hT.counted && hT.acc >= Math.min(30, (duration || 60) * 0.5)) { hT.counted = true; r.count++; r.last = now; histTrim(); if (currentPage === 0 && !HL.group) histRefresh(); }
    saveDirty = true; hDirtyAt = hDirtyAt || now;                  /* pagehide / blur / hidden flush it; the 15 s timer below writes it while playing */
    if (now - hDirtyAt > 15000) { hDirtyAt = 0; persistNow(); }
  }, 1000);
  audio.addEventListener('ended', () => { hT.acc = 0; hT.counted = false; });   /* repeat-one: the next lap counts again */

  const HL = { tab: 'most', group: null, all: false };
  const HL_TABS = [['most', 'Most played'], ['recent', 'Recent'], ['least', 'Least played'], ['time', 'Listening time'], ['artist', 'Artist'], ['music', 'Music director']];
  const hlDur = sec => { sec = Math.round(sec); if (sec < 60) return sec + ' s'; const m = Math.round(sec / 60); return m < 60 ? m + ' min' : Math.floor(m / 60) + ' h ' + (m % 60) + ' min'; };
  function hlWhen(ts) {
    if (!ts) return '';
    const d = new Date(ts), n = new Date(), t = d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
    const dd = Math.round((new Date(n.getFullYear(), n.getMonth(), n.getDate()) - new Date(d.getFullYear(), d.getMonth(), d.getDate())) / 864e5);
    return dd === 0 ? 'Today ' + t : dd === 1 ? 'Yesterday ' + t : d.toLocaleDateString([], { day: 'numeric', month: 'short' }) + ' ' + t;
  }
  const hlNames = v => String(v || '').split(/\s*[,;&\/]\s*/).map(x => x.trim()).filter(Boolean);
  function hlRecs() { return Object.values(store.history).filter(r => r.count > 0 && byId(r.id)); }
  function hlGroups(kind) {
    const m = new Map();
    hlRecs().forEach(r => hlNames(kind === 'artist' ? r.artist : r.musicDirector).forEach(n => {
      const k = n.toLowerCase(); let g = m.get(k); if (!g) m.set(k, g = { name: n, count: 0, totalSec: 0, last: 0, tracks: 0 });
      g.count += r.count; g.totalSec += r.totalSec; g.last = Math.max(g.last, r.last); g.tracks++;
    }));
    return [...m.values()].sort((a, b) => b.count - a.count || b.totalSec - a.totalSec);
  }
  function hlTracks() {
    let a = hlRecs();
    if (HL.group) { const k = HL.group.name.toLowerCase(), f = HL.group.kind === 'artist' ? 'artist' : 'musicDirector'; a = a.filter(r => hlNames(r[f]).some(n => n.toLowerCase() === k)); }
    const T = HL.group ? 'most' : HL.tab;
    if (T === 'recent') a.sort((x, y) => y.last - x.last);
    else if (T === 'least') a.sort((x, y) => x.count - y.count || y.last - x.last);
    else if (T === 'time') a.sort((x, y) => y.totalSec - x.totalSec || y.count - x.count);
    else a.sort((x, y) => y.count - x.count || y.totalSec - x.totalSec || y.last - x.last);
    return a;
  }
  function histHomeHTML() {
    const chips = HL_TABS.map(([k, l]) => `<button type="button" class="hl-chip${!HL.group && HL.tab === k ? ' on' : ''}" data-hl-tab="${k}">${l}</button>`).join('');
    let body = '', head = '';
    const isGroup = !HL.group && (HL.tab === 'artist' || HL.tab === 'music');
    if (!hlRecs().length) body = '<div class="hl-empty">Play some music. Your most played songs, listening time and favourite artists will show up here.</div>';
    else if (isGroup) {
      const g = hlGroups(HL.tab), shown = HL.all ? g : g.slice(0, 10);
      body = shown.map(x => `<button type="button" class="hl-row" data-hl-group="${escapeHtml(x.name)}"><div class="hl-ico">${escapeHtml(x.name.slice(0, 1).toUpperCase())}</div><div class="hl-info"><div class="hl-t">${escapeHtml(x.name)}</div><div class="hl-s">${plural(x.count, 'play')} · ${hlDur(x.totalSec)} · ${plural(x.tracks, 'song')}</div></div></button>`).join('')
        + (g.length > 10 ? `<button type="button" class="hl-more" data-hl-all>${HL.all ? 'Show less' : 'Show all ' + g.length}</button>` : '');
      if (!g.length) body = '<div class="hl-empty">No ' + (HL.tab === 'music' ? 'music director tags' : 'artists') + ' in your history yet.</div>';
    } else {
      const a = hlTracks(), shown = HL.all ? a : a.slice(0, 10);
      if (HL.group) head = `<button type="button" class="hl-back" data-hl-back>‹ ${escapeHtml(HL.group.name)}</button>`;
      body = shown.map(r => { const s = byId(r.id); return `<button type="button" class="hl-row" data-hl-play="${escapeHtml(r.id)}"><div class="song-thumb" style="background-image:url('${s.art}')"></div><div class="hl-info"><div class="hl-t">${escapeHtml(r.title)}</div><div class="hl-s">${escapeHtml(r.artist)}${r.musicDirector ? ' · ' + escapeHtml(r.musicDirector) : ''}</div><div class="hl-s">${plural(r.count, 'play')} · ${hlDur(r.totalSec)} · ${hlWhen(r.last)}</div></div></button>`; }).join('')
        + (a.length > 10 ? `<button type="button" class="hl-more" data-hl-all>${HL.all ? 'Show less' : 'Show all ' + a.length}</button>` : '');
      if (!a.length) body = '<div class="hl-empty">Nothing here yet.</div>';
    }
    return `<div class="hl" id="histBox"><div class="section-head"><h2>Listening</h2></div><div class="hl-chips">${chips}</div>${head}<div class="hl-list">${body}</div></div>`;
  }
  function histHomeBind(el) {
    const box = el.querySelector('#histBox'); if (!box) return;
    box.addEventListener('click', e => {
      const t = e.target.closest('button'); if (!t) return;
      if (t.dataset.hlTab) { HL.tab = t.dataset.hlTab; HL.group = null; HL.all = false; histRefresh(); }
      else if (t.dataset.hlGroup) { HL.group = { kind: HL.tab, name: t.dataset.hlGroup }; HL.all = false; histRefresh(); }
      else if ('hlBack' in t.dataset) { HL.group = null; HL.all = false; histRefresh(); }
      else if ('hlAll' in t.dataset) { HL.all = !HL.all; histRefresh(); }
      else if (t.dataset.hlPlay) { const list = hlTracks().map(r => byId(r.id)).filter(Boolean), s = byId(t.dataset.hlPlay); if (s) playCollection(list, false, s); }
    });
  }
  function histRefresh() {                                         /* redraw only the Listening box (keeps the Home scroll position) */
    const old = document.getElementById('histBox'); if (!old) return;
    const t = document.createElement('div'); t.innerHTML = histHomeHTML(); const nb = t.firstElementChild;
    old.replaceWith(nb); histHomeBind(nb.parentElement);
  }
