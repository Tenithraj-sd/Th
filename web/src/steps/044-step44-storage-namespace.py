# 44 ── primary storage namespace: org.yo.music (localStorage backup key); the old aura.state.v1 copy is migrated once
rep("  const LS_KEY = 'aura.state.v1';", """  const APP_ID = 'org.yo.music';
  const LS_KEY = APP_ID + '.state.v1';
  try { if (localStorage.getItem(LS_KEY) === null) { const old = localStorage.getItem('aura.state.v1'); if (old !== null) localStorage.setItem(LS_KEY, old); } } catch (e) { /* ignore */ }""")
rep("  const LS_MIGRATED = 'aura.state.migrated';", "  const LS_MIGRATED = 'org.yo.music.state.migrated';")
