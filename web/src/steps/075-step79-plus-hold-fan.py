# 79 ── player "+" button: hold and slide to pick (features/player/plus-hold-fan.js). Same look as the Mid filter button on Artists (initHoldFan, line mode,
#        52 px round-square options). Options: Search to add / Add to playlist / Album next (the playing track's album goes next in the queue).
#        Tap and double tap keep working; a hold or slide never also fires the tap.
rep("  function queueRowHTML(song, i) {", read('features/player/plus-hold-fan.js') + "\n  function queueRowHTML(song, i) {")
rep('aria-label="Search to add to the queue (double tap: add to playlist)" title="Tap: search to add · Double tap: add to playlist"',
    'aria-label="Add: search to add (tap), add to playlist (double tap), more options (hold and slide)" title="Tap: search to add · Double tap: add to playlist · Hold: more"')
