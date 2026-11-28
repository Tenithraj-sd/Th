  /* ===== step 75: Listening statistics (Settings > Library > Listening statistics, side page kind 'ls') =====
     store.daily = { 'YYYY-MM-DD': listenedSeconds }  (local days, ~13 months kept). Filled by dailyAdd(), called from the step 70 history tick,
     so it only holds time listened from this version on (older history has no per-day data).
     Page = bar chart (Day: last 7 days / Week: last 8 weeks / Month: last 6 months, tap a bar) + progress bars for tracks, artists and music
     directors with the old Home filters (Most played, Recent, Least played, Listening time, Artist, Music director). Lists are all time (store.history). */
  const DAILY_KEEP = 400;
  const p2 = n => (n < 10 ? '0' : '') + n;
  const dayKey = ts => { const d = new Date(ts); return d.getFullYear() + '-' + p2(d.getMonth() + 1) + '-' + p2(d.getDate()); };
  function dailyAdd(now, dt) {
    if (!store.daily || typeof store.daily !== 'object') store.daily = {};
    const k = dayKey(now), fresh = !(k in store.daily);
    store.daily[k] = Math.round(((store.daily[k] || 0) + dt) * 10) / 10;
    if (fresh) { const ks = Object.keys(store.daily).sort(); if (ks.length > DAILY_KEEP) ks.slice(0, ks.length - DAILY_KEEP).forEach(x => delete store.daily[x]); }
  }
  const LS = { range: 'day', sel: -1, all: false };
  const LS_RANGES = [['day', 'Day'], ['week', 'Week'], ['month', 'Month']];
  const lsDay = (base, back) => { const d = new Date(base); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() - back); return d; };
  const lsSum = (from, to) => { let t = 0; const D = store.daily || {}; for (let d = new Date(from); d <= to; d.setDate(d.getDate() + 1)) t += D[dayKey(d)] || 0; return t; };
  function lsBars() {                                    /* [{ label, name, sec, days }] oldest first, last = the current period */
    const now = new Date(), out = [], WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    if (LS.range === 'day') {
      for (let i = 6; i >= 0; i--) { const d = lsDay(now, i); out.push({ label: WD[d.getDay()].slice(0, 3), name: i === 0 ? 'Today' : i === 1 ? 'Yesterday' : WD[d.getDay()] + ' ' + d.getDate() + ' ' + MO[d.getMonth()], sec: (store.daily || {})[dayKey(d)] || 0, days: 1 }); }
    } else if (LS.range === 'week') {
      const mon = lsDay(now, (now.getDay() + 6) % 7);    /* Monday of this week */
      for (let i = 7; i >= 0; i--) {
        const a = new Date(mon); a.setDate(a.getDate() - i * 7); const b = new Date(a); b.setDate(b.getDate() + 6);
        out.push({ label: a.getDate() + '/' + (a.getMonth() + 1), name: i === 0 ? 'This week' : a.getDate() + ' ' + MO[a.getMonth()] + ' – ' + b.getDate() + ' ' + MO[b.getMonth()], sec: lsSum(a, b), days: i === 0 ? (now.getDay() + 6) % 7 + 1 : 7 });
      }
    } else {
      for (let i = 5; i >= 0; i--) {
        const a = new Date(now.getFullYear(), now.getMonth() - i, 1, 12), b = new Date(a.getFullYear(), a.getMonth() + 1, 0, 12);
        out.push({ label: MO[a.getMonth()], name: i === 0 ? 'This month' : MO[a.getMonth()] + ' ' + a.getFullYear(), sec: lsSum(a, b), days: i === 0 ? now.getDate() : b.getDate() });
      }
    }
    return out;
  }
  const lsHM = sec => { sec = Math.round(sec); if (sec < 60) return sec + ' s'; const m = Math.round(sec / 60); return m < 60 ? m + ' min' : Math.floor(m / 60) + ' h ' + (m % 60) + ' min'; };
  function lsChartHTML() {
    const bars = lsBars(); if (LS.sel < 0 || LS.sel >= bars.length) LS.sel = bars.length - 1;
    const max = Math.max(60, ...bars.map(b => b.sec)), sel = bars[LS.sel];
    const seg = `<div class="af-seg ls-seg" role="tablist" aria-label="Chart range">${LS_RANGES.map(([k, l]) => `<button type="button" role="tab" data-ls-range="${k}" aria-selected="${LS.range === k}" class="${LS.range === k ? 'on' : ''}">${l}</button>`).join('')}</div>`;
    const cols = bars.map((b, i) => `<button type="button" class="ls-col${i === LS.sel ? ' on' : ''}" data-ls-bar="${i}" aria-label="${escapeHtml(b.name)}: ${lsHM(b.sec)}"><span class="ls-bar"><i style="height:${b.sec > 0 ? Math.max(3, Math.round(b.sec / max * 100)) : 0}%"></i></span><em>${escapeHtml(b.label)}</em></button>`).join('');
    const best = bars.reduce((a, b) => (b.sec > a.sec ? b : a), bars[0]), total = bars.reduce((n, b) => n + b.sec, 0);
    const bestL = LS.range === 'day' ? 'Best day' : LS.range === 'week' ? 'Best week' : 'Best month';
    const legend = total > 0 ? '' : '<small>Play some music to fill the chart</small>';
    return `${seg}<div class="ls-card"><div class="ls-sel"><span>${escapeHtml(sel.name)}</span><b>${sel.sec > 0 ? lsHM(sel.sec) : '0 min'}</b>${legend}</div><div class="ls-chart">${cols}</div><div class="ls-foot"><div><span>Total</span><b>${lsHM(total)}</b></div><div><span>${bestL}</span><b>${best.sec > 0 ? escapeHtml(best.label) + ' · ' + lsHM(best.sec) : '–'}</b></div></div></div>`;
  }
  const LS_TABS = ['most', 'time', 'music'];               /* chips kept: Most played, Listening time, Music director (Recent, Least played, Artist removed) */
  const lsInit = n => escapeHtml(String(n || '?').trim().slice(0, 1).toUpperCase());
  function lsListHTML() {
    if (!LS_TABS.includes(HL.tab)) { HL.tab = 'most'; HL.group = null; }
    const chips = HL_TABS.filter(([k]) => LS_TABS.includes(k)).map(([k, l]) => `<button type="button" class="hl-chip${!HL.group && HL.tab === k ? ' on' : ''}" data-ls-tab="${k}">${l}</button>`).join('');
    const isGroup = !HL.group && (HL.tab === 'artist' || HL.tab === 'music');
    let head = '', rows = '', more = '';
    if (!hlRecs().length) rows = '<div class="hl-empty">Play some music. Your most played songs, listening time and favourite artists will show up here.</div>';
    else if (isGroup) {
      const g = hlGroups(HL.tab), shown = LS.all ? g : g.slice(0, 10), top = Math.max(1, ...g.map(x => x.count));
      rows = shown.map((x, i) => `<button type="button" class="ls-row" data-ls-group="${escapeHtml(x.name)}"><span class="ls-rk">${i + 1}</span><div class="hl-ico">${lsInit(x.name)}</div><div class="ls-info"><div class="ls-top"><span class="hl-t">${escapeHtml(x.name)}</span><span class="ls-val">${plural(x.count, 'play')}</span></div><div class="ls-track"><i style="width:${Math.max(3, Math.round(x.count / top * 100))}%"></i></div><div class="hl-s">${lsHM(x.totalSec)} · ${plural(x.tracks, 'song')}</div></div></button>`).join('');
      if (!g.length) rows = '<div class="hl-empty">No ' + (HL.tab === 'music' ? 'music director tags' : 'artists') + ' in your history yet.</div>';
      if (g.length > 10) more = `<button type="button" class="hl-more" data-ls-all>${LS.all ? 'Show less' : 'Show all ' + g.length}</button>`;
    } else {
      const a = hlTracks(), shown = LS.all ? a : a.slice(0, 10), T = HL.group ? 'most' : HL.tab;
      const mc = Math.max(1, ...hlRecs().map(r => r.count)), mt = Math.max(1, ...hlRecs().map(r => r.totalSec));
      if (HL.group) head = `<button type="button" class="hl-back" data-ls-back>‹ ${escapeHtml(HL.group.name)}</button>`;
      rows = shown.map((r, i) => {
        const s = byId(r.id), byTime = T === 'time', pctv = byTime ? r.totalSec / mt : r.count / mc;
        const val = byTime ? lsHM(r.totalSec) : plural(r.count, 'play'), sub = T === 'recent' ? hlWhen(r.last) : byTime ? plural(r.count, 'play') : lsHM(r.totalSec);
        return `<button type="button" class="ls-row" data-ls-play="${escapeHtml(r.id)}"><span class="ls-rk">${i + 1}</span><div class="song-thumb" style="background-image:url('${s.art}')"></div><div class="ls-info"><div class="ls-top"><span class="hl-t">${escapeHtml(r.title)}</span><span class="ls-val">${val}</span></div><div class="ls-track"><i style="width:${Math.max(3, Math.round(pctv * 100))}%"></i></div><div class="hl-s">${escapeHtml(r.artist)}${r.musicDirector ? ' · ' + escapeHtml(r.musicDirector) : ''} · ${sub}</div></div></button>`;
      }).join('');
      if (!a.length) rows = '<div class="hl-empty">Nothing here yet.</div>';
      if (a.length > 10) more = `<button type="button" class="hl-more" data-ls-all>${LS.all ? 'Show less' : 'Show all ' + a.length}</button>`;
    }
    return `<h3 class="set-side-h">Top music · all time</h3><div class="hl-chips ls-chips">${chips}</div>${head}<div class="ls-list">${rows}</div>${more}`;
  }
  function lsSideHTML(ico, lab, P) {
    return `<div class="ls-page">${lsChartHTML()}${lsListHTML()}
      <div class="settings-group set-reset"><button class="settings-row" type="button" data-act="resetMost" data-search="reset most listened">${ico(P.reset, true)}${lab('Reset most-listened data', 'Clears play counts, listening time, the chart and Most Played')}<span class="settings-value chip">Reset</span></button></div></div>`;
  }
  const lsRedraw = () => { if (window.__side === 'ls') renderSettings(); };
  document.addEventListener('click', e => {                /* #setSide is created later in the script, so listen on the document */
    if (window.__side !== 'ls' || !e.target.closest('#setSide')) return;
    const t = e.target.closest('[data-ls-range],[data-ls-bar],[data-ls-tab],[data-ls-group],[data-ls-back],[data-ls-all],[data-ls-play]'); if (!t) return;
    const d = t.dataset; buzz(6);
    if (d.lsRange) { LS.range = d.lsRange; LS.sel = -1; }
    else if (d.lsBar !== undefined) LS.sel = +d.lsBar;
    else if (d.lsTab) { HL.tab = d.lsTab; HL.group = null; LS.all = false; }
    else if (d.lsGroup) { HL.group = { kind: HL.tab, name: d.lsGroup }; LS.all = false; }
    else if ('lsBack' in d) { HL.group = null; LS.all = false; }
    else if ('lsAll' in d) LS.all = !LS.all;
    else if (d.lsPlay) { const list = hlTracks().map(r => byId(r.id)).filter(Boolean), s = byId(d.lsPlay); if (s) playCollection(list, false, s); return; }
    lsRedraw();
  });
