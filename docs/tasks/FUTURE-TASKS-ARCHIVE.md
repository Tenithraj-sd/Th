# docs/tasks/FUTURE-TASKS-ARCHIVE.md — task prompt for the next rounds (items 4, 5, 6 of the request list)

Paste this file (plus the kit zip) into an AI assistant. Do the tasks **one at a time, in this order: 6 -> 5 -> 4** (5 and the Home integration need the listening history of 6; 4 is independent).
Rules are the same as always: read `docs/ABOUT.md`, `docs/WEB-ROUTE-GUIDE.md`, `docs/WEB-RULES.md`; never hand-edit `web/index.html`; add a **new last step** (step 70, 71, 72 ...) to `web/src/steps/` with its code in a new `web/src/*.js` / `*.css` file (same pattern as step 69: `features/playlists/playlist-search-add.js`, `features/player/player-buttons.css + features/playlists/playlist-search-add.css`); regenerate; `node --check` every inline script; update `docs/WEB-ROUTE-GUIDE.md`, `docs/WEB-RULES.md`, `docs/PENDING-TASKS.md`; return a checkpoint zip. Do not invent `LocalMusic` plugin methods; new data goes into the user data (`store.*`), which is saved as a whole.

## What the code already gives you (found while reading it)

- **Persistence**: `store` = `{favorites, playlists, recents, albumKind, settings}`. `userPayload()` saves the WHOLE `store` (plugin `user.json` + `data.db` extra keys + localStorage). To add a new top-level key (`history`, `recovery`): initialise it in `const store = {...}`, add it to `KNOWN_USER_KEYS`, load it in `mergeState(o)`. Saving: `persistSoon()` (400 ms) or `persistNow()` (immediate; also runs on `visibilitychange` / `pagehide` / `blur`).
- **Playback hooks** (all inside the main IIFE, search the built `index.html`): `loadSong(i, autoplay)` (track changes), `startPlayback()` (calls `noteRecent(song)`), `pausePlayback()`, `onEnded()`, `audio` events `timeupdate` / `ended` / `error`, `seekTo(t)`, globals `currentTime`, `duration`, `isPlaying`, `playlist[idx]` (the current UI song object: `id, title, artist, album, musicDirector, lyricist, duration, src, art`).
- **Existing play counters**: `libStore.notePlayed(id)` (Kotlin side `playCount` / `lastPlayed`, used by the sort `played` in `engine/library-store.js`). It has no duration, artist snapshot or history, so the JS side needs its own record.
- **Pages / lists**: Playlists page is `renderPlaylist()` (cards: `favCardHTML()` then `store.playlists`), a playlist page is `renderDetail(el, {... songs, plId ...})`. Home is `renderHome()`; its sort pill uses `SORTS` / `SORT_LABELS`, filters use `window.__homeQ`. Song rows: `songRowsHTML(songs, o)`.
- **Step 69** (done): `renderPlaylist` is wrapped (`renderPlaylist0`) so every playlist page gets the "Search & Add Tracks" button. Reuse that wrapper pattern for a Most Played page.

## Task 6 — Listening history and statistics — **DONE in step 70 (built, untested; use `hlRecs()` / `store.history`)**

Goal: a listening activity tracker that every other feature reads.
- Store `store.history = { [trackId]: { id, title, artist, musicDirector, album, count, totalSec, last } }` (title / artist / composer / album are snapshots so the record survives a rescan; `last` = ms timestamp; keep a cap, e.g. drop the oldest records beyond 5,000).
- Counting rule (write it down in docs/WEB-ROUTE-GUIDE.md): a play counts when the track has played >= 30 s or >= 50 % of its length (whichever is smaller); `totalSec` is the real listened time (sum of `timeupdate` deltas while `isPlaying`, ignoring seeks, flushed on pause / track change / `pagehide`); `last` set when it counts. Skips under the threshold do not count.
- UI: Home gets a "Listening" section (history + filters) — chips / sort pill with: Most played, Recently played, Least played (of tracks with count > 0), Total listening time, Artist, Music director. Artist / Music director = grouped view (name, plays, total time; tap = that person's songs). Each row shows count + total time + last played date/time.
- "Clear listening history" in Settings (`clearHistory` action already exists for `store.recents`) must also clear `store.history`.
- Verify with a headless browser: fake `audio.currentTime` / events or use the sim mode (`simMode`) with the demo songs.

## Task 5 — Most Played playlist — **DONE in step 71 (built, untested)**

- A pinned, automatic "Most Played" card on the Playlists page (next to the Favorites card: `favCardHTML`), page built with `renderDetail` + `plId: 'most'`.
- Content = `store.history` sorted by `count` desc (tie: `totalSec`, then `last`), only tracks still in the library (`byId`), top 50 (state the number in docs/WEB-ROUTE-GUIDE.md), recomputed on every render (updates by itself as the history changes).
- Tap a row = play (`playCollection(songs, false, s)`), Play this / Queue this work. No "Search & Add Tracks" button and no add / remove (it is automatic): skip it in `plAddInject` (it only runs when `view.playlist` is a user playlist or `'fav'`, so check `renderPlaylist` handles `view.playlist === 'most'` before the user-playlist branch).
- Do not put it in `store.playlists` (it is computed, never saved).

## Task 4 — Uncompleted track recovery cache — **DONE in step 71 (built, untested)**

- Store `store.recovery = [{ id, title, artist, album, pos, dur, t }]` (max 15, newest first, `t` = ms when saved). Add to `KNOWN_USER_KEYS` + `mergeState`; drop entries older than 7 days on load and every time the list is touched (`Date.now() - t > 7*864e5`); also drop entries whose track no longer exists.
- Save the position: every ~5 s while playing (cheap `persistSoon`), and immediately (`persistNow`) on `pause`, track change before the end, `visibilitychange: hidden`, `pagehide`. A track that ended normally (`onEnded`) or reached >= 95 % is removed from the cache. Position < 5 s is not worth caching.
- Interruption cases to cover: app killed (the last 5 s write), phone shut down (same; the cache is on disk), app closed while playing, playback stopped before the end (a track change by the user also counts as "unfinished" when position is between 5 s and 95 %).
- On next launch: toast / card "Resume <title> from m:ss" and an entry point that stays: a "Continue listening" row on Home (list of the cached tracks, newest first, tap = `loadSong` + seek to `pos` + play) with a swipe / ✕ to dismiss one entry. Seeking before metadata is loaded: set `audio.currentTime` in a one-shot `loadedmetadata` handler.
- Settings > Playback: a "Clear recovery cache" row is nice to have.
- Test: simulate `pagehide` mid-track in the headless browser, reload, check the entry and the resume position.

## Output you must return each time

Checkpoint zip `yo-kit.zip` (`yo/` at the top, same layout) with the regenerated `web/index.html`, the new patch files, updated `docs/WEB-ROUTE-GUIDE.md`, `docs/WEB-RULES.md`, `docs/PENDING-TASKS.md`, this file (mark finished tasks as DONE), and the exact commands you ran + what you could NOT test (phone, WebView, real touch).
