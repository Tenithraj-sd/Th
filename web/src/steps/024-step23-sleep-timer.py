# 23 ── sleep timer: End of this track, End of next track, 5 min, 15 min, Custom
rep("  var sleepTimer = null, sleepEnd = 0, wakeLock = null;", "  var sleepTimer = null, sleepEnd = 0, wakeLock = null, sleepTracks = 0;   /* sleepTracks: track ends left before pausing (1 = this track, 2 = next track) */")
rep("    bt.classList.toggle('timing', !!sleepEnd);\n    if (sleepEnd) {\n      const txt = fmtSleep(sleepEnd - Date.now());",
    "    bt.classList.toggle('timing', !!sleepEnd || !!sleepTracks);\n    if (!sleepEnd && sleepTracks) {\n      const txt = sleepTracks > 1 ? 'Next' : 'Track';\n      bt.querySelector('.sleep-time').textContent = txt; bt.classList.remove('long');\n      bt.setAttribute('aria-label', 'Sleep timer, ' + (sleepTracks > 1 ? 'end of next track' : 'end of this track')); bt.title = 'Sleep timer · ' + (sleepTracks > 1 ? 'end of next track' : 'end of this track');\n    } else if (sleepEnd) {\n      const txt = fmtSleep(sleepEnd - Date.now());")
rep("    clearTimeout(sleepTimer); sleepTimer = null; sleepEnd = 0;\n    if (min) {", "    clearTimeout(sleepTimer); sleepTimer = null; sleepEnd = 0; sleepTracks = 0;\n    if (min) {")
rep("  function askCustomSleep() {", """  function setSleepTrack(n) {                       /* pause when the current track ends (n = 1) or when the next one ends (n = 2) */
    clearTimeout(sleepTimer); sleepTimer = null; sleepEnd = 0; sleepTracks = n;
    showToast(n > 1 ? 'Sleep timer · end of next track' : 'Sleep timer · end of this track');
    updateSleepBtn();
  }
  function askCustomSleep() {""")
rep("""      [{ v: 0, t: 'Off' }, { v: 5, t: '5 minutes' }, { v: 10, t: '10 minutes' }, { v: 15, t: '15 minutes' }, { v: 30, t: '30 minutes' }, { v: 'custom', t: 'Custom…' }], sleepEnd ? '' : 0,
      v => { if (v === 'custom') askCustomSleep(); else { setSleep(+v); if (currentPage === 4) renderSettings(); } });""",
"""      [{ v: 0, t: 'Off' }, { v: 't1', t: 'End of this track' }, { v: 't2', t: 'End of next track' }, { v: 5, t: '5 minutes' }, { v: 15, t: '15 minutes' }, { v: 'custom', t: 'Custom…' }], sleepTracks ? 't' + sleepTracks : (sleepEnd ? '' : 0),
      v => { if (v === 'custom') askCustomSleep(); else { if (v === 't1' || v === 't2') setSleepTrack(+v.slice(1)); else setSleep(+v); if (currentPage === 4) renderSettings(); } });""")
rep("""      { l: '5 min', h: num(5), v: 5 },
      { l: '10 min', h: num(10), v: 10 }, { l: '15 min', h: num(15), v: 15 }, { l: '30 min', h: num(30), v: 30 },
      { l: 'Custom', h: PEN, v: -1 }
    ], it => { if (it.v === -1) askCustomSleep(); else { setSleep(it.v); if (currentPage === 4) renderSettings(); } }, openSleepPicker);""",
"""      { l: 'End of this track', h: '<b>End</b><i>this</i>', v: 't1' },
      { l: 'End of next track', h: '<b>End</b><i>next</i>', v: 't2' },
      { l: '5 min', h: num(5), v: 5 }, { l: '15 min', h: num(15), v: 15 },
      { l: 'Custom', h: PEN, v: -1 }
    ], it => { if (it.v === -1) askCustomSleep(); else { if (it.v === 't1' || it.v === 't2') setSleepTrack(+it.v.slice(1)); else setSleep(it.v); if (currentPage === 4) renderSettings(); } }, (() => { let last = 0; return () => { const n = Date.now(); if (n - last < 380) { last = 0; setSleep(0); buzz(10); } else last = n; }; })());   /* tap does nothing; double tap = off; hold = pick */""")
rep("const sleepLabel = () => sleepEnd ? Math.max(1, Math.ceil((sleepEnd - Date.now()) / 60000)) + ' min left' : 'Off';",
    "const sleepLabel = () => sleepTracks ? (sleepTracks > 1 ? 'End of next track' : 'End of this track') : sleepEnd ? Math.max(1, Math.ceil((sleepEnd - Date.now()) / 60000)) + ' min left' : 'Off';")
rep("  function onEnded() {\n    if (repeatMode === 'one')", """  function onEnded() {
    if (sleepTracks > 0 && --sleepTracks === 0) {      /* sleep timer: the chosen track just ended */
      pausePlayback(); updateSleepBtn(); showToast('Sleep timer · playback paused'); if (currentPage === 4) renderSettings(); return;
    }
    updateSleepBtn();
    if (repeatMode === 'one')""")
