# 73 ── Home redesign (y73.js / y73.css): greeting with the user's name, two "Play now" cards (Favorites, Most Played), "All songs" with the filters
#        Most listened / A-Z / Shuffle. Removes the hero card ("Continue listening"), "Play all" and the "Listening" box from renderHome.
rep("""      ${hs ? '' : `<div class="home-head"><h1>${greeting()}</h1><p>${plural(allSongs.length, 'song')} in your library</p></div>`}
      ${cur && !hs ? `
        <div class="hero" id="heroCard" style="--art:url('${cur.art}')">
          <div class="hero-text">
            <div class="hero-kicker">${isPlaying ? 'Now playing' : 'Continue listening'}</div>
            <div class="hero-title ellipsis">${escapeHtml(cur.title)}</div>
            <div class="hero-sub ellipsis">${escapeHtml(cur.artist)}</div>
          </div>
          <button class="hero-play" id="heroPlay" type="button" aria-label="${isPlaying ? 'Pause' : 'Play'}">${isPlaying ? ICON.pause : ICON.play}</button>
        </div>` : ''}
      ${hs ? '' : `<div class="action-row">
        <button class="btn-pill primary" data-act="playall" type="button">${ICON.play}Play all</button>
      </div>`}
      ${hs ? '' : histHomeHTML()}
      <div class="section-head"><h2>${hq ? plural(songs.length, 'result') : 'All songs'}</h2><button class="sort-pill" data-act="sort" type="button">${SORT_LABELS[store.settings.sort] || SORT_LABELS.default}</button></div>
""", """      ${hs ? '' : `<div class="home-head"><h1>${homeGreet()}</h1></div>`}
      ${hs ? '' : homeCardsHTML()}
      <div class="section-head hm-head"><h2>${hq ? plural(songs.length, 'result') : 'All songs'}</h2></div>
      ${hs ? '' : homeFiltersHTML()}
""")
rep("""    let songs = sortedSongs();
    if (hq) {""", """    let songs = homeOrder();
    if (hq) {""")
rep("""    if (cur && !hs) {
      $('heroCard').addEventListener('click', e => { if (e.target.closest('#heroPlay')) return; openPlayer(); });
      $('heroPlay').addEventListener('click', e => { e.stopPropagation(); togglePlay(); });
    }
    { const pa = el.querySelector('[data-act="playall"]'); if (pa) pa.onclick = () => playCollection(songs, false); }
    el.querySelector('[data-act="sort"]').onclick = () => {
      store.settings.sort = SORTS[(SORTS.indexOf(store.settings.sort) + 1) % SORTS.length];
      persistSoon(); renderHome(); buzz(6);
    };
    bindSongs(el, s => playSong(s));
    mountVirtualLists(el);
    histHomeBind(el);
  }
""", """    homeBind(el);
    bindSongs(el, s => playSong(s));
    mountVirtualLists(el);
  }
""")
rep("  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */", read('features/home/home-page.js') + "\n  /* ----- SETTINGS ----- */\n  /* ----- settings helpers ----- */")
rep("</head>", "<style id=\"yo-y73-css\">\n" + read('features/home/home-page.css') + "</style>\n</head>")
