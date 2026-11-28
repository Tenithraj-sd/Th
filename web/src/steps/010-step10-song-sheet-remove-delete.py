# 10 ── song sheet: remove from library / delete from phone
rep("    if (plId) acts.push({ k: 'remove', t: 'Remove from playlist', danger: true,",
    "    if (libStore) { acts.push({ k: 'hide', t: 'Remove from library', danger: true, i: ICON.trash }); acts.push({ k: 'delfile', t: 'Delete from phone…', danger: true, i: ICON.trash }); }\n    if (plId) acts.push({ k: 'remove', t: 'Remove from playlist', danger: true,")
rep("    else if (k === 'artist') { goToArtist(s); }\n", "    else if (k === 'artist') { goToArtist(s); }\n    else if (k === 'hide') confirmRemoveSongs([s], '“' + s.title + '”');\n    else if (k === 'delfile') confirmDeleteFiles([s], '“' + s.title + '”');\n")
rep("const lyr = (s.lyrics || []).filter(l => l && l !== 'No lyrics available for this track.');", "const lyr = s.lyricsKind ? [s.lyricsKind] : (s.lyrics || []).filter(l => l && l !== 'No lyrics available for this track.');")
