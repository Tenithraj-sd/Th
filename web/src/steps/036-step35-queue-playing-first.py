# 35 ── queue: playing song is the FIRST row on open (spacer lets it sit at the top even near the end), bigger trash button,
#        pull up at the very bottom = "Save queue to playlist" button next to the last track; player prev / next = vertical rounded rectangles; Home: no Recently played
rep("""  function scrollQueueToCurrent() {
    const w = queueList.querySelector('.queue-row-wrapper[data-qidx="' + idx + '"]');
    queueList.scrollTop = w ? Math.max(0, w.offsetTop - queueList.offsetTop) : 0;   /* playing + next songs in front, past songs above */
  }
""", """  const QUEUE_TAIL_HTML = `<div class="queue-tail" id="queueTail"><button class="queue-save-btn" id="queueSaveBtn" type="button">${ICON.plus}<span>Save queue to playlist</span></button></div><div class="queue-spacer" id="queueSpacer"></div>`;
  function queueTailInit() {                         /* spacer under the queue: tall enough that the playing row can always scroll to the top */
    const t = $('queueTail'), sp = $('queueSpacer'); if (!t || !sp) return;
    $('queueSaveBtn').onclick = () => { buzz(8); openPlaylistPickerMany(playlist); };
    const w = queueList.querySelector('.queue-row-wrapper[data-qidx="' + idx + '"]');
    sp.style.height = (w ? Math.max(0, queueList.clientHeight - (t.offsetTop - w.offsetTop) - 16) : 0) + 'px';
  }
  function queueTailShow() {
    const t = $('queueTail'); if (!t || t.classList.contains('show')) return;
    t.classList.add('show'); buzz(10);
    setTimeout(() => { if (t.isConnected) t.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }, 280);
  }
  (() => {                                           /* at the bottom of the queue, a new swipe up reveals the save button */
    let y0 = 0, startAtEnd = false;
    const atEnd = () => queueList.scrollTop + queueList.clientHeight >= queueList.scrollHeight - 3;
    queueList.addEventListener('touchstart', e => { y0 = e.touches[0].clientY; startAtEnd = atEnd(); }, { passive: true });
    queueList.addEventListener('touchmove', e => { if (startAtEnd && !qGesture && y0 - e.touches[0].clientY > 45) { startAtEnd = false; queueTailShow(); } }, { passive: true });
    queueList.addEventListener('wheel', e => { if (e.deltaY > 20 && atEnd()) queueTailShow(); }, { passive: true });
  })();
  function scrollQueueToCurrent() {
    queueTailInit();
    const w = queueList.querySelector('.queue-row-wrapper[data-qidx="' + idx + '"]');
    queueList.scrollTop = w ? Math.max(0, w.offsetTop - 6) : 0;   /* the playing song is the first row, the queue continues below it */
  }
""")
rep("""      queueList.innerHTML = playlist.map((s, i) => queueRowHTML(s, i)).join('');
      bindQueueInteractions();
      return;""", """      queueList.innerHTML = playlist.map((s, i) => queueRowHTML(s, i)).join('') + QUEUE_TAIL_HTML;
      bindQueueInteractions(); queueTailInit();
      return;""")
rep("else queueList.appendChild(fromW);", "else queueList.insertBefore(fromW, $('queueTail') || null);")
# Home: Recently played removed
rep("    const recents = store.recents.map(byId).filter(Boolean).slice(0, 3);\n", "")
rep("""      ${recents.length && !hq ? `
        <div class="section-head"><h2>Recently played</h2></div>
        <div class="recent-grid">${recents.map(s => `
          <div class="recent-tile" data-id="${escapeHtml(s.id)}" role="button" tabindex="0">
            <div class="recent-art" style="background-image:url('${s.art}')"></div>
            <div class="recent-title ellipsis">${escapeHtml(s.title)}</div>
          </div>`).join('')}</div>` : ''}
""", "")
rep("    el.querySelectorAll('.recent-tile').forEach(t => t.addEventListener('click', () => { const s = byId(t.dataset.id); if (s) playSong(s); }));\n", "")
rep("</head>", """<style id="yo-queue-ctl-css">
  /* queue: bigger trash button */
  #queueClearBtn.queue-icon-btn { width: 3.5rem !important; height: 3.5rem !important; }
  #queueClearBtn.queue-icon-btn svg { width: 1.6rem !important; height: 1.6rem !important; }
  /* queue: "Save queue to playlist" appears under the last track after a swipe up at the bottom */
  .queue-tail { height: 0; overflow: hidden; transition: height .28s var(--ease); }
  .queue-tail.show { height: 72px; }
  .queue-save-btn { display: flex; align-items: center; justify-content: center; gap: .5rem; width: 100%; height: 56px; margin-top: 8px; border-radius: var(--r-ctl); background: var(--hi); color: var(--on-hi); font: 800 .95rem Inter, system-ui, sans-serif; }
  .queue-save-btn:active { transform: scale(.97); }
  .queue-save-btn svg { width: 1.2rem; height: 1.2rem; }
  .queue-spacer { flex: none; }
  /* player: previous / next = vertical rounded rectangles (were ovals) */
  .controls .btn-solid { border-radius: 28px !important; }
</style>
</head>""")
