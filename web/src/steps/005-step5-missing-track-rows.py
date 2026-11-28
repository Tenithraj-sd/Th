# 5 ── rows: missing state
rep("<div class=\"song-item${cur ? ' current' : ''}\" data-id", "<div class=\"song-item${cur ? ' current' : ''}${s.missing ? ' missing' : ''}\" data-id")
rep("<div class=\"song-sub\">${escapeHtml(s.artist)} · ${escapeHtml(s.album)}</div>", "<div class=\"song-sub\">${escapeHtml(s.artist)} · ${escapeHtml(s.album)}${s.missing ? ' · File missing' : ''}</div>")
rep("class=\"queue-item${isCurrent ? ' active' : ''}\"", "class=\"queue-item${isCurrent ? ' active' : ''}${song.missing ? ' missing' : ''}\"")

# 5b ── findings fixed after A1-A9 (PROMPT.md A17): no redundant save at boot, correct toast for an all-missing "Queue all"
rep("    store.settings.light = !!light; persistSoon();", "    if (store.settings.light !== !!light) { store.settings.light = !!light; persistSoon(); }   /* boot applies the saved theme: that is not a change to save */")
