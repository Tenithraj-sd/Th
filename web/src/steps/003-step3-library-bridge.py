# 3 ── replace the old loadNativeLibrary with the bridge
a = s.index("  async function loadNativeLibrary() {"); b = s.index("  const LS_KEY = 'aura.state.v1';")
s = s[:a] + bridge + "\n" + s[b:]
rep("  const byId = id => allSongs.find(s => s.id === id);\n", "")
rep("allSongs.forEach((s, i) => { s.id = s.id || 'demo-' + (i + 1); });", "allSongs.forEach((s, i) => { s.id = s.id || 'demo-' + (i + 1); });\n  reindexSongs();")
