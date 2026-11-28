# 47 ── page order: Home, Playlists, ALBUMS, ARTISTS (was Artists, Albums). The logical page ids stay (artist = 2, album = 3) so no
#        other code changes; only the position on the pager (CSS `order` + POS map), the swipe maths and the nav fan change.
rep("  const TOTAL_PAGES = 5;\n", "  const TOTAL_PAGES = 5;\n  const POS = [0, 1, 3, 2, 4];                     /* logical page id -> position on the pager; the swap is its own inverse, so POS also maps back */\n")
assert s.count("(currentPage * 100) / TOTAL_PAGES") == 3
s = s.replace("(currentPage * 100) / TOTAL_PAGES", "(POS[currentPage] * 100) / TOTAL_PAGES")
rep("    prevTranslate = -currentPage * pager.clientWidth;", "    prevTranslate = -POS[currentPage] * pager.clientWidth;")
rep("    if (velocityX < -flick || dx < -threshold) { if (currentPage < TOTAL_PAGES - 1) next = currentPage + 1; else { next = 0; wrap = 1; } }\n    else if (velocityX > flick || dx > threshold) { if (currentPage > 0) next = currentPage - 1; else { next = TOTAL_PAGES - 1; wrap = -1; } }",
    "    const pp = POS[currentPage];\n    if (velocityX < -flick || dx < -threshold) { if (pp < TOTAL_PAGES - 1) next = POS[pp + 1]; else { next = 0; wrap = 1; } }\n    else if (velocityX > flick || dx > threshold) { if (pp > 0) next = POS[pp - 1]; else { next = TOTAL_PAGES - 1; wrap = -1; } }")
rep("updateUI((currentPage + 1) % TOTAL_PAGES, true)", "updateUI(POS[(POS[currentPage] + 1) % TOTAL_PAGES], true)")
rep("  const FAN_PAGES = [0, 1, 2, 3];                 /* Home, Playlists, Artists, Albums (Settings = double-tap) */", "  const FAN_PAGES = [0, 1, 3, 2];                 /* Home, Playlists, Albums, Artists (Settings = double-tap) */")
rep("</head>", """<style id="yo-order-css">
  /* visual order of the pages: Home, Playlists, Albums, Artists, Settings (page ids are unchanged) */
  .page[data-page="0"] { order: 0; } .page[data-page="1"] { order: 1; } .page[data-page="3"] { order: 2; } .page[data-page="2"] { order: 3; } .page[data-page="4"] { order: 4; }
</style>
</head>""")
