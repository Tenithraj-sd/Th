# 89 ── (a) Volume bar: plain progress bar in #637859 (fill + thumb), no orange glow / pulse ring (features/player/volume-bar.css).
#        (b) Artist page: "Playlist" button removed (step 20 edited in place). Album page: "Playlist" and trash buttons removed (step 62 / playlist-add-albums.js edited in place).
#        (c) Queue restore (features/queue/queue-restore.js): store.queueSnap keeps the queue + current track; reopened after a close / power-off the same queue
#            comes back. The Resume pop-up is shown at start for that track when it has a store.recovery entry (7 days).
rep("'recovery', 'daily'];", "'recovery', 'daily', 'queueSnap'];")
rep("    if (Array.isArray(o.recovery)) store.recovery =", "    if (o.queueSnap && Array.isArray(o.queueSnap.ids)) store.queueSnap = { ids: o.queueSnap.ids.filter(x => typeof x === 'string'), idx: Math.max(0, +o.queueSnap.idx || 0), t: +o.queueSnap.t || 0 };\n    if (Array.isArray(o.recovery)) store.recovery =")
rep("    idx = 0;\n    if (playlist.length) { duration = playlist[0].duration; loadSong(0, false); miniPlayer.classList.add('show'); }",
    "    const _qr = qsRestore();                                  /* step 89: same queue as it was left */\n    idx = _qr ? qsIdx : 0;\n    if (playlist.length) { duration = playlist[idx].duration; loadSong(idx, false); miniPlayer.classList.add('show'); }")
rep("    uiReady = true;\n    if (playlist.length && store.settings.autoplay) startPlayback();",
    "    uiReady = true;\n    qsOn = true; if (_qr) qsStartResume();\n    if (playlist.length && store.settings.autoplay) startPlayback();")
rep("  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */", read('features/queue/queue-restore.js') + "\n  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */")
rep("</head>", "<style id=\"yo-y89-css\">\n" + read('features/player/volume-bar.css') + "</style>\n</head>")
