# 4 ── persistence: user.json in the plugin (localStorage stays as the backup)
rep("      try { localStorage.setItem(LS_KEY, JSON.stringify(store)); } catch (e) {}\n      if (API.online) {",
    "      try { localStorage.setItem(LS_KEY, JSON.stringify(store)); } catch (e) {}\n      saveUserNative();\n      if (API.online) {")
rep("  function noteRecent(s) {\n    if (!s || store.recents[0] === s.id) return;",
    "  function noteRecent(s) {\n    if (s && libStore) libStore.notePlayed(s.id).catch(() => {});\n    if (!s || store.recents[0] === s.id) return;")
