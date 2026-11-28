# 20 ── lyric card: parseLyrics (word / line / plain), word highlight, no fake timing for plain lyrics
rep("    lyricPct2: 100, animatedCovers: true, lyricsDefault: false,", "    lyricPct2: 100, animatedCovers: true, lyricsDefault: false, wordHL: true,")
rep("keys: ['light', 'lyricPct2', 'animatedCovers', 'lyricsDefault']", "keys: ['light', 'lyricPct2', 'animatedCovers', 'lyricsDefault', 'wordHL']")
rep("P.showLy, 'show lyrics default'), true)}", "P.showLy, 'show lyrics default') +\n        tog('wordHL', 'Word highlight', 'Estimated word-by-word fill on timed lyrics', P.showLy, 'word highlight karaoke lyrics'), true)}")
rep("        if (k === 'wake') updateWake();", "        if (k === 'wake') updateWake();\n        if (k === 'wordHL' && playlist[idx]) { buildLyrics(playlist[idx]); syncLyrics(currentTime, true); }")
a = s.index("  var lyricEls = [], lyricTimes = [], lyricReal"); b = s.index("  ['touchstart', 'wheel', 'pointerdown'].forEach(ev => lyricsScrollArea")
LY_NEW = r"""  var lyricEls = [], lyricTimes = [], lyricActive = -1, lyricPauseUntil = 0, lyricWords = [], lyricKind = 'none';
  /* parseLyrics(lines | text) -> { kind: 'word' | 'line' | 'plain' | 'none', lines: [{ t, text, words? }] }
     word  = enhanced LRC, <mm:ss.xx> before each word;  line = [mm:ss.xx] per line;  plain = no stamps (shown as is, no timing).
     Several stamps on one line repeat the line; [offset:+/-ms] shifts all times; [ti:] [ar:] ... header lines are dropped. */
  function parseLyrics(input) {
    const src = (Array.isArray(input) ? input.join('\n') : String(input == null ? '' : input)).replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n').split('\n');
    const STAMP = /\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]/y, WST = /<(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?>/g;
    const num = (m, sec, f) => (+m) * 60 + (+sec) + (f ? parseFloat('0.' + f) : 0);
    let offset = 0; const rows = [];
    for (const raw of src) {
      const line = raw.trim(); if (!line) continue;
      if (/^\[[A-Za-z#]+:[^\]]*\]$/.test(line)) { const o = line.match(/^\[offset:\s*([+-]?\d+)\s*\]$/i); if (o) offset = +o[1]; continue; }
      const stamps = []; let pos = 0, m;
      for (;;) {
        STAMP.lastIndex = pos; m = STAMP.exec(line); if (!m) break;
        stamps.push(num(m[1], m[2], m[3])); pos = STAMP.lastIndex; while (line.charCodeAt(pos) === 32) pos++;
      }
      const rest = line.slice(pos);
      if (/<\d{1,3}:\d{1,2}/.test(rest)) {
        const tags = []; let g; WST.lastIndex = 0;
        while ((g = WST.exec(rest))) tags.push({ i: g.index, e: WST.lastIndex, t: num(g[1], g[2], g[3]) });
        if (tags.length) {
          const lineT = stamps.length ? stamps[0] : tags[0].t, segs = [];
          if (tags[0].i > 0) segs.push({ t: lineT, text: rest.slice(0, tags[0].i) });
          tags.forEach((tg, k) => segs.push({ t: tg.t, text: rest.slice(tg.e, k + 1 < tags.length ? tags[k + 1].i : rest.length) }));
          const words = segs.filter(x => x.text !== '');
          if (words.length) { words[0].text = words[0].text.replace(/^\s+/, ''); words[words.length - 1].text = words[words.length - 1].text.replace(/\s+$/, ''); }
          const ws = words.filter(x => x.text !== ''), text = ws.map(x => x.text).join('');
          (stamps.length ? stamps : [lineT]).forEach(T => rows.push({ t: T, text, words: ws.map(x => ({ t: x.t + (T - lineT), text: x.text })) }));
          continue;
        }
      }
      if (stamps.length) stamps.forEach(T => rows.push({ t: T, text: rest.trim() }));
      else rows.push({ t: null, text: line });
    }
    if (!rows.some(r => r.t !== null)) {
      const lines = rows.map(r => ({ t: null, text: r.text })).filter(r => r.text.trim());
      if (!lines.length || (lines.length === 1 && /^no lyrics/i.test(lines[0].text))) return { kind: 'none', lines: [] };
      return { kind: 'plain', lines };
    }
    const sh = offset / 1000; let prev = 0;
    rows.forEach(r => {
      if (r.t === null) r.t = prev; else prev = r.t;
      r.t = Math.max(0, r.t - sh);
      if (r.words) r.words.forEach(w => { w.t = Math.max(0, w.t - sh); });
    });
    rows.sort((x, y) => x.t - y.t);
    return { kind: rows.some(r => r.words && r.words.length) ? 'word' : 'line', lines: rows };
  }
  function lyricPreviewLines(input) { return parseLyrics(input).lines.map(l => l.text.trim()).filter(x => /[\p{L}\p{N}]/u.test(x)); }   /* words only: no stamps, no header tags */
  function buildLyrics(song) {
    lyricsContainer.innerHTML = ''; lyricEls = []; lyricTimes = []; lyricWords = []; lyricActive = -1;
    lyricsView.style.setProperty('--lv-glow', song.glow || '#3b2f66');
    const P = parseLyrics(song.lyrics); lyricKind = P.kind;
    if (P.kind === 'none') {
      const p = document.createElement('p'); p.className = 'ly-line ly-empty'; p.textContent = 'No lyrics available for this track.';
      lyricsContainer.appendChild(p); lyricsScrollArea.scrollTo({ top: 0 }); return;
    }
    if (P.kind === 'plain') {                         /* no timing at all: every line fully visible, nothing moves, taps do nothing */
      P.lines.forEach(x => { const p = document.createElement('p'); p.className = 'ly-line ly-plain'; p.textContent = x.text; lyricsContainer.appendChild(p); });
      lyricsScrollArea.scrollTo({ top: 0 }); return;
    }
    const wordHL = store.settings.wordHL !== false;
    P.lines.forEach((x, i) => {
      const p = document.createElement('p'); p.className = 'ly-line'; p.tabIndex = 0; p.setAttribute('role', 'button');
      let ws = null;
      if (x.words && x.words.length) {                /* real word times from the file */
        ws = x.words.map(w => { const sp = document.createElement('span'); sp.className = 'ly-w'; sp.textContent = w.text; p.appendChild(sp); return { t: w.t, el: sp, on: false }; });
      } else if (wordHL && x.text.trim()) {           /* estimate: fill the words between this line's time and the next, weighted by length */
        let nx = null; for (let j = i + 1; j < P.lines.length; j++) if (P.lines[j].t > x.t) { nx = P.lines[j].t; break; }
        const gap = nx === null ? 6 : nx - x.t, toks = x.text.split(/(\s+)/);
        const chars = toks.reduce((n, z) => n + (z.trim() ? z.length : 0), 0) || 1;
        const dur = Math.min(gap * 0.92, Math.max(1.2, chars * 0.075)); let acc = 0; ws = [];
        toks.forEach(z => {
          if (!z) return;
          if (!z.trim()) { p.appendChild(document.createTextNode(z)); return; }
          const sp = document.createElement('span'); sp.className = 'ly-w'; sp.textContent = z; p.appendChild(sp);
          ws.push({ t: x.t + dur * acc / chars, el: sp, on: false }); acc += z.length;
        });
      } else p.textContent = x.text;
      lyricsContainer.appendChild(p); lyricEls.push(p); lyricTimes.push(x.t); lyricWords.push(ws);
    });
    lyricsScrollArea.scrollTo({ top: 0 });
  }
  function lyricWordsAt(a, t) {
    const ws = lyricWords[a]; if (!ws) return;
    for (let k = 0; k < ws.length; k++) { const on = ws[k].t <= t + 0.05; if (ws[k].on !== on) { ws[k].on = on; ws[k].el.classList.toggle('on', on); } }
  }
  function syncLyrics(t, force) {
    if (!lyricEls.length) return;
    let a = -1;
    for (let i = 0; i < lyricTimes.length; i++) { if (lyricTimes[i] <= t + 0.15) a = i; else break; }
    if (a === lyricActive && !force) { if (a >= 0) lyricWordsAt(a, t); return; }
    lyricActive = a;
    for (let i = 0; i < lyricEls.length; i++) {
      const el = lyricEls[i], d = a < 0 ? Math.min(i + 1, 4) : Math.min(Math.abs(i - a), 4);
      el.style.setProperty('--d', d);
      el.classList.toggle('ly-active', i === a);
      el.classList.toggle('ly-past', a >= 0 && i < a);
    }
    if (a >= 0) lyricWordsAt(a, t);
    if (Date.now() < lyricPauseUntil && !force) return;
    const el = lyricEls[Math.max(a, 0)];
    const ar = lyricsScrollArea.getBoundingClientRect(), er = el.getBoundingClientRect();
    const top = lyricsScrollArea.scrollTop + (er.top - ar.top) - lyricsScrollArea.clientHeight * 0.38 + er.height / 2;
    lyricsScrollArea.scrollTo({ top: Math.max(0, top), behavior: force ? 'auto' : 'smooth' });
  }
"""
s = s[:a] + LY_NEW + s[b:]
