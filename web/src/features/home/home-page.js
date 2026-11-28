  /* ===== step 73: Home redesign =====
     Greeting with the user's name (settings.userName, default "Tenith"), two "Play now" cards (Favorites, Most Played), then "All songs" with the
     filter buttons Most listened / A-Z / Shuffle (settings.homeFilter). The hero card ("Continue listening"), "Play all" and the "Listening" box are
     no longer drawn on Home; history counting (step 70) and the recovery cache (steps 71 / 72) keep running. */
  const HM_FILTERS = [['az', 'A\u2013Z'], ['shuffle', 'Shuffle']];          /* "Most listened" removed in step 76 (Most Played has its own card) */
  const HM = { ids: null, n: -1 };
  const homeName = () => String((store.settings && store.settings.userName) || '').trim() || 'Tenith';
  function homeGreet() {
    const h = new Date().getHours(), n = escapeHtml(homeName());
    if (h >= 5 && h < 12) return 'Good morning, ' + n;
    if (h >= 12 && h < 17) return 'Good afternoon, ' + n;
    if (h >= 17 && h < 22) return 'Good evening, ' + n;
    return 'Hey ' + n;                                   /* late night / small hours: a plain "Hey" fits better than "Good night" */
  }
  const homeFilter = () => { const f = store.settings && store.settings.homeFilter; return f === 'shuffle' ? f : 'az'; };      /* an old saved 'most' becomes A\u2013Z */
  let _haKey = '', _haVal = null;
  function homeAZ() {                                   /* title order, cached per library version (no 5,000-row localeCompare per render) */
    if (libStore) {
      const key = libStore.ver + ':' + songsVer;
      if (_haKey !== key) { _haKey = key; _haVal = libStore.sortedIds('title').map(id => uiById.get(id)).filter(Boolean); }
      return _haVal;
    }
    return [...allSongs].sort((x, y) => String(x.title).localeCompare(String(y.title)));
  }
  function homeShuffleIds(force) {                      /* the shuffled order stays the same until the Shuffle button is pressed again */
    if (force || !HM.ids || HM.n !== allSongs.length) {
      const a = allSongs.map(s => s.id);
      for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
      HM.ids = a; HM.n = allSongs.length;
    }
    return HM.ids;
  }
  function homeOrder() {
    const f = homeFilter();
    if (f === 'shuffle') return homeShuffleIds(false).map(byId).filter(Boolean);
    const az = homeAZ();
    if (f === 'az') return az;
    return az;
  }
  function homeCardsHTML() {
    const nf = favSongs().length, nm = mostSongs().length;
    const card = (k, icon, name, n) => `<button class="hm-card" data-hm-play="${k}" type="button" aria-label="Play now: ${name}">
      <span class="hm-ico">${icon}</span>
      <span class="hm-txt"><span class="hm-k">Play now</span><span class="hm-n">${name}</span><span class="hm-m">${plural(n, 'song')}</span></span></button>`;
    return `<div class="hm-cards">${card('fav', ICON_STAR, 'Favorites', nf)}${card('most', MOST_ICON, 'Most Played', nm)}</div>`;
  }
  function homeFiltersHTML() {
    const f = homeFilter();
    return `<div class="hm-filters" role="group" aria-label="Sort all songs">` + HM_FILTERS.map(([k, l]) => `<button class="hm-chip${f === k ? ' on' : ''}" data-hm-f="${k}" type="button" aria-pressed="${f === k}">${l}</button>`).join('') + `</div>`;
  }
  function homeBind(el) {
    el.querySelectorAll('[data-hm-play]').forEach(b => {          /* single tap = Play now, double tap = open that playlist's page (swipe back returns Home) */
      let timer = null;
      b.onclick = () => {
        const k = b.dataset.hmPlay;
        if (timer) { clearTimeout(timer); timer = null; buzz(12); homeOpenPlaylist(k); return; }
        timer = setTimeout(() => {
          timer = null;
          const fav = k === 'fav', list = fav ? favSongs() : mostSongs();
          if (!list.length) { showToast(fav ? 'No favorites yet' : 'Play some music first. Most Played fills itself.'); return; }
          playCollection(list, false);
        }, 280);
      };
    });
    el.querySelectorAll('[data-hm-f]').forEach(b => b.onclick = () => {
      const f = b.dataset.hmF;
      if (f === 'shuffle') homeShuffleIds(true);
      store.settings.homeFilter = f; persistSoon(); renderHome(); buzz(6);
    });
  }
