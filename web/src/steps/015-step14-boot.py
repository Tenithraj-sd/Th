# 14 ── boot
rep("    if (NATIVE) await loadNativeLibrary();\n    else try {", "    if (NATIVE) { nativeState = 'loading'; const _up = prefetchUser(); await loadNativeLibrary(); await loadUserNative(_up); }   /* user data is read whether or not the library opened (no permission yet must not stop saving) */\n    else try {")
rep("        lib.songs.forEach((s, i) => allSongs.push(normalizeSong(s, i)));\n      }", "        lib.songs.forEach((s, i) => allSongs.push(normalizeSong(s, i)));\n        reindexSongs();\n      }")
rep("    playlist = [...allSongs];\n    const v = Number(store.settings.volume);", "    playlist = allSongs.filter(playable);\n    const v = Number(store.settings.volume);")
rep("    updateUI(0, false);\n    if (playlist.length && store.settings.autoplay) startPlayback();", "    updateUI(0, false);\n    uiReady = true;\n    if (playlist.length && store.settings.autoplay) startPlayback();")
