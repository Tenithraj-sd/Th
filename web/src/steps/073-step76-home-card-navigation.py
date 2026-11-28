# 76 ── Home: "Most listened" filter removed (y73.js); the Favorites / Most Played cards: single tap = Play now, double tap = open that playlist's page,
#        swipe right / back button / phone back button on that page returns to Home (y76.js: homeOpenPlaylist, window.__fromHome, openView + updateUI wrappers)
rep("  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */", read('features/home/home-card-navigation.js') + "\n  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */")
