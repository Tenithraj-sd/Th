# 7 ── sorted views and grouped data come from caches
rep("""  function sortedSongs() {
    const m = store.settings.sort, a = [...allSongs];""", """  let _ssKey = '', _ssVal = null;
  function sortedSongs() {
    const m = store.settings.sort;
    if (libStore && (m === 'title' || m === 'artist')) {       /* the store keeps these orders: no 5,000-row localeCompare per render */
      const key = m + ':' + libStore.ver;
      if (_ssKey !== key) { _ssKey = key; _ssVal = libStore.sortedIds(m).map(id => uiById.get(id)).filter(Boolean); }
      return _ssVal;
    }
    const a = [...allSongs];""")
rep("""  function groupAlbums() {
    const map = new Map();""", """  let _gaV = -1, _gaVal = null, _gpV = -1, _gpVal = null, _anV = -1, _anVal = null;
  function groupAlbums() {
    if (_gaV === songsVer && _gaVal) return _gaVal;
    const map = new Map();""")
rep("""      map.get(s.album).songs.push(s);
    });
    return [...map.values()];""", """      map.get(s.album).songs.push(s);
    });
    _gaV = songsVer; return (_gaVal = [...map.values()]);""")
rep("""  function groupArtists() {
    const map = new Map();""", """  function groupArtists() {
    if (_gpV === songsVer && _gpVal) return _gpVal;
    const map = new Map();""")
rep("""a.songs.push(s); a.albums.add(s.album);
    });
    return [...map.values()];""", """a.songs.push(s); a.albums.add(s.album);
    });
    _gpV = songsVer; return (_gpVal = [...map.values()]);""")
rep("""  function allArtistNames() {
    const map = new Map();""", """  function allArtistNames() {
    if (_anV === songsVer && _anVal) return _anVal;
    const map = new Map();""")
rep("    return [...map.values()].sort((a, b) => a.name.localeCompare(b.name));\n  }", "    _anV = songsVer; return (_anVal = [...map.values()].sort((a, b) => a.name.localeCompare(b.name)));\n  }")
rep("""  function artistsOf(s) {                       /* artists + lyricist + music director, so tapping any name can filter by that person */
    const out = artistsOnly(s),""", """  function artistsOf(s) {                       /* artists + lyricist + music director, so tapping any name can filter by that person */
    if (s._an) return s._an;
    const out = artistsOnly(s),""")
rep("    splitNames(s.lyricist).forEach(add); splitNames(s.musicDirector).forEach(add);\n    return out;", "    splitNames(s.lyricist).forEach(add); splitNames(s.musicDirector).forEach(add);\n    s._an = out;\n    return out;")
