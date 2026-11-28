# 40 ── (a) the select bar was inside the player overlay (invisible on pages): move it to the phone root, top of the screen, slide-down pop-up;
#        (b) Home: while the search bar is open (even before typing) hide the greeting, the now-playing card and Play all
rep("  $('selX').addEventListener('click', () => { buzz(8); selExit(); });",
    "  phone.appendChild($('selBar'));                    /* top of the screen, over every page (it used to sit inside the player overlay) */\n  $('selX').addEventListener('click', () => { buzz(8); selExit(); });")
rep("</head>", """<style id="yo-selbar-top-css">
  .sel-bar { position: absolute !important; top: 0 !important; left: 0; right: 0; display: flex !important; transform: translateY(-110%); opacity: 0; pointer-events: none; transition: transform .22s cubic-bezier(.2,.8,.2,1), opacity .18s ease; z-index: 500 !important; }
  .phone.selecting .sel-bar { transform: none; opacity: 1; pointer-events: auto; }
</style>
</head>""")
rep("    const hq = String(window.__homeQ || '').trim();\n", "    const hq = String(window.__homeQ || '').trim(), hs = !!hq || !!(document.getElementById('subSearch') && document.getElementById('subSearch').classList.contains('open'));   /* hs: search bar open -> no greeting / card / Play all */\n")
rep("      ${hq ? '' : `<div class=\"home-head\">", "      ${hs ? '' : `<div class=\"home-head\">")
rep("      ${cur && !hq ? `", "      ${cur && !hs ? `")
rep("      ${hq ? '' : `<div class=\"action-row\">", "      ${hs ? '' : `<div class=\"action-row\">")
rep("    if (cur && !hq) {", "    if (cur && !hs) {")
rep("e.hidden = false; e.classList.add('open'); i.value = ctxQ() || ''; setTimeout(() => i.focus(), 60);\n", "e.hidden = false; e.classList.add('open'); i.value = ctxQ() || ''; setTimeout(() => i.focus(), 60);\n    if (currentPage === 0) renderHome();\n")
rep("      if (wasHome) { window.__homeQ = ''; renderHome(); }\n    }\n    syncSubSearch();\n", "      if (wasHome) { window.__homeQ = ''; }\n    }\n    if (currentPage === 0) renderHome();\n    syncSubSearch();\n")
