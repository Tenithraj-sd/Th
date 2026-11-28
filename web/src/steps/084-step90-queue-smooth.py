# 90 ── Smooth queue / search: features/queue/queue-smooth.css (one curve for search bar, filter row, list swap, + icon turn), queue-search-bar.js edited in place
#        (no list rebuild when the bar opens with an empty search, icon turn, focus after the slide with preventScroll, + bar slides in while the page grows,
#        shorter double-tap wait), motion.js edited in place (bar does not fold during the queue close).
rep("</head>", "<style id=\"yo-y90-css\">\n" + read('features/queue/queue-smooth.css') + "</style>\n</head>")
# 91 ── (same step file) queue opening no longer freezes: a long queue is drawn as
#        playing + next 40 while the page grows, the rest in chunks after the animation (queue-search-content.js, qFillRest).
