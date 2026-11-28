# 28 ── part 40: a song whose file cannot be opened is deleted from library.db (bridge.js audioFailed)
rep("  audio.addEventListener('error', () => { simMode = true; if (isPlaying) startSim(); });", "  audio.addEventListener('error', () => { simMode = true; if (isPlaying) startSim(); if (typeof audioFailed === 'function') audioFailed(); });")
