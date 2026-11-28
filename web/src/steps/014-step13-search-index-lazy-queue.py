# 13 ── search: store index + debounced queue search + lazy queue rendering
rep("    const matches = allSongs.filter(s => s.title.toLowerCase().includes(q) || s.artist.toLowerCase().includes(q) || s.album.toLowerCase().includes(q));\n    if (!matches.length) {\n      searchResults",
    "    const matches = searchSongs(q);\n    if (!matches.length) {\n      searchResults")
rep("  function renderQueueContent() {\n    const q = queueSearchQuery.toLowerCase().trim();\n",
    "  function renderQueueContent() {\n    const q = queueSearchQuery.toLowerCase().trim();\n    if (!q && !queuePanel.classList.contains('open')) return;     /* a closed queue is not drawn: with thousands of songs it was rebuilt on every track change */\n")
rep("      const res = allSongs.filter(matches);", "      const res = searchSongs(queueSearchQuery, 200);")
rep("    const libMatches = allSongs.filter(s => matches(s) && !playlist.includes(s));", "    const libMatches = searchSongs(queueSearchQuery, 200).filter(s => !playlist.includes(s));")
rep("    queueSearchClear.classList.toggle('show', !!queueSearchQuery);\n    renderQueueContent();\n  });", "    queueSearchClear.classList.toggle('show', !!queueSearchQuery);\n    clearTimeout(queueSearchTimer); queueSearchTimer = setTimeout(renderQueueContent, 80);\n  });")
rep("  queueSearchInput.addEventListener('input', e => {", "  let queueSearchTimer = null;\n  queueSearchInput.addEventListener('input', e => {")
