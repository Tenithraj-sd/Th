  /* ===== Track details > Edit tags (steps 91-92): Title, Singer(s), Album, Year, Music director, Lyricist (+ Remove cover).
     Save WRITES THE REAL TAGS INTO THE MUSIC FILE (plugin writeTags -> Kotlin TagWriter; MP3 / FLAC / M4A). The file keeps only
     title, singer, album, year, music director, lyricist, lyrics, cover; every other tag is removed. yo's own edit copy is updated too.
     Every box has a clear (x). Singer / Music director / Lyricist / Album suggest names already in the library after a few letters. ===== */
  const TE_CLEARED = '​';
  const TE_FIELDS = [['title', 'Title', 'text'], ['artist', 'Singer(s), separated by commas', 'people'], ['album', 'Album', 'album'],
    ['year', 'Year', 'num'], ['composer', 'Music director', 'people'], ['lyricist', 'Lyricist', 'people']];
  /* names already in the library: { n: name, c: {singer, composer, lyricist, album counts} } */
  function teNamePool() {
    const m = new Map(), add = (name, role) => {
      const n = String(name || '').trim(); if (!n) return;
      const k = n.toLowerCase(); let r = m.get(k); if (!r) { r = { n, c: { artist: 0, composer: 0, lyricist: 0, album: 0 } }; m.set(k, r); }
      r.c[role]++;
    };
    allSongs.forEach(x => {
      artistsOnly(x).forEach(n => add(n, 'artist')); splitNames(x.musicDirector).forEach(n => add(n, 'composer')); splitNames(x.lyricist).forEach(n => add(n, 'lyricist'));
      if (x.album && x.album !== 'Unknown Album') add(x.album, 'album');
    });
    return [...m.values()];
  }
  function openTagEdit(s) {
    const t = s && s._t;
    if (!libStore || !t) { showToast('Editing is not available here'); return; }
    const edited = Array.isArray(t.edits) ? t.edits : [], fileV = t.tagv || {};
    const cur = k => { const v = t[k]; return v == null || v === 0 || v === TE_CLEARED ? '' : String(v); };
    const fileVal = k => { const v = fileV[k]; return v == null || v === 0 ? '' : String(v); };
    const X = '<svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';
    const field = ([k, label, ty]) => `<div class="te-f"><span>${label}${edited.includes(k) ? '<i class="te-ed">edited</i>' : ''}</span>
        <div class="te-box"><input data-k="${k}" data-ty="${ty}" type="text" ${ty === 'num' ? 'inputmode="numeric" maxlength="4"' : ''} value="${escapeHtml(cur(k))}" autocomplete="off" autocapitalize="off" spellcheck="false">
        <button type="button" class="te-x" data-clear="${k}" aria-label="Clear ${escapeHtml(label)}">${X}</button></div>
        <div class="te-sug" data-sug="${k}" hidden></div>
        ${edited.includes(k) ? `<p class="te-file">File says: ${escapeHtml(fileVal(k)) || 'nothing'}</p>` : ''}</div>`;
    const hasCover = !!(s._t && s._t.art);
    openSheet(`<div style="min-width:0"><h3 id="sheetTitle">Edit tags</h3><p class="sheet-sub ellipsis">${escapeHtml(s.title)}</p></div>`,
      `<div class="te">${TE_FIELDS.map(field).join('')}
        ${hasCover ? '<button class="btn-pill te-cov" type="button" data-cover>Remove cover</button>' : ''}
        <p class="te-help">Save writes these tags into the music file itself (MP3, FLAC, M4A). Every other tag in the file (genre, track number, comment, links, encoder...) is removed; only title, singer, album, year, music director, lyricist, lyrics and cover stay. The phone may ask you once to allow the change.</p>
        <div class="action-row te-foot"><button class="btn-pill" type="button" data-clearall>Clear all</button>${edited.length ? '<button class="btn-pill" type="button" data-reset>Reset to file</button>' : ''}</div>
        <div class="action-row"><button class="btn-pill primary" type="button" data-save>Save to file</button></div></div>`,
      body => {
        const inputs = [...body.querySelectorAll('input[data-k]')];
        const pool = teNamePool();
        const paint = () => inputs.forEach(i => i.parentNode.classList.toggle('has', !!i.value));
        paint();
        /* ---- suggestions: type a few letters of the name after the last comma ---- */
        const roleOf = { artist: 'artist', composer: 'composer', lyricist: 'lyricist', album: 'album' };
        const sugFor = inp => body.querySelector('[data-sug="' + inp.dataset.k + '"]');
        const hideSug = inp => { const b = sugFor(inp); if (b) { b.hidden = true; b.innerHTML = ''; } };
        const tokenOf = inp => { const v = inp.value, ty = inp.dataset.ty; if (ty === 'people') { const i = v.lastIndexOf(','); return { head: i < 0 ? '' : v.slice(0, i + 1) + ' ', q: v.slice(i + 1).trim() }; } return { head: '', q: v.trim() }; };
        const showSug = inp => {
          const ty = inp.dataset.ty; if (ty !== 'people' && ty !== 'album') { return; }
          const { q } = tokenOf(inp), box = sugFor(inp); if (!box) return;
          if (!q) { hideSug(inp); return; }
          const ql = q.toLowerCase(), role = roleOf[inp.dataset.k];
          const used = new Set(ty === 'people' ? inp.value.split(',').slice(0, -1).map(x => x.trim().toLowerCase()) : []);
          const score = r => (ty === 'album' ? r.c.album : r.c.artist + r.c.composer + r.c.lyricist) * 1 + r.c[role] * 3;
          const list = pool.filter(r => {
            if (ty === 'album' ? !r.c.album : !(r.c.artist || r.c.composer || r.c.lyricist)) return false;
            const k = r.n.toLowerCase(); return !used.has(k) && k !== ql && k.includes(ql);
          }).sort((a, b) => (b.n.toLowerCase().startsWith(ql) - a.n.toLowerCase().startsWith(ql)) || (score(b) - score(a)) || a.n.localeCompare(b.n)).slice(0, 6);
          if (!list.length) { hideSug(inp); return; }
          box.innerHTML = list.map(r => `<button type="button" class="te-s" data-n="${escapeHtml(r.n)}">${escapeHtml(r.n)}</button>`).join('');
          box.hidden = false;
        };
        inputs.forEach(i => {
          i.addEventListener('input', () => { paint(); showSug(i); });
          i.addEventListener('focus', () => showSug(i));
          i.addEventListener('blur', () => setTimeout(() => hideSug(i), 180));
        });
        body.querySelectorAll('.te-sug').forEach(box => {
          box.addEventListener('pointerdown', e => e.preventDefault());                /* keep the keyboard open */
          box.addEventListener('click', e => {
            const b = e.target.closest('.te-s'); if (!b) return;
            const inp = body.querySelector('input[data-k="' + box.dataset.sug + '"]'), { head } = tokenOf(inp);
            inp.value = head + b.dataset.n + (inp.dataset.ty === 'people' ? ', ' : '');
            paint(); hideSug(inp); inp.focus(); buzz(6);
            if (inp.dataset.ty === 'people') showSug(inp);
          });
        });
        body.querySelectorAll('[data-clear]').forEach(b => b.addEventListener('click', () => {
          const i = body.querySelector('input[data-k="' + b.dataset.clear + '"]'); i.value = ''; paint(); hideSug(i); i.focus(); buzz(6);
        }));
        body.querySelector('[data-clearall]').addEventListener('click', () => { inputs.forEach(i => { i.value = ''; hideSug(i); }); paint(); buzz(10); });
        let rmCover = false;
        const cv = body.querySelector('[data-cover]');
        if (cv) cv.addEventListener('click', () => { rmCover = !rmCover; cv.textContent = rmCover ? 'Cover will be removed (tap to keep)' : 'Remove cover'; cv.classList.toggle('on', rmCover); buzz(6); });
        const back = () => { const u = byId(s.id) || s; openTrackInfo(u); };
        let busy = false;
        const save = () => {
          if (busy) return;
          const val = k => (body.querySelector('input[data-k="' + k + '"]').value || '').trim();
          const yr = val('year');
          if (yr && !/^\d{4}$/.test(yr)) { showToast('Year must be 4 digits'); return; }
          /* overlay = yo's own copy (same values), so every screen shows the change at once */
          const patch = {}, derive = {};
          TE_FIELDS.forEach(([k]) => {
            const v = val(k); if (v === cur(k)) return;
            if (k === 'year') { patch.year = v ? Number(v) : 0; derive.year = patch.year; } else { patch[k] = v || TE_CLEARED; derive[k] = v; }
          });
          const tags = { title: val('title'), singer: val('artist'), album: val('album'), year: yr, musicDirector: val('composer'), lyricist: val('lyricist') };
          const LM = LMP();
          if (!LM || typeof LM.writeTags !== 'function') { showToast('Update the app to write tags into the file'); return; }
          if (!Object.keys(patch).length && !rmCover) { closeSheet(); return; }
          busy = true; buzz(8);
          const sv = body.querySelector('[data-save]'); sv.textContent = 'Writing to file...'; sv.disabled = true;
          const o = Object.keys(patch).length ? libStore.optimisticEdit([s.id], patch, () => derive) : { rollback() {} };
          const req = { ids: [s.id], tags, overlay: patch }; if (rmCover) req.cover = 'REMOVE';
          Promise.resolve(LM.writeTags(req)).then(r => {
            if (r && r.written > 0) { showToast('Tags written to the file'); if (rmCover) { try { libStore.covers && libStore.covers.clear && libStore.covers.clear(); } catch (e) { /* ignore */ } } back(); }
            else {
              o.rollback(); busy = false; sv.disabled = false; sv.textContent = 'Save to file';
              showToast(r && r.cancelled ? 'Cancelled: the file was not changed' : 'Could not write the file' + (r && r.error ? ': ' + r.error : ''));
            }
          }).catch(err => { o.rollback(); busy = false; sv.disabled = false; sv.textContent = 'Save to file'; showToast('Could not write the file' + (err && err.message ? ': ' + err.message : '')); });
        };
        body.querySelector('[data-save]').addEventListener('click', save);
        inputs.forEach(inp => inp.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); hideSug(inp); save(); } }));
        const rs = body.querySelector('[data-reset]');
        if (rs) rs.addEventListener('click', () => {
          buzz(8);
          libStore.resetEdits([s.id]).then(() => { showToast('Back to the file tags'); back(); }).catch(() => showToast('Could not reset'));
        });
      });
  }
