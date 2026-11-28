  /* ===== step 84: playlist add mode > "Filter" chip + filter panel =====
     The chip sits in the Songs / Albums tab row of the add screen ("Filter" or "Filter · n"). It opens a bottom panel (like the queue panel):
     role tabs Music director (first) / Singer (ONE role at a time; switching role drops the other role's ticks), a check list of the people of that role (song count per person, counted with the OTHER roles'
     ticks applied, 0 = greyed), the ticked people as chips on top, a search box pinned at the bottom and a live "Show n songs · m albums" button.
     Ticks inside the single active role = OR (one or many people). Show / close / backdrop go back to the add screen, which is redrawn with the filtered Songs and Albums.
     The filter resets when add mode ends (plAddInject). State: window.__pf = { sel: [{ role, key }], role, q }. */
  const PF_ROLES = [['music', 'Music director'], ['singer', 'Singer']];
  const PF_SHORT = { music: 'MD', singer: 'Singer' };
  const PF_MAX = 200;
  window.__pf = { sel: [], role: 'music', q: '' };
  const pfActive = () => window.__pf.sel.length > 0;
  function pfReset() { window.__pf.sel = []; window.__pf.role = 'music'; window.__pf.q = ''; }
  function pfOk(s, except) {                                     /* every role that has ticks must match (OR inside a role), except the role being counted */
    const by = {}; window.__pf.sel.forEach(e => { if (e.role !== except) (by[e.role] = by[e.role] || []).push(e.key); });
    return Object.keys(by).every(r => namesByRole(s, r).some(n => by[r].includes(akey(n))));
  }
  const pfTest = s => pfOk(s, null);
  const pfAlbumOk = a => !pfActive() || paPlayable(a).some(pfTest);
  function pfCounts() {
    let songs = 0; const albums = new Set();
    allSongs.forEach(s => { if (s && !s.missing && pfTest(s)) { songs++; if (s.album && !noAlbumName(s.album)) albums.add(s.album); } });
    return { songs, albums: albums.size };
  }
  function pfRedrawAdd() {                                       /* back on the add screen: rebuild the lists with the filter */
    const box = $('plAddBox'), t = plAddTarget();
    if (box && t && t.id === window.__plAdd) { plAddFill(box, t); }
  }
  let pfWrap = null;
  function pfBuild() {
    if (pfWrap) return pfWrap;
    pfWrap = document.createElement('div'); pfWrap.className = 'plf-wrap'; pfWrap.setAttribute('aria-hidden', 'true');
    pfWrap.innerHTML = `<div class="plf-back"></div><div class="plf-panel" role="dialog" aria-label="Filter">
      <div class="plf-drag"></div>
      <div class="plf-head"><b>Filter</b><button type="button" class="plf-clear" data-plf="clear">Clear</button><button type="button" class="plf-x" data-plf="close" aria-label="Close filter"><svg viewBox="0 0 24 24"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg></button></div>
      <div class="plf-sel" id="plfSel"></div>
      <div class="plf-roles" role="tablist" id="plfRoles"></div>
      <div class="plf-list" id="plfList"></div>
      <div class="plf-bottom"><div class="plf-search"><svg viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5"/><line x1="20" y1="20" x2="15.3" y2="15.3"/></svg><input id="plfIn" type="search" inputmode="search" autocomplete="off" spellcheck="false" placeholder="Search artist" aria-label="Search artist"></div>
        <button type="button" class="plf-show" id="plfShow" data-plf="close"></button></div></div>`;
    phone.appendChild(pfWrap);
    pfWrap.addEventListener('click', e => {
      const t = e.target;
      if (t.closest('.plf-back') || t.closest('[data-plf="close"]')) { pfClose(); return; }
      if (t.closest('[data-plf="clear"]')) { buzz(8); window.__pf.sel = []; pfRender(); return; }
      const rt = t.closest('[data-plf-role]'); if (rt) { buzz(6); window.__pf.sel = window.__pf.sel.filter(e => e.role === rt.dataset.plfRole); window.__pf.role = rt.dataset.plfRole; window.__pf.q = ''; $('plfIn').value = ''; pfRender(); return; }
      const ch = t.closest('[data-plf-rm]'); if (ch) { buzz(6); const [r, k] = ch.dataset.plfRm.split('\u0001'); window.__pf.sel = window.__pf.sel.filter(e => !(e.role === r && e.key === k)); pfRender(); return; }
      const row = t.closest('[data-plf-key]'); if (row) {
        buzz(6); const k = row.dataset.plfKey, r = window.__pf.role, has = window.__pf.sel.some(e => e.role === r && e.key === k);
        window.__pf.sel = has ? window.__pf.sel.filter(e => !(e.role === r && e.key === k)) : window.__pf.sel.filter(e => e.role === r).concat([{ role: r, key: k }]);   /* only one role at a time */
        pfRender(true);
      }
    });
    $('plfIn').addEventListener('input', e => { window.__pf.q = e.target.value; pfRender(true); });
    return pfWrap;
  }
  function pfRender(keepScroll) {
    const w = pfBuild(), pf = window.__pf, role = pf.role, listEl = $('plfList'), st = keepScroll ? listEl.scrollTop : 0;
    const nm = r => (PF_ROLES.find(x => x[0] === r) || ['', r])[1];
    $('plfSel').innerHTML = pf.sel.length ? pf.sel.map(e => `<button type="button" class="plf-chip" data-plf-rm="${escapeHtml(e.role + '\u0001' + e.key)}"><em>${PF_SHORT[e.role]}</em>${escapeHtml(sfName(e.key))}<svg viewBox="0 0 24 24"><line x1="7" y1="7" x2="17" y2="17"/><line x1="17" y1="7" x2="7" y2="17"/></svg></button>`).join('') : '';
    $('plfSel').classList.toggle('on', pf.sel.length > 0);
    w.querySelector('.plf-clear').hidden = !pf.sel.length;
    $('plfRoles').innerHTML = PF_ROLES.map(([r, l]) => { const n = pf.sel.filter(e => e.role === r).length; return `<button type="button" role="tab" class="plf-role${r === role ? ' on' : ''}" aria-selected="${r === role}" data-plf-role="${r}">${l}${n ? '<small>' + n + '</small>' : ''}</button>`; }).join('');
    const q = String(pf.q || '').toLowerCase().trim(), picked = new Set(pf.sel.filter(e => e.role === role).map(e => e.key));
    let people = namesForRole(role).filter(e => !q || e.name.toLowerCase().includes(q));
    const total = people.length; people = people.slice(0, PF_MAX);
    const rows = people.map(e => {
      const n = e.songs.filter(s => s && !s.missing && pfOk(s, role)).length, on = picked.has(e.key);
      return `<button type="button" class="plf-row${on ? ' on' : ''}${n ? '' : ' zero'}" data-plf-key="${escapeHtml(e.key)}" role="checkbox" aria-checked="${on}"><span class="plf-box">${on ? PA_TICK : ''}</span><span class="plf-nm">${escapeHtml(e.name)}</span><span class="plf-n">${plural(n, 'song')}</span></button>`;
    }).join('');
    listEl.innerHTML = rows ? rows + (total > PF_MAX ? `<div class="pa-hint">Showing ${PF_MAX} of ${total}. Search to narrow it down.</div>` : '') : `<div class="pa-none">${q ? 'No ' + nm(role).toLowerCase() + ' found' : 'No ' + nm(role).toLowerCase() + ' tags in your music'}</div>`;
    listEl.scrollTop = st;
    const c = pfCounts(); $('plfShow').textContent = pf.sel.length ? 'Show ' + plural(c.songs, 'song') + ' · ' + plural(c.albums, 'album') : 'Show all';
  }
  function pfOpen() {
    const w = pfBuild(); window.__pf.q = ''; $('plfIn').value = ''; pfRender();
    w.setAttribute('aria-hidden', 'false'); void w.offsetWidth; w.classList.add('show');
  }
  function pfClose() {
    if (!pfWrap || !pfWrap.classList.contains('show')) return;
    pfWrap.classList.remove('show'); pfWrap.setAttribute('aria-hidden', 'true'); buzz(8);
    $('plfIn').blur(); pfRedrawAdd();
  }
  document.addEventListener('click', e => {                        /* capture: the chip and the "clear filter" button inside the add screen */
    const box = e.target.closest('#plAddBox'); if (!box) return;
    const fb = e.target.closest('[data-pa-filter]'), cl = e.target.closest('[data-pa-fclear]');
    if (!fb && !cl) return;
    e.stopPropagation();
    if (fb) { buzz(8); pfOpen(); return; }
    buzz(8); pfReset(); pfRedrawAdd();
  }, true);
