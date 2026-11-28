# 17 ── swipe navigation: left/right swipe moves between the main pages (loops); inside a sub page (album / artist / playlist) a swipe either way goes back to its main page
rep("const SWIPE_NAV = false;      /* left/right swipe between pages is off; use the nav button (set true to restore) */", "const SWIPE_NAV = true;")
rep("""  function pagerDown(e) {
    if (!SWIPE_NAV) return;
    finishWrap();""", """  function pagerDown(e) {
    if (!SWIPE_NAV) return;
    if (playerOverlay.classList.contains('open') || sheet.classList.contains('open') || queuePanel.classList.contains('open')) return;
    const subKind = { 1: 'playlist', 2: 'artist', 3: 'album' }[currentPage];
    if ((subKind && view[subKind]) || (currentPage === 2 && artistFilter.key)) return;   /* sub page open: right-to-left paging is blocked until the user swipes back (left to right) */
    if (e.target.closest && e.target.closest('input, textarea, select, .progress-bar, .stepper, .switch')) return;
    finishWrap();""")
rep("""    updateUI(next, true, wrap);
    lockAxis = null; velocityX = 0;
  }""", """    if (Math.abs(dx) > 10) navSwallowUntil = Date.now() + 350;   /* the finger lifting after a swipe must not tap a song row */
    updateUI(next, true, wrap);
    lockAxis = null; velocityX = 0;
  }
  let navSwallowUntil = 0;
  pager.addEventListener('click', e => { if (Date.now() < navSwallowUntil) { navSwallowUntil = 0; e.stopPropagation(); e.preventDefault(); } }, true);""")
