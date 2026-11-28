  /* ===== step 77 + 78: A-Z scroll bar on Home, Playlists, Albums, Artists and their detail pages (playlist, album, artist) =====
     Step 78: no round handle any more (it looked like a screen-recorder touch dot), bubble + line use the app's cream (--play), the bar works on every
     list page and only shows when the page really scrolls. The bubble shows a letter (# for digits / symbols / other scripts) only when the list is
     in alphabetical order; otherwise (Shuffle, playlist order) the bar just scrolls.
     Older note (step 77):
     A thin thumb on the right edge of Home. Touch it and drag: the page scrolls with your finger, a round handle sits under the finger and a
     blue bubble shows the letter of the song you are passing (A-Z filter; the Shuffle filter scrolls without a letter). The list dims while
     dragging. The thumb follows the normal scroll, fades when idle, and is hidden when the list is short, on other pages, and while the Home
     search bar is open. Only the thumb itself is touchable, so the row buttons at the edge keep working. */
  const AZ = { el: null, thumb: null, bub: null, pid: null, grab: 0, order: null, letter: '', fadeT: 0, raf: 0, drag: false };
  const AZ_TOP = 14, AZ_BOT = 150, AZ_MIN = 48;                      /* track insets in px: below the status bar, above the mini player / nav button */
  const azPage = () => (currentPage >= 0 && currentPage <= 3) ? document.querySelector('.page[data-page="' + currentPage + '"]') : null;
  const azKey = t => { const c = String(t || '').trim().normalize('NFD').replace(/[̀-ͯ]/g, '').charAt(0).toUpperCase(); return c >= 'A' && c <= 'Z' ? c : '#'; };
  function azBuild() {
    if (AZ.el) return;
    const bar = document.createElement('div'); bar.className = 'az-bar'; bar.id = 'azBar'; bar.hidden = true;
    bar.innerHTML = '<div class="az-thumb" id="azThumb" role="scrollbar" aria-label="Scroll list" aria-orientation="vertical"><i class="az-line"></i><b class="az-bubble"></b></div>';
    $('dashboard').appendChild(bar);
    AZ.el = bar; AZ.thumb = bar.firstElementChild; AZ.bub = AZ.thumb.querySelector('.az-bubble');
    const stop = e => e.stopPropagation();
    ['touchstart', 'mousedown'].forEach(n => AZ.thumb.addEventListener(n, stop, { passive: true }));
    AZ.thumb.addEventListener('pointerdown', azDown);
    AZ.thumb.addEventListener('pointermove', azMove);
    AZ.thumb.addEventListener('pointerup', azUp); AZ.thumb.addEventListener('pointercancel', azUp);
    AZ.thumb.addEventListener('lostpointercapture', azUp);
  }
  function azGeo() {                                               /* thumb size / position from the live scroll state; null = nothing to show */
    const pg = azPage(), dash = $('dashboard'); if (!pg || !dash) return null;
    const max = pg.scrollHeight - pg.clientHeight; if (max < 60) return null;
    const dr = dash.getBoundingClientRect(), pr = pg.getBoundingClientRect();
    const top = pr.top - dr.top + AZ_TOP, track = pr.bottom - dr.top - AZ_BOT - top; if (track < AZ_MIN * 2) return null;
    const h = Math.min(track, Math.max(AZ_MIN, track * pg.clientHeight / pg.scrollHeight));
    return { pg, max, dr, top, track, h, y: top + Math.min(1, Math.max(0, pg.scrollTop / max)) * (track - h) };
  }
  function azSync() {
    AZ.raf = 0; azBuild();
    const hidden = !azPage() || (currentPage === 0 && !!window.__homeQ);
    const g = hidden ? null : azGeo();
    if (!g) { if (!AZ.drag) AZ.el.hidden = true; return; }
    AZ.el.hidden = false;
    AZ.thumb.style.height = g.h + 'px';
    if (!AZ.drag) AZ.thumb.style.transform = 'translateY(' + g.y + 'px)';
  }
  const azSched = () => { if (!AZ.raf) AZ.raf = requestAnimationFrame(azSync); };
  function azAwake() {                                             /* full opacity while scrolling, fade out a moment after */
    AZ.el.classList.add('act'); clearTimeout(AZ.fadeT);
    AZ.fadeT = setTimeout(() => { if (!AZ.drag) AZ.el.classList.remove('act'); }, 1100);
  }
  function azNames() {                                             /* first letters of the list on this page in screen order, or null when it is not alphabetical */
    const pg = azPage(); if (!pg) return null;
    const v = pg.querySelector('.vlist'); let names;
    if (v && v.__yoSongs) names = v.__yoSongs.map(s => s.title);
    else names = Array.from(pg.querySelectorAll('.song-title, .album-name, .playlist-name')).map(n => n.textContent);
    if (names.length < 2) return null;
    const keys = names.map(azKey); let last = '';
    for (const k of keys) { if (k === '#') continue; if (last && k < last) return null; last = k; }
    return keys;
  }
  function azLetter(frac) {                                        /* letter at this point of the list ('' = list is not alphabetical) */
    const o = AZ.order; if (!o || !o.length) return '';
    return o[Math.round(frac * (o.length - 1))];
  }
  function azDown(e) {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    const g = azGeo(); if (!g || AZ.pid !== null) return;
    AZ.pid = e.pointerId; AZ.drag = true;
    try { AZ.thumb.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    AZ.grab = e.clientY - AZ.thumb.getBoundingClientRect().top;
    AZ.order = azNames(); AZ.letter = '';
    AZ.thumb.style.transition = 'none';
    AZ.el.classList.add('act', 'drag'); $('dashboard').classList.add('az-drag');
    buzz(6); e.preventDefault(); e.stopPropagation();
    azMove(e);
  }
  function azMove(e) {
    if (e.pointerId !== AZ.pid) return;
    const g = azGeo(); if (!g) return;
    const span = Math.max(1, g.track - g.h);
    const y = Math.min(g.top + span, Math.max(g.top, e.clientY - g.dr.top - AZ.grab));
    const frac = (y - g.top) / span;
    AZ.thumb.style.transform = 'translateY(' + y + 'px)';
    g.pg.scrollTop = frac * g.max;
    const L = azLetter(frac);
    AZ.bub.textContent = L; AZ.bub.classList.toggle('none', !L);
    if (L && L !== AZ.letter) { if (AZ.letter) buzz(3); AZ.letter = L; }
    e.preventDefault();
  }
  function azUp(e) {
    if (AZ.pid === null || (e && e.pointerId !== AZ.pid)) return;
    try { AZ.thumb.releasePointerCapture(AZ.pid); } catch (err) { /* ignore */ }
    AZ.pid = null; AZ.drag = false; AZ.order = null;
    AZ.thumb.style.transition = '';
    AZ.el.classList.remove('drag'); $('dashboard').classList.remove('az-drag');
    azAwake(); azSched();
  }
  (() => {
    document.querySelectorAll('.page[data-page]').forEach(pg => pg.addEventListener('scroll', () => { azSched(); if (AZ.el && !AZ.el.hidden) azAwake(); }, { passive: true }));
    const mv = mountVList; mountVList = function (el, songs) { try { el.__yoSongs = songs; } catch (err) { /* ignore */ } return mv.apply(this, arguments); };
    const rp = renderPlaylist; renderPlaylist = function () { const r = rp.apply(this, arguments); azSched(); return r; };
    const ral = renderAlbums; renderAlbums = function () { const r = ral.apply(this, arguments); azSched(); return r; };
    const rar = renderArtists; renderArtists = function () { const r = rar.apply(this, arguments); azSched(); return r; };
    window.addEventListener('resize', azSched);
    const rh = renderHome; renderHome = function () { const r = rh.apply(this, arguments); azSched(); return r; };
    const uu = updateUI; updateUI = function () { const r = uu.apply(this, arguments); azSched(); return r; };
    azSched();
  })();

