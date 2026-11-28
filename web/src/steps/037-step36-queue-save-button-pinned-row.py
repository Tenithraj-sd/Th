# 36 ── queue: save button hides again when you scroll back (only a new pull-up brings it back); search button sits next to the down arrow (same look);
#        mini-player-like "now playing" row pinned at the top of the queue (art, title, progress, play / pause, next); list starts at the NEXT song
# 36a ── save button: hide on scroll back
rep("  function queueTailShow() {\n", """  let _qtGuard = 0, _qtTop = 0;                      /* after a reveal its own scroll is ignored for a moment; a scroll back up hides the button */
  queueList.addEventListener('scroll', () => {
    const t = $('queueTail'); if (!t || !t.classList.contains('show')) return;
    if (Date.now() < _qtGuard) { _qtTop = queueList.scrollTop; return; }
    if (queueList.scrollTop < _qtTop - 30) t.classList.remove('show'); else if (queueList.scrollTop > _qtTop) _qtTop = queueList.scrollTop;
  }, { passive: true });
  function queueTailShow() {
""")
rep("    t.classList.add('show'); buzz(10);\n", "    t.classList.add('show'); buzz(10); _qtGuard = Date.now() + 800; _qtTop = queueList.scrollTop;\n")
# 36b ── the playing song is pinned above the list, so the list starts at the next song
rep("""    const w = queueList.querySelector('.queue-row-wrapper[data-qidx="' + idx + '"]');
    sp.style.height""", """    const w = queueList.querySelector('.queue-row-wrapper[data-qidx="' + (idx + 1) + '"]') || queueList.querySelector('.queue-row-wrapper[data-qidx="' + idx + '"]');
    sp.style.height""")
rep("""    const w = queueList.querySelector('.queue-row-wrapper[data-qidx="' + idx + '"]');
    queueList.scrollTop = w ? Math.max(0, w.offsetTop - 6) : 0;   /* the playing song is the first row, the queue continues below it */""",
"""    const w = queueList.querySelector('.queue-row-wrapper[data-qidx="' + (idx + 1) + '"]') || queueList.querySelector('.queue-row-wrapper[data-qidx="' + idx + '"]');
    queueList.scrollTop = w ? Math.max(0, w.offsetTop - 6) : 0;   /* the playing song is pinned in the row above; the queue continues from the next song */""")
# 36c ── pinned now-playing row: markup, sync, buttons
rep('      <div class="queue-search-wrap" id="queueSearchWrap">', """      <div class="queue-now" id="queueNow">
        <div class="qn-art" id="qnArt"></div>
        <div class="qn-info"><div class="qn-title ellipsis" id="qnTitle">—</div><div class="qn-sub ellipsis" id="qnSub">—</div></div>
        <button class="qn-btn" id="qnPlay" type="button" aria-label="Play/Pause"><svg viewBox="0 0 24 24" fill="currentColor" id="qnPlayIcon"><path d="M8 4.6v14.8a1 1 0 0 0 1.53.85l11-7.4a1 1 0 0 0 0-1.7l-11-7.4A1 1 0 0 0 8 4.6Z"/></svg></button>
        <button class="qn-btn" id="qnNext" type="button" aria-label="Next"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M18 5.5a1 1 0 0 0-2 0v13a1 1 0 1 0 2 0v-13ZM5.6 6.1a1.2 1.2 0 0 1 1.8-1L15.2 11a1.2 1.2 0 0 1 0 2l-7.8 5.9a1.2 1.2 0 0 1-1.8-1V6.1Z"/></svg></button>
        <div class="qn-bar"><div class="qn-fill" id="qnFill"></div></div>
      </div>
      <div class="queue-search-wrap" id="queueSearchWrap">""")
rep("  function scrollQueueToCurrent() {\n    queueTailInit();\n", """  function syncQueueNow(s) {                         /* pinned row: art + title + artist of the playing song */
    if (!s) return;
    $('qnArt').style.backgroundImage = `url('${s.art || PLACEHOLDER_ART}')`;
    $('qnTitle').textContent = s.title; $('qnSub').textContent = s.artist;
  }
  function syncQueueNowAll() {                       /* + play icon and progress (the row follows the mini player from then on) */
    syncQueueNow(playlist[idx]);
    $('qnPlayIcon').innerHTML = isPlaying ? PAUSE_PATH : `<path d="${PLAY_PATH}"/>`;
    $('qnFill').style.width = (duration ? (currentTime / duration) * 100 : 0) + '%';
  }
  $('qnPlay').addEventListener('click', e => { e.stopPropagation(); togglePlay(); });
  $('qnNext').addEventListener('click', e => { e.stopPropagation(); nextSong(); });
  function scrollQueueToCurrent() {
    syncQueueNowAll();
    queueTailInit();
""")
rep("    $('miniArtist').textContent = s.artist;\n", "    $('miniArtist').textContent = s.artist;\n    syncQueueNow(s);\n")
rep("    miniPlayIcon.innerHTML = isPlaying ? PAUSE_PATH : `<path d=\"${PLAY_PATH}\"/>`;\n",
    "    miniPlayIcon.innerHTML = isPlaying ? PAUSE_PATH : `<path d=\"${PLAY_PATH}\"/>`;\n    $('qnPlayIcon').innerHTML = miniPlayIcon.innerHTML;\n")
rep("    miniProgress.style.setProperty('--mp-w', pct + '%');\n", "    miniProgress.style.setProperty('--mp-w', pct + '%');\n    $('qnFill').style.width = pct + '%';\n")
# 36d ── page search / nav buttons hidden while the queue is open (queue has its own search button)
rep("    queueBackdrop.classList.add('show');\n    renderQueue();\n", "    queueBackdrop.classList.add('show'); phone.classList.add('queue-open');\n    renderQueue();\n")
rep("    queuePanel.classList.remove('open');\n    queueBackdrop.classList.remove('show');\n    setAddBarOpen(false);\n",
    "    queuePanel.classList.remove('open');\n    queueBackdrop.classList.remove('show'); phone.classList.remove('queue-open');\n    setAddBarOpen(false);\n")
rep("</head>", """<style id="yo-queue-now-css">
  /* queue search button: bottom, left of the down arrow, same look */
  #queueFindBtn.queue-icon-btn, #queueFindBtn.queue-icon-btn.active { position: absolute; right: calc(16px + 52px + 10px); bottom: calc(16px + var(--safe-bot, 0px)); z-index: 5; width: 52px; height: 52px; border-radius: var(--r-ctl); background: var(--hi) !important; color: var(--on-hi) !important; box-shadow: var(--shadow-float); }
  #queueFindBtn.queue-icon-btn.active { box-shadow: inset 0 0 0 3px var(--on-hi), var(--shadow-float); }
  #queueFindBtn.queue-icon-btn svg { width: 26px; height: 26px; }
  .phone.queue-open #subSearch, .phone.queue-open #miniNavToggle { visibility: hidden !important; }
  /* pinned now-playing row: the mini player in the shape of a track row */
  .queue-now { position: relative; display: flex; align-items: center; gap: 14px; padding: 10px; margin: 2px 10px 8px; min-height: 4.2rem; border-radius: 12px; background: var(--surface-3); overflow: hidden; flex-shrink: 0; }
  .qn-art { width: 3.2rem; height: 3.2rem; border-radius: .65rem; background: #333 center / cover; flex-shrink: 0; }
  .qn-info { flex: 1; min-width: 0; }
  .qn-title { font: 700 .9rem Inter, system-ui, sans-serif; color: var(--text); margin-bottom: 3px; }
  .qn-sub { font: 500 .75rem Inter, system-ui, sans-serif; color: var(--text-2); }
  .qn-btn { width: 2.75rem; height: 2.75rem; border-radius: 50%; display: grid; place-items: center; flex-shrink: 0; -webkit-tap-highlight-color: transparent; }
  .qn-btn:active { transform: scale(.92); }
  .qn-btn svg { width: 20px; height: 20px; }
  #qnPlay { background: var(--play); color: var(--on-play); }
  #qnNext { background: var(--btn); color: var(--on-btn); }
  .qn-bar { position: absolute; left: 0; right: 0; bottom: 0; height: 3px; background: var(--surface-2); }
  .qn-fill { height: 100%; width: 0; background: var(--hi); }
</style>
</head>""")
