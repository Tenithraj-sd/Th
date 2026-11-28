# 91/92 ── Track details > Edit tags (Save WRITES THE REAL FILE TAGS via plugin writeTags / Kotlin TagWriter; name suggestions while typing) (features/trackinfo/track-tag-edit.js / .css): Title, Singer(s), Album, Year, Music director, Lyricist.
#        Every box has a clear (x), "Clear all" empties every box, "Reset to file" removes the edits. A cleared box is saved as a real empty value
#        (text = zero-width sentinel that Kotlin maps to "", year = 0). Saved in yo only, the music file is never changed.
rep("  function showLyricsFor(s) {", read('features/trackinfo/track-tag-edit.js') + "  function showLyricsFor(s) {")
rep("        ${lyrBlock}\n      </div>`,", "        ${lyrBlock}\n        ${libStore && s._t ? `<button class=\"sheet-action te-open\" data-edit type=\"button\">${ICON.note}<span>Edit tags</span></button>` : ''}\n      </div>`,")
rep("      body => {\n        body.querySelectorAll('.tlink').forEach(", "      body => {\n        const _eb = body.querySelector('[data-edit]'); if (_eb) _eb.addEventListener('click', () => { buzz(8); openTagEdit(s); });\n        body.querySelectorAll('.tlink').forEach(")
rep("</head>", "<style id=\"yo-y91-css\">\n" + read('features/trackinfo/track-tag-edit.css') + "</style>\n</head>")
