# 42 ── Settings round 3: rows removed (Home row buttons, Crossfade, Clear queue, Open player, Songs, Favorites, Add songs, Add music folder, Check library, folder rows);
#        "Lyrics" row -> side page (size, show by default, word highlight); Sleep timer options chosen by the user (+ custom times) -> side page; storage card = tracks + size
# 42a ── remove rows
rep("        tog('homeRowBtns', 'Home row buttons', 'Show Add to playlist and Add next (+) on Home track rows', P.cover, 'home row buttons add playlist queue plus') +\n", "")
rep("${o.home && store.settings.homeRowBtns ? `", "${false ? `")
rep("        if (k === 'homeRowBtns') renderHome();\n", "")
rep("        pick('crossfade', P.xfade, 'crossfade transition overlap') +\n", "")
rep("    crossfade:       ['Crossfade', 'Overlap tracks for smooth transitions', [['off', 'Off'], ['1', '1s'], ['3', '3s'], ['6', '6s'], ['12', '12s']]],\n", "")
rep("keys: ['crossfade', 'gapless', 'skip'", "keys: ['gapless', 'skip'")
rep("        act('clearQueue', 'Clear queue', null, P.trash, plural(playlist.length, 'track'), 'clear queue', { chip: true }) +\n", "")
rep("        act('gestures', 'Gesture guide', null, P.gesture, '›', 'gesture guide swipe') +\n        act('openPlayer', 'Open player', null, P.player, '›', 'open player'))}",
    "        act('gestures', 'Gesture guide', null, P.gesture, '›', 'gesture guide swipe'))}")
rep("        info('Songs', allSongs.length, P.songs, 'songs library') + info('Favorites', store.favorites.length, P.heart, 'favorites') + info('Playlists'", "        info('Playlists'")
rep("act('addFiles', 'Add songs…', null, P.songs, '›', 'add songs files') + act('addFolder', 'Add music folder…', null, P.folder, '›', 'add music folder') + act('folders'", "act('folders'")
rep(" + act('check', 'Check library', null, P.shield, '›', 'check library integrity') : '') +", " : '') +")
# 42b ── Lyrics row -> side page
rep("        stepper +\n", "")
rep("        tog('lyricsDefault', 'Show lyrics by default', 'Open player with lyrics visible', P.showLy, 'show lyrics default') +\n",
    "        act('lyrics', 'Lyrics', 'Size, show by default, word highlight', P.lyrics, '›', 'lyrics size show default word highlight karaoke') +\n")
rep("        tog('wordHL', 'Word highlight', 'Estimated word-by-word fill on timed lyrics', P.showLy, 'word highlight karaoke lyrics') +\n", "")
# 42c ── sleep options (user chooses which times the picker / fan show)
rep("  function openSleepPicker() {\n", r"""  /* ---- Settings side pages (Lyrics, Sleep timer options) ---- */
  (() => {
    const d = document.createElement('div'); d.className = 'set-side'; d.id = 'setSide';
    d.innerHTML = '<div class="set-side-head"><button class="set-side-back" id="setSideBack" type="button" aria-label="Back">' + ICON.back + '</button><h2 id="setSideTitle"></h2></div><div class="set-side-body" id="setSideBody"></div>';
    $('dashboard').appendChild(d);
    $('setSideBack').addEventListener('click', () => { buzz(6); closeSettingsSide(); });
  })();
  function closeSettingsSide() { window.__side = null; const d = $('setSide'); if (d) d.classList.remove('open'); }
  window.__closeSide = () => { if (!window.__side) return false; closeSettingsSide(); return true; };
  function openSettingsSide(kind) { window.__side = kind; renderSettings(); }
  const SLEEP_MINS = [5, 10, 15, 20, 30, 45, 60, 90, 120], SLEEP_MAX_ON = 6, PEN_SVG = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>';
  const sleepOptsNow = () => (Array.isArray(store.settings.sleepOpts) ? store.settings.sleepOpts : ['t1', 't2', 5, 15]);
  const sleepCustomNow = () => (Array.isArray(store.settings.sleepCustom) ? store.settings.sleepCustom : []);
  const sleepAll = () => ['t1', 't2', ...[...new Set([...SLEEP_MINS, ...sleepCustomNow()])].sort((a, b) => a - b)];
  const sleepName = v => (v === 't1' ? 'End of this track' : v === 't2' ? 'End of next track' : v + (v === 1 ? ' minute' : ' minutes'));
  const sleepOn = () => sleepAll().filter(v => sleepOptsNow().includes(v));
  const SLEEP_FAN = [];
  function sleepFanFill() {                          /* the hold-and-slide fan in the player follows the user's choice */
    SLEEP_FAN.length = 0; SLEEP_FAN.push({ l: 'Off', h: '<b>Off</b>', v: 0 });
    sleepOn().forEach(v => SLEEP_FAN.push(v === 't1' ? { l: 'End of this track', h: '<b>End</b><i>this</i>', v } : v === 't2' ? { l: 'End of next track', h: '<b>End</b><i>next</i>', v } : { l: v + ' min', h: '<b>' + v + '</b><i>min</i>', v }));
    SLEEP_FAN.push({ l: 'Custom', h: PEN_SVG, v: -1 });
  }
  sleepFanFill();
  function setSleepOpt(v, on) {
    const cur = sleepOptsNow().slice();
    if (on && !cur.includes(v)) { if (cur.length >= SLEEP_MAX_ON) { showToast('Up to ' + SLEEP_MAX_ON + ' options'); return false; } cur.push(v); }
    if (!on) { const i = cur.indexOf(v); if (i >= 0) cur.splice(i, 1); }
    store.settings.sleepOpts = cur; persistSoon(); sleepFanFill(); return true;
  }
  function askSleepPreset() {
    openSheet(`<div><h3 id="sheetTitle">Add a timer option</h3><p class="sheet-sub">Minutes (1–720)</p></div>`,
      `<div class="sleep-custom"><input id="sleepPresetIn" type="number" inputmode="numeric" min="1" max="720" placeholder="e.g. 25" aria-label="Minutes"><button class="sheet-action" id="sleepPresetOk" type="button"><span>Add</span></button></div>`,
      body => {
        const inp = body.querySelector('#sleepPresetIn');
        const go = () => {
          const n = Math.round(+inp.value); if (!(n >= 1 && n <= 720)) { showToast('Enter 1–720 minutes'); return; }
          closeSheet();
          if (!SLEEP_MINS.includes(n) && !sleepCustomNow().includes(n)) { store.settings.sleepCustom = [...sleepCustomNow(), n]; persistSoon(); }
          setSleepOpt(n, true); renderSettings();
        };
        body.querySelector('#sleepPresetOk').addEventListener('click', go);
        inp.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
        setTimeout(() => inp.focus(), 250);
      });
  }
  $('setSide').addEventListener('click', e => {
    const del = e.target.closest('[data-sdel]');
    if (del) { e.stopPropagation(); const v = +del.dataset.sdel; store.settings.sleepCustom = sleepCustomNow().filter(x => x !== v); setSleepOpt(v, false); buzz(8); renderSettings(); return; }
    const so = e.target.closest('[data-sopt]');
    if (so) { const raw = so.dataset.sopt, v = raw === 't1' || raw === 't2' ? raw : +raw; if (setSleepOpt(v, !sleepOptsNow().includes(v))) buzz(8); renderSettings(); return; }
    if (e.target.closest('[data-sadd]')) { buzz(8); askSleepPreset(); }
  });
  function openSleepPicker() {
""")
rep("[{ v: 0, t: 'Off' }, { v: 't1', t: 'End of this track' }, { v: 't2', t: 'End of next track' }, { v: 5, t: '5 minutes' }, { v: 15, t: '15 minutes' }, { v: 'custom', t: 'Custom…' }]",
    "[{ v: 0, t: 'Off' }, ...sleepOn().map(v => ({ v, t: sleepName(v) })), { v: 'custom', t: 'Custom…' }]")
a = s.index("initHoldFan($('sleepBtn'), ["); b = s.index("], it => {", a)
s = s[:a] + "initHoldFan($('sleepBtn'), SLEEP_FAN" + s[b + 1:]
rep("    function build() {\n      const hr = host.getBoundingClientRect()", "    function build() {\n      N = items.length; SEC = 90 / N; R = Math.max(150, Math.ceil(58 / (SEC * Math.PI / 180)));   /* the item list can change (Sleep timer options) */\n      const hr = host.getBoundingClientRect()")
rep("const host = opt.host || $('playerOverlay') || phone, N = items.length, SEC = 90 / N, DEAD = 26;\n    const R = Math.max(150, Math.ceil(58 / (SEC * Math.PI / 180)));",
    "const host = opt.host || $('playerOverlay') || phone, DEAD = 26;\n    let N = items.length, SEC = 90 / N, R = Math.max(150, Math.ceil(58 / (SEC * Math.PI / 180)));")
rep("crossfade: 'off', gapless: true, homeRowBtns: false\n", "gapless: true, sleepOpts: ['t1', 't2', 5, 15], sleepCustom: []\n")
rep("sleep:         { title: 'Sleep timer',         keys: [],", "sleep:         { title: 'Sleep timer',         keys: ['sleepOpts', 'sleepCustom'],")
rep("        if (sec === 'sleep') setSleep(0);\n", "        if (sec === 'sleep') { setSleep(0); sleepFanFill(); }\n")
rep("${sec('sleep', act('sleep', 'Stop playback after', 'Automatically pause when the timer ends', P.sleep, sleepLabel(), 'sleep timer stop pause', { chip: true }), true)}",
    "${sec('sleep', act('sleep', 'Stop playback after', 'Automatically pause when the timer ends', P.sleep, sleepLabel(), 'sleep timer stop pause', { chip: true }) + act('sleepOpts', 'Timer options', 'Choose the times the picker shows', P.sleep, sleepOn().length + ' set ›', 'sleep timer options presets custom minutes', { chip: true }), true)}")
rep("        case 'sleep': openSleepPicker(); break;\n", "        case 'sleep': openSleepPicker(); break;\n        case 'sleepOpts': openSettingsSide('sl'); break;\n        case 'lyrics': openSettingsSide('ly'); break;\n")
# side body is rendered together with the settings list (same helpers)
rep("    if (!el._v3) { el._v3 = true; bindSettings(el); }\n", r"""    const side = $('setSide');
    if (window.__side) {
      let title = '', body = '';
      if (window.__side === 'ly') {
        title = 'Lyrics';
        body = `<div class="settings-group">${stepper}${tog('lyricsDefault', 'Show lyrics by default', 'Open the player with lyrics visible', P.showLy, 'show lyrics default')}${tog('wordHL', 'Word highlight', 'Estimated word-by-word fill on timed lyrics', P.showLy, 'word highlight karaoke lyrics')}</div>`;
      } else {
        title = 'Sleep timer options';
        const on = sleepOptsNow(), cust = sleepCustomNow();
        body = `<p class="set-side-note">Pick up to ${SLEEP_MAX_ON} times. They appear in the sleep picker and in the player's hold-and-slide timer. <b>${sleepOn().length}/${SLEEP_MAX_ON}</b> selected.</p><div class="settings-group">` +
          sleepAll().map(v => `<button class="settings-row" type="button" role="switch" data-sopt="${v}" aria-checked="${on.includes(v)}">${ico(P.sleep)}${lab(sleepName(v), typeof v === 'number' && cust.includes(v) ? 'Your own time' : null)}<span class="settings-value">${typeof v === 'number' && cust.includes(v) ? `<span class="sopt-del" data-sdel="${v}" role="button" aria-label="Delete">✕</span>` : ''}<span class="switch${on.includes(v) ? ' on' : ''}"></span></span></button>`).join('') +
          `</div><div class="settings-group"><button class="settings-row" type="button" data-sadd>${ico(P.sleep)}${lab('Add your own time', 'Minutes, 1–720')}<span class="settings-value chip">+</span></button></div>`;
      }
      $('setSideTitle').textContent = title; $('setSideBody').innerHTML = body; side.classList.add('open');
    } else side.classList.remove('open');
    if (!side._v3) { side._v3 = true; bindSettings(side); }
    if (!el._v3) { el._v3 = true; bindSettings(el); }
""")
rep("      if (sheet.classList.contains('open')) closeSheet();\n      else if (window.__sel.on) selExit();\n      else if (lyricsView.classList.contains('fullscreen')) setFullscreenLyrics(false);",
    "      if (sheet.classList.contains('open')) closeSheet();\n      else if (window.__closeSide && window.__closeSide()) { }\n      else if (window.__sel.on) selExit();\n      else if (lyricsView.classList.contains('fullscreen')) setFullscreenLyrics(false);")
rep("  function updateBadge(i) {\n    selCheck();\n", "  function updateBadge(i) {\n    selCheck();\n    if (i !== 4 && window.__side) closeSettingsSide();\n")
# 42d ── storage card: tracks + total size
a = s.index("    const storage = `<div class=\"storage-card\"")
b = s.index("<span id=\"stDev\">Calculating…</span></div></div>`;", a) + len("<span id=\"stDev\">Calculating…</span></div></div>`;")
s = s[:a] + r"""    const bytesOf = t => Number(t && (t.size || (t._t && (t._t.size ?? t._t.sizeBytes ?? t._t.fileSize ?? t._t.bytes)))) || 0;
    let sizeTot = 0, sizeKnown = 0;
    allSongs.forEach(t => { const b = bytesOf(t); if (b > 0) { sizeTot += b; sizeKnown++; } else sizeTot += (t.duration || 0) * 32000; });   /* unknown size: estimate from length at 256 kbps */
    const sizeExact = allSongs.length > 0 && sizeKnown === allSongs.length;
    const storage = `<div class="storage-card" data-search="storage tracks size total">
        <div class="stor-stats"><div><b>${allSongs.length.toLocaleString()}</b><span>${allSongs.length === 1 ? 'Track' : 'Tracks'}</span></div><div><b>${sizeExact || !allSongs.length ? '' : '≈ '}${fmtBytes(sizeTot)}</b><span>Total size</span></div></div>
${sizeExact || !allSongs.length ? '' : '<div class="storage-legend"><span>Size is estimated from track length</span></div>'}</div>`;""" + s[b:]
rep("${sec('storage', storage + folderRows + act('clearCache', 'Clear cache', 'Downloads are kept',", "${sec('storage', storage + act('clearCache', 'Clear cache', 'Frees temporary files',")
rep("</head>", """<style id="yo-settings3-css">
  .set-side { position: absolute; inset: 0; z-index: 30; display: flex; flex-direction: column; background: var(--d-bg); color: var(--d-text); transform: translateX(100%); visibility: hidden; transition: transform .25s cubic-bezier(.2,.8,.2,1), visibility 0s .25s; }
  .set-side.open { transform: none; visibility: visible; transition: transform .25s cubic-bezier(.2,.8,.2,1); }
  .set-side-head { display: flex; align-items: center; gap: 12px; padding: calc(10px + env(safe-area-inset-top, 0px)) 14px 10px; flex-shrink: 0; }
  .set-side-back { width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center; background: var(--d-surface-3); color: var(--d-text); flex-shrink: 0; }
  .set-side-back svg { width: 22px; height: 22px; }
  .set-side-head h2 { font: 800 1.2rem Inter, system-ui, sans-serif; margin: 0; }
  .set-side-body { flex: 1; overflow-y: auto; padding: 4px 12px calc(170px + var(--safe-bot, 0px)); }
  .set-side-note { font-size: .8rem; color: var(--d-text-sub); margin: 0 6px 10px; line-height: 1.4; }
  .sopt-del { width: 1.9rem; height: 1.9rem; display: inline-grid; place-items: center; border-radius: 50%; margin-right: .4rem; color: var(--d-text-sub); }
  .sopt-del:active { background: var(--d-surface-3); }
  .stor-stats { display: flex; gap: 12px; margin-bottom: .7rem; }
  .stor-stats > div { flex: 1; background: var(--d-surface-3); border-radius: .85rem; padding: .8rem .9rem; }
  .stor-stats b { display: block; font: 800 1.35rem Inter, system-ui, sans-serif; color: var(--d-text); }
  .stor-stats span { font-size: .74rem; color: var(--d-text-sub); }
</style>
</head>""")
