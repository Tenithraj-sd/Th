# 39 ── (a) select bar belongs to the page it was started on: leaving that page / sub page / opening the player or queue ends it; (b) Albums > Single rows show the album name
rep("  function selStart(s) { window.__sel.on = true;",
    "  const selSig = () => [currentPage, view.playlist, view.artist, view.album, artistFilter.key].join('|');\n  function selCheck() { if (window.__sel && window.__sel.on && window.__sel.sig !== selSig()) selExit(); }   /* another page / sub page -> the selection ends */\n  function selStart(s) { window.__sel.sig = selSig(); window.__sel.on = true;")
rep("  function updateBadge(i) {\n", "  function updateBadge(i) {\n    selCheck();\n")
rep("  function renderTab(i) {\n", "  function renderTab(i) {\n    selCheck();\n")
rep("  function openPlayer() {\n", "  function openPlayer() {\n    selExit();\n")
rep("  function openQueue() {\n", "  function openQueue() {\n    selExit();\n")
rep("<div class=\"song-sub\">${escapeHtml(s.artist)} · ${escapeHtml(s.album)}${s.missing ? ' · File missing' : ''}</div>",
    "<div class=\"song-sub\">${o.album ? escapeHtml(s.album) : escapeHtml(s.artist) + ' · ' + escapeHtml(s.album)}${s.missing ? ' · File missing' : ''}</div>")
rep("`<div class=\"song-list\">${songRowsHTML(singleList)}</div>`", "`<div class=\"song-list\">${songRowsHTML(singleList, { album: true })}</div>`")
rep("</head>", """<style id="yo-selbar-css">
  .sel-bar { z-index: 100 !important; }
  .phone.selecting .mini-player { z-index: 1; }
</style>
</head>""")
