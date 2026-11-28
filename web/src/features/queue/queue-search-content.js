  const QI_NEXT = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5.5l9 6.5-9 6.5z"/><line x1="19" y1="5" x2="19" y2="19"/></svg>';
  const QI_END = '<svg viewBox="0 0 24 24" aria-hidden="true"><line x1="4" y1="7" x2="14" y2="7"/><line x1="4" y1="12" x2="14" y2="12"/><line x1="4" y1="17" x2="11" y2="17"/><polyline points="16 14 20 17 16 20"/></svg>';
  const Q_TAG = '<span class="q-tag">Already added</span>';
  function libAddRowHTML(song) {                    /* a library result in 'add' mode has two buttons: Next / End; a song that is already queued carries a tag and Next / End move it */
    return `
      <div class="queue-item lib-item lib-two" data-title="${escapeHtml(song.id)}" role="button" tabindex="0">
        <div class="queue-thumb" style="background-image:url('${song.art}')"></div>
        <div class="queue-info"><h4>${escapeHtml(song.title)}</h4><p>${escapeHtml(song.artist)}${playlist.includes(song) ? Q_TAG : ''}</p></div>
        <div class="lib-acts">
          <button class="lib-act" data-a="next" type="button" aria-label="Play next">${QI_NEXT}<span>Next</span></button>
          <button class="lib-act" data-a="end" type="button" aria-label="Add to the end of the queue">${QI_END}<span>End</span></button>
        </div>
      </div>`;
  }
  function collTag(c) {                             /* album row: all tracks queued = "Already added", some = "n of m added" */
    const ok = c.songs.filter(playable), have = ok.filter(x => playlist.includes(x)).length;
    return !ok.length || !have ? '' : have === ok.length ? Q_TAG : '<span class="q-tag">' + have + ' of ' + ok.length + ' added</span>';
  }
  function collAddRowHTML(c) {
    return `<div class="search-result coll-row" data-cid="${escapeHtml(c.id)}" role="button" tabindex="0">
        <img class="search-result-thumb" src="${c.cover || PLACEHOLDER_ART}" alt="" draggable="false">
        <div class="search-result-info"><h4>${escapeHtml(c.name)}</h4><p>${c.kind}${c.sub ? ' · ' + escapeHtml(c.sub) : ''} · ${plural(c.songs.length, 'song')}${collTag(c)}</p>
          <div class="coll-btns"><button type="button" data-cnext>${QI_NEXT}Next</button><button type="button" data-cend>${QI_END}End</button></div></div></div>`;
  }
  function queueNextAll(songs) {                    /* a whole album / artist / playlist goes right after the current track, in order */
    if (!songs || !songs.length) { showToast('Nothing to add yet'); return; }
    const add = songs.filter(x => playable(x) && !playlist.includes(x));
    if (!add.length) { showToast(songs.some(playable) ? 'Already in queue' : 'These songs are missing from your phone'); return; }
    if (!playlist.length) { playlist.push(...add); loadSong(0, false); } else playlist.splice(idx + 1, 0, ...add);
    renderQueue(); renderTab(currentPage);
    showToast(plural(add.length, 'song') + ' playing next'); buzz(10);
  }
  function qPlace(songs, where) {                   /* Next / End for a song or an album: add what is missing, MOVE what is already queued (never duplicates, album order kept) */
    const list = (songs || []).filter(playable);
    if (!list.length) { showToast(songs && songs.length ? 'These songs are missing from your phone' : 'Nothing to add yet'); return; }
    let moved = 0, added = 0;
    if (!playlist.length) { playlist.push(...list); added = list.length; loadSong(0, false); }
    else {
      const cur = playlist[idx], mv = list.filter(x => x !== cur);
      if (!mv.length) { showToast('Already playing'); return; }
      mv.forEach(x => { const i = playlist.indexOf(x); if (i >= 0) { playlist.splice(i, 1); moved++; } else added++; });
      idx = playlist.indexOf(cur);
      if (where === 'next') playlist.splice(idx + 1, 0, ...mv); else playlist.push(...mv);
    }
    renderQueue(); renderTab(currentPage);
    showToast((moved && !added ? 'Moved ' : added && !moved ? 'Added ' : 'Updated ') + plural(list.length, 'song') + (where === 'next' ? ' to play next' : ' to the end')); buzz(10);
  }
  function collBindAdd(root, list) {
    root.querySelectorAll('.coll-row').forEach(row => {
      const c = list.find(x => x.id === row.dataset.cid); if (!c) return;
      row.querySelector('[data-cnext]').addEventListener('click', e => { e.stopPropagation(); buzz(8); qPlace(c.songs, 'next'); });
      row.querySelector('[data-cend]').addEventListener('click', e => { e.stopPropagation(); buzz(8); qPlace(c.songs, 'end'); });
      row.addEventListener('click', e => { if (e.target.closest('button')) return; buzz(8); qPlace(c.songs, 'next'); });
    });
  }
  /* filter row: pinned under the search bar (outside the scrolling list). Built once; a filter with 0 results folds away smoothly */
  const queueFilters = $('queueFilters');
  const QF = [['song', 'Song'], ['album', 'Album']];                 /* search to add / play now: songs and albums only (no Artist / Playlist) */
  function qfBuild() {
    if (queueFilters._built) return;
    queueFilters._built = true;
    queueFilters.innerHTML = `<div class="srch-tabs qf-tabs" role="tablist" aria-label="Search in">${QF.map(([k, t]) => `<button type="button" role="tab" data-st="${k}" aria-selected="false" class="gone">${t}<small>0</small></button>`).join('')}</div>`;
    queueFilters.addEventListener('click', e => {
      const b = e.target.closest('[data-st]'); if (!b || b.classList.contains('gone')) return;
      e.stopPropagation(); if (srchTab.queue === b.dataset.st) return;
      srchTab.queue = b.dataset.st; buzz(6); renderQueueContent(); queueList.classList.remove('q-swap'); void queueList.offsetWidth; queueList.classList.add('q-swap');   /* step 92: Songs / Albums tab fades the results in */
    });
  }
  function qfUpdate(counts, tab, show) {
    qfBuild();
    queueFilters.classList.toggle('show', !!show);
    queueFilters.querySelectorAll('[data-st]').forEach(b => {
      const k = b.dataset.st, n = counts[k] || 0;
      b.querySelector('small').textContent = n;
      b.classList.toggle('gone', n === 0); b.classList.toggle('on', k === tab);
      b.setAttribute('aria-selected', k === tab); b.tabIndex = n ? 0 : -1;
    });
  }
  function renderQueue() {
    queueCountEl.textContent = playlist.length;
    if (window.__peek) window.__peek();
    queueSearchClear.classList.toggle('show', !!queueSearchQuery);
    renderQueueContent();
  }
  let qTok = 0;
  function qFillRest(a0, b0, tok) {                         /* append rows b0.. and prepend rows ..a0 in chunks of 250, keeping the scroll position */
    const alive = () => tok === qTok && queuePanel.classList.contains('open') && !queueSearchQuery.trim() && !queuePanel.classList.contains('yo-anim');
    const tail = () => $('queueTail');
    let hi = b0, lo = a0;
    const step = () => {
      if (!alive()) { if (tok === qTok && queuePanel.classList.contains('yo-anim')) setTimeout(step, 80); return; }
      const t = tail(); if (!t) return;
      if (hi < playlist.length) {
        const e = Math.min(playlist.length, hi + 250);
        t.insertAdjacentHTML('beforebegin', playlist.slice(hi, e).map((s, k) => queueRowHTML(s, hi + k)).join('')); hi = e;
      } else if (lo > 0) {
        const s0 = Math.max(0, lo - 250), h0 = queueList.scrollHeight, st = queueList.scrollTop;
        queueList.insertAdjacentHTML('afterbegin', playlist.slice(s0, lo).map((s, k) => queueRowHTML(s, s0 + k)).join('')); lo = s0;
        queueList.scrollTop = st + (queueList.scrollHeight - h0);
      } else { queueTailInit(); return; }
      setTimeout(step, 16);
    };
    step();
  }
  function renderQueueContent() {
    const q = queueSearchQuery.toLowerCase().trim();
    if (!q && !queuePanel.classList.contains('open')) return;     /* a closed queue is not drawn: with thousands of songs it was rebuilt on every track change */
    if (!q) {
      qfUpdate({}, srchTab.queue, false); qSig = '';
      if (!playlist.length) { queueList.innerHTML = `<div class="queue-empty">Queue is empty.<br>Tap <b>+</b> above to add songs.</div>`; return; }
      qTok++;
      if (playlist.length > 80 && queuePanel.classList.contains('yo-anim') && queuePanel.classList.contains('open')) {
        /* step 91: the page is still growing -> draw only the playing song + the next 40 (what is on screen), the rest follows in small chunks AFTER the animation,
           so the opening never freezes on a long queue. The playing row is first either way, so nothing moves when the rest arrives. */
        const a0 = Math.min(idx, playlist.length - 1), b0 = Math.min(playlist.length, a0 + 40), tok = qTok;
        queueList.innerHTML = playlist.slice(a0, b0).map((s, k) => queueRowHTML(s, a0 + k)).join('') + QUEUE_TAIL_HTML;
        queueTailInit();
        setTimeout(() => qFillRest(a0, b0, tok), (typeof MO_DUR === 'number' ? MO_DUR : 460) + 60);
        return;
      }
      queueList.innerHTML = playlist.map((s, i) => queueRowHTML(s, i)).join('') + QUEUE_TAIL_HTML;
      bindQueueInteractions(); queueTailInit();
      return;
    }
    const m = queueSearchOpen && queueSearchMode === 'add' ? 'add' : 'find', st = queueList.scrollTop;
    const matches = s => s.title.toLowerCase().includes(q) || s.artist.toLowerCase().includes(q) || s.album.toLowerCase().includes(q);
    const inQueue = playlist.map((s, i) => ({ s, i })).filter(({ s }) => matches(s));
    if (m === 'find') {                                           /* plain search inside the queue: no filter row, the normal queue rows (drag, swipe, tap to play) */
      qfUpdate({}, srchTab.queue, false);
      const sig = 'find|' + q, keep = sig === qSig; qSig = sig;
      queueList.innerHTML = inQueue.length
        ? `<div class="queue-section-label">In queue <span>${inQueue.length}</span></div>` + inQueue.map(({ s, i }) => queueRowHTML(s, i)).join('')
        : `<div class="queue-empty">No track in the queue matches "${escapeHtml(queueSearchQuery)}"</div>`;
      queueList.scrollTop = keep ? st : 0;
      bindQueueInteractions();
      return;
    }
    const d = srchData(queueSearchQuery), found = searchSongs(queueSearchQuery, 200);
    const counts = { song: found.length, album: d.albums.length };
    let tab = QF.some(([k]) => k === srchTab.queue) ? srchTab.queue : 'song';
    if (!counts[tab]) { const f = QF.find(([k]) => counts[k] > 0); if (f) { tab = f[0]; srchTab.queue = tab; } }
    const any = QF.some(([k]) => counts[k] > 0);
    qfUpdate(counts, tab, any);
    const sig = m + '|' + q + '|' + tab, keep = sig === qSig; qSig = sig;
    const none = `<div class="queue-empty">No results for "${escapeHtml(queueSearchQuery)}"</div>`;
    let html = '', list = null;
    if (tab === 'song') html = counts.song ? `<div class="queue-section-label">Songs <span>${found.length}</span></div>` + found.map(libAddRowHTML).join('') : none;
    else { list = d.albums; html = list.length ? list.map(collAddRowHTML).join('') : none; }
    queueList.innerHTML = html;
    queueList.scrollTop = keep ? st : 0;
    bindQueueInteractions();
    if (list && list.length) collBindAdd(queueList, list);
  }

  /* QUEUE GESTURES */
  let qGesture = null;
  function bindQueueInteractions() {
    queueList.querySelectorAll('.lib-item').forEach(item => {
      item.addEventListener('click', e => {
        e.stopPropagation();
        const id = item.dataset.title, btn = e.target.closest('.lib-act');
        if (btn && btn.dataset.a === 'end') qPlace([byId(id)], 'end');
        else qPlace([byId(id)], 'next');
      });
    });
  }
