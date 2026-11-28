  /* ===== step 72a / 80: "Resume" pop-up inside the player page (replaces Home > Continue listening) =====
     When a track with an unfinished entry in store.recovery starts playing, a Resume button appears over the album art card, just above the
     play / pause button. Its background fills over 6 s (live progress). Playback is NOT held (step 80):
       the track starts from 0:00 and keeps playing
       tap Resume within 6 s -> jump to the saved position and keep playing
       no tap                -> the pop-up just closes (the cache entry stays; it is replaced as the track plays and removed when it ends)
       another track loaded  -> pop-up cancelled
     A track that is only loaded paused (app start, empty queue) is "armed": the pop-up shows when play is pressed. */
  const RS_MS = 6000;
  let rs = null, rsArm = '';
  function rsEl() {
    let el = document.getElementById('rsPop'); if (el) return el;
    el = document.createElement('div'); el.id = 'rsPop'; el.className = 'rs-pop'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Resume playback');
    el.innerHTML = '<button type="button" class="rs-btn" id="rsBtn"><span class="rs-fill"></span><svg class="rs-ic" viewBox="0 0 24 24" fill="currentColor"><path d="M8 4.6v14.8a1 1 0 0 0 1.53.85l11-7.4a1 1 0 0 0 0-1.7l-11-7.4A1 1 0 0 0 8 4.6Z"/></svg><span class="rs-tx">Resume</span><span class="rs-ts" id="rsTs"></span></button>';
    ['pointerdown', 'pointerup', 'touchstart', 'touchend', 'dblclick', 'contextmenu'].forEach(ev => el.addEventListener(ev, e => e.stopPropagation()));
    el.querySelector('#rsBtn').addEventListener('click', e => { e.stopPropagation(); buzz(10); rsResume(); });
    $('mediaCard').appendChild(el);
    return el;
  }
  function rsHide() {
    if (rs) { clearTimeout(rs.timer); rs = null; }
    const el = document.getElementById('rsPop'); if (el) el.classList.remove('show');
  }
  function rsShow(s, atStart) {
    const r = (store.recovery || []).find(x => x.id === s.id); if (!r) return false;
    rsHide(); rsArm = '';
    const el = rsEl(), bar = el.querySelector('.rs-fill');
    el.querySelector('#rsTs').textContent = fmt(r.pos);
    el.style.setProperty('--rs-ms', RS_MS + 'ms');
    el.classList.remove('show'); bar.style.animation = 'none'; void el.offsetWidth; bar.style.animation = '';
    el.classList.add('show');
    rs = { id: s.id, pos: r.pos, start: !!atStart, timer: setTimeout(() => { rsHide(); if (atStart) rsArm = s.id; }, RS_MS) };   /* no tap: it only closes (at app start the song stays armed, so Play shows it again) */
    if (!$('playerOverlay').classList.contains('open')) openPlayer();
    return true;
  }
  function rsResume() {
    if (!rs) return;
    const e = rs, s = playlist[idx]; rsHide();
    if (!s || s.id !== e.id) return;
    if (e.start && !isPlaying) startPlayback();                           /* app-start pop-up: the song was only loaded, so Resume also plays it */
    seekTo(e.pos);                                                        /* the track is already playing from 0:00: just jump */
    if (audio.readyState < 1) audio.addEventListener('loadedmetadata', () => { seekTo(e.pos); }, { once: true });
  }
  const loadSongRs = loadSong;
  loadSong = function (i, autoplay, dir) {
    const want = autoplay === undefined ? isPlaying : autoplay, prev = playlist[idx], prevId = prev ? prev.id : '', wasPlaying = isPlaying;
    rsHide(); rsArm = '';
    const r = loadSongRs.call(this, i, false, dir);              /* load only; playback is started below */
    const s = playlist[idx];
    if (s && !(s.id === prevId && wasPlaying) && (store.recovery || []).some(x => x.id === s.id && x.pos >= 5)) rsArm = s.id;
    if (want) startPlayback();                                   /* armed track -> startPlayback also shows the pop-up */
    return r;
  };
  const startPlaybackRs = startPlayback;
  startPlayback = function () {
    const s = playlist[idx];
    if (rsArm && s && rsArm === s.id && currentTime < 1) { rsShow(s); }   /* pop-up over a track that plays from 0:00 */
    rsArm = '';
    return startPlaybackRs.apply(this, arguments);
  };
