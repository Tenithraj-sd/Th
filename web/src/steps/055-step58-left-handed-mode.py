# 58 ── Left-handed mode: Settings > Appearance > "Hand" (Right-handed / Left-handed), saved in settings.hand, mirrors the main controls
#        (round nav button + its menu, mini player, search bar buttons, queue buttons, card play / + buttons). No tour / tutorial.
rep("    lyricPct2: 100, animatedCovers: true,", "    hand: 'right', lyricPct2: 100, animatedCovers: true,")
rep("    skip:            ['Skip interval', 'Back / forward buttons in the player', [[5, '5s'], [10, '10s'], [15, '15s'], [30, '30s']]],",
    "    skip:            ['Skip interval', 'Back / forward buttons in the player', [[5, '5s'], [10, '10s'], [15, '15s'], [30, '30s']]],\n    hand:            ['Hand', 'Which side the main controls sit on', [['right', 'Right-handed'], ['left', 'Left-handed']]],")
rep("keys: ['light', 'lyricPct2', 'animatedCovers',", "keys: ['light', 'hand', 'lyricPct2', 'animatedCovers',")
rep("        tog('animatedCovers', 'Animated covers', 'Subtle motion on album art', P.cover, 'animated covers album art') +",
    "        pick('hand', P.gesture, 'hand handed left right layout mirror') +\n        tog('animatedCovers', 'Animated covers', 'Subtle motion on album art', P.cover, 'animated covers album art') +")
rep("    phone.classList.toggle('no-cover-anim', !sget('animatedCovers'));",
    "    phone.classList.toggle('no-cover-anim', !sget('animatedCovers'));\n    phone.classList.toggle('lefty', sget('hand') === 'left');")
rep("</head>", """<style id="yo-lefty-css">
  /* Left-handed: the round nav button, its menu, the mini player and the other right-edge controls move to the left edge */
  .phone.lefty .mini-search { right: auto; left: max(12px, env(safe-area-inset-left)); }
  .phone.lefty .mini-player { left: calc(12px + var(--mini-search) + 10px); right: 12px; padding-left: 10px; padding-right: 16px; }
  /* left-handed order: play / pause, next, art, title + artist.  right-handed (default): art, title + artist, play / pause, next */
  .phone.lefty .mini-player .mini-controls { order: 1; }
  .phone.lefty .mini-player .mini-art { order: 2; }
  .phone.lefty .mini-player .mini-info { order: 3; }
  .phone.lefty .mini-nav { right: auto; left: max(12px, env(safe-area-inset-left)); transform-origin: bottom left; }
  .phone.lefty .subsearch.open { flex-direction: row-reverse; }
  .phone.lefty .subsearch.open .ss-bar { padding-right: 0; padding-left: 1rem; transform-origin: left center; }
  .phone.lefty .subsearch .ss-close { margin-right: 0; margin-left: calc((var(--mini-search) - 3rem) / 2); }
  .phone.lefty .album-acts { right: auto; left: .5rem; flex-direction: row-reverse; }
  .phone.lefty .queue-close-btn { right: auto; left: 16px; }
  .phone.lefty #queueFindBtn.queue-icon-btn, .phone.lefty #queueFindBtn.queue-icon-btn.active { right: auto; left: calc(16px + 52px + 10px); }
</style>
</head>""")
