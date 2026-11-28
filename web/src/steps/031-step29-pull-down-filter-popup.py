# 29 ── part 40: pull-down search on Home only, pull-down on Artists opens the filter popup, filter popup + song filter styles
rep("    const KIND_PAGE = { playlist: 1, artist: 2, album: 3 };\n",
    "    const KIND_PAGE = { playlist: 1, artist: 2, album: 3 };\n    const pullKind = page => { const n = +page.dataset.page; return n !== 0 && n === currentPage ? 'psearch' : null; };   /* no pull-down on Home; every other page: that page's own search */\n")
rep("top: page.scrollTop <= 0, kind: openKind(),", "top: page.scrollTop <= 0 && !!pullKind(page), pk: pullKind(page), kind: openKind(),")
rep("hint(0, false); if (s.dy * .55 >= PULL_TH) { showSearchBar(true); buzz(10); }",
    "hint(0, false); if (s.dy * .55 >= PULL_TH) { openPageSearch(); buzz(10); }")
rep("</head>", """<style id="yo-p40-css">
  /* filter popup (Artists / Albums) */
  /* song filter: one screen */
  .sf-chips { display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; padding: .1rem .25rem .55rem; }
  .sf-chips:empty { display: none; }
  .sf-chip { display: inline-flex; align-items: center; border-radius: 9999px; background: var(--d-surface-3); overflow: hidden; max-width: 100%; }
  .sf-chip-b { display: inline-flex; gap: .4rem; align-items: center; min-width: 0; padding: .45rem .2rem .45rem .8rem; font: 700 .8rem Inter, system-ui, sans-serif; color: var(--d-text); }
  .sf-chip-n { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .sf-chip-b em { font-style: normal; font-size: .58rem; font-weight: 800; letter-spacing: .05em; text-transform: uppercase; opacity: .6; white-space: nowrap; }
  .sf-chip-x { width: 2rem; align-self: stretch; display: grid; place-items: center; color: var(--d-text-sub); flex: none; }
  .sf-chip-x svg { width: .75rem; height: .75rem; }
  .sf-clear { padding: .4rem .6rem; font: 700 .78rem Inter, system-ui, sans-serif; color: var(--d-text-sub); text-decoration: underline; }
  .sf-actrow { display: flex; gap: .5rem; align-items: center; padding: 0 .25rem .6rem; }
  .sf-actrow .sf-mode { margin: 0; flex: 0 0 auto; min-width: 8rem; }
  .sf-actrow .sf-show { flex: 1; padding-top: .75rem; padding-bottom: .75rem; }
  .sf-actrow .sf-show[disabled] { opacity: .4; pointer-events: none; }
</style>
</head>""")
