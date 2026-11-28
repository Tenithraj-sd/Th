# 59 ── Filter button position (Settings > Appearance > "Filter button": Left / Mid / Right, settings.filterPos, default Mid).
#        Independent of the Hand setting: it only decides where the round filter button (Artists / Albums) sits in its row.
#        The hold-and-slide fan opens toward the middle of the screen from wherever the button is (initHoldFan measures it at hold time).
rep("    hand: 'right', lyricPct2: 100,", "    hand: 'right', filterPos: 'mid', lyricPct2: 100,")
rep("    hand:            ['Hand', 'Which side the main controls sit on', [['right', 'Right-handed'], ['left', 'Left-handed']]],",
    "    hand:            ['Hand', 'Which side the main controls sit on', [['right', 'Right-handed'], ['left', 'Left-handed']]],\n    filterPos:       ['Filter button', 'Where the round filter button sits in its row', [['left', 'Left'], ['mid', 'Mid'], ['right', 'Right']]],")
rep("keys: ['light', 'hand', 'lyricPct2',", "keys: ['light', 'hand', 'filterPos', 'lyricPct2',")
rep("        pick('hand', P.gesture, 'hand handed left right layout mirror') +",
    "        pick('hand', P.gesture, 'hand handed left right layout mirror') +\n        pick('filterPos', P.list, 'filter button position left mid middle centre center right') +")
rep("    phone.classList.toggle('lefty', sget('hand') === 'left');",
    "    phone.classList.toggle('lefty', sget('hand') === 'left');\n    phone.dataset.fpos = ['left', 'mid', 'right'].indexOf(sget('filterPos')) >= 0 ? sget('filterPos') : 'mid';")
rep("</head>", """<style id="yo-fpos-css">
  /* the row above the nav button holds the filter button (bar closed): its place comes from the Filter button setting, not from the Hand setting */
  .phone .subsearch:not(.open) { flex-direction: row; }
  .phone[data-fpos="left"] .subsearch:not(.open) { justify-content: flex-start; }
  .phone[data-fpos="mid"] .subsearch:not(.open) { justify-content: center; }
  .phone[data-fpos="right"] .subsearch:not(.open) { justify-content: flex-end; }
  .phone[data-fpos] .subsearch:not(.open) .ss-filter { margin-left: 0; margin-right: 0; }
  .phone[data-fpos="left"] .subsearch:not(.open) .ss-filter { margin-left: calc((var(--mini-search) - 52px) / 2); }
  .phone[data-fpos="right"] .subsearch:not(.open) .ss-filter { margin-right: calc((var(--mini-search) - 52px) / 2); }
</style>
</head>""")
