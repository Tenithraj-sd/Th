# 77 ── Home A-Z scroll bar (home-az-scrubber.js / .css): touch + drag the thumb on the right edge, a round handle under the finger and a blue letter bubble
#        (A-Z filter) like the system app drawer; the list dims while dragging. Hidden on short lists, other pages and while the Home search bar is open.
rep("  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */", read('features/home/home-az-scrubber.js') + "\n  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */")
rep("</head>", "<style id=\"yo-az-css\">\n" + read('features/home/home-az-scrubber.css') + "</style>\n</head>")
