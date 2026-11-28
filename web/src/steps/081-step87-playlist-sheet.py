# 87 ── Add to playlist sub page (player "+") becomes a queue-style bottom sheet (features/player/add-playlist-sheet.css):
#        drag bar + header (title, close), track row, sticky All / Added tabs, Done button pinned at the bottom. Backdrop tap closes it.
rep('''<div class="pl-page-head">''', '''<div class="pl-sheet"><div class="pl-sheet-head"><div class="pl-drag"></div><div class="pl-head-row">''')
rep('''<div class="pl-page-title">Add to playlist</div>
        <button class="pl-done" id="plDone" type="button">Done</button>
      </div>''', '''<div class="pl-page-title">Add to playlist</div>
      </div></div>''')
rep('''<div class="pl-page-list" id="plList"></div>
    </div>''', '''<div class="pl-page-list" id="plList"></div>
      <div class="pl-foot"><button class="pl-done" id="plDone" type="button">Done</button></div>
    </div></div>''')
rep("</head>", "<style id=\"yo-y87-css\">\n" + read('features/player/add-playlist-sheet.css') + "</style>\n</head>")
rep("  $('plBack').addEventListener('click',", "  plPage.addEventListener('click', e => { if (e.target === plPage) { buzz(6); closePlPage(); } });\n  $('plBack').addEventListener('click',")
