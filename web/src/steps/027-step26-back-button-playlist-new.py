# 26 ── phone back button, playlist "+ New", player background, labels
rep("      else if (currentPage !== 0) updateUI(0, true);\n      else window.Capacitor.Plugins.App.minimizeApp();",
    "      else if (subSearchOpen()) closeSubSearch(true);\n      else if (searchResults.classList.contains('show') || $('topBar').classList.contains('open')) hideSearchBar();\n      else if (currentSubKind()) openView(currentSubKind(), null);          /* person / album / playlist page -> that tab's main list */\n      else if (currentPage !== 0) updateUI(0, true);\n      else window.Capacitor.Plugins.App.minimizeApp();")
rep("  function bindArtistFilter(el) {", """  function currentSubKind() {                       /* the sub page open on the current tab, if any */
    if (currentPage === 2 && artistFilter.key) return 'artist';
    const k = { 1: 'playlist', 2: 'artist', 3: 'album' }[currentPage];
    return k && view[k] ? k : null;
  }
  function bindArtistFilter(el) {""")
rep("""      <div class="section-head" style="justify-content:flex-end"><button class="sort-pill" id="newPlaylistBtn" type="button">+ New</button></div>""",
    """      <div class="pl-new-row"><button class="pl-new-btn" id="newPlaylistBtn" type="button">${ICON.plus}<span>New playlist</span></button></div>""")
rep("${ICON.play}Play all</button>\n          <button class=\"btn-pill\" data-act=\"queueall\" type=\"button\">${ICON.plus}Queue all</button>",
    "${ICON.play}Play this</button>\n          <button class=\"btn-pill\" data-act=\"queueall\" type=\"button\">${ICON.plus}Queue this</button>")
rep("</head>", """<style id="yo-p39-css">
  /* playlist: bigger New playlist button */
  .pl-new-row { padding: .4rem .35rem .7rem; }
  .pl-new-btn { width: 100%; height: 3.1rem; display: flex; align-items: center; justify-content: center; gap: .55rem; border-radius: 9999px;
    background: var(--yo-ink); color: var(--yo-on); font: 800 .95rem Inter, system-ui, sans-serif; box-shadow: 0 6px 18px rgba(0,0,0,.28); transition: transform .15s; }
  .pl-new-btn svg { width: 1.2rem; height: 1.2rem; stroke-width: 2.6; }
  .pl-new-btn:active { transform: scale(.97); }
  /* player: plain single colour behind the art card (flat) */
  .ambient { background: none !important; }
  /* filter sheet */
  .sf-sec { margin: .9rem 0 .45rem; font-size: .66rem; font-weight: 800; letter-spacing: .09em; text-transform: uppercase; color: var(--d-text-sub); }
  .sf-sec:first-child { margin-top: .2rem; }
  .sf-empty { margin: 0 0 .5rem; font-size: .85rem; color: var(--d-text-sub); }
  .sf-ent { display: flex; align-items: center; gap: .6rem; padding: .55rem .6rem .55rem .85rem; margin-bottom: .45rem; border-radius: 1.1rem; background: var(--d-surface-3); }
  .sf-who { flex: 1; min-width: 0; display: flex; flex-direction: column; align-items: flex-start; gap: .35rem; }
  .sf-nm { max-width: 100%; font-size: .95rem; font-weight: 700; color: var(--d-text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .sf-role { flex: none; padding: .3rem .7rem; border-radius: 9999px; font: 800 .7rem Inter, system-ui, sans-serif; white-space: nowrap; background: var(--yo-ink); color: var(--yo-on); }
  .sf-role.fixed { background: var(--d-surface-2); color: var(--d-text-sub); }
  .sf-x { background: var(--d-surface-2); }
  .sf-add { width: 100%; display: flex; align-items: center; justify-content: center; gap: .5rem; padding: .8rem; border-radius: 1.1rem; border: 1.5px dashed var(--d-border); color: var(--d-text); font: 700 .88rem Inter, system-ui, sans-serif; }
  .sf-add svg { width: 1.05rem; height: 1.05rem; }
  .sf-add:active { background: var(--d-surface-3); }
  .sf-mode { margin: 0 0 .4rem; }
  .sf-help { margin: 0 0 .2rem; font-size: .76rem; color: var(--d-text-sub); }
  .sf-foot { margin-top: 1rem; }
  .sf-foot .btn-pill { padding-top: .8rem; padding-bottom: .8rem; }
</style>
</head>""")
