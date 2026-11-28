# 8 ── home: native empty / scanning states
old_empty = s[s.index("      if (NATIVE) {\n        const denied = nativeState === 'denied'"):s.index("      el.innerHTML = `<div class=\"empty\"><h2>No songs yet</h2>")]
new_empty = """      if (NATIVE) {
        if (nativeState === 'loading') { el.innerHTML = ''; return; }
        const denied = nativeState === 'denied', err = nativeState === 'error', scanning = nativeState === 'scanning';
        const btn = (id, label, primary) => `<button class="btn-pill${primary ? ' primary' : ''}" id="${id}" type="button" style="display:inline-flex;flex:none;padding:.8rem 1.4rem;margin:.25rem">${label}</button>`;
        el.innerHTML = `<div class="empty"><h2>${denied ? 'Music access needed' : scanning ? 'Scanning your music…' : err ? 'Could not read music' : 'No music found'}</h2>
          <p>${denied ? 'Allow “Music and audio” for Aura Music (phone Settings › Apps › Aura Music › Permissions), then tap Retry.' : scanning ? escapeHtml(scanNote || 'This only takes a moment the first time.') : libStore ? 'Add songs or a whole folder, or copy music onto your phone and rescan.' : 'Copy songs onto your phone, then tap Retry.'}</p>
          ${scanning ? '' : `<p style="margin-top:1rem">${libStore && !denied ? btn('emptyAddFiles', 'Add songs', true) + btn('emptyAddFolder', 'Add folder', false) : ''}${btn('nativeRetry', libStore && !denied ? 'Rescan' : 'Retry', !(libStore && !denied))}</p>`}</div>`;
        const retry = $('nativeRetry'); if (retry) retry.addEventListener('click', () => { if (libStore && !denied) runScan('full', true); else location.reload(); });
        const af = $('emptyAddFiles'); if (af) af.addEventListener('click', addSongsFlow);
        const ad = $('emptyAddFolder'); if (ad) ad.addEventListener('click', addFolderFlow);
        return;
      }
"""
s = s.replace(old_empty, new_empty)
