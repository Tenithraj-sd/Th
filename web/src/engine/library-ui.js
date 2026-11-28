  /* ================================================================
     LIBRARY UI: virtual song lists, remove / delete confirmations, Trash, add songs / folders.
     ================================================================ */
  /* AURA-LIB-UI:BEGIN */
  const VLIST_MIN = 80, VLIST_OVER = 8;
  const vlistReg = new Map(); let vlistSeq = 0;
  const vlistLive = new Set(); const vMeasure = {};            /* vMeasure[numbered] = { rh, gap } measured once, reset on resize */
  /* rows as HTML, or an empty placeholder that mountVirtualLists() fills with only the rows on screen */
  const rowOpts = (o, i) => o.numbered ? { num: i + 1 } : o.home ? { home: true } : o.album ? { album: true } : null;   /* o.album: Albums > Single rows show the album name instead of the artist */   /* o.home: Home rows = art, title, playlist, add next, more */
  function songRowsHTML(songs, o) {
    if (typeof window.__subSongFilter === 'function' && currentPage !== 0) songs = window.__subSongFilter(songs);
    o = o || {};
    if (songs.length < VLIST_MIN) return songs.map((s, i) => songRowHTML(s, rowOpts(o, i))).join('');
    const k = 'v' + (++vlistSeq); vlistReg.set(k, { songs, o });
    if (vlistReg.size > 16) vlistReg.delete(vlistReg.keys().next().value);
    return '<div class="vlist" data-vkey="' + k + '"></div>';
  }
  function mountVirtualLists(root, plId) {
    root.querySelectorAll('.vlist[data-vkey]').forEach(el => {
      const e = vlistReg.get(el.dataset.vkey); vlistReg.delete(el.dataset.vkey);
      if (e) mountVList(el, e.songs, e.o, plId);
    });
  }
  function mountVList(el, songs, o, plId) {
    const page = el.closest('.page'); if (!page) { el.innerHTML = songs.map((s, i) => songRowHTML(s, rowOpts(o, i))).join(''); bindSongs(el, null, plId); return; }
    const mk = i => songRowHTML(songs[i], rowOpts(o, i));
    const keepTop = page.scrollTop, nk = o.numbered ? 'n' : o.home ? 'h' : 'p';
    let m = vMeasure[nk];
    el.style.position = 'relative';
    if (!m) {                                                 /* measure one row, in normal flow, once */
      el.innerHTML = mk(0);
      const probe = el.firstElementChild;
      m = vMeasure[nk] = { rh: (probe && probe.offsetHeight) || 64, gap: parseFloat(getComputedStyle(el.parentElement).rowGap) || 0 };
      el.innerHTML = '';
    }
    const pitch = m.rh + m.gap, rows = new Map();
    el.style.height = Math.max(0, songs.length * pitch - m.gap) + 'px';
    if (page.scrollTop !== keepTop) page.scrollTop = keepTop;
    const live = { el, sched: null };
    const update = () => {
      if (!el.isConnected) return;
      const pr = page.getBoundingClientRect(), er = el.getBoundingClientRect();
      const [a, b] = vWindow(page.scrollTop, page.scrollTop + (er.top - pr.top), page.clientHeight || 600, pitch, songs.length, VLIST_OVER);
      for (const [i, n] of rows) if (i < a || i >= b) { n.remove(); rows.delete(i); }
      const add = []; let html = '';
      for (let i = a; i < b; i++) if (!rows.has(i)) { add.push(i); html += mk(i); }
      if (!add.length) return;
      const tmp = document.createElement('div'); tmp.innerHTML = html;
      bindSongs(tmp, null, plId);
      const nodes = Array.from(tmp.children);
      for (let k = 0; k < nodes.length; k++) {
        const n = nodes[k], i = add[k];
        n.classList.remove('stagger'); n.style.animation = 'none';
        n.style.position = 'absolute'; n.style.left = '0'; n.style.right = '0'; n.style.top = (i * pitch) + 'px'; n.style.height = m.rh + 'px';
        rows.set(i, n); el.appendChild(n);
      }
    };
    let raf = 0; live.sched = () => { if (!raf) raf = requestAnimationFrame(() => { raf = 0; update(); }); };
    if (!page._vOn) {
      page._vOn = true;
      page.addEventListener('scroll', () => { for (const l of vlistLive) if (l.el.isConnected && l.el.closest('.page') === page) l.sched(); else if (!l.el.isConnected) vlistLive.delete(l); }, { passive: true });
    }
    vlistLive.add(live);
    update();
  }
  window.addEventListener('resize', () => { delete vMeasure.n; delete vMeasure.p; delete vMeasure.h; for (const l of vlistLive) if (l.el.isConnected) l.sched(); else vlistLive.delete(l); });

  /* ---- confirmations: nothing leaves the library or the phone without one ---- */
  function confirmSheet(title, note, okLabel, onOk) {
    openSheet('<h3 id="sheetTitle">' + escapeHtml(title) + '</h3>',
      '<p class="sheet-note">' + escapeHtml(note) + '</p><div class="sheet-input"><button class="btn-pill" id="cfNo" type="button">Cancel</button><button class="btn-pill danger" id="cfYes" type="button">' + escapeHtml(okLabel) + '</button></div>',
      body => { body.querySelector('#cfNo').onclick = closeSheet; body.querySelector('#cfYes').onclick = () => { closeSheet(); onOk(); }; });
  }
  function confirmRemoveSongs(songs, what) {
    if (!libStore || !songs.length) return;
    const ids = songs.map(s => s.id);
    confirmSheet('Remove ' + what + ' from your library?', 'The audio file stays on your phone and will not come back when you rescan. You can bring it back from Settings › Trash.', 'Remove', async () => {
      try { await libStore.hide(ids); showToast(ids.length === 1 ? 'Removed from library' : plural(ids.length, 'song') + ' removed'); buzz(10); }
      catch (e) { showToast('Could not remove'); }
    });
  }
  function confirmDeleteFiles(songs, what) {
    if (!libStore || !songs.length) return;
    const ids = songs.map(s => s.id);
    confirmSheet('Delete ' + what + ' from this phone?', 'The audio file will be permanently deleted from your phone’s storage. Android will ask you to confirm. This can’t be undone.', 'Delete', async () => {
      try {
        const r = (await libStore.deleteFiles(ids)) || {}, n = r.deleted | 0, f = r.failed | 0;
        showToast(r.cancelled && !n ? 'Nothing was deleted' : f ? n + ' deleted · ' + f + ' failed' : (n === 1 ? 'File deleted' : n + ' files deleted')); buzz(10);
      } catch (e) { showToast('Could not delete'); }
    });
  }
  function openAlbumManage(a) {
    openSheet('<div><h3 id="sheetTitle">' + escapeHtml(a.name) + '</h3><p class="sheet-sub">' + plural(a.songs.length, 'song') + '</p></div>',
      '<button class="sheet-action danger" id="alRm" type="button">' + ICON.trash + '<span>Remove album from library</span></button>' +
      '<button class="sheet-action danger" id="alDel" type="button">' + ICON.trash + '<span>Delete album files from phone…</span></button>',
      body => {
        body.querySelector('#alRm').onclick = () => { closeSheet(); confirmRemoveSongs(a.songs, 'this album'); };
        body.querySelector('#alDel').onclick = () => { closeSheet(); confirmDeleteFiles(a.songs, 'this album'); };
      });
  }

  /* ---- Trash ---- */
  async function openTrash() {
    const LM = LMP(); if (!LM || !libStore) return;
    let r; try { r = await LM.trash(); } catch (e) { showToast('Could not open Trash'); return; }
    renderTrashSheet((r && r.tracks) || []);
  }
  function renderTrashSheet(items) {
    const MAX = 200, shown = items.slice(0, MAX); trashCount = items.length;
    const head = '<div><h3 id="sheetTitle">Trash</h3><p class="sheet-sub">' + (items.length ? plural(items.length, 'song') + ' removed from your library' : 'Nothing here') + '</p></div>';
    const body = items.length
      ? '<button class="sheet-action" data-restore-all="1" type="button">' + ICON.plus + '<span>Restore all</span></button>' +
        '<button class="sheet-action danger" data-empty="1" type="button">' + ICON.trash + '<span>Empty Trash…</span></button>' +
        shown.map(t => '<button class="sheet-action" data-restore="' + escapeHtml(t.id) + '" type="button">' + ICON.plus + '<span>' + escapeHtml(t.title || 'Untitled') + ' · ' + escapeHtml(t.artist || 'Unknown Artist') + '</span></button>').join('') +
        (items.length > MAX ? '<p class="sheet-note">Showing the first ' + MAX + '. “Restore all” brings back everything.</p>' : '')
      : '<p class="sheet-note">Songs you remove from your library wait here until you restore them.</p>';
    openSheet(head, body, b => {
      b.onclick = async e => {
        const t = e.target && e.target.closest && e.target.closest('[data-restore],[data-restore-all],[data-empty]'); if (!t) return;
        if (t.dataset.empty) {
          closeSheet();
          confirmSheet('Empty Trash?', 'These songs are forgotten for good and will not come back when your music is rescanned. Your audio files are not deleted.', 'Empty Trash', async () => {
            try { await LMP().emptyTrash(); trashCount = 0; showToast('Trash emptied'); if (currentPage === 4) renderSettings(); } catch (err) { showToast('Could not empty Trash'); }
          });
          return;
        }
        const ids = t.dataset.restoreAll ? items.map(x => x.id) : [t.dataset.restore];
        try { await libStore.restore(ids); items = items.filter(x => ids.indexOf(x.id) < 0); showToast(plural(ids.length, 'song') + ' restored'); buzz(10); if (!items.length) closeSheet(); else renderTrashSheet(items); }
        catch (err) { showToast('Could not restore'); }
      };
    });
  }

  /* ---- library check (Settings › Check library): integrityCheck report + Repair ---- */
  function integrityRows(r) {
    const n = k => (r && r[k]) | 0, rows = [];
    if (n('danglingFavorites')) rows.push(['Favorites that point to songs no longer in the library', n('danglingFavorites')]);
    if (n('danglingPlaylistItems')) rows.push(['Playlist entries that point to songs no longer in the library', n('danglingPlaylistItems')]);
    if (n('danglingRecents')) rows.push(['Recently played entries that point to songs no longer in the library', n('danglingRecents')]);
    if (n('missingArt')) rows.push(['Cover images missing from the cache', n('missingArt')]);
    const fixable = rows.length > 0, dup = ((r && r.duplicatePaths) || []).length;
    if (dup) rows.push(['Files listed more than once (only reported, nothing is deleted)', dup]);
    return { rows: rows, fixable: fixable };
  }
  async function openIntegrity() {
    const LM = LMP(); if (!LM || !libStore) return;
    showToast('Checking your library…');
    let r; try { r = await LM.integrityCheck({ repair: false }); } catch (e) { showToast('Could not check the library'); return; }
    renderIntegritySheet(r || {});
  }
  function renderIntegritySheet(r) {
    const x = integrityRows(r), healthy = !x.rows.length;
    const head = '<div><h3 id="sheetTitle">Library check</h3><p class="sheet-sub">' + (healthy ? 'Everything looks healthy' : plural(x.rows.length, 'kind') + ' of problem found') + '</p></div>';
    const body = (healthy ? '<p class="sheet-note">Your songs, favorites, playlists and covers are consistent.</p>'
        : x.rows.map(p => '<p class="sheet-note">' + escapeHtml(p[0]) + ': <b>' + p[1] + '</b></p>').join('')) +
      (x.fixable ? '<button class="sheet-action" data-repair="1" type="button">' + ICON.plus + '<span>Repair</span></button><p class="sheet-note">Repair forgets the dead references and clears the missing covers. Your songs and audio files are not touched.</p>' : '') +
      '<button class="sheet-action" data-again="1" type="button">' + ICON.plus + '<span>Check again</span></button>';
    openSheet(head, body, b => {
      b.onclick = async e => {
        const t = e.target && e.target.closest && e.target.closest('[data-repair],[data-again]'); if (!t) return;
        const LM = LMP(); if (!LM) return;
        try {
          if (t.dataset.repair) {
            try { await LM.integrityCheck({ repair: true }); } catch (err) { showToast('Repair failed'); return; }
            await refreshUser();                               /* the plugin may have dropped dead ids from user.json: re-read it */
            showToast('Library repaired'); buzz(10);
          }
          renderIntegritySheet(await LM.integrityCheck({ repair: false }) || {});
        } catch (err) { closeSheet(); showToast('Could not check the library'); }
      };
    });
  }

  /* ---- add songs / folders ---- */
  async function addSongsFlow() {
    const LM = LMP(); if (!LM) return;
    try {
      const r = await LM.addFiles(); if (!r || r.cancelled) return;
      const n = (r.added | 0) + (r.restoredOrUpdated | 0);
      showToast(n ? plural(n, 'song') + ' added' : 'No new songs');
    } catch (e) { showToast('Could not add songs'); }
  }
  async function addFolderFlow() {
    const LM = LMP(); if (!LM) return;
    try {
      const r = await LM.addFolder(); if (!r || r.cancelled) return;
      const n = (r.added | 0) + (r.restoredOrUpdated | 0);
      showToast(n ? plural(n, 'song') + ' added' : 'No new songs in that folder');
    } catch (e) { showToast('Could not add the folder'); }
  }
  const folderName = u => { try { return decodeURIComponent(String(u)).split(/[:/]/).filter(Boolean).pop() || String(u); } catch (e) { return String(u); } };
  async function openFolders() {
    const LM = LMP(); if (!LM) return;
    let r; try { r = await LM.listFolders(); } catch (e) { showToast('Could not read folders'); return; }
    const list = (r && r.folders) || [];
    openSheet('<div><h3 id="sheetTitle">Music folders</h3><p class="sheet-sub">' + (list.length ? 'Tap a folder to stop scanning it' : 'No extra folders added') + '</p></div>',
      list.length ? list.map((u, i) => '<button class="sheet-action" data-fi="' + i + '" type="button">' + ICON.trash + '<span>' + escapeHtml(folderName(u)) + '</span></button>').join('')
        : '<p class="sheet-note">Use “Add music folder…” in Settings to pick one.</p>',
      b => {
        b.onclick = e => {
          const t = e.target && e.target.closest && e.target.closest('[data-fi]'); if (!t) return;
          const u = list[+t.dataset.fi]; closeSheet();
          confirmSheet('Stop scanning “' + folderName(u) + '”?', 'Aura forgets this folder. Its songs stay until the next scan, then show as missing if the files are not found elsewhere.', 'Stop scanning', async () => {
            try { await LMP().removeFolder({ uri: u }); showToast('Folder removed'); } catch (err) { showToast('Could not remove the folder'); }
          });
        };
      });
  }
  /* AURA-LIB-UI:END */
