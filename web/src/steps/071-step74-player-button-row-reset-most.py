# 74 ── (a) Player button row done properly (y74.css): one colour, vertical Prev / Next, big rounded-square Play / Pause, one axis, fixed row height.
#        (b) Settings > Data & reset: "Reset most-listened data" row (y74.js). (Statistics screen = item 4, still pending.)
rep("        case 'clearHistory':", "        case 'resetMost': resetMostData(); break;\n        case 'clearHistory':")
rep("['History & cache', [act('clearHistory',", "['History & cache', [act('resetMost', 'Reset most-listened data', 'Clears play counts, listening time and Most Played. Favorites and playlists stay', P.reset, 'Reset', 'reset most listened played counts listening time statistics', { chip: true, danger: true }), act('clearHistory',")
rep("  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */", read('features/settings/reset-most-listened.js') + "\n  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */")
rep("</head>", "<style id=\"yo-y74-css\">\n" + read('features/player/player-button-row.css') + "</style>\n</head>")
