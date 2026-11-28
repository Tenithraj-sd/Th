# 82 ── Add whole albums to a playlist (y82.js / y82.css):
#        (a) playlist page > Search & Add Tracks: Songs / Albums tabs, + on an album row adds all its tracks;
#        (b) Albums page: "Add to playlist" button on the album detail and a + on every album card (opens the normal Add to playlist sheet).
rep("  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */", read('features/playlists/playlist-add-albums.js') + "\n  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */")
rep("</head>", "<style id=\"yo-y82-css\">\n" + read('features/playlists/playlist-add-albums.css') + "</style>\n</head>")
