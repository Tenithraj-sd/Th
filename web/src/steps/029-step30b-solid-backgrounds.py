# 30b ── no transparent backgrounds: every tinted / see-through fill becomes a solid colour, no blur, no dimmed fan buttons
rep("</head>", """<style id="yo-solid-css">
  /* no pop-up messages at all (sleep timer, added to queue, already added ...) */
  .queue-toast { display: none !important; }
  /* the nav button and its menu also work when no mini player is showing */
  .mini-player:not(.show) ~ .mini-navbtn { transform: none; pointer-events: auto; opacity: 1; }
  .mini-player:not(.show) ~ .mini-nav.open { opacity: 1; pointer-events: auto; transform: none; }
  .mini-player:not(.show) ~ .nav-scrim.show { opacity: 1; pointer-events: auto; }
  .mini-player:not(.show) ~ .subsearch { bottom: calc(12px + var(--mini-search) + 10px + var(--safe-bot)); }
</style>
</head>""")

rep("  function showToast(text) {\n    queueToastText.textContent = text;", "  function showToast(text) {\n    return;      /* no pop-up messages in this app */\n    queueToastText.textContent = text;")
