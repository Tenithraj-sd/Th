# 60 ── Filter button in the Mid position: the options open as a straight horizontal line above the button (not the 90-degree arc),
#        so the finger can slide straight up to an option and release. Left / Right positions keep the arc.
rep("    let fan = null, cx = 0, cy = 0, dirX = 1, peek = -1, geo = [], pid = null, sx = 0, sy = 0, mode = null, holdT = null;",
    "    let fan = null, cx = 0, cy = 0, dirX = 1, peek = -1, geo = [], pid = null, sx = 0, sy = 0, mode = null, holdT = null, lineMode = false;\n    const LSTEP = 78, LRISE = 112;")
rep("      geo = items.map((it, j) => { const mid = 90 - SEC * (j + .5); return { bx: dirX * R * Math.cos(rad(mid)), by: -R * Math.sin(rad(mid)), ex: dirX * 14 * Math.cos(rad(mid)), ey: -14 * Math.sin(rad(mid)) }; });",
    """      lineMode = !!(opt.line && opt.line());
      if (lineMode) {                                   /* one straight row, centred on the button, kept inside the screen */
        const half = (N - 1) / 2 * LSTEP, mid = cx - hr.left;
        const shift = Math.max(0, 40 + half - mid) - Math.max(0, mid + half + 40 - hr.width);
        geo = items.map((it, j) => ({ bx: (j - (N - 1) / 2) * LSTEP + shift, by: -LRISE, ex: 0, ey: -12 }));
      } else
      geo = items.map((it, j) => { const mid = 90 - SEC * (j + .5); return { bx: dirX * R * Math.cos(rad(mid)), by: -R * Math.sin(rad(mid)), ex: dirX * 14 * Math.cos(rad(mid)), ey: -14 * Math.sin(rad(mid)) }; });""")
rep("      const dx = (x - cx) * dirX, dy = cy - y;\n      if (Math.hypot(dx, dy) < DEAD) return -1;",
    """      if (lineMode) {                                   /* slide up, then left / right along the row: the nearest option wins */
        if (cy - y < DEAD) return -1;
        let best = -1, bd = 1e9; geo.forEach((g, j) => { const d = Math.abs(x - (cx + g.bx)); if (d < bd) { bd = d; best = j; } });
        return bd <= LSTEP / 2 + 6 ? best : -1;
      }
      const dx = (x - cx) * dirX, dy = cy - y;
      if (Math.hypot(dx, dy) < DEAD) return -1;""", scope=("function initHoldFan(toggle, items, onPick, onTap, opt) {", "    function update(x, y) {"))
rep("{ host: phone, cur: it => it.v === getActive() });", "{ host: phone, cur: it => it.v === getActive(), line: () => phone.dataset.fpos === 'mid' });")
