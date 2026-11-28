# 13 ── system volume (phone media volume, not app-only), light haptics, app name "yo"
rep("  function openPlayer() {", sys_js + "\n  function openPlayer() {")
rep("  const buzz = ms => { try { if (store.settings.haptics) navigator.vibrate && navigator.vibrate(ms); } catch(e){} };",
    "  const buzz = ms => { try { if (!store.settings.haptics) return; if (nativeHaptic(ms)) return; navigator.vibrate && navigator.vibrate(Math.min(+ms || 8, 12)); } catch(e){} };")
rep("    audio.volume = volumeLevel / 100;\n    store.settings.volume = volumeLevel; persistSoon();",
    "    applyAudioVolume(); if (sysVol) pushSystemVolume(volumeLevel);\n    store.settings.volume = volumeLevel; persistSoon();")
rep("audio.src = s.src; audio.volume = volumeLevel / 100; audio.load();", "audio.src = s.src; applyAudioVolume(); audio.load();")
rep("    lastBucket = Math.floor(volumeLevel / 5);\n    applyTheme(!!store.settings.light);", "    lastBucket = Math.floor(volumeLevel / 5);\n    initSystemControls();\n    applyTheme(!!store.settings.light);")
rep("    if (navigator.vibrate) {\n      document.addEventListener('pointerdown', function (e) {", "    {\n      document.addEventListener('pointerdown', function (e) {")
rep("        if (t) navigator.vibrate(8);", "        if (t && window.__auraBuzz) window.__auraBuzz(6);   # same light haptic, respects the Haptic feedback setting".replace("# same","/* same").replace("setting","setting */"))
rep("<title>Aura Music</title>", "<title>yo</title>")
rep("for Aura Music (phone Settings › Apps › Aura Music › Permissions)", "for yo (phone Settings › Apps › yo › Permissions)")

rep("    if (isVolumeMode) scheduleVolRevert(VOL_REVERT_DRAG_MS); else seekTo(currentTime);", "    if (isVolumeMode) { scheduleVolRevert(VOL_REVERT_DRAG_MS); syncSystemVolume(); } else seekTo(currentTime);")
