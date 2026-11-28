# 18 ── lyrics size: the old 75% look is the new 100% (scale = pct x 0.75); range 75-200 %; saved old values are converted once
rep("    lyricPct: 100, animatedCovers: true, lyricsDefault: false,", "    lyricPct2: 100, animatedCovers: true, lyricsDefault: false,")
rep("keys: ['light', 'lyricPct', 'animatedCovers', 'lyricsDefault']", "keys: ['light', 'lyricPct2', 'animatedCovers', 'lyricsDefault']")
rep("  function applyLyricSize() { const p = Number(store.settings.lyricPct); phone.style.setProperty('--ly-scale', (isFinite(p) && p >= 75 && p <= 150 ? p : 100) / 100); }",
"""  const LY_BASE = 0.75, LY_MIN = 75, LY_MAX = 200;
  function lyricPctNow() {
    const st = store.settings;
    if (st.lyricPct2 === undefined && st.lyricPct !== undefined) {            /* old scale -> new scale: old 75 % becomes 100 % */
      const o = Number(st.lyricPct);
      st.lyricPct2 = isFinite(o) ? clamp(Math.round(o / LY_BASE / 5) * 5, LY_MIN, LY_MAX) : 100;
      delete st.lyricPct; persistSoon();
    }
    const p = Number(sget('lyricPct2'));
    return isFinite(p) ? clamp(p, LY_MIN, LY_MAX) : 100;
  }
  function applyLyricSize() { phone.style.setProperty('--ly-scale', (lyricPctNow() / 100) * LY_BASE); }""")
rep("        const next = clamp((+sget('lyricPct') || 100) + (+stepBtn.dataset.step) * 5, 75, 150);\n        store.settings.lyricPct = next;", "        const next = clamp(lyricPctNow() + (+stepBtn.dataset.step) * 5, LY_MIN, LY_MAX);\n        store.settings.lyricPct2 = next;")
rep("    const pct = clamp(+sget('lyricPct') || 100, 75, 150);", "    const pct = lyricPctNow();")
rep('aria-valuemin="75" aria-valuemax="150"', 'aria-valuemin="75" aria-valuemax="200"')
