# 81 ── (a) Launch queue: the queue is built from ALL playable songs in a fresh random order at every launch (the first row is loaded in the player;
#        autoplay stays governed by the existing setting, NATIVE never auto-starts).
#        (b) Resume cache page: live "Now playing" row on top (see step 80 JS, edited in place).
rep("    playlist = allSongs.filter(playable);\n    const v = Number(store.settings.volume);",
    "    playlist = allSongs.filter(playable);\n    for (let i = playlist.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); const t = playlist[i]; playlist[i] = playlist[j]; playlist[j] = t; }   /* step 81: shuffled queue at every launch */\n    const v = Number(store.settings.volume);")
