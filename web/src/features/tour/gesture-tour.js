  /* ---- practical gesture tour (Settings > Gesture guide): a coach overlay on the REAL app. Each step shows an animated finger,
          waits until you really do the gesture (state is polled), then moves on. "Next" always works.
          Steps carry a topic (pages / player / queue / library) so one part can be replayed; steps whose screen has no content are skipped with a note. ---- */
  const YoTour = (() => {
    let root = null, card = null, hand = null, spot = null, poll = null, doneT = null, placeT = null, steps = [], si = -1, active = false, topic = null;
    const playerOpen = () => playerOverlay.classList.contains('open');
    const queueIsOpen = () => queuePanel.classList.contains('open');
    const sheetOpen = () => sheet.classList.contains('open');
    const firstRow = () => document.querySelector('#homeList .song-item');
    const hasSongs = () => allSongs.length > 0;
    const q1 = sel => document.querySelector(sel);
    const qIds = () => playlist.map(s => s.id).join('|');
    const sleepKey = () => (sleepEnd || 0) + '|' + (sleepTracks || 0);
    const tryDo = f => { try { f(); } catch (e) { /* ignore */ } };
    const lefty = () => phone.classList.contains('lefty');
    const val = v => typeof v === 'function' ? v() : v;                 /* titles, texts and gestures may depend on Hand / Filter button settings */
    const gOf = st => val(st.g) || { k: 'tap' };
    const fpos = () => phone.dataset.fpos || 'mid';
    const TOPICS = [['pages', 'Pages'], ['player', 'Player'], ['queue', 'Queue'], ['library', 'Library']];

    /* ---------- helpers that put the app in the right screen ---------- */
    function ensureSong() {
      if (!hasSongs()) return false;
      if (!playlist.length) playlist.push(allSongs[0]);
      if (!miniPlayer.classList.contains('show')) loadSong(Math.min(idx, playlist.length - 1), false);
      return true;
    }
    function ensureQueue(n) {                          /* at least n songs in the queue, so queue steps have rows to work on */
      ensureSong();
      for (let i = 0; i < allSongs.length && playlist.length < n; i++) if (!playlist.includes(allSongs[i])) playlist.push(allSongs[i]);
      tryDo(renderQueue);
    }
    function resetViews() {
      const had = !!(view.playlist || view.album || view.artist || artistFilter.key);
      view.playlist = null; view.album = null; view.artist = null; artistFilter.key = null;
      return had;
    }
    function closeOverlays() {
      tryDo(() => { if (sheetOpen()) closeSheet(); });
      if (queueIsOpen()) closeQueue();
      if (playerOpen()) closePlayer();
      tryDo(() => closeSubSearch(true));
      tryDo(selExit);
      if (window.__side) closeSettingsSide();
    }
    function goPage(n, keepViews) {                    /* n: 0 Home, 1 Playlists, 2 Albums, 3 Artists... as numbered in updateUI */
      closeOverlays();
      const had = keepViews ? false : resetViews();
      if (currentPage !== n) updateUI(n, false); else if (had) tryDo(() => renderTab(n));
    }
    const goHome = () => goPage(0);
    function albumsReady() {                           /* album cards only exist on the Album tab (Single lists plain songs) */
      if (albumTab !== 'album') { albumTab = 'album'; renderAlbums(); }
    }
    function nthRow(n) { return document.querySelectorAll('#homeList .song-item')[n] || null; }

    /* ---------- skip reasons (a step whose screen has nothing to show) ---------- */
    const needTwo = () => allSongs.length < 2 ? 'this step needs at least two songs' : null;
    const needThree = () => allSongs.length < 3 ? 'this step needs at least three songs' : null;
    const needPl = () => store.playlists.length ? null : 'no playlists yet (create one first)';
    const needAlb = () => albumBuckets().cards.length ? null : 'no albums in the library';
        const needArt = () => groupArtists().length ? null : 'no artists in the library';

    const S = [
      /* ============ PAGES ============ */
      { topic: 'pages', t: 'Swipe between pages', d: 'Swipe left or right on any page. The order is Home, Playlists, Albums, Artists, Settings, and it loops.',
        tg: () => $('pager'), g: { k: 'swipe', dx: -150, dy: 0 }, setup(st) { goHome(); st.p = currentPage; }, check: st => currentPage !== st.p },
      { topic: 'pages', t: 'Hold the round button, then slide', d: () => 'Press and hold the round button at the bottom ' + (lefty() ? 'left' : 'right') + ', slide toward a page and let go to open it. A quick tap goes to the next page.', need: true,
        tg: () => $('miniNavToggle'), g: () => ({ k: 'slide', dx: lefty() ? 70 : -70, dy: -70 }), setup(st) { ensureSong(); goHome(); st.p = currentPage; }, check: st => currentPage !== st.p },
      { topic: 'pages', t: 'Double-tap the round button', d: 'Double-tap it to jump straight to Settings.', need: true,
        tg: () => $('miniNavToggle'), g: { k: 'dtap' }, setup() { ensureSong(); goHome(); }, check: () => currentPage === 4 },
      { topic: 'pages', t: 'Artists: hold the filter button, then slide', skip: needArt,
        d: () => 'On the Artists page, press and hold the round filter button above the mini bar' + (fpos() === 'mid' ? ', slide up' : ', slide toward the middle') + ' to All, Singer, Lyricist or Music director, and let go. A quick tap picks the next one.',
        tg: () => $('ssFilter'), g: () => ({ k: 'slide', dx: fpos() === 'left' ? 70 : fpos() === 'right' ? -70 : 0, dy: fpos() === 'mid' ? -90 : -70 }),
        setup(st) { goPage(2); tryDo(() => { if (artistFilter.role !== 'artist') { artistFilter.role = 'artist'; renderArtists(); } }); st.r = artistFilter.role; },
        check: st => artistFilter.role !== st.r,
        leave() { tryDo(() => { if (artistFilter.role !== 'artist') { artistFilter.role = 'artist'; renderArtists(); } }); } },
                  /* ============ PLAYER ============ */
      { topic: 'player', t: 'Tap a song to play it', d: 'Tap any song. The full player opens.', need: true,
        tg: firstRow, g: { k: 'tap' }, setup() { goHome(); }, check: () => playerOpen() },
      { topic: 'player', t: 'Swipe down to minimize', d: 'In the full player, swipe down on the cover to shrink it to the mini bar.', need: true,
        tg: () => $('mediaCard'), g: { k: 'swipe', dx: 0, dy: 170 }, setup() { ensureSong(); if (!playerOpen()) openPlayer(); }, check: () => !playerOpen() },
      { topic: 'player', t: 'Swipe up on the mini bar', d: 'Swipe up on the mini player at the bottom to expand it again.', need: true,
        tg: () => $('miniPlayer'), g: { k: 'swipe', dx: 0, dy: -110 }, setup() { ensureSong(); if (queueIsOpen()) closeQueue(); if (playerOpen()) closePlayer(); }, check: () => playerOpen() },
      { topic: 'player', t: 'Swipe sideways to change track', d: 'On the player, swipe right on the cover for the next track, left for the previous one.', need: true, skip: needTwo,
        tg: () => $('mediaCard'), g: { k: 'swipe', dx: 160, dy: 0 }, setup(st) { ensureSong(); if (queueIsOpen()) closeQueue(); if (!playerOpen()) openPlayer(); st.i = idx; st.id = playlist[idx] && playlist[idx].id; },
        check: st => idx !== st.i || (playlist[idx] && playlist[idx].id !== st.id) },
      { topic: 'player', t: 'Double-tap the cover for details', d: 'Double-tap the album art on the player. Track details open: format, size, album and artist links.', need: true,
        tg: () => $('mediaCard'), g: { k: 'dtap' },
        setup() { ensureSong(); if (queueIsOpen()) closeQueue(); if (!playerOpen()) openPlayer(); tryDo(() => { if (mediaCard.classList.contains('show-lyrics')) $('roundToggle').click(); }); },
        check: () => sheetOpen() && !!sheetBody.querySelector('.tinfo-row'), leave() { tryDo(() => { if (sheetOpen()) closeSheet(); }); } },
      { topic: 'player', t: 'Drag the seek bar', d: 'Drag the thin bar under the cover to jump to another part of the song. The thumb grows while you hold it.', need: true,
        tg: () => $('progressBar'), g: { k: 'swipe', dx: 110, dy: 0 }, setup(st) { ensureSong(); if (queueIsOpen()) closeQueue(); if (!playerOpen()) openPlayer(); st.prev = currentTime; },
        check: st => { const d = Math.abs(currentTime - (st.prev === undefined ? currentTime : st.prev)); st.prev = currentTime; return isDragging || d > 3; } },
      { topic: 'player', t: 'Volume button', d: 'The round volume button controls the phone volume. Hold it and slide, the same hold-and-slide style as the other round buttons. Just look: nothing to do here, tap Next.', need: true, info: true,
        tg: () => $('volBtn'), g: { k: 'hold' }, setup() { ensureSong(); if (queueIsOpen()) closeQueue(); if (!playerOpen()) openPlayer(); } },
      { topic: 'player', t: 'Hold the lyrics for full screen', d: 'On the player, open the lyrics view, then press and hold the lyrics for about a second. Swipe sideways to leave full screen.', need: true,
        tg: () => $('lyricsView'), g: { k: 'hold' },
        setup() { ensureSong(); if (queueIsOpen()) closeQueue(); if (!playerOpen()) openPlayer(); if (!mediaCard.classList.contains('show-lyrics')) tryDo(() => $('roundToggle').click()); },
        check: () => lyricsView.classList.contains('fullscreen'), leave() { tryDo(() => setFullscreenLyrics(false)); } },
      { topic: 'player', t: 'Hold the sleep button, then slide', d: 'On the player, press and hold the sleep timer button, slide to a choice (end of this track, minutes...) and let go. The timer is switched off again when this step ends.', need: true,
        tg: () => $('sleepBtn'), g: { k: 'slide', dx: -70, dy: -70 },
        setup(st) { ensureSong(); if (queueIsOpen()) closeQueue(); if (!playerOpen()) openPlayer(); tryDo(() => { if (mediaCard.classList.contains('show-lyrics')) $('roundToggle').click(); }); st.k = sleepKey(); },
        check: st => sleepKey() !== st.k, leave(st) { if (st && sleepKey() !== st.k) tryDo(() => setSleep(0)); } },
      { topic: 'player', t: 'Mini bar: swipe sideways', d: () => lefty() ? 'On the mini bar, swipe left for the next track, right for the previous one.' : 'On the mini bar, swipe right for the next track, left for the previous one.', need: true, skip: needTwo,
        tg: () => $('miniPlayer'), g: () => ({ k: 'swipe', dx: lefty() ? -150 : 150, dy: 0 }), setup(st) { ensureSong(); closeOverlays(); st.i = idx; st.id = playlist[idx] && playlist[idx].id; },
        check: st => idx !== st.i || (playlist[idx] && playlist[idx].id !== st.id) },
      { topic: 'player', t: 'Mini bar: double-tap', d: 'Double-tap the mini bar to play or pause. A single tap opens the player. Swipe up on it any time to expand it.', need: true,
        tg: () => $('miniPlayer'), g: { k: 'dtap' }, setup(st) { ensureSong(); closeOverlays(); st.p = isPlaying; }, check: st => isPlaying !== st.p },

      /* ============ QUEUE ============ */
      { topic: 'queue', t: 'Swipe up for the queue', d: 'Swipe up on the player to open the queue. The playing song is pinned on top; the list continues with the next songs.', need: true,
        tg: () => $('mainPlayer'), g: { k: 'swipe', dx: 0, dy: -170 }, setup() { ensureSong(); if (!playerOpen()) openPlayer(); if (queueIsOpen()) closeQueue(); }, check: () => queueIsOpen() },
      { topic: 'queue', t: 'The pinned row', d: 'Swipe the pinned playing row right for the next track, left for the previous one, or double-tap it to play / pause.', need: true,
        tg: () => $('queueNow'), g: { k: 'swipe', dx: 140, dy: 0 }, setup(st) { ensureQueue(3); closeOverlays(); openPlayer(); openQueue(); st.i = idx; st.p = isPlaying; },
        check: st => idx !== st.i || isPlaying !== st.p },
      { topic: 'queue', t: 'Swipe a row to remove it', d: 'Swipe a song in the list sideways to take it out of the queue (your library is not touched). The playing song resists.', need: true, skip: needThree,
        tg: () => q1('#queueList .queue-item:not(.active)'), g: { k: 'swipe', dx: -130, dy: 0 },
        setup(st) { ensureQueue(4); if (!playerOpen()) openPlayer(); if (!queueIsOpen()) openQueue(); st.n = playlist.length; }, check: st => playlist.length < st.n },
      { topic: 'queue', t: 'Drag the handle to reorder', d: 'Press the ≡ handle at the right of a row and drag it up or down to move the song.', need: true, skip: needThree,
        tg: () => q1('#queueList .queue-item:not(.active) .queue-drag-handle') || q1('#queueList .queue-item:not(.active)'), g: { k: 'swipe', dx: 0, dy: 90 },
        setup(st) { ensureQueue(4); if (!playerOpen()) openPlayer(); if (!queueIsOpen()) openQueue(); st.n = playlist.length; st.q = qIds(); },
        check: st => playlist.length === st.n && qIds() !== st.q },
      { topic: 'queue', t: 'Pull up to save the queue', d: 'At the very end of the queue, swipe up once more: a "Save queue to playlist" button appears. (The list was scrolled to the end for you.)', need: true,
        tg: () => queueList, g: { k: 'swipe', dx: 0, dy: -140 },
        setup() { ensureQueue(3); if (!playerOpen()) openPlayer(); if (!queueIsOpen()) openQueue(); tryDo(() => { const t = $('queueTail'); if (t) t.classList.remove('show'); }); setTimeout(() => { queueList.scrollTop = queueList.scrollHeight; }, 380); },
        check: () => { const t = $('queueTail'); return (!!t && t.classList.contains('show')) || sheetOpen(); },
        leave() { tryDo(() => { const t = $('queueTail'); if (t) t.classList.remove('show'); if (sheetOpen()) closeSheet(); }); } },
      { topic: 'queue', t: 'Swipe the header down to close', d: 'Swipe the queue header down (or tap the down arrow) to close the queue.', need: true,
        tg: () => $('queueHeader'), g: { k: 'swipe', dx: 0, dy: 130 }, setup() { ensureSong(); if (!playerOpen()) openPlayer(); if (!queueIsOpen()) openQueue(); tryDo(() => { if (sheetOpen()) closeSheet(); }); },
        check: () => !queueIsOpen() },

      /* ============ LIBRARY ============ */
      { topic: 'library', t: 'Hold a song to select', d: 'Press and hold a song for a second. Select mode starts: a bar with the count appears at the top.', need: true,
        tg: firstRow, g: { k: 'hold' }, setup() { goHome(); }, check: () => !!(window.__sel && window.__sel.on), leave() { /* the next step continues the selection */ } },
      { topic: 'library', t: 'Select two more songs', d: 'In select mode a tap on a row selects it. Tap two more songs.', need: true, skip: needThree,
        tg: () => nthRow(2) || nthRow(1), g: { k: 'tap' },
        setup() { goHome(); tryDo(() => { if (!window.__sel.on) { const r = firstRow(), s = r && byId(r.dataset.id); if (s) selStart(s); } }); },
        check: () => !!(window.__sel && window.__sel.on && window.__sel.ids.size >= 3) },
      { topic: 'library', t: 'Add them to a playlist or the queue', d: 'Tap Add to playlist or Add to queue in the top bar. The ✕ cancels select mode.', need: true, skip: needThree,
        tg: () => $('selPlaylist'), g: { k: 'tap' },
        setup() { goHome(); tryDo(() => { if (!window.__sel.on) { [0, 1, 2].forEach(i => { const r = nthRow(i), s = r && byId(r.dataset.id); if (s) (i === 0 ? selStart(s) : selToggle(s)); }); } }); },
        check: () => sheetOpen() || !(window.__sel && window.__sel.on), leave() { tryDo(() => { if (sheetOpen()) closeSheet(); }); tryDo(selExit); } },
      { topic: 'library', t: 'The ⋮ row menu', d: 'Tap the ⋮ at the right of any song: Play next, Add to queue, Add to playlist, Details, Go to album, Go to artist, Remove.', need: true,
        tg: () => q1('#homeList .song-more'), g: { k: 'tap' }, setup() { goHome(); }, check: () => sheetOpen(), leave() { tryDo(() => { if (sheetOpen()) closeSheet(); }); } },

      { topic: 'library', t: 'Playlists: new playlist', d: 'On the Playlists page, tap New playlist. A box opens where you type the name.',
        tg: () => $('newPlaylistBtn'), g: { k: 'tap' }, setup() { goPage(1); },
        check: () => sheetOpen() && !!sheetBody.querySelector('#sheetInput'), leave() { tryDo(() => { if (sheetOpen()) closeSheet(); }); } },
      { topic: 'library', t: 'Playlists: open one', d: 'Tap a playlist card to open its page: Play / Queue this, search inside, rename or delete.', skip: needPl,
        tg: () => q1('#playlistList [data-open]'), g: { k: 'tap' }, setup() { goPage(1); }, check: () => !!view.playlist },
      { topic: 'library', t: 'Playlist: swipe right to go back', d: 'On a playlist page, swipe right to go back to the list.', skip: needPl,
        tg: () => $('pager'), g: { k: 'swipe', dx: 150, dy: 0 },
        setup() { goPage(1, true); if (!view.playlist && store.playlists[0]) openView('playlist', store.playlists[0].id); }, check: () => !view.playlist },

      { topic: 'library', t: 'Albums: open one', d: 'Tap an album card: its tracks, Play this / Queue this and the manage button.', skip: needAlb,
        tg: () => q1('#albumList .album-card[data-album]'), g: { k: 'tap' }, setup() { goPage(3); albumsReady(); }, check: () => !!view.album },
      { topic: 'library', t: 'Album: swipe right to go back', d: 'Swipe right on the album page to return to the album list.', skip: needAlb,
        tg: () => $('pager'), g: { k: 'swipe', dx: 150, dy: 0 },
        setup() { goPage(3, true); if (!view.album) { albumsReady(); const c = q1('#albumList .album-card[data-album]'); if (c) openView('album', c.dataset.album); } }, check: () => !view.album },

            { topic: 'library', t: 'Artists: open a person', d: 'Tap a name or card to open that person\'s page, with tabs for each role.', skip: needArt,
        tg: () => q1('#artistList .album-card[data-person]') || q1('#artistList .af-name'), g: { k: 'tap' }, setup() { goPage(2); }, check: () => !!artistFilter.key || !!view.artist },
      { topic: 'library', t: 'Artist: swipe right to go back', d: 'Swipe right on the person page to return to the artist list.', skip: needArt,
        tg: () => $('pager'), g: { k: 'swipe', dx: 150, dy: 0 },
        setup() { goPage(2, true); if (!artistFilter.key && !view.artist) { const c = q1('#artistList .album-card[data-person]') || q1('#artistList .af-name'); if (c) c.click(); } }, check: () => !artistFilter.key && !view.artist },

      { topic: 'library', t: 'Settings: open a side page', d: 'In Settings, tap Lyrics. It opens as a side page (Sleep timer options does the same).',
        tg: () => $('settingLyrics'), g: { k: 'tap' }, setup() { goPage(4); }, check: () => window.__side === 'ly', leave() { /* next step swipes it away */ } },
      { topic: 'library', t: 'Settings: swipe right to go back', d: 'Swipe right on a settings side page to close it (the back arrow and the phone back button work too).',
        tg: () => $('setSide'), g: { k: 'swipe', dx: 150, dy: 0 }, setup() { goPage(4); if (!window.__side) openSettingsSide('ly'); }, check: () => !window.__side, leave() { if (window.__side) closeSettingsSide(); } }
    ];

    /* ---------- the cheat sheet (Quick list) ---------- */
    const QUICK = () => [
      ['Whole app', [['Swipe left / right', 'next / previous page (loops)'], ['Round button (' + (lefty() ? 'left' : 'right') + '): tap / hold + slide / double-tap', 'next page / pick a page / Settings'], ['Filter button (Artists): tap / hold + slide', 'next choice / pick All, Singer, Lyricist or Music director'], ['Hold a song', 'select mode (Add to playlist / queue)'], ['⋮ on a row', 'Play next, Add to queue, Details, Go to album / artist...'], ['Swipe right on a sub page', 'go back']]],
      ['Player', [['Swipe down / up', 'minimize / queue'], ['Swipe the cover right / left', 'next / previous track'], ['Double-tap the cover', 'track details'], ['+ in the player: tap / double-tap', 'add to queue or play next (Settings) / Add to playlist page'], ['⋮ next to the title', 'track menu'], ['Hold the lyrics', 'lyrics full screen'], ['Hold the sleep button, slide', 'sleep timer'], ['Drag the seek bar', 'seek']]],
      ['Queue', [['Swipe a row sideways', 'remove it'], ['Drag ≡', 'reorder'], ['Pull up at the end', 'Save queue to playlist'], ['Pinned row: swipe / double-tap', 'next, previous / play, pause'], ['Swipe the header down', 'close']]],
      ['Mini bar', [['Swipe up', 'open the player'], [lefty() ? 'Swipe left / right' : 'Swipe right / left', 'next / previous track'], ['Double-tap', 'play / pause']]]
    ];
    function quickList() {
      const body = QUICK().map(([h, rows]) => '<div class="yt-qh">' + h + '</div>' + rows.map(([a, b]) => '<div class="tinfo-row"><small>' + escapeHtml(a) + '</small><b>' + escapeHtml(b) + '</b></div>').join('')).join('');
      openSheet('<div><h3 id="sheetTitle">Gesture quick list</h3><p class="sheet-sub">Every gesture on one page</p></div>', body, () => {});
    }

    /* ---------- tour engine ---------- */
    const INTRO = { t: 'Practical gesture tour', extra: 'topics', next: 'Whole tour', tg: () => null, g: { k: 'tap' } };
    const OUTRO = { t: 'You are all set', extra: 'end', next: 'Finish', tg: () => null, g: { k: 'tap' }, setup() { goHome(); } };
    function makeSteps(tp) {
      const body = S.filter(s => (!s.need || hasSongs()) && (!tp || s.topic === tp));
      INTRO.d = hasSongs() ? 'You will try each gesture for real, right here in the app. Do the gesture shown by the finger. Tap Skip step any time. Run all ' + body.length + ' steps, or pick one topic.'
        : 'You will try the gestures right here in the app. Songs are needed for the player and queue steps: add music first and run the tour again.';
      OUTRO.d = tp ? 'That was the ' + (TOPICS.find(x => x[0] === tp) || [0, tp])[1] + ' topic. Replay another topic, or open the quick list.' : 'Run this tour again any time from Settings > Gesture guide.';
      return [INTRO].concat(body, [OUTRO]);
    }
    function build() {
      if (root) return;
      root = document.createElement('div'); root.className = 'yt-root'; root.id = 'yoTour';
      root.innerHTML = '<div class="yt-spot" id="ytSpot"></div><div class="yt-hand" id="ytHand"><i></i></div>' +
        '<div class="yt-card" id="ytCard"><div class="yt-top"><span class="yt-n" id="ytN"></span><button class="yt-skip" id="ytSkip" type="button">Skip tour</button></div>' +
        '<h3 id="ytT"></h3><p id="ytD"></p><p class="yt-note" id="ytNote"></p><div class="yt-extra" id="ytExtra"></div><div class="yt-ok" id="ytOk">Nice, that worked</div>' +
        '<div class="yt-act"><button class="yt-btn ghost" id="ytBack" type="button">Back</button><button class="yt-btn" id="ytNext" type="button">Next</button></div></div>';
      phone.appendChild(root);
      card = $('ytCard'); hand = $('ytHand'); spot = $('ytSpot');
      $('ytSkip').addEventListener('click', () => stop(true));
      $('ytNext').addEventListener('click', () => go(si + 1, 1));
      $('ytBack').addEventListener('click', () => go(si - 1, -1));
      $('ytExtra').addEventListener('click', e => {
        const b = e.target.closest('button'); if (!b) return;
        if (b.dataset.topic) { topic = b.dataset.topic; steps = makeSteps(topic); go(1, 1); }
        else if (b.dataset.quick) { stop(false); quickList(); }
        else if (b.dataset.again) { topic = null; steps = makeSteps(null); go(0, -1); }
      });
    }
    function extraHTML(kind) {
      if (kind === 'topics') return '<div class="yt-chips">' + TOPICS.map(x => '<button class="yt-chip" type="button" data-topic="' + x[0] + '">' + x[1] + '</button>').join('') + '</div>';
      if (kind === 'end') return '<div class="yt-chips"><button class="yt-chip" type="button" data-quick="1">Quick list</button><button class="yt-chip" type="button" data-again="1">Choose a topic</button></div>';
      return '';
    }
    function place() {                                   /* follow the target (lists scroll, pages slide) */
      const st = steps[si]; if (!st || !st.tg) return;
      const el = st.tg();
      if (!el || el.hidden) { spot.style.opacity = 0; hand.style.opacity = 0; return; }
      const p = phone.getBoundingClientRect(), r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) { spot.style.opacity = 0; hand.style.opacity = 0; return; }
      const g = gOf(st), big = r.width > p.width * 0.8 && r.height > p.height * 0.4;
      spot.style.opacity = big ? 0 : 1;
      spot.style.left = (r.left - p.left - 4) + 'px'; spot.style.top = (r.top - p.top - 4) + 'px';
      spot.style.width = (r.width + 8) + 'px'; spot.style.height = (r.height + 8) + 'px';
      let cx = r.left - p.left + r.width / 2, cy = r.top - p.top + r.height / 2;
      if (g.top) cy = r.top - p.top + Math.min(130, r.height * 0.25);
      if (g.k === 'swipe' || g.k === 'slide') { cx -= (g.dx || 0) / 2; cy -= (g.dy || 0) / 2; }
      cx = Math.max(30, Math.min(p.width - 30, cx)); cy = Math.max(30, Math.min(p.height - 30, cy));
      hand.style.opacity = 1; hand.style.left = cx + 'px'; hand.style.top = cy + 'px';
      hand.style.setProperty('--dx', (g.dx || 0) + 'px'); hand.style.setProperty('--dy', (g.dy || 0) + 'px');
      const atTop = (cy + (g.dy || 0) / 2) < p.height * 0.5;
      card.classList.toggle('bottom', atTop); card.classList.toggle('top', !atTop);
    }
    function go(n, d) {
      clearTimeout(doneT); doneT = null;
      const cur = steps[si]; if (cur && cur.leave) tryDo(() => cur.leave(cur.st));
      d = d || (n < si ? -1 : 1);
      const notes = [];
      while (n > 0 && n < steps.length - 1) {            /* steps whose screen has no content are skipped, with a note */
        let why = null; try { why = steps[n].skip && steps[n].skip(); } catch (e) { why = null; }
        if (!why) break;
        notes.push(steps[n].t + ': ' + why); n += d;
      }
      if (n < 0) n = 0;
      if (n >= steps.length) { stop(false); return; }
      si = n; const st = steps[si]; st.st = {};
      tryDo(() => { st.setup && st.setup(st.st); });
      $('ytN').textContent = si === 0 ? 'WELCOME' : si === steps.length - 1 ? 'DONE' : (si + ' / ' + (steps.length - 2));
      $('ytT').textContent = val(st.t); $('ytD').textContent = val(st.d);
      $('ytNote').textContent = notes.length ? 'Skipped: ' + notes.join('; ') : '';       /* showToast is a no-op in this app, so the note lives on the card */
      $('ytExtra').innerHTML = extraHTML(st.extra);
      $('ytOk').classList.remove('on'); card.classList.remove('done');
      $('ytBack').style.visibility = si === 0 ? 'hidden' : 'visible';
      $('ytNext').textContent = st.next || (st.check ? 'Skip step' : 'Next');
      const g0 = gOf(st); hand.className = 'yt-hand k-' + g0.k + (g0.two ? ' two' : ''); void hand.offsetWidth;
      clearTimeout(placeT); placeT = setTimeout(place, 60); place();
    }
    function tick() {
      if (!active) return;
      place();
      const st = steps[si];
      if (!st || !st.check || card.classList.contains('done')) return;
      let ok = false; try { ok = !!st.check(st.st); } catch (e) { ok = false; }
      if (ok) {
        card.classList.add('done'); $('ytOk').classList.add('on'); $('ytNext').textContent = 'Next'; buzz(10);
        doneT = setTimeout(() => go(si + 1, 1), 1100);
      }
    }
    function start(tp) {
      if (active) return;
      build();
      topic = tp || null; steps = makeSteps(topic);
      active = true; root.classList.add('on'); phone.classList.add('touring');
      window.__tourOn = true;
      si = -1; go(0, 1);
      poll = setInterval(tick, 140);
    }
    function stop() {
      active = false; clearInterval(poll); clearTimeout(doneT); clearTimeout(placeT); window.__tourOn = false;
      const cur = steps[si]; if (cur && cur.leave) tryDo(() => cur.leave(cur.st));
      if (root) root.classList.remove('on'); phone.classList.remove('touring');
      tryDo(() => { store.settings.tourDone = true; persistSoon(); });
    }

    /* ---------- offer the tour once, on the first launch with music ---------- */
    (function offerOnce() {
      let tries = 0;
      const t = setInterval(() => {
        if (++tries > 24) { clearInterval(t); return; }
        try {
          const stg = store.settings;
          if (stg.tourDone || stg.tourOffered) { clearInterval(t); return; }
          if (active || !hasSongs() || sheetOpen() || playerOpen() || queueIsOpen() || (typeof NATIVE !== 'undefined' && NATIVE && typeof scanBusy !== 'undefined' && scanBusy)) return;
          clearInterval(t); stg.tourOffered = true; persistSoon();
          openSheet('<div><h3 id="sheetTitle">Take a quick tour?</h3><p class="sheet-sub">Try the gestures for real, right in the app. You can replay it any time from Settings.</p></div>',
            '<button class="sheet-action" data-go type="button"><span>Start the tour</span></button><button class="sheet-action" data-no type="button"><span>Not now</span></button>',
            body => {
              body.querySelector('[data-go]').onclick = () => { closeSheet(); setTimeout(() => start(), 300); };
              body.querySelector('[data-no]').onclick = () => closeSheet();
            });
        } catch (e) { /* the app is still starting: try again */ }
      }, 2500);
    })();

    window.__tourStop = () => { if (!active) return false; stop(); return true; };       /* phone back button ends the tour first */
    return { start, stop, quickList, get active() { return active; } };
  })();
  function openGestureGuide() { YoTour.start(); }
