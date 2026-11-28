# 48 ── Settings side pages (Lyrics, Sleep timer options): swipe right = back (the page follows the finger)
rep("    $('setSideBack').addEventListener('click', () => { buzz(6); closeSettingsSide(); });\n  })();",
    r"""    $('setSideBack').addEventListener('click', () => { buzz(6); closeSettingsSide(); });
    let pid = null, sx = 0, sy = 0, lx = 0, lt = 0, vx = 0, lock = null;
    const reset = () => { pid = null; lock = null; d.style.transition = ''; d.style.transform = ''; };
    d.addEventListener('pointerdown', e => {
      if (!d.classList.contains('open') || pid !== null) return;
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      if (e.target.closest && e.target.closest('input[type="range"], .progress-bar, .stepper')) return;
      pid = e.pointerId; sx = lx = e.clientX; sy = e.clientY; lt = performance.now(); vx = 0; lock = null;
    });
    d.addEventListener('pointermove', e => {
      if (e.pointerId !== pid) return;
      const dx = e.clientX - sx, dy = e.clientY - sy, now = performance.now(), dt = now - lt;
      if (dt > 0) { vx = vx * 0.6 + ((e.clientX - lx) / dt) * 0.4; lx = e.clientX; lt = now; }
      if (!lock) {
        if (Math.abs(dx) > 8 && Math.abs(dx) > Math.abs(dy) * 1.2) { lock = 'h'; d.style.transition = 'none'; try { d.setPointerCapture(pid); } catch (err) { /* ignore */ } }
        else if (Math.abs(dy) > 10) { pid = null; return; }
        else return;
      }
      d.style.transform = 'translateX(' + Math.max(0, dx) + 'px)';
    });
    const end = e => {
      if (e.pointerId !== pid) return;
      const dx = e.clientX - sx, w = d.clientWidth || 1, wasH = lock === 'h';
      reset();
      if (wasH && (dx > w * 0.28 || (vx > 0.45 && dx > 40))) { buzz(6); closeSettingsSide(); }
    };
    d.addEventListener('pointerup', end); d.addEventListener('pointercancel', end);
  })();""")
rep("</head>", """<style id="yo-sideswipe-css">
  .set-side, .set-side * { touch-action: pan-y; }
  .set-side-body { overscroll-behavior-x: none; }
</style>
</head>""")
