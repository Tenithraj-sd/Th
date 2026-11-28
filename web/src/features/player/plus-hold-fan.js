  /* ===== step 79: player "+" button = hold and slide (same look as the Artists filter button in the Mid position) =====
     Hold "+" (or just slide it), a straight row of three round-square options opens above it, slide to one and release:
       1  Search to add   -> the queue opens with the search bar; every library result has Next / End (old single tap)
       2  Add to playlist -> the Add to playlist page for the playing track (old double tap)
       3  This album next -> every song of the playing track's album (not already queued) goes right after the current track
     Tap and double tap still work as before. A press that turns into a hold / slide never also counts as a tap. */
  const PLUS_SV = p => '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">' + p + '</svg>';
  const PLUS_FAN = [
    { l: 'Search to add', h: PLUS_SV('<circle cx="10.5" cy="10.5" r="6.5"/><line x1="20" y1="20" x2="15.3" y2="15.3"/>'), v: 'search' },
    { l: 'Add to playlist', h: PLUS_SV('<line x1="4" y1="6" x2="14" y2="6"/><line x1="4" y1="12" x2="14" y2="12"/><line x1="4" y1="18" x2="10" y2="18"/><line x1="17" y1="14" x2="17" y2="20"/><line x1="14" y1="17" x2="20" y2="17"/>'), v: 'playlist' },
    { l: 'This album next', h: PLUS_SV('<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="2.4"/>'), v: 'album' }
  ];
  function plusAlbumNext() {                         /* option 3 (This album next): the playing track's album goes next in the queue, in library order */
    const s = playlist[idx]; if (!s) { showToast('Nothing is playing'); return; }
    const a = s.album && s.album !== 'Unknown Album' ? groupAlbums().find(x => x.name === s.album) : null;
    if (!a) { showToast('This track has no album'); return; }
    queueNextAll(a.songs);
  }
  (() => {
    const btn = queueAddBtn; let downT = 0, moved = false;
    btn.addEventListener('pointerdown', e => { downT = Date.now(); moved = false; sx0 = e.clientX; sy0 = e.clientY; }, true);
    let sx0 = 0, sy0 = 0;
    btn.addEventListener('pointermove', e => { if (Math.hypot(e.clientX - sx0, e.clientY - sy0) > 12) moved = true; }, true);
    btn.addEventListener('click', e => {             /* the click that follows a hold / slide must not also run the tap action */
      if (moved || (downT && Date.now() - downT > 230)) { e.stopImmediatePropagation(); e.preventDefault(); downT = 0; moved = false; }
    }, true);
    initHoldFan(btn, PLUS_FAN, it => {
      if (it.v === 'search') qOpenBar('add');
      else if (it.v === 'playlist') openPlPage();
      else plusAlbumNext();
    }, null, { line: () => true, cur: () => false });
  })();
