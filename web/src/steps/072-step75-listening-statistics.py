# 75 ── Listening statistics (y75.js / y75.css): Settings > Library > "Listening statistics" (side page 'ls'), bar chart per day / week / month from the new
#        store.daily (seconds per local day, filled by dailyAdd() in the step 70 tick) + progress-bar lists (tracks / artists / music directors) with the
#        old Home filters. "Reset most-listened data" (Data & reset, and at the bottom of the statistics page) now also clears store.daily.
rep("    favorites: [], playlists: [], recents: [], albumKind: {}, history: {}, recovery: [],", "    favorites: [], playlists: [], recents: [], albumKind: {}, history: {}, recovery: [], daily: {},")
rep("'albumKind', 'history', 'recovery'];", "'albumKind', 'history', 'recovery', 'daily'];")
rep("    if (Array.isArray(o.recents)) store.recents = strs(o.recents).slice(0, 12);\n",
    "    if (Array.isArray(o.recents)) store.recents = strs(o.recents).slice(0, 12);\n    if (o.daily && typeof o.daily === 'object' && !Array.isArray(o.daily)) { const dd = {}; Object.keys(o.daily).forEach(k => { const v = +o.daily[k]; if (/^\\d{4}-\\d{2}-\\d{2}$/.test(k) && isFinite(v) && v > 0) dd[k] = Math.min(86400, v); }); store.daily = dd; }\n")
rep("store.recents = []; store.history = {}; store.recovery = [];", "store.recents = []; store.history = {}; store.daily = {}; store.recovery = [];")
rep("  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */", read('features/history/listening-statistics.js') + "\n  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */")
rep("</head>", "<style id=\"yo-y75-css\">\n" + read('features/history/listening-statistics.css') + "</style>\n</head>")
rep("dt: 'Data & reset' };", "dt: 'Data & reset', ls: 'Listening statistics' };")
rep("      else if (kind === 'dt') body = grp(R.dt);\n", "      else if (kind === 'dt') body = grp(R.dt);\n      else if (kind === 'ls') body = lsSideHTML(ico, lab, P);\n")
rep("        ['', [nav('src', 'Song Sources',", "        ['', [nav('ls', 'Listening statistics', 'Chart of your listening time, top songs, artists and music directors', P.cell, 'listening statistics chart screen time most played top tracks artists music directors listening time'), nav('src', 'Song Sources',")
rep("      if (nv) { buzz(6); openSettingsSide(nv.dataset.nav); if (nv.dataset.nav === 'src') srcLoad(); return; }", "      if (nv) { buzz(6); if (nv.dataset.nav === 'ls') { LS.sel = -1; LS.all = false; } openSettingsSide(nv.dataset.nav); if (nv.dataset.nav === 'src') srcLoad(); return; }")
