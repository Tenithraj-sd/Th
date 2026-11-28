# 2 ── CSS
rep("</head>", """<style id="aura-library-css">
  .vlist { position: relative; width: 100%; }
  .song-item.missing, .queue-item.missing { opacity: .45; }\n  /* seek bar: thin rounded track, white fill, tall pill thumb, muted times */\n  .progress-bar { height: 4px; border-radius: 999px; background: #3b4350; }\n  .progress-bar.dragging { height: 6px; }\n  .progress-fill { border-radius: 999px; background: #fff; }\n  .progress-thumb { width: 5px; height: 22px; border-radius: 3px; background: #fff; box-shadow: 0 0 10px rgba(255,255,255,.55); transition: height .15s ease; }\n  .progress-bar.dragging .progress-thumb { height: 28px; }\n  .time-labels { font-size: .85rem; margin-top: 14px; font-weight: 500; letter-spacing: .01em; }\n  .ly-actions { display: flex; gap: .6rem; justify-content: center; flex-wrap: wrap; margin-top: 1.2rem; }\n  .ly-actions button { font: inherit; font-size: .95rem; font-weight: 600; padding: .7rem 1.1rem; border-radius: 999px; border: 1px solid rgba(255,255,255,.28); background: rgba(255,255,255,.12); color: inherit; cursor: pointer; }\n  .ly-actions button:active { transform: scale(.97); }
</style>
</head>""")
