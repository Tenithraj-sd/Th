# 24 ── tabs above the mini player, search-row filter (80/20), person page = sub page for swipe-back
rep("  <nav class=\"mini-nav\" id=\"miniNav\" aria-label=\"Pages\">", "  <div class=\"subtabs\" id=\"subTabs\" role=\"tablist\" aria-label=\"Sections\" hidden></div>\n  <nav class=\"mini-nav\" id=\"miniNav\" aria-label=\"Pages\">")
rep("      <div class=\"right-actions\">", "      <button class=\"sf-btn\" id=\"btnSearchFilter\" type=\"button\" aria-label=\"Filter by artist\" title=\"Filter by artist and role\"><svg viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><polygon points=\"22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3\"/></svg><span class=\"sf-n\" hidden></span></button>\n      <div class=\"right-actions\">")
rep("    const openKind = () => { for (const k in KIND_PAGE)", "    const openKind = () => { if (currentPage === 2 && artistFilter.key) return 'artist'; for (const k in KIND_PAGE)")
rep("  function openView(kind, val) {\n    view[kind] = val;", "  function openView(kind, val) {\n    if (kind === 'artist' && val == null) artistFilter.key = null;\n    view[kind] = val;")
rep("    syncMiniNav(i);\n    renderTab(i);", "    syncMiniNav(i);\n    renderTab(i);\n    syncSubTabs();")
rep("    if (!searchQuery && !e.target.closest('.search-bar') && !e.target.closest('.search-results') && !e.target.closest('.mini-nav')) hideSearchBar();",
    "    if (!searchQuery && !songFilter.ents.length && !sheet.classList.contains('open') && !e.target.closest('.search-bar') && !e.target.closest('.sf-btn') && !e.target.closest('.search-results') && !e.target.closest('.mini-nav')) hideSearchBar();")
rep("    if (!q) { hideSearchResults(); return; }\n    const matches = searchSongs(q);\n    if (!matches.length) {\n      searchResults.innerHTML = `<div class=\"search-empty\">No songs match \"${escapeHtml(searchQuery)}\"</div>`;",
    "    if (!q && !songFilter.ents.length) { hideSearchResults(); return; }\n    const matchesAll = sfApply(q ? searchSongs(q, 1000) : allSongs); sfLast = matchesAll;\n    const matches = matchesAll.slice(0, 300);\n    if (!matches.length) {\n      searchResults.innerHTML = sfHeadHTML(matchesAll) + `<div class=\"search-empty\">No songs match ${q ? '\"' + escapeHtml(searchQuery) + '\"' : 'this filter'}</div>`;\n      sfBindHead(matchesAll);")
rep("    searchResults.innerHTML = matches.map(s => {", "    searchResults.innerHTML = sfHeadHTML(matchesAll) + matches.map(s => {")
rep("    searchResults.classList.add('show');\n    searchResults.querySelectorAll('.search-result').forEach(el => {", "    searchResults.classList.add('show');\n    sfBindHead(matchesAll);\n    searchResults.querySelectorAll('.search-result').forEach(el => {")
rep("  $('homeList').innerHTML = '<div class=\"sk-row\"></div>'.repeat(7);\n", """  { const _ra = renderArtists, _rb = renderAlbums;      /* keep the tab bar above the mini player in step with these pages */
    renderArtists = function () { _ra(); syncSubTabs(); };
    renderAlbums = function () { _rb(); syncSubTabs(); }; }
""")
SFJS = r"""  /* ===== tabs above the mini player (Artists: Artist / Singer / Lyricist / Music director; Albums: Album / Single). No bar any more: a round filter button opens them in a popup ===== */
  function subTabModel() {
    if (currentPage === 2 && !artistFilter.key && !view.artist) return { items: AF_TABS, active: artistFilter.role, set: k => { artistFilter.role = k; renderArtists(); } };
    if (currentPage === 3 && !view.album) return { items: ALBUM_TABS, active: albumTab, set: k => { albumTab = k; renderAlbums(); } };
    return null;
  }
  function subTabGo(key, dir) {
    const m = subTabModel(); if (!m || key === m.active) return;
    const d = dir || (m.items.findIndex(x => x[0] === key) > m.items.findIndex(x => x[0] === m.active) ? 1 : -1);
    buzz(8); m.set(key);
    const pg = pagerTrack.children[currentPage]; if (pg) pg.scrollTop = 0;
    const box = $(currentPage === 2 ? 'artistList' : 'albumList');
    if (box) { box.classList.remove('tab-in-r', 'tab-in-l'); void box.offsetWidth; box.classList.add(d > 0 ? 'tab-in-r' : 'tab-in-l'); }
  }
  function syncSubTabs() { syncSubSearch(); }
  /* ===== pull-down search for every page except Home: a search bar opens above the mini player and filters THAT page only ===== */
  let subQ = '', subCtx = '';
  const subSearchOpen = () => { const e = $('subSearch'); return !!e && e.classList.contains('open'); };
  const ctxKey = () => currentPage + '|' + (view.playlist || '') + '|' + (view.album || '') + '|' + (view.artist || '') + '|' + (artistFilter.key || '');
  const inDetail = () => (currentPage === 1 && view.playlist) || (currentPage === 3 && view.album) || (currentPage === 2 && (view.artist || artistFilter.key));
  const ctxQ = () => currentPage === 3 && !view.album ? albumQ : currentPage === 2 && !inDetail() ? artistFilter.q : subQ;
  function ctxPlaceholder() {
    if (inDetail()) return 'Search these songs';
    if (currentPage === 1) return 'Search playlists';
    if (currentPage === 3) return albumTab === 'single' ? 'Search singles' : 'Search albums';
    return 'Search ' + (AF_NOUN[artistFilter.role] || 'artists');
  }
  function applyArtistQ() {                         /* hide the rows / cards of the open page that do not match the search text */
    const qq = String(ctxQ() || '').toLowerCase().trim(); let n = 0;
    const pg = pagerTrack.children[currentPage]; if (!pg) return;
    let nodes;
    if (inDetail()) nodes = pg.querySelectorAll('.song-item');
    else if (currentPage === 1) nodes = pg.querySelectorAll('.playlist-card[data-open]');
    else if (currentPage === 2) nodes = pg.querySelectorAll('.af-name, .album-card[data-n]');
    else nodes = [];
    nodes.forEach(r => { const hit = !qq || (r.dataset.n || r.textContent).toLowerCase().includes(qq); r.hidden = !hit; if (hit) n++; });
    const none = $('afNone'); if (none) none.hidden = n > 0 || !qq;
  }
  window.__subSongFilter = list => {                /* songRowsHTML asks: while a sub page search is typed, only matching songs are listed */
    if (!subQ || !inDetail()) return list;
    const toks = subQ.toLowerCase().trim().split(/\s+/).filter(Boolean); if (!toks.length) return list;
    return list.filter(x => { const h = (x.title + ' ' + x.artist + ' ' + x.album + ' ' + (x.musicDirector || '') + ' ' + (x.lyricist || '')).toLowerCase(); return toks.every(t => h.includes(t)); });
  };
  let _sqRaf = 0;
  const redrawDetail = () => { cancelAnimationFrame(_sqRaf); _sqRaf = requestAnimationFrame(() => renderTab(currentPage)); };
  function openSubSearch() {
    const e = $('subSearch'), i = $('ssInput'); if (!e || !i) return;
    subCtx = ctxKey(); i.placeholder = ctxPlaceholder(); i.setAttribute('aria-label', i.placeholder);
    e.hidden = false; e.classList.add('open'); i.value = ctxQ() || ''; setTimeout(() => i.focus(), 60);
  }
  function closeSubSearch(clear) {
    const e = $('subSearch'), i = $('ssInput'); if (!e) return;
    e.classList.remove('open'); if (i) i.blur();
    if (clear !== false) {
      const wasAlbums = !!albumQ, wasDetail = !!subQ && inDetail();
      artistFilter.q = ''; subQ = ''; if (i) i.value = ''; applyArtistQ();
      if (wasAlbums) { albumQ = ''; if (currentPage === 3 && !view.album) renderAlbums(); }
      if (wasDetail) redrawDetail();
    }
    syncSubSearch();
  }
  function syncSubSearch() {                        /* filter buttons only on the Artists / Albums main lists; the bar itself only while it is open */
    const e = $('subSearch'); if (!e) return;
    const main2 = currentPage === 2 && !inDetail(), main3 = currentPage === 3 && !view.album;
    const fa = $('ssFilter'), fb = $('ssFilterA'); if (fa) fa.hidden = !main2; if (fb) fb.hidden = !main3;
    if (e.classList.contains('open') && subCtx !== ctxKey()) { closeSubSearch(true); return; }
    e.hidden = !(main2 || main3 || e.classList.contains('open'));
  }
  function openPageSearch() {                       /* pull-down on any page but Home */
    if (currentPage === 4) { const i = $('settingsSearch'); if (i) { i.scrollIntoView({ block: 'center' }); i.focus(); } return; }
    if (currentPage === 0) { showSearchBar(true); return; }
    if (!subSearchOpen()) openSubSearch(); else { const i = $('ssInput'); if (i) i.focus(); }
  }
  $('ssClose').addEventListener('click', () => { buzz(6); closeSubSearch(true); });
  $('ssInput').addEventListener('input', e => {
    const v = e.target.value;
    if (currentPage === 3 && !view.album) { albumQ = v; renderAlbums(); }
    else if (inDetail()) { subQ = v; redrawDetail(); }
    else { if (currentPage === 2) artistFilter.q = v; else subQ = v; applyArtistQ(); }
  });
  /* ===== round filter button: hold and slide (like the sleep timer) ===== */
  const FAN_H = { artist: 'All', singer: 'Singer', lyricist: 'Lyricist', music: 'Music', album: 'Album', single: 'Single' };
  const FAN_L = { artist: 'All', singer: 'Singer', lyricist: 'Lyricist', music: 'Music director', album: 'Album', single: 'Single' };
  function bindFilterFan(btn, tabs, getActive, setTab) {      /* hold the round button and slide to a choice, release to pick; a plain tap goes to the next choice */
    const items = tabs.map(k => ({ v: k, l: FAN_L[k], h: '<b class="sm">' + FAN_H[k] + '</b>' }));
    const go = k => { if (k !== getActive()) setTab(k); };       /* no pop-up message after a pick */
    initHoldFan(btn, items, it => go(it.v), () => { const i = tabs.indexOf(getActive()); go(tabs[(i + 1) % tabs.length]); }, { host: phone, cur: it => it.v === getActive() });
  }
  bindFilterFan($('ssFilter'), AF_TABS.map(x => x[0]), () => artistFilter.role, k => subTabGo(k));
  bindFilterFan($('ssFilterA'), ALBUM_TABS.map(x => x[0]), () => albumTab, k => subTabGo(k));
  $('ssInput').addEventListener('keydown', e => { if (e.key === 'Enter') e.target.blur(); });
  /* ===== search-row filter: several people, each with a role (Singer / Lyricist / Music director / any) ===== */
  const songFilter = { ents: [], any: false };      /* ents: { key, role: 'any' | 'singer' | 'lyricist' | 'music' } */
  let sfLast = [];
  const SF_ROLE_NAME = r => r === 'any' ? 'Any role' : afRoleName(r);
  function sfTest(s, e) {
    if (e.role === 'any') return AF_ROLES.some(r => namesByRole(s, r[0]).some(n => akey(n) === e.key));
    return namesByRole(s, e.role).some(n => akey(n) === e.key);
  }
  function sfApply(list) {
    const es = songFilter.ents; if (!es.length) return list;
    return list.filter(s => songFilter.any ? es.some(e => sfTest(s, e)) : es.every(e => sfTest(s, e)));
  }
  function sfPeople() {                             /* every name, with the roles it has and a song count per role */
    const idx = afIndex(), map = new Map();
    AF_ROLES.forEach(([role]) => idx[role].forEach(e => {
      let p = map.get(e.key); if (!p) { p = { key: e.key, name: e.name, roles: {} }; map.set(e.key, p); }
      p.roles[role] = e.songs.length;
    }));
    return [...map.values()].sort((a, b) => a.name.localeCompare(b.name));
  }
  function sfName(key) { const idx = afIndex(); for (const r of AF_ROLES) if (idx[r[0]].has(key)) return idx[r[0]].get(key).name; return key; }
  function sfSync() {
    const b = $('btnSearchFilter'); if (!b) return;
    const n = songFilter.ents.length, c = b.querySelector('.sf-n');
    b.classList.toggle('on', n > 0); c.hidden = !n; c.textContent = n;
  }
  function sfHeadHTML(all) {
    if (!songFilter.ents.length) return '';
    const parts = songFilter.ents.map(e => `<span class="sf-tag"><em>${SF_ROLE_NAME(e.role)}</em>${escapeHtml(sfName(e.key))}</span>`).join(`<b class="sf-or">${songFilter.any ? 'or' : '+'}</b>`);
    return `<div class="sf-head"><div class="sf-tags">${parts}</div>
      <div class="sf-sub">${plural(all.length, 'song')}${all.length > 300 ? ' (first 300 shown)' : ''}</div>
      <div class="sf-acts"><button type="button" data-sf-play>Play this</button><button type="button" data-sf-queue>Queue this</button><button type="button" data-sf-edit>Edit</button><button type="button" data-sf-clear>Clear</button></div></div>`;
  }
  function sfBindHead(all) {
    const on = (sel, fn) => { const b = searchResults.querySelector(sel); if (b) b.addEventListener('click', e => { e.stopPropagation(); buzz(8); fn(); }); };
    on('[data-sf-play]', () => { if (!all.length) return; hideSearchResults(); playCollection(all, false); });
    on('[data-sf-queue]', () => queueAll(all));
    on('[data-sf-edit]', () => openSongFilter());
    on('[data-sf-clear]', () => { songFilter.ents = []; songFilter.any = false; sfSync(); renderSearchResults(); });
  }
  function openSongFilter() {                       /* one screen: search box, tap a person to add, chips, All / Any, one Show button */
    const f = songFilter, people = sfPeople();
    const setHead = (t, sub) => { sheetHead.innerHTML = `<div><h3 id="sheetTitle">${t}</h3>${sub ? `<p class="sheet-sub">${sub}</p>` : ''}</div>`; };
    const backBtn = `<button class="sheet-action" data-back type="button">${ICON.back}<span>Back</span></button>`;
    function main() {
      setHead('Filter songs');
      f.ents.forEach(e => { const rs = afRolesOf(e.key); if (rs.length === 1) e.role = rs[0][0]; });   /* one role only: that role, never "Any" */
      sheetBody.innerHTML = `<div class="af-search"><input id="sfQ" type="search" inputmode="search" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Search a singer, lyricist or music director" aria-label="Search name"></div>
        <div class="sf-chips" id="sfChips"></div><div class="sf-actrow" id="sfAct"></div><div id="sfList"></div>`;
      const chipsEl = sheetBody.querySelector('#sfChips'), actEl = sheetBody.querySelector('#sfAct'), listEl = sheetBody.querySelector('#sfList'), inp = sheetBody.querySelector('#sfQ');
      const drawChips = () => {
        chipsEl.innerHTML = f.ents.map((e, i) => {
          const multi = afRolesOf(e.key).length > 1;
          return `<span class="sf-chip"><button type="button" class="sf-chip-b" ${multi ? `data-edit="${i}"` : 'tabindex="-1"'}><span class="sf-chip-n">${escapeHtml(sfName(e.key))}</span><em>${SF_ROLE_NAME(e.role)}${multi ? ' ▾' : ''}</em></button><button type="button" class="sf-chip-x" data-rm="${i}" aria-label="Remove">${AF_X}</button></span>`;
        }).join('') + (f.ents.length ? '<button type="button" class="sf-clear" data-clear>Clear</button>' : '');
      };
      const drawAct = () => {
        const n = f.ents.length ? sfApply(allSongs).length : 0;
        actEl.innerHTML = (f.ents.length > 1 ? `<div class="af-seg sf-mode" role="tablist" aria-label="Match"><button type="button" data-mode="all" class="${f.any ? '' : 'on'}">All</button><button type="button" data-mode="any" class="${f.any ? 'on' : ''}">Any</button></div>` : '')
          + `<button class="btn-pill primary sf-show" type="button" data-show ${n ? '' : 'disabled'}>${f.ents.length ? 'Show ' + plural(n, 'song') : 'Pick a person'}</button>`;
      };
      const drawList = () => {
        const qq = inp.value.toLowerCase().trim(), ls = (qq ? people.filter(p => p.name.toLowerCase().includes(qq)) : people), shown = ls.slice(0, 80);
        const row = p => `<button class="sheet-action" data-k="${escapeHtml(p.key)}" type="button">${sv('<circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7"/>')}<span>${escapeHtml(p.name)}</span><em class="gap-sub">${f.ents.some(e => e.key === p.key) ? '✓ ' : ''}${AF_ROLES.filter(r => p.roles[r[0]]).map(r => r[1] + ' ' + p.roles[r[0]]).join(' · ')}</em></button>`;
        listEl.innerHTML = shown.length ? shown.map(row).join('') + (ls.length > shown.length ? `<p class="af-hint">${ls.length - shown.length} more: type to narrow</p>` : '') : '<p class="af-hint">No match</p>';
      };
      const redraw = () => { sfSync(); drawChips(); drawAct(); drawList(); };
      inp.oninput = drawList;
      sheetBody.onclick = e => {
        const b = e.target.closest('button'); if (!b || b.disabled) return;
        if (b.dataset.rm !== undefined) { f.ents.splice(+b.dataset.rm, 1); redraw(); }
        else if (b.dataset.clear !== undefined) { f.ents = []; f.any = false; redraw(); }
        else if (b.dataset.edit !== undefined) role(+b.dataset.edit);
        else if (b.dataset.mode !== undefined) { f.any = b.dataset.mode === 'any'; drawAct(); }
        else if (b.dataset.show !== undefined) { closeSheet(); showSearchBar(false); sfSync(); renderSearchResults(); }
        else if (b.dataset.k !== undefined) {
          const p = people.find(x => x.key === b.dataset.k); if (!p) return;
          const rs = AF_ROLES.filter(r => p.roles[r[0]]);
          if (rs.length === 1) { add(p.key, rs[0][0]); inp.value = ''; redraw(); } else role(-1, p.key);   /* ask the role only when the person has more than one */
        }
      };
      redraw();
    }
    function add(key, rl) {
      if (f.ents.some(e => e.key === key && e.role === rl)) { showToast('Already added'); return false; }
      f.ents.push({ key, role: rl }); buzz(8); return true;
    }
    function role(i, key) {                         /* choose or change the role of one person */
      const k = i >= 0 ? f.ents[i].key : key, idx = afIndex(), cur = i >= 0 ? f.ents[i].role : '';
      const have = AF_ROLES.filter(r => idx[r[0]].has(k)).map(r => [r[0], r[1], idx[r[0]].get(k).songs.length]);
      const opts = have.length > 1 ? [['any', 'Any role', allSongs.filter(s => sfTest(s, { key: k, role: 'any' })).length]].concat(have) : have;
      setHead(escapeHtml(sfName(k)), 'Which work should match?');
      sheetBody.innerHTML = backBtn + opts.map(o => `<button class="sheet-action" data-r="${o[0]}" type="button">${ICON.note}<span>${o[1]}</span><em>${cur === o[0] ? '✓' : plural(o[2], 'song')}</em></button>`).join('');
      sheetBody.onclick = e => {
        const b = e.target.closest('button'); if (!b) return;
        if (b.dataset.back !== undefined) return main();
        if (b.dataset.r === undefined) return;
        if (i >= 0) { f.ents[i].role = b.dataset.r; buzz(6); } else add(k, b.dataset.r);
        sfSync(); main();
      };
    }
    openSheet('<div></div>', '', () => main());
  }
  $('btnSearchFilter').addEventListener('click', () => { buzz(8); openSongFilter(); });
  sfSync();
  function bindArtistFilter(el) {"""
rep("  function bindArtistFilter(el) {", SFJS)
rep("</head>", """<style id="yo-p38-css">
  /* tabs above the mini player */
    display: flex; gap: .3rem; padding: .25rem; border-radius: 9999px; background: var(--d-surface-2); border: 1px solid var(--d-border); box-shadow: 0 8px 24px rgba(0,0,0,.4);
    transition: bottom .4s var(--ease); }
  .page[data-page="2"] .page-content, .page[data-page="3"] .page-content { padding-bottom: calc(112px + 60px + var(--safe-bot)); }
  /* search row: 80% search bar + 20% filter button */
  .top-floating-bar.open { grid-template-columns: minmax(0, 4fr) minmax(0, 1fr); }
  .top-floating-bar:not(.open) .sf-btn { display: none; }
  .sf-btn { position: relative; align-self: stretch; min-height: 2.75rem; padding: 0; border-radius: 9999px; display: grid; place-items: center; cursor: pointer;
    background: #111317; border: 1px solid #2A2C35; color: var(--d-text-sub); transition: background .2s, color .2s; -webkit-tap-highlight-color: transparent; }
  .phone.light .sf-btn { background: #F5F5FA; border-color: #C7C5D0; color: #46464F; }
  .sf-btn svg { width: 1.2rem; height: 1.2rem; }
  .sf-btn:active { transform: scale(.95); }
  .sf-btn.on { background: var(--yo-ink); color: var(--yo-on); border-color: transparent; }
  .sf-n { position: absolute; top: -.25rem; right: .15rem; min-width: 1.1rem; height: 1.1rem; padding: 0 .25rem; border-radius: 9999px; display: grid; place-items: center;
    background: var(--yo-on); color: var(--yo-ink); border: 1.5px solid var(--yo-ink); font: 800 .62rem Inter, system-ui, sans-serif; }
  .sf-n[hidden] { display: none; }
  .sf-head { padding: .5rem .5rem .6rem; border-bottom: 1px solid var(--d-border); margin-bottom: .3rem; }
  .sf-tags { display: flex; flex-wrap: wrap; gap: .35rem; align-items: center; }
  .sf-tag { display: inline-flex; gap: .4rem; align-items: center; padding: .3rem .65rem; border-radius: 9999px; background: var(--d-surface-3); font-size: .78rem; font-weight: 700; color: var(--d-text); }
  .sf-tag em { font-style: normal; font-size: .58rem; font-weight: 800; letter-spacing: .05em; text-transform: uppercase; opacity: .6; }
  .sf-or { font-size: .72rem; color: var(--d-text-sub); }
  .sf-sub { margin: .45rem 0 .1rem; font-size: .78rem; color: var(--d-text-sub); }
  .sf-acts { display: flex; gap: .4rem; margin-top: .5rem; }
  .sf-acts button { flex: 1; padding: .5rem .2rem; border-radius: 9999px; border: 1px solid var(--d-border); background: var(--d-surface-3); color: var(--d-text); font: 700 .75rem Inter, system-ui, sans-serif; }
  .sf-acts button[data-sf-play] { background: var(--yo-ink); color: var(--yo-on); border-color: transparent; }
  .sf-ent { display: flex; align-items: center; gap: .5rem; padding: .35rem 0; }
  .sf-role { flex-shrink: 0; padding: .5rem .8rem; border-radius: 9999px; background: var(--yo-ink); color: var(--yo-on); font: 800 .74rem Inter, system-ui, sans-serif; white-space: nowrap; }
  .sf-nm { flex: 1; min-width: 0; font-weight: 700; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .sf-x { width: 2rem; height: 2rem; border-radius: 50%; display: grid; place-items: center; background: var(--d-surface-3); color: var(--d-text-sub); flex-shrink: 0; }
  .sf-x svg { width: .8rem; height: .8rem; }
  .sf-mode { margin: .6rem 0; }
  .sf-foot { margin-top: .8rem; }
  .sf-foot .btn-pill[disabled] { opacity: .4; pointer-events: none; }
</style>
</head>""")
