  /* ----- queue search bar. Two modes (step 83: play-now and double tap removed):
       'add'  (+ single tap, or Search to add in the hold fan)  search the library (Songs / Albums), every row has [Next] [End]; rows already in the queue carry a tag
       'find' (search button tap, or Find in queue in the hold fan)  plain filter of the tracks that are already in the queue ----- */
  const queueFindBtn = $('queueFindBtn');
  const QPH = { add: 'Search to add to queue', find: 'Find a track in the queue' };
  let qSig = '';
  function qOpenBar(mode) {                                  /* step 92: ONE way to open the search bar from the + tap, the hold fans and the search button: page first, bar slides in while it is still growing */
    if (!queuePanel.classList.contains('open')) { openQueue(); setTimeout(() => setAddBarOpen(true, mode), 140); } else setAddBarOpen(true, mode);
  }
  function setAddBarOpen(open, mode) {
    const wasOpen = queueSearchOpen, wasMode = queueSearchMode, hadQ = !!queueSearchQuery;
    queueSearchOpen = open;
    if (open) queueSearchMode = mode || queueSearchMode;
    const m = queueSearchMode;
    queueSearchWrap.classList.toggle('show', open);
    queuePanel.dataset.qmode = open ? m : '';
    queueAddBtn.classList.toggle('active', open && m === 'add');
    queueFindBtn.classList.toggle('active', open && m === 'find');
    { const ico = queueAddBtn.querySelector('svg'), nx = (open && m === 'add') ? ICON_CLOSE : ICON_PLUS;
      if (ico.dataset.ic !== nx) { ico.dataset.ic = nx; ico.innerHTML = nx; ico.classList.remove('q-ico-pop'); void ico.getBoundingClientRect(); ico.classList.add('q-ico-pop'); } }   /* step 90: icon turns instead of snapping */
    queueSearchInput.placeholder = QPH[m] || QPH.add;
    queueSearchInput.setAttribute('aria-label', QPH[m] || QPH.add);
    qSig = '';
    if (open) {
      if (wasOpen && wasMode !== m) { queueSearchQuery = ''; queueSearchInput.value = ''; queueSearchClear.classList.remove('show'); }   /* another mode = a fresh search */
      setTimeout(() => { if (queueSearchOpen) { try { queueSearchInput.focus({ preventScroll: true }); } catch (e) { queueSearchInput.focus(); } } }, 360);   /* after the bar has slid in: the keyboard does not fight the slide */
    } else { queueSearchQuery = ''; queueSearchInput.value = ''; queueSearchClear.classList.remove('show'); }
    if (hadQ) {                                               /* step 90: the rows are rebuilt only when the search text changes what is listed (an empty search shows the same queue: no rebuild, no flash) */
      renderQueueContent();
      queueList.classList.remove('q-swap'); void queueList.offsetWidth; queueList.classList.add('q-swap');
      if (!open && queuePanel.classList.contains('open')) scrollQueueToCurrent();
    }
  }
  /* one button, one click or two: the single action waits 300 ms for a second click; an open bar closes at once on the first click */
  function clickPair(btn, o) {
    let t = null, last = 0;
    btn.addEventListener('click', () => {
      const now = Date.now();
      if (t) { clearTimeout(t); t = null; last = 0; o.dbl(); return; }                 /* second click while the first one waits */
      if (now - last < 260) { last = 0; o.dbl(); return; }                             /* second click right after a close */
      if (o.isOpen()) { last = now; o.close(); return; }
      last = 0; t = setTimeout(() => { t = null; o.single(); }, 240);
    });
  }
  clickPair(queueAddBtn, {
    isOpen: () => queueSearchOpen && queueSearchMode === 'add',
    close: () => { setAddBarOpen(false); buzz(8); },
    single: () => { qOpenBar('add'); buzz(8); },
    dbl: () => { buzz(12); openPlPage(); }                                              /* double click: Add to playlist sub page */
  });
  /* the search button's tap / hold fan is bound once, in loop-sleep-search.js (searchBtnBind); a second tap handler here made the bar open and close at once (step 92) */
