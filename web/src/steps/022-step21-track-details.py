# 21 ── track details: Singer(s), tappable names with a role, clean lyrics preview, Show lyrics always visible
rep("const people = (ic, label, str) => {", "const people = (ic, label, str, role) => {")
rep(r"""data-p="${escapeHtml(akey(n))}">""", r"""data-p="${escapeHtml(akey(n))}" data-role="${role || ''}">""")
rep("    const names = artistsOnly(s);\n    const rows = [", "    const names = artistsOnly(s);\n    const yr = (String(s.year || '').match(/\\d{4}/) || [''])[0];\n    const rows = [")
rep("people('director', 'Music director', s.musicDirector),", "people('director', 'Music director', s.musicDirector, 'music'),")
rep("people('artist', names.length > 1 ? 'Artists' : 'Artist', names.join(', ') || s.artist),", "people('artist', names.length > 1 ? 'Singers' : 'Singer', names.join(', ') || s.artist, 'singer'),")
rep("row('year', 'Year', s.year ? escapeHtml(s.year) : 'Unknown', !s.year),", "row('year', 'Year', yr || 'Unknown', !yr),")
rep("people('pen', 'Lyricist', s.lyricist)", "people('pen', 'Lyricist', s.lyricist, 'lyricist')")
a = s.index("    const lyrLines = lyr.join("); b = s.index("    openSheet(\n      `<div style=\"min-width:0\"><h3 id=\"sheetTitle\">Track details</h3></div>`,")
s = s[:a] + r"""    const lyrBlock = '';                              /* no lyric card in track details */
""" + s[b:]
rep("          else applyArtistFilter(b.dataset.p);\n        }));", "          else applyArtistFilter(b.dataset.p, b.dataset.role);\n        }));")
a = s.index("        const lb = body.querySelector('.tinfo-lyr button');"); b = s.index("  function goToArtist(s) {")
s = s[:a] + r"""      });
  }
  function showLyricsFor(s) {                       /* not playing: play it first, then open the lyric card */
    const showIt = () => { if (!mediaCard.classList.contains('show-lyrics')) $('roundToggle').click(); };
    if (playlist[idx] !== s) {
      if (s.missing) { showToast('This file is missing from your phone'); return; }
      playSong(s); setTimeout(showIt, 560);
    } else if (playerOverlay.classList.contains('open')) setTimeout(showIt, 200);
    else { openPlayer(); setTimeout(showIt, 520); }
  }
""" + s[b:]
