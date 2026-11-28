# 72 ── (a) Resume pop-up in the player page (y72.js / y72.css): replaces Home > "Continue listening" and the launch toast of step 71.
#        A track with an entry in store.recovery is held, a Resume button over the art card (above play / pause) fills over 6 s;
#        tap = continue from the saved position, no tap = plays from 0:00 and the entry is forgotten.
rep("  setTimeout(() => { recPrune(); const r = store.recovery.find(x => byId(x.id)); if (r && !isPlaying) showToast('Resume \u201c' + r.title + '\u201d from ' + fmt(r.pos) + ' \u00b7 Home \u203a Continue listening'); }, 5000);\n", "")
rep("${hs ? '' : recHomeHTML() + histHomeHTML()}", "${hs ? '' : histHomeHTML()}")
rep("    histHomeBind(el); recHomeBind(el);\n  }\n\n  /* ----- ALBUMS ----- */", "    histHomeBind(el);\n  }\n\n  /* ----- ALBUMS ----- */")
rep("  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */", read('features/recovery/resume-popup.js') + "\n  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */")
rep("</head>", "<style id=\"yo-y72-css\">\n" + read('features/recovery/resume-popup.css') + "</style>\n</head>")
