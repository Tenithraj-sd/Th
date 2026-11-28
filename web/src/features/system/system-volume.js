  /* ================================================================
     SYSTEM VOLUME + LIGHT HAPTICS (native Android; the web demo keeps the old in-page behaviour)
     The volume slider IS the phone's media volume: it drives the same stream as the hardware buttons, and hardware
     changes move the slider. audio.volume stays at 1 so the two never multiply. If the plugin lacks setVolume
     (older build), sysVol turns false and the slider falls back to audio.volume.
     ================================================================ */
  let sysVol = false;                    /* set in initSystemControls (LMP is declared further down the file) */
  let sysVolBusy = false, sysVolPending = null;
  function applyAudioVolume() { audio.volume = sysVol ? 1 : volumeLevel / 100; }
  /* the slider shows exactly what the phone reports (the phone has ~15 steps, so 47% becomes 47 or 53) */
  function takeSystemLevel(r) {
    const v = clamp(Math.round(+(r && r.level) || 0), 0, 100);
    if (v === volumeLevel) return;
    volumeLevel = v; lastBucket = Math.floor(v / 5); store.settings.volume = v; updateVolumeUI();
  }
  function pushSystemVolume(level) {      /* coalesce drags: at most one call in flight, always ends on the latest value */
    sysVolPending = level;
    if (sysVolBusy) return;
    sysVolBusy = true;
    const go = () => {
      const v = sysVolPending; sysVolPending = null;
      const LM = LMP();
      if (!LM) { sysVol = false; sysVolBusy = false; applyAudioVolume(); return; }
      LM.setVolume({ level: v }).then(r => { if (!isDragging && sysVolPending == null) takeSystemLevel(r); }, () => { sysVol = false; applyAudioVolume(); })
        .then(() => { if (sysVol && sysVolPending != null) go(); else sysVolBusy = false; });
    };
    go();
  }
  function syncSystemVolume() {           /* ask the phone what the volume is now and follow it (after a drag, on resume) */
    const LM = NATIVE && sysVol ? LMP() : null;
    if (!LM) return;
    setTimeout(() => {
      if (isDragging || sysVolBusy) return;
      LM.getVolume().then(r => { if (!isDragging && !sysVolBusy) takeSystemLevel(r); }, () => {});
    }, 120);
  }
  function initSystemControls() {
    const LM = NATIVE ? LMP() : null;
    if (!LM) { sysVol = false; return; }
    sysVol = true;
    LM.getVolume().then(r => { takeSystemLevel(r); applyAudioVolume(); }, () => { sysVol = false; applyAudioVolume(); });
    try {
      LM.addListener('volumeChanged', ev => {
        if (isDragging) return;                                       /* the user is holding the bar: syncSystemVolume runs when they let go */
        takeSystemLevel(ev);
        if (playerOverlay.classList.contains('open')) { setVolumeMode(true); scheduleVolRevert(VOL_REVERT_BUTTON_MS); }   /* hardware key: show it on the bar */
      });
    } catch (e) {}
    document.addEventListener('visibilitychange', () => { if (!document.hidden) syncSystemVolume(); });
    window.addEventListener('focus', syncSystemVolume);
  }
  function nativeHaptic(ms) {             /* little vibration: 4-14 ms, soft amplitude (a bit firmer for important actions) */
    const LM = NATIVE ? LMP() : null;
    if (!LM) return false;
    ms = +ms || 8;
    LM.haptic({ ms: Math.max(4, Math.min(14, Math.round(ms * 0.8))), amp: ms >= 15 ? 90 : 50 }).catch(() => {});
    return true;
  }
  window.__auraBuzz = ms => buzz(ms);

