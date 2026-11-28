# 55 ── (a) pull-down / swipe-down is back on Home, Playlists, Albums and Artists (Settings excluded): Home / Albums / Artists open the inline search bar
#        above the mini player, Playlists (list) opens "New playlist" (38b);  (b) the ✕ close button leaves the bar and sits above the nav button;
#        (c) round filter buttons are back on the Albums / Artists lists, also above the nav button, with the nav-style gesture: hold, slide, release to pick (tap = next choice)
rep("const pullKind = page => null;   /* pull-down search removed */",
    "const pullKind = page => { const n = +page.dataset.page; return n === currentPage && n <= 3 ? 'psearch' : null; };   /* Home / Playlists / Albums / Artists (not Settings) */")
rep("""      <button class="ss-x" id="ssClose" type="button" aria-label="Close search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg></button>
    </div>
  </div>""", """    </div>
    <button class="ss-filter" id="ssFilter" type="button" aria-label="Filter" title="Filter"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/></svg></button>
    <button class="ss-filter" id="ssFilterA" hidden type="button" aria-label="Filter" title="Filter"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/></svg></button>
    <button class="ss-close" id="ssClose" type="button" aria-label="Close search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg></button>
  </div>""")
rep("  $('ssInput').addEventListener('keydown', e => { if (e.key === 'Enter') e.target.blur(); });\n",
    """  bindFilterFan($('ssFilter'), AF_TABS.map(x => x[0]), () => artistFilter.role, k => subTabGo(k));    /* Artists: All / Singer / Lyricist / Music director */
  bindFilterFan($('ssFilterA'), ALBUM_TABS.map(x => x[0]), () => albumTab, k => subTabGo(k));         /* Albums: Album / Single */
  $('ssInput').addEventListener('keydown', e => { if (e.key === 'Enter') e.target.blur(); });
""")
rep("</head>", """<style id="yo-subsearch-css">
  /* search bar above the mini player; the close button and the filter button sit above the nav button (centred on it) */
  .subsearch .ss-bar { flex: 1; width: auto; min-width: 0; padding-right: 1rem; }
  .subsearch .ss-filter, .subsearch .ss-close { flex: none; margin-right: calc((var(--mini-search) - 3rem) / 2); }
  .ss-close { width: 3rem; height: 3rem; border-radius: 50%; display: none; place-items: center; background: var(--yo-ink); color: var(--yo-on); box-shadow: 0 8px 22px rgba(0,0,0,.4); transition: transform .15s; }
  .ss-close svg { width: 1.25rem; height: 1.25rem; }
  .ss-close:active { transform: scale(.92); }
  .subsearch.open .ss-close { display: grid; animation: ssIn .22s var(--ease) both; }
</style>
</head>""")
