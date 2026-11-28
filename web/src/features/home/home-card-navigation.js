  /* ===== step 76: Home cards open their playlist page; swipe / back returns to Home =====
     Double tap on the Favorites / Most Played card on Home opens that playlist's sub page (Playlists tab, view.playlist = 'fav' | 'most').
     window.__fromHome remembers where it came from: closing the page (swipe right, the back button in the page, the phone back button) goes
     back to Home instead of the Playlists list. Any other way of leaving (nav menu, tabs) forgets it, so the page then behaves as usual. */
  window.__fromHome = false;
  function homeOpenPlaylist(k) {
    window.__fromHome = true;
    view.playlist = k;
    renderTab(1);
    const pc = document.querySelector('.page[data-page="1"]'); if (pc) pc.scrollTop = 0;
    updateUI(1, true);
    staggerIn(1);
  }
  const openViewBase = openView;
  openView = function (kind, val) {
    if (kind === 'playlist' && val == null && window.__fromHome && currentPage === 1) {
      window.__fromHome = false;
      const pc = document.querySelector('.page[data-page="1"]');
      if (pc) pc.style.visibility = 'hidden';                    /* the Playlists list is not shown while the page slides away to Home */
      view.playlist = null; renderTab(1);
      updateUI(0, true); buzz(6);
      setTimeout(() => { if (pc) pc.style.visibility = ''; }, 460);
      return;
    }
    return openViewBase.apply(this, arguments);
  };
  const updateUIBase = updateUI;
  updateUI = function (i) { if (i !== 1 && window.__fromHome) window.__fromHome = false; return updateUIBase.apply(this, arguments); };
