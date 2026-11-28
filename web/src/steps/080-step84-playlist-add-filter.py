# 84 ── Playlist add mode: "Filter" chip + filter panel (features/playlists/playlist-add-filter.js / .css).
#        Chip in the Songs / Albums tab row; panel like the queue panel: role tabs Music director / Singer / Lyricist, check list of people,
#        selected chips, search pinned at the bottom, live "Show n songs · m albums"; Show / close returns to the add screen with the filtered lists.
rep("  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */", read('features/playlists/playlist-add-filter.js') + "\n  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */")
rep("</head>", "<style id=\"yo-y84-css\">\n" + read('features/playlists/playlist-add-filter.css') + "</style>\n</head>")
