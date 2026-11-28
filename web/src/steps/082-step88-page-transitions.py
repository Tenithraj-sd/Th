# 88 ── Smooth page transitions (features/motion/page-transitions.js / .css):
#        album / artist / playlist detail screens slide in / out with parallax (was an instant swap), the finger back-swipe continues into the same reveal,
#        main tab swipe and the Settings side pages use the same soft curve.
rep("  function openView(kind, val) {\n    if (kind === 'artist' && val == null) artistFilter.key = null;\n    view[kind] = val;\n    renderTab(currentPage);\n    const p = pagerTrack.children[currentPage]; if (p) p.scrollTop = 0;\n    staggerIn(currentPage);\n    buzz(6);\n  }",
    read('features/motion/page-transitions.js') + """  function openView(kind, val) {
    if (kind === 'artist' && val == null) artistFilter.key = null;
    const back = window.__ptBack; window.__ptBack = false;
    const p0 = pagerTrack.children[currentPage];
    const moved = ptSwap(val == null ? -1 : 1, () => {
      view[kind] = val;
      renderTab(currentPage);
      const p = pagerTrack.children[currentPage]; if (p) p.scrollTop = 0;
    }, back);
    if (!moved) staggerIn(currentPage);
    buzz(6);
  }""")
# finger back swipe: the detail is already off screen (translated + faded) when the list is rebuilt, so no ghost of it is taken
rep("el.style.opacity = ''; openView(s.kind, null); }, 200);", "el.style.opacity = ''; window.__ptBack = true; openView(s.kind, null); }, 200);")
rep("</head>", "<style id=\"yo-y88-css\">\n" + read('features/motion/page-transitions.css') + "</style>\n</head>")
