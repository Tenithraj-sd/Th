# 67 ── Queue: (a) no Shuffle icon in the track rows (Shuffle + Trash stay in the queue header), (b) the down arrow and the search button
#        fade in only after the queue page has finished opening, (c) a long queue opens without freezing: rows are no longer one compositor
#        layer each, off-screen rows skip layout / paint (content-visibility), the row gestures use ONE delegated listener set instead of
#        5 listeners per row, and the rows are built one frame after the opening animation has started.
rep("    queueList.querySelectorAll('.queue-item[data-qidx]').forEach(item => {\n      item.addEventListener('pointerdown', onQDown);\n      item.addEventListener('pointermove', onQMove);\n      item.addEventListener('pointerup', onQUp);\n      item.addEventListener('pointercancel', onQCancel);\n      item.addEventListener('click', onQClick);\n    });\n", "")
rep("    const item = e.currentTarget;\n    const isDrag = !!e.target.closest('.queue-drag-handle');", "    const item = e.target.closest('.queue-item[data-qidx]'); if (!item) return;\n    const isDrag = !!e.target.closest('.queue-drag-handle');")
rep("    const qIdx = +e.currentTarget.dataset.qidx;", "    const qRow = e.target.closest && e.target.closest('.queue-item[data-qidx]'); if (!qRow) return;\n    const qIdx = +qRow.dataset.qidx;")
rep("  function onQDown(e) {", """  queueList.addEventListener('pointerdown', e => { if (e.target.closest && e.target.closest('.queue-item[data-qidx]')) onQDown(e); });
  queueList.addEventListener('pointermove', onQMove);
  queueList.addEventListener('pointerup', onQUp);
  queueList.addEventListener('pointercancel', onQCancel);
  queueList.addEventListener('click', e => { if (e.target.closest && e.target.closest('.queue-item[data-qidx]')) onQClick(e); });
  function onQDown(e) {""")
rep("</head>", """<style id="yo-queue-r67-css">
  .queue-row-wrapper { will-change: auto; content-visibility: auto; contain-intrinsic-size: auto 4.2rem; }
  .queue-row-wrapper.swiping, .queue-row-wrapper.will-delete { will-change: transform; }
  /* down arrow + search button: hidden while the page opens, then fade in (delay = the opening animation, 460 ms) */
  #queueCloseBtn, #queueFindBtn.queue-icon-btn { opacity: 0; pointer-events: none; }
  .queue-panel.open #queueCloseBtn, .queue-panel.open #queueFindBtn.queue-icon-btn { animation: yoQBtnIn .24s ease calc(var(--yo-dur, 460ms) + 20ms) both; }
  @keyframes yoQBtnIn { 0% { opacity: 0; transform: scale(.8); pointer-events: none; } 100% { opacity: 1; transform: none; pointer-events: auto; } }
  @media (prefers-reduced-motion: reduce) { .queue-panel.open #queueCloseBtn, .queue-panel.open #queueFindBtn.queue-icon-btn { animation-delay: 0s; } }
</style>
</head>""")
