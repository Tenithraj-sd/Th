# 54 ── user data must survive closing the app: the 400 ms save delay lost the last change when the app was swiped away.
#        Now every change is also written the moment the app goes to the background / is closed (visibilitychange, pagehide),
#        and the star saves at once. The plugin writes user.json AND data.db (see UserStore.kt).
rep("""  function persistSoon() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => {
      try { localStorage.setItem(LS_KEY, JSON.stringify(store)); } catch (e) {}
      saveUserNative();
      if (API.online) {
        fetch('/api/state', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(store) }).catch(() => {});
      }
    }, 400);
  }""", """  let saveDirty = false;
  function persistNow() {                              /* write user data right now (localStorage backup + plugin user.json + data.db) */
    clearTimeout(saveTimer); saveDirty = false;
    try { localStorage.setItem(LS_KEY, JSON.stringify(store)); } catch (e) {}
    saveUserNative();
    if (API.online) {
      fetch('/api/state', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(store) }).catch(() => {});
    }
  }
  function persistSoon() {
    clearTimeout(saveTimer); saveDirty = true;
    saveTimer = setTimeout(persistNow, 400);
  }
  const flushIfDirty = () => { if (saveDirty) persistNow(); };
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') flushIfDirty(); });
  window.addEventListener('pagehide', flushIfDirty);
  window.addEventListener('blur', flushIfDirty);""")
# the star: save immediately (no waiting for the delay)
rep("    syncFavBtn(s, true); buzz(on ? 12 : 6);", "    syncFavBtn(s, true); buzz(on ? 12 : 6); persistNow();")
