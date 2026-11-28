  /* ===== step 74: Settings > Data & reset > "Reset most-listened data" ===== */
  function resetMostData() {
    confirmSheet('Reset most-listened data?', 'Play counts, listening time, the statistics chart and the Most Played list are cleared. Favorites, playlists and the resume cache stay.', 'Reset', () => {
      store.history = {}; store.daily = {}; persistNow(); renderSettings(); renderHome(); renderPlaylist(); showToast('Most-listened data reset');
    });
  }
