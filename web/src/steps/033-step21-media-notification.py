# 21 ── notification + lock screen player (native MediaSession + foreground service; no-op on the web)
rep("  function openPlayer() {", np_js + "\n  function openPlayer() {")
rep("    initSystemControls();\n", "    initSystemControls();\n    initNowPlaying();\n")
rep("    if ('mediaSession' in navigator) navigator.mediaSession.playbackState = isPlaying ? 'playing' : 'paused';\n    updateWake();",
    "    if ('mediaSession' in navigator) navigator.mediaSession.playbackState = isPlaying ? 'playing' : 'paused';\n    npSchedule();\n    updateWake();")
rep("    updateProgressUI(); renderQueue(); updateMediaSession();\n    miniPlayer.classList.add('show');",
    "    updateProgressUI(); renderQueue(); updateMediaSession(); npSchedule();\n    miniPlayer.classList.add('show');")
rep("    if (!simMode) { try { audio.currentTime = currentTime; } catch(e){} }\n    updateProgressUI();\n  }",
    "    if (!simMode) { try { audio.currentTime = currentTime; } catch(e){} }\n    updateProgressUI(); npSchedule();\n  }")
