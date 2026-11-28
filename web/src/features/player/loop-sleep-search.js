  /* ===== step 83: player button row = [Loop / Sleep] [+] [Search] [-10] [+10] =====
     (a) Loop / Sleep is ONE button (#sleepBtn). Normally it is the loop button: tap switches loop queue <-> loop one (repeatMode, onEnded unchanged).
         Hold and slide = the sleep timer fan (Off, End of this track, End of next track, minutes, Custom). While a timer runs the button shows the sleep
         icon + time left (class .timing); double tap or hold > Off ends the timer and it fades back to the loop icon (the loop mode is kept).
         The old loop button (#queueLoopAllBtn) is taken out of the page but kept as a hidden state holder, so setRepeatMode keeps working.
     (b) Search button (#plSearchBtn, where the loop button used to be) and the queue's #queueFindBtn behave the same: tap = Find in queue,
         hold and slide = Find in queue / Search to add. No double tap, no play-now mode. */
  const LS_LOOP = () => repeatMode === 'one' ? 'Loop current track' : 'Loop queue';
  function loopSleepLabel() { return LS_LOOP() + ' · tap: switch · hold: sleep timer'; }
  window.__loopSleepLabel = loopSleepLabel;
  (() => {
    const sb = $('sleepBtn'); if (!sb || sb.dataset.ls) return; sb.dataset.ls = '1';
    sb.insertAdjacentHTML('afterbegin', '<span class="loop-ico" aria-hidden="true"></span>');
    queueLoopAllBtn.remove();                                     /* still referenced by setRepeatMode (hidden state holder) */
  })();
  function syncLoopIco() {
    const sb = $('sleepBtn'), li = sb && sb.querySelector('.loop-ico'); if (!li) return;
    li.innerHTML = queueLoopAllBtn.innerHTML;
    if (!sb.classList.contains('timing')) { sb.setAttribute('aria-label', loopSleepLabel()); sb.title = loopSleepLabel(); }
  }
  const setRepeatMode0 = setRepeatMode;
  setRepeatMode = function (mode) { setRepeatMode0(mode); syncLoopIco(); };
  window.__loopSleepTap = (() => {
    let last = 0;
    return () => {
      if (sleepEnd || sleepTracks) {                              /* sleep mode: single tap does nothing, double tap = timer off */
        const n = Date.now();
        if (n - last < 380) { last = 0; setSleep(0); buzz(10); if (currentPage === 4) renderSettings(); } else last = n;
        return;
      }
      last = 0; setRepeatMode(repeatMode === 'one' ? 'queue' : 'one'); buzz(8);
    };
  })();
  syncLoopIco(); updateSleepBtn();

  /* (b) search buttons */
  const SRCH_SV = p => '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">' + p + '</svg>';
  const SRCH_ICO = '<circle cx="10.5" cy="10.5" r="6.5"/><line x1="20" y1="20" x2="15.3" y2="15.3"/>';
  const SEARCH_FAN = [
    { l: 'Find in queue', h: SRCH_SV(SRCH_ICO), v: 'find' },
    { l: 'Search to add', h: SRCH_SV('<circle cx="10" cy="10" r="6"/><line x1="19" y1="19" x2="14.5" y2="14.5"/><line x1="10" y1="7.5" x2="10" y2="12.5"/><line x1="7.5" y1="10" x2="12.5" y2="10"/>'), v: 'add' }
  ];
  function searchBtnBind(btn, tap, host) {
    let downT = 0, moved = false, sx0 = 0, sy0 = 0;
    btn.title = 'Tap: find in queue · Hold: more'; btn.setAttribute('aria-label', 'Search: find in queue (tap), search to add (hold and slide)');
    btn.addEventListener('pointerdown', e => { downT = Date.now(); moved = false; sx0 = e.clientX; sy0 = e.clientY; }, true);
    btn.addEventListener('pointermove', e => { if (Math.hypot(e.clientX - sx0, e.clientY - sy0) > 12) moved = true; }, true);
    btn.addEventListener('click', e => {                          /* a hold / slide must not also run the tap */
      if (moved || (downT && Date.now() - downT > 230)) { e.stopImmediatePropagation(); e.preventDefault(); downT = 0; moved = false; }
    }, true);
    btn.addEventListener('click', tap);
    initHoldFan(btn, SEARCH_FAN, it => qOpenBar(it.v), null, { line: () => true, cur: () => false, host: host });   /* host: the fan opens inside the element the button lives in, above the button */
  }
  (() => {
    const b = document.createElement('button');
    b.type = 'button'; b.id = 'plSearchBtn'; b.className = 'queue-icon-btn xa-btn'; b.innerHTML = SRCH_SV(SRCH_ICO);
    queueAddBtn.insertAdjacentElement('afterend', b);
    searchBtnBind(b, () => { buzz(8); qOpenBar('find'); });
    searchBtnBind(queueFindBtn, () => { buzz(8); if (queueSearchOpen && queueSearchMode === 'find') setAddBarOpen(false); else setAddBarOpen(true, 'find'); }, queuePanel);
  })();
