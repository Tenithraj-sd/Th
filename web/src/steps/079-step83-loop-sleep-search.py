# 83 ── (a) player button row = [Loop / Sleep] [+] [Search] [-10] [+10]: Loop and Sleep timer are ONE button (#sleepBtn): tap = loop queue <-> one,
#        hold and slide = sleep timer fan, double tap / Off = back to loop. (b) Search button where the loop button was, same behaviour as the queue's
#        search button: tap = Find in queue, hold and slide = Find in queue / Search to add; double tap and play-now removed (queue-search-*.js).
#        (c) Search to add: Songs / Albums only, Next / End on every row, "Already added" / "n of m added" tag, Next / End MOVE an already queued item.
rep("  function queueRowHTML(song, i) {", read('features/player/loop-sleep-search.js') + "\n  function queueRowHTML(song, i) {")
rep("</head>", "<style id=\"yo-y83-css\">\n" + read('features/player/loop-sleep-search.css') + "</style>\n</head>")
# the tap of the merged button (loop toggle / double tap off) is decided in loop-sleep-search.js
rep("(() => { let last = 0; return () => { const n = Date.now(); if (n - last < 380) { last = 0; setSleep(0); buzz(10); } else last = n; }; })());   /* tap does nothing; double tap = off; hold = pick */",
    "() => { if (window.__loopSleepTap) window.__loopSleepTap(); });   /* tap = loop switch (sleep mode: double tap = off); hold = pick */")
# the idle label of the button is the loop label
rep("bt.setAttribute('aria-label', 'Sleep timer'); bt.title = 'Sleep timer'; }", "const ll = window.__loopSleepLabel ? window.__loopSleepLabel() : 'Sleep timer'; bt.setAttribute('aria-label', ll); bt.title = ll; }")
