# 80 ── (a) Resume pop-up no longer holds playback (features/recovery/resume-popup.js, edited in place): the track starts from 0:00 and keeps
#        playing; the Resume button (6 s fill) only seeks to the saved position when tapped; no tap = it just closes and the cache entry stays.
#        (b) Settings > Library > "Resume cache" (side page 'rc', features/recovery/resume-cache-settings.js / .css): the recovery cache list
#        (max 15) with stopped time / full time, a progress bar and an x button per row.
rep("dt: 'Data & reset', ls: 'Listening statistics' };", "dt: 'Data & reset', ls: 'Listening statistics', rc: 'Resume cache' };")
rep("      else if (kind === 'ls') body = lsSideHTML(ico, lab, P);\n", "      else if (kind === 'ls') body = lsSideHTML(ico, lab, P);\n      else if (kind === 'rc') body = rcSideHTML(ico, lab, P);\n")
rep("nav('src', 'Song Sources', 'Scan storage", "nav('rc', 'Resume cache', plural((store.recovery || []).length, 'track') + ' stopped before the end, with the time you stopped at', P.hist, 'resume cache unfinished tracks stopped continue listening position time remove', 'settingResumeCache'), nav('src', 'Song Sources', 'Scan storage")
rep("  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */", read('features/recovery/resume-cache-settings.js') + "\n  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */")
rep("</head>", "<style id=\"yo-y80-css\">\n" + read('features/recovery/resume-cache-settings.css') + "</style>\n</head>")
