# 15 ── lyric card: HOLD 1.3 s = full screen (was double-tap); swipe left/right in full screen = back to the player
OLD_DT = """  (() => {
    let lastTap = 0, sx = 0, sy = 0;
    lyricsView.addEventListener('pointerdown', e => { sx = e.clientX; sy = e.clientY; });
    lyricsView.addEventListener('pointerup', e => {
      if (Math.abs(e.clientX - sx) > 10 || Math.abs(e.clientY - sy) > 10) { lastTap = 0; return; }
      const now = Date.now();
      if (now - lastTap < 300) { setFullscreenLyrics(!lyricsView.classList.contains('fullscreen')); buzz(10); lastTap = 0; }
      else lastTap = now;
    });
  })();
"""
NEW_HOLD = """  (() => {                                          /* hold the lyric card 1.3 s -> full screen; swipe left/right -> back */
    const HOLD_MS = 1300, MOVE = 10, SWIPE_X = 60;
    let timer = null, sx = 0, sy = 0, pid = null, wasFull = false, swallowUntil = 0;
    const isFull = () => lyricsView.classList.contains('fullscreen');
    const stopHold = () => { clearTimeout(timer); timer = null; lyricsView.classList.remove('holding'); };
    lyricsView.addEventListener('pointerdown', e => {
      if (e.button !== undefined && e.button > 0) return;
      stopHold(); sx = e.clientX; sy = e.clientY; pid = e.pointerId; wasFull = isFull();
      if (wasFull) return;
      lyricsView.classList.add('holding');
      timer = setTimeout(() => {
        timer = null; lyricsView.classList.remove('holding');
        swallowUntil = Date.now() + 700;               /* the release after the hold must not tap a lyric line */
        setFullscreenLyrics(true); buzz(18);
      }, HOLD_MS);
    });
    lyricsView.addEventListener('pointermove', e => {
      if (timer && Math.hypot(e.clientX - sx, e.clientY - sy) > MOVE) stopHold();
    });
    lyricsView.addEventListener('pointerup', e => {
      const dx = e.clientX - sx, dy = e.clientY - sy;
      stopHold();
      if (wasFull && e.pointerId === pid && isFull() && Math.abs(dx) > SWIPE_X && Math.abs(dx) > Math.abs(dy) * 1.5) {
        swallowUntil = Date.now() + 450;
        setFullscreenLyrics(false); buzz(10);
      }
      wasFull = false;
    });
    lyricsView.addEventListener('pointercancel', () => { stopHold(); wasFull = false; });
    lyricsView.addEventListener('click', e => {
      if (Date.now() < swallowUntil) { swallowUntil = 0; e.stopPropagation(); e.preventDefault(); }
    }, true);
    lyricsView.addEventListener('contextmenu', e => e.preventDefault());
  })();
"""
rep(OLD_DT, NEW_HOLD)
rep("${g('Double-tap', 'Lyrics full-screen (lyrics view)')}",
    "${g('Hold lyrics 1.3 s', 'Lyrics full-screen')}${g('Swipe ← / → (full-screen)', 'Back to the player')}")
