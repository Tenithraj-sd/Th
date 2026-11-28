  /* round 68: Settings = a main page (search + category list) and sub pages (side pages). Registry for the search lives in SETREG. */
  let SETREG = [];
  const SIDE_TITLES = { ap: 'Appearance', pb: 'Playback', ly: 'Lyrics', sp: 'Sleep timer', sl: 'Timer options', src: 'Song Sources', dt: 'Data & reset' };
  function renderSettings() {
    const el = $('settingsList');
    const pg = el.closest('.page'), keepScroll = pg ? pg.scrollTop : 0;
    const ico = (p, warn) => `<span class="settings-icon${warn ? ' warn' : ''}">${sv(p)}</span>`;
    const lab = (t, h) => `<span class="settings-label"><span class="settings-title">${t}</span>${h ? `<span class="settings-hint">${h}</span>` : ''}</span>`;
    const tog = (k, t, h, p, s) => `<button class="settings-row" type="button" role="switch" data-tog="${k}" data-search="${s}" aria-checked="${!!sget(k)}">${ico(p)}${lab(t, h)}<span class="settings-value"><span class="switch${sget(k) ? ' on' : ''}"></span></span></button>`;
    const pick = (k, p, s) => `<button class="settings-row" type="button" data-pick="${k}" data-search="${s}" aria-haspopup="dialog">${ico(p)}${lab(OPT[k][0], OPT[k][1])}<span class="settings-value chip">${optLabel(k)}</span></button>`;
    const act = (a, t, h, p, val, s, o) => `<button class="settings-row${o && o.danger ? ' danger' : ''}" type="button" id="setting${a.charAt(0).toUpperCase() + a.slice(1)}" data-act="${a}" data-search="${s}">${ico(p, o && o.danger)}${lab(t, h)}${val != null ? `<span class="settings-value${o && o.chip ? ' chip' : ''}">${val}</span>` : ''}</button>`;
    const info = (t, val, p, s) => `<div class="settings-row" data-search="${s}">${ico(p)}${lab(t)}<span class="settings-value">${val}</span></div>`;
    const nav = (kind, t, sum, p, s, id) => `<button class="settings-row nav-row" type="button"${id ? ` id="${id}"` : ''} data-nav="${kind}" data-search="${s}">${ico(p)}${lab(t, sum)}<span class="settings-chev" aria-hidden="true">›</span></button>`;
    const P = {
      lyrics: '<path d="M4 7h10M4 12h16M4 17h8"/>', density: '<rect x="4" y="5" width="16" height="3" rx="1"/><rect x="4" y="11" width="16" height="3" rx="1"/><rect x="4" y="17" width="16" height="2" rx="1"/>',
      motion: '<path d="M3 12h4l3-8 4 16 3-8h4"/>', cover: '<circle cx="12" cy="12" r="9"/><path d="M8 12l2.5 2.5L16 9"/>', showLy: '<path d="M4 6h16M4 12h12M4 18h8"/>',
      theme: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>', quality: '<path d="M3 12h2l2-6 3 12 3-9 2 3h6"/>', xfade: '<path d="M4 8h6M4 16h6M14 8h6M14 16h6"/><path d="M10 8c4 0 4 8 8 8"/>',
      gapless: '<path d="M5 12h14"/><path d="M9 8l-4 4 4 4M15 8l4 4-4 4"/>', vol: '<path d="M11 5L6 9H3v6h3l5 4V5z"/><path d="M15 9a4 4 0 0 1 0 6"/><path d="M18 6a8 8 0 0 1 0 12"/>',
      skip: '<path d="M4 12h6M9 7l5 5-5 5"/><path d="M14 7l6 5-6 5"/>', autoplay: '<path d="M7 4l13 8-13 8V4z"/>', eq: '<path d="M6 20V10M6 6V4M12 20v-6M12 10V4M18 20v-2M18 14V4"/><circle cx="6" cy="8" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="18" cy="16" r="2"/>',
      screen: '<rect x="5" y="2" width="14" height="20" rx="3"/><path d="M11 18h2"/>', haptic: '<path d="M3 9v6M7 6v12M17 6v12M21 9v6"/><rect x="10" y="4" width="4" height="16" rx="1.5"/>',
      dlq: '<path d="M4 17V7a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/><path d="M9 12h6"/>', cell: '<path d="M4 20V10M9 20V6M14 20v-8M19 20V4"/>',
      heart: '<path d="M20.8 8.6a5 5 0 0 0-8.4-2A5 5 0 0 0 4 12c0 4.4 4 7 8 10 4-3 8-5.6 8-10a5 5 0 0 0 .8-3.4z"/>', saver: '<path d="M4 12a8 8 0 0 1 16 0"/><path d="M4 12a8 8 0 0 0 16 0"/><path d="M2 2l20 20"/>',
      offline: '<path d="M18 10a4 4 0 0 0-6.3-3.3"/><path d="M6 10a4 4 0 0 0 1 7.9h11"/><path d="M3 3l18 18"/>', star: '<path d="M12 2l2.4 7.4H22l-6.2 4.5 2.4 7.4-6.2-4.6L5.8 21.3l2.4-7.4L2 9.4h7.6z"/>',
      recs: '<path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M5 19l3-3M16 8l3-3"/>', sleep: '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2 2M9 2h6"/>',
      trash: '<path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M6 6l1 14h10l1-14"/>', book: '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/>',
      gesture: '<path d="M9 11V5a2 2 0 0 1 4 0v6"/><path d="M13 9a2 2 0 0 1 4 0v3a6 6 0 0 1-6 6h-1a5 5 0 0 1-4-2l-2-3a1.6 1.6 0 0 1 2.4-2L9 13"/>',
      player: '<path d="M7 4l13 8-13 8V4z"/>', songs: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>', list: '<line x1="4" y1="6" x2="16" y2="6"/><line x1="4" y1="12" x2="16" y2="12"/><line x1="4" y1="18" x2="10" y2="18"/>',
      folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
      src: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>', rescan: '<path d="M21 12a9 9 0 1 1-3-6.7"/><path d="M21 4v5h-5"/>', hist: '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 14"/>',
      ver: '<path d="M20.6 13.4L12 22l-9-9V4h9l8.6 8.6z"/><circle cx="8" cy="8" r="1.4" fill="currentColor"/>', doc: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6"/>',
      shield: '<path d="M12 2l8 3v7c0 5-3.5 8.5-8 10-4.5-1.5-8-5-8-10V5l8-3z"/>', reset: '<path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 4v5h5"/>', out: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="M16 17l5-5-5-5"/><path d="M21 12H9"/>'
    };
    const pct = lyricPctNow();
    const stepper = `<div class="settings-row" data-search="lyrics size text">${ico(P.lyrics)}${lab('Lyrics size', 'Adjust the lyric text size')}
        <div class="stepper" role="spinbutton" aria-label="Lyrics size" aria-valuemin="75" aria-valuemax="200" aria-valuenow="${pct}">
          <button class="stepper-btn" type="button" data-step="-1" aria-label="Decrease">A−</button><span class="stepper-value">${pct}%</span><button class="stepper-btn" type="button" data-step="1" aria-label="Increase">A+</button>
        </div></div>`;
    /* storage numbers (shown on the Song Sources page) */
    const bytesOf = t => Number(t && (t.size || (t._t && (t._t.size ?? t._t.sizeBytes ?? t._t.fileSize ?? t._t.bytes)))) || 0;
    let sizeTot = 0, sizeKnown = 0;
    allSongs.forEach(t => { const b = bytesOf(t); if (b > 0) { sizeTot += b; sizeKnown++; } else sizeTot += (t.duration || 0) * 32000; });   /* unknown size: estimate from length at 256 kbps */
    const sizeExact = allSongs.length > 0 && sizeKnown === allSongs.length;
    const sizeTxt = (sizeExact || !allSongs.length ? '' : '≈ ') + fmtBytes(sizeTot);
    const storage = `<div class="storage-card" data-search="storage tracks size total">
        <div class="stor-stats"><div><b>${allSongs.length.toLocaleString()}</b><span>${allSongs.length === 1 ? 'Track' : 'Tracks'}</span></div><div><b>${sizeTxt}</b><span>Total size</span></div></div>
${sizeExact || !allSongs.length ? '' : '<div class="storage-legend"><span>Size is estimated from track length</span></div>'}</div>`;
    const resetRow = id => `<div class="settings-group set-reset"><button class="settings-row" type="button" data-reset="${id}">${ico(P.reset)}${lab('Reset to defaults', 'Only the options on this page')}</button></div>`;

    /* ---- rows of every page (also feeds the search) ---- */
    const R = {
      ap: [
        ['Layout', [pick('hand', P.gesture, 'hand handed left right layout mirror'), pick('filterPos', P.list, 'filter button position left mid middle centre center right')]],
        ['Visuals', [tog('animatedCovers', 'Animated covers', 'Subtle motion on album art', P.cover, 'animated covers album art')]]
      ],
      pb: [
        ['Playback', [tog('gapless', 'Gapless playback', 'Remove silence between tracks', P.gapless, 'gapless silence'), pick('skip', P.skip, 'skip interval seek seconds')]],
        ['Behaviour', [tog('autoplay', 'Autoplay on launch', 'Start playing when the app opens', P.autoplay, 'autoplay launch'), tog('wake', 'Keep screen on while playing', 'Handy for reading lyrics', P.screen, 'keep screen on wake lock'), tog('haptics', 'Haptic feedback', 'Vibrate on taps and gestures', P.haptic, 'haptic vibration feedback')]]
      ],
      ly: [
        ['', [stepper, tog('lyricsDefault', 'Show lyrics by default', 'Open the player with lyrics visible', P.showLy, 'show lyrics default'), tog('wordHL', 'Word highlight', 'Estimated word-by-word fill on timed lyrics', P.showLy, 'word highlight karaoke lyrics')]]
      ],
      sp: [
        ['', [act('sleep', 'Stop playback after', 'Automatically pause when the timer ends', P.sleep, sleepLabel(), 'sleep timer stop pause', { chip: true }), nav('sl', 'Timer options', 'Choose the times the picker shows', P.sleep, 'sleep timer options presets custom minutes')]]
      ],
      lib: [
        ['', [nav('src', 'Song Sources', 'Scan storage, include or exclude folders', P.folder, 'song sources scan storage include exclude folders music folders size tracks', 'settingSources'),
              ...((NATIVE && libStore) ? [act('trash', 'Trash', 'Songs you removed from the library', P.trash, trashCount ? plural(trashCount, 'song') : 'Empty', 'trash removed songs', { chip: true })] : [])]]
      ],
      dt: [
        ['History & cache', [act('clearHistory', 'Clear listening history', null, P.hist, store.recents.length, 'clear listening history recent', { chip: true }), act('clearCache', 'Clear cache', 'Frees temporary files', P.trash, 'Clear', 'clear cache storage', { chip: true })]],
        ['Reset', [act('resetAll', 'Reset all settings', 'Restore every option to its default. Songs, favorites and playlists are kept', P.reset, null, 'reset settings default', { danger: true })]]
      ],
      help: [['', [act('gestures', 'Gesture guide', 'A short hands-on tour of the swipes and holds', P.gesture, null, 'gesture guide swipe tour help')]]]
    };
    const grp = (list, flat) => list.map(([h, rows]) => (h ? `<h3 class="set-side-h">${h}</h3>` : '') + `<div class="settings-group">${rows.join('')}</div>`).join('');
    /* search registry: every row of every page, labelled by its page */
    const flat = (k) => R[k].flatMap(g => g[1]).map(html => ({ html, s: (((html.match(/data-search="([^"]*)"/) || [])[1] || '') + ' ' + html.replace(/<[^>]+>/g, ' ')).toLowerCase() }));
    SETREG = [['Appearance', 'ap'], ['Playback', 'pb'], ['Lyrics', 'ly'], ['Sleep timer', 'sp'], ['Library', 'lib'], ['Data & reset', 'dt'], ['Help', 'help']].map(([title, k]) => ({ title, rows: flat(k) }));

    const lyricsSum = pct + '% · ' + (sget('lyricsDefault') ? 'shown by default' : 'on request');
    el.innerHTML = `
      <div class="settings-search">
        ${sv('<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>')}
        <input type="search" id="settingsSearch" placeholder="Search settings" autocomplete="off" aria-label="Search settings" value="${escapeHtml(settingsQuery)}">
      </div>
      <div id="setMain">
        <h3 class="set-side-h">Preferences</h3>
        <div class="settings-group">
          ${nav('ap', 'Appearance', optLabel('hand') + ' · filter button ' + optLabel('filterPos').toLowerCase(), P.cover, 'appearance hand layout filter animated covers')}
          ${nav('pb', 'Playback', 'Skip ' + skipSec() + 's · ' + (sget('gapless') ? 'gapless' : 'gapless off'), P.player, 'playback gapless skip autoplay screen haptic')}
          ${nav('ly', 'Lyrics', lyricsSum, P.lyrics, 'lyrics size show default word highlight karaoke', 'settingLyrics')}
          ${nav('sp', 'Sleep timer', sleepLabel(), P.sleep, 'sleep timer stop pause')}
        </div>
        <h3 class="set-side-h">Library</h3>
        <div class="settings-group">${R.lib[0][1].join('')}</div>
        <h3 class="set-side-h">More</h3>
        <div class="settings-group">
          ${nav('dt', 'Data & reset', 'History, cache, defaults', P.shield, 'data reset history cache defaults clear')}
          ${R.help[0][1].join('')}
        </div>
      </div>
      <div id="setResults" hidden></div>`;
    const side = $('setSide');
    if (window.__side) {
      const kind = window.__side;
      let body = '';
      if (kind === 'ap') body = grp(R.ap) + resetRow('appearance');
      else if (kind === 'pb') body = grp(R.pb) + resetRow('playback');
      else if (kind === 'ly') body = grp(R.ly) + resetRow('lyrics');
      else if (kind === 'sp') body = grp(R.sp) + resetRow('sleep');
      else if (kind === 'dt') body = grp(R.dt);
      else if (kind === 'src') {
        body = storage + `<div class="settings-group">${info('Source', `<i class="status-dot${API.online ? '' : ' off'}"></i>${NATIVE ? 'This phone' : API.online ? 'Server library' : 'Demo library'}`, P.src, 'source library')}</div>`
          + srcSideHTML(ico, lab, P)
          + `<h3 class="set-side-h">Maintenance</h3><div class="settings-group">${((API.online || NATIVE) ? act('rescan', 'Rescan library', 'Re-read every file now', P.rescan, scanBusy ? 'Scanning…' : '›', 'rescan library scan') : '')}</div>`;
      } else {
        const on = sleepOptsNow(), cust = sleepCustomNow();
        body = `<p class="set-side-note">Pick up to ${SLEEP_MAX_ON} times. They appear in the sleep picker and in the player's hold-and-slide timer. <b>${sleepOn().length}/${SLEEP_MAX_ON}</b> selected.</p><div class="settings-group">` +
          sleepAll().map(v => `<button class="settings-row" type="button" role="switch" data-sopt="${v}" aria-checked="${on.includes(v)}">${ico(P.sleep)}${lab(sleepName(v), typeof v === 'number' && cust.includes(v) ? 'Your own time' : null)}<span class="settings-value">${typeof v === 'number' && cust.includes(v) ? `<span class="sopt-del" data-sdel="${v}" role="button" aria-label="Delete">✕</span>` : ''}<span class="switch${on.includes(v) ? ' on' : ''}"></span></span></button>`).join('') +
          `</div><div class="settings-group"><button class="settings-row" type="button" data-sadd>${ico(P.sleep)}${lab('Add your own time', 'Minutes, 1–720')}<span class="settings-value chip">+</span></button></div>`;
      }
      const bodyEl = $('setSideBody'), scr = side._kind === kind ? bodyEl.scrollTop : 0;
      $('setSideTitle').textContent = SIDE_TITLES[kind] || ''; bodyEl.innerHTML = body;
      if (side._kind !== kind) {                      /* another page: slide the content in from the side it belongs to */
        bodyEl.classList.remove('sw-f', 'sw-b'); void bodyEl.offsetWidth;
        if (side.classList.contains('open')) bodyEl.classList.add((window.__sideDir || 'f') === 'b' ? 'sw-b' : 'sw-f');
      }
      bodyEl.scrollTop = scr; side._kind = kind;
      side.classList.add('open');
    } else { side.classList.remove('open'); side._kind = null; }
    if (!side._v3) { side._v3 = true; bindSettings(side); }
    if (!el._v3) { el._v3 = true; bindSettings(el); }
    applySettingsFilter(el);
    if (pg) pg.scrollTop = keepScroll;
  }
