# 9 ── album detail: remove / delete (native engine only)
rep("meta: `${plural(sel.songs.length, 'song')} · ${totalMin(sel.songs)}`, songs: sel.songs, numbered: true });",
    "meta: `${plural(sel.songs.length, 'song')} · ${totalMin(sel.songs)}`, songs: sel.songs, numbered: true,\n        extra: libStore ? `<button class=\"btn-pill icon danger\" id=\"albManage\" type=\"button\" aria-label=\"Remove album\">${ICON.trash}</button>` : '',\n        bindExtra: root => { const b = root.querySelector('#albManage'); if (b) b.onclick = () => openAlbumManage(sel); } });")
