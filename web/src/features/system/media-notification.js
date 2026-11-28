  /* ================================================================
     NOTIFICATION + LOCK SCREEN PLAYER (native Android; on the web / without the plugin every function here does nothing)
     The audio stays in this page. Native (MediaNotifService) owns the MediaSession + notification; we only tell it what is playing:
       setNowPlaying({title, artist, album, duration ms, position ms, playing, art?})
     on track change, play / pause, seek and when the real duration becomes known. NEVER per timeupdate: Android moves the progress
     bar by itself from position + playing. Presses come back as "mediaControl" {action, position}.
     ================================================================ */
  let npTimer = null, npArtKey = null, npAsked = false, npActive = false, npDur = 0;
  function npSupported() { const LM = NATIVE ? LMP() : null; return !!(LM && LM.setNowPlaying); }
  function npSchedule(now) {                /* several triggers fire together (load -> play -> state): merge them into one call */
    if (!npSupported() || !playlist.length) return;
    if (isDragging) return;               /* the seek bar is being dragged: the drop calls seekTo, which schedules */
    if (!isPlaying && !npActive) return;  /* nothing was played yet: no notification just for opening the app */
    clearTimeout(npTimer);
    npTimer = setTimeout(npPush, now ? 0 : 120);
  }
  function npPush() {
    npTimer = null;
    const LM = NATIVE ? LMP() : null;
    if (!LM || !LM.setNowPlaying || !playlist[idx]) return;
    if (isPlaying && !npAsked && LM.requestNotifPermission) {     /* Android 13+: ask once, at the first play */
      npAsked = true;
      let p; try { p = LM.requestNotifPermission(); } catch (e) { p = null; }
      Promise.resolve(p).catch(() => {}).then(npSend);            /* shown or refused, the service + lock screen player still start */
      return;
    }
    npSend();
  }
  function npSend() {
    const LM = NATIVE ? LMP() : null, s = playlist[idx];
    if (!LM || !LM.setNowPlaying || !s) return;
    if (!isPlaying && !npActive) return;
    npActive = true;
    const dur = Math.max(0, +duration || +s.duration || 0);
    const o = {
      title: String(s.title || ''), artist: String(s.artist || ''), album: String(s.album || ''),
      duration: Math.round(dur * 1000),
      position: Math.round(clamp(+currentTime || 0, 0, dur || (+currentTime || 0)) * 1000),
      playing: !!isPlaying
    };
    npDur = dur;
    const art = /^data:image\/svg/.test(s.art || '') ? '' : String(s.art || '');   /* the placeholder cannot be decoded: no cover */
    if (art !== npArtKey) { o.art = art; npArtKey = art; }                          /* the cover only travels when the song changed */
    let r; try { r = LM.setNowPlaying(o); } catch (e) { r = null; npArtKey = null; }
    if (r && r.catch) r.catch(() => { npArtKey = null; });
  }
  function npClear() {
    npActive = false; npArtKey = null; clearTimeout(npTimer); npTimer = null;
    const LM = NATIVE ? LMP() : null;
    if (LM && LM.clearNowPlaying) { try { const r = LM.clearNowPlaying(); if (r && r.catch) r.catch(() => {}); } catch (e) {} }
  }
  function initNowPlaying() {
    const LM = NATIVE ? LMP() : null;
    if (!LM || !LM.setNowPlaying) return;
    try {
      LM.addListener('mediaControl', ev => {
        const a = ev && ev.action;
        if (!playlist.length) return;
        if (a === 'play') { if (!isPlaying) startPlayback(); }
        else if (a === 'pause') { if (isPlaying) pausePlayback(); }
        else if (a === 'next') nextSong();
        else if (a === 'prev') prevSong();
        else if (a === 'seek') seekTo((+ev.position || 0) / 1000);
        else if (a === 'stop') { npClear(); if (isPlaying) pausePlayback(); }   /* swiped away: native already removed it */
      });
    } catch (e) {}
    audio.addEventListener('loadedmetadata', () => { if (npActive && isFinite(audio.duration) && Math.abs(audio.duration - npDur) > 1) npSchedule(); });
  }
