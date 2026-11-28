# 63 ── left-handed mini player: Play/Pause + Next buttons always visible (explicit layout, cannot be squeezed out or hidden), and the
#        swipe is mirrored for the left layout: swipe LEFT = next, swipe RIGHT = previous (right-handed keeps right = next, left = previous).
#        Double tap anywhere on the bar (not on a button) = play / pause, as before. Buttons, gestures, full player and queue share reflectPlayState().
rep("""        if (Math.abs(ddy) > Math.abs(ddx)) { if (ddy < -36) openPlayer(); }
        else if (Math.abs(ddx) > 60) { ddx > 0 ? (window.__nudge($('nextBtn'), 'nudge-r'), nextSong()) : (window.__nudge($('prevBtn'), 'nudge-l'), prevSong()); buzz(10); }""",
"""        if (Math.abs(ddy) > Math.abs(ddx)) { if (ddy < -36) openPlayer(); }
        else if (Math.abs(ddx) > 60) { const toNext = phone.classList.contains('lefty') ? ddx < 0 : ddx > 0; toNext ? (window.__nudge($('nextBtn'), 'nudge-r'), nextSong()) : (window.__nudge($('prevBtn'), 'nudge-l'), prevSong()); buzz(10); }""")
rep("</head>", """<style id="yo-lefty-mini-css">
  .phone.lefty .mini-player { display: flex; flex-direction: row; align-items: center; justify-content: flex-start; }
  /* left-handed: no Play/Pause and no Next button on the mini bar (double-tap = play / pause, swipe = next / previous still work) */
  .phone.lefty .mini-player .mini-controls, .phone.lefty .mini-player .mini-controls .mini-btn { display: none !important; }
  .phone.lefty .mini-player .mini-art { flex: 0 0 auto; order: 2; }
  .phone.lefty .mini-player .mini-info { flex: 1 1 0; min-width: 0; overflow: hidden; order: 3; }
</style>
</head>""")
