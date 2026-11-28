# 69 ── (a) stable rounded-square player buttons (y69.css): every control of the full player, the mini player and the queue pinned row is one
#        square size + one radius, icon centred by grid, no shape / size change on play, press, swipe nudge or page change;
#        (b) playlist "Search & Add Tracks" (y69.js): button inside every playlist page + Favorites, pull-down opens the same inline search bar,
#        the button switches it to the music library, every result has a + that adds the track to THIS playlist (persistNow); a tick shows it is in
rep("  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */",
    read('features/playlists/playlist-search-add.js') + "\n  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */")
rep("</head>", "<style id=\"yo-y69-css\">\n" + read('features/player/player-buttons.css') + read('features/playlists/playlist-search-add.css') + "</style>\n</head>")
