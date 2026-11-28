# docs/APP-TOUR.md — full yo app tour: every page, every gesture, and what the tour still lacks

Source: read from the code of this kit (`web/index.html` + `web/src/*`). Nothing here was tested on a phone.
Page order: **Home, Playlists, Albums, Artists, Settings** (swipe loops). Tour code: `features/tour/gesture-tour.js` (`YoTour`).

---

## 1. Whole-app gestures (work on every page)

| Gesture | Where | Result |
|---|---|---|
| Swipe left / right | any main page | next / previous page (Home, Playlists, Albums, Artists, Settings, loops). Blocked while a sub page (album, artist, playlist, person) is open: swipe right goes back instead |
| Hold the round nav button, slide, release | bottom right (shows when a song is loaded) | fan of pages, release on one to open it |
| Double-tap the round nav button | bottom right | Settings |
| Tap the round nav button | bottom right | next page |
| Hold a track row | any song list | select mode: top bar with ✕ + count, Add to playlist, Add to queue; tap rows to select; ✕ cancels. Leaving the page, opening the player or the queue ends it |
| Tap a track row | any song list | play it, opens the full player |
| ⋮ on a row | any song list | menu: Play next, Add to queue, Add to playlist, Details, Go to album, Go to artist, Remove / Delete |
| Phone back button | everywhere | closes the top-most thing: sheet, side page, search, sub page, then goes to Home, then minimizes |

## 2. Page by page

### Home
- Greeting, now-playing card, **Play all**, **All songs** list (sort pill "Library order").
- Search: the round search button opens the inline search that filters the Home list.
- Row: tap = play, hold = select, ⋮ = menu.

### Playlists
- **New playlist** button; list of playlist cards (Favorites included).
- **New playlist** button creates one.
- Tap a card = playlist page (hero card with Play / Queue this, search inside, swipe right = back). Rename / Delete in the playlist menu. Row ⋮ has "Remove from playlist".

### Albums
- Album cards only (the Album / Single round button was removed; singles have no tab now). Long-press an album = "Move to" Album / Single.
- Tap an album = album page (tracks, Play this / Queue this, manage / remove, swipe right = back).

### Artists
- Artist list (the role round button was removed).
- Round search button = search popup.
- Tap an artist / name = person page (tabs by role, search, swipe right = back).

### Settings
- Search settings box. Sections: **Appearance** (Animated covers, Lyrics side page), **Playback**, **Sleep timer** (options side page), **Player & queue**, **Library** (Rescan, Trash, Folders), **Storage** (tracks + total size, Clear cache), **Danger zone** (Reset all).
- Side pages (Lyrics, Sleep options): back arrow, phone back, or swipe right.
- Gesture guide row starts the tour.

## 3. Full player

| Gesture | Result |
|---|---|
| Swipe down | minimize to the mini bar |
| Swipe up | open the queue |
| Swipe right / left on the cover | next / previous track |
| Double-tap the cover | Track details |
| Hold the lyrics ~1.3 s | lyrics full screen; swipe sideways leaves it |
| Round buttons | volume (system volume, hold-and-slide style), cover / lyrics toggle, sleep timer, add, loop, -10 s, +10 s |
| Hold the sleep button, slide, release | sleep timer fan: end of this / next track, minutes, custom |
| Drag the seek bar | seek (tall thumb); times under it |
| Previous / Next (tall rounded buttons) | change track |

## 4. Queue

| Gesture | Result |
|---|---|
| Open | playing song pinned on top (art, title, progress, play / pause, next); list starts at the next song |
| Pinned row: swipe right / left, double-tap | next / previous track, play / pause |
| Swipe a row sideways | remove it (never the playing song: it resists + toast) |
| Drag ≡ | reorder |
| Pull the list up at the end | "Save queue to playlist" button (hides again when you scroll back) |
| Search button next to the down arrow | search to add songs |
| Swipe the header down / ↓ arrow | close |
| Hold a row | select mode |

## 5. Mini bar

| Gesture | Result |
|---|---|
| Swipe up | expand the player |
| Swipe right / left | next / previous track |
| Double-tap | play / pause |
| Round nav button beside it | see section 1 |

---

## 6. What the tour covers today (34 gesture steps + intro + finish)

Topics (the intro card lets you run all, or just one): **Pages, Player, Queue, Library**.

**Pages**
1. Swipe between pages
2. Hold the round button, then slide
3. Double-tap the round button

**Player**
4. Tap a song to play it
5. Swipe down to minimize
6. Swipe up on the mini bar
7. Swipe sideways to change track
8. Double-tap the cover for details
9. Drag the seek bar
10. Volume button (info only)
11. Hold the lyrics for full screen
12. Hold the sleep button, then slide
13. Mini bar: swipe sideways
14. Mini bar: double-tap

**Queue**
15. Swipe up for the queue
16. The pinned row (swipe / double-tap)
17. Swipe a row to remove it
18. Drag the handle to reorder
19. Pull up to save the queue
20. Swipe the header down to close

**Library**
21. Hold a song to select
22. Select two more songs
23. Add them to a playlist or the queue
24. The ⋮ row menu
25. Playlists: new playlist (tap the button)
26. Playlists: open one
27. Swipe right to go back (playlist)
28. Albums: hold one to move it
29. Albums: open one
30. Swipe right to go back (album)
31. Artists: open a person
32. Swipe right to go back (person)
33. Settings: open a side page
34. Swipe right to go back (settings side page)

Extras built in: steps whose screen is empty are skipped with a toast (no playlists, no real albums, fewer than 2 / 3 songs); the end card has **Quick list** and **Choose a topic**; the tour is offered once on first launch (`settings.tourOffered`, `settings.tourDone`).

**Removed from the app on request:** two-finger swipe (top search bar) and the song filter in the top search bar.

**Back (step 55):** pull / swipe down on Home, Albums and Artists = search bar above the mini player (✕ above the nav button); pull down on Playlists = New playlist; round filter button above the nav button on Albums (Album / Single) and Artists (All / Singer / Lyricist / Music director): hold, slide, release to pick, tap = next. The tour has no steps for these yet.

## 7. What is still open

1. **Test every step with a finger on a phone** (item 18 of the old list). Likeliest to need tuning: sleep hold-and-slide, drag-reorder, queue pull-up save, seek bar, mini-bar double-tap. Tell me the step number if one does not tick.
2. Volume step has no detection (state is not exposed); it is "Next" only.
3. Not covered yet: select-mode actions on other pages, the Library page row menu variants (Remove / Delete), Albums "Remove album", Queue search button, Artists search popup.

## 8. How to add a step (for the assistant)

Edit `features/tour/gesture-tour.js`, array `S`. A step is
`{ t: title, d: text, need: true (needs a song), tg: () => element, g: { k: 'swipe'|'slide'|'tap'|'dtap'|'hold', dx, dy },
setup(st) { put the app in the right screen }, check(st) { true when the gesture really happened }, leave() { clean up } }`.
Then regenerate: `python3 web/build.py`, syntax-check, update `docs/WEB-ROUTE-GUIDE.md` (step 49 line).

## Tour update (this kit)
- Hand-aware: the round-button and mini-bar steps follow Left-/Right-handed (side, slide direction, swipe direction).
- New steps: Artists filter button (hold + slide, follows the Filter button setting) and Albums filter button.
- The five "Swipe right to go back" steps now have their own titles (Playlist / Album / Artist / Settings).
- Skipped steps are noted on the tour card (the app's toast is disabled, so the old note never showed).
- The phone back button ends a running tour first. Quick list includes the filter button and follows the Hand setting.
