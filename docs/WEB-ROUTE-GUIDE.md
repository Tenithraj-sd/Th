# WEB-ROUTE-GUIDE: where everything is in `web/` (yo)

Read this first. It says **which file holds what** and **where to edit for a given change**. The working rules for an AI assistant are in `docs/WEB-RULES.md`.
Paths without a prefix are relative to `web/src/`.

## 1. The one rule

`web/index.html` is **generated**. Never hand-edit it.

```
python3 web/build.py            # regenerate index.html + syntax-check every inline script (needs node)
python3 web/build.py --no-check # regenerate only
```

Edit a source file below, run the command, test, then rebuild the APK with `./build-apk.sh`.

## 2. Folder map

```
web/
├── index.html                     BUILT output (what the APK loads). Regenerated, never edited
├── build.py                       the build: base page + every step in file-name order -> index.html (+ syntax check)
└── src/
    ├── base/
    │   └── index.original.html    the user's own page WITHOUT the library patch (the only hand-written page)
    ├── engine/                    the library engine, JS side
    │   ├── library-store.js       tracks, sorting, search matcher, albums / artists (inlined by step 1)
    │   ├── library-bridge.js      every LocalMusic plugin call and event (replaces loadNativeLibrary)
    │   └── library-ui.js          virtual lists, row builder, remove / trash / folders / integrity UI
    ├── features/                  one folder per feature: its JS and CSS side by side
    │   ├── system/                system-volume.js (phone volume + haptics), media-notification.js (lock-screen player)
    │   ├── motion/                motion.js (mini player <-> player <-> queue transitions, queue shuffle)
    │   ├── tour/                  gesture-tour.js (practical gesture tour)
    │   ├── settings/              settings-pages.js (main page + side pages), reset-most-listened.js
    │   ├── queue/                 queue-search-bar.js, queue-search-content.js, queue-playlist-page.js
    │   ├── player/                player-buttons.css (stable rounded squares), player-button-row.css (the main button row)
    │   ├── playlists/             playlist-search-add.js / .css (Search & Add Tracks)
    │   ├── history/               listening-history.js / .css (counting), listening-statistics.js / .css (chart screen)
    │   ├── home/                  home-page.js / .css (greeting, cards, filters), home-card-navigation.js, home-az-scrubber.js / .css (A-Z scroll bar)
    │   └── recovery/              most-played-and-recovery.js / .css, resume-popup.js / .css, resume-cache-settings.js / .css
    └── steps/                     one Python file per step, run in file-name order (see 4)
```

## 3. Which file for which change

| I want to change… | Edit | Notes |
|---|---|---|
| Anything in the user's own page (markup, base CSS, base JS) | `base/index.original.html` | Then fix any anchor in `steps/` that stopped matching |
| A feature / new UI / new setting | a **new last step**: `steps/075-step78-<name>.py` + its JS / CSS in `features/<feature>/` | Steps run in file-name order. The step reads its files with `read('features/<feature>/<file>')` |
| Rows in lists, virtual lists, remove / trash / folders UI | `engine/library-ui.js` | `songRowsHTML(songs, {numbered|home})`, `rowOpts`, `mountVList` |
| Anything that calls the Kotlin plugin (open, scan, edit, lyrics, art…) | `engine/library-bridge.js` | Only the contract methods listed in `docs/WEB-RULES.md` exist |
| Library data, sorting, search matcher, albums / artists | `engine/library-store.js` | UI side calls `searchSongs(q, limit)` |
| System volume / haptics | `features/system/system-volume.js` | `buzz()`, `sysVol` |
| Lock-screen / notification player | `features/system/media-notification.js` | No-op on the web |
| Player button row (sizes, colours) | `features/player/player-button-row.css` | Variables `--pb`, `--pk-w`, `--pk-h`, `--pp`; Play / Pause colour is the last rule |
| Home page | `features/home/home-page.js` + `.css` | Greeting, Play now cards, A-Z / Shuffle filters |
| Home A-Z scroll bar | `features/home/home-az-scrubber.js` + `.css` | `AZ_TOP` / `AZ_BOT` = track insets, `--az-accent` = bubble colour, `azKey()` = letter rule (non A-Z = `#`) |
| Listening history / statistics / Most Played | `features/history/*`, `features/recovery/most-played-and-recovery.js` | `store.history`, `store.daily` |
| Settings pages / rows | `features/settings/settings-pages.js` | Row registry `SETREG`, side pages `SIDE_TITLES` |
| Theme | **dark only** (`steps/045-step46-dark-only.py`); do not re-add a light toggle unless asked | |
| Colours / theme tokens (dark page bg #3b3636, dark player bg #242424) | the `yo-theme-css` block inside `steps/032-step30-tag-edit-screen.py` (later adjusted by `steps/034-step99-raw-colours-to-tokens.py`) (search `dark theme:`) | The old `theme.css` reference copy was removed: it was out of date |

## 4. Step file index (run order = file order)

Step numbers repeat in places (13, 21, 30): the **file number** (first three digits) is the run order. Every step starts with a comment that explains it.

| File (`web/src/steps/`) | Step | What it does (first line of the file) |
|---|---|---|
| `001-step1-inline-library-store.py` | 1 | inline LibraryStore before the main script (single-file app: nothing extra to copy to www/) |
| `002-step2-library-css.py` | 2 | CSS |
| `003-step3-library-bridge.py` | 3 | replace the old loadNativeLibrary with the bridge |
| `004-step4-user-data-persistence.py` | 4 | persistence: user.json in the plugin (localStorage stays as the backup) |
| `005-step5-missing-track-rows.py` | 5 | rows: missing state |
| `006-step6-library-ui-virtual-lists.py` | 6 | virtual lists + confirmations + trash (UI block goes right before openSongSheet) |
| `007-step7-cached-sorted-views.py` | 7 | sorted views and grouped data come from caches |
| `008-step8-home-empty-states.py` | 8 | home: native empty / scanning states |
| `009-step9-album-remove-delete.py` | 9 | album detail: remove / delete (native engine only) |
| `010-step10-song-sheet-remove-delete.py` | 10 | song sheet: remove from library / delete from phone |
| `011-step11-settings-library-actions.py` | 11 | settings: add songs / folders / trash / rescan without reloading |
| `012-step13-system-volume-haptics.py` | 13 | system volume (phone media volume, not app-only), light haptics, app name "yo" |
| `013-step12-playback-missing-files.py` | 12 | playback: never land on a missing file |
| `014-step13-search-index-lazy-queue.py` | 13 | search: store index + debounced queue search + lazy queue rendering |
| `015-step14-boot.py` | 14 | boot |
| `016-step15-lyric-card-fullscreen.py` | 15 | lyric card: HOLD 1.3 s = full screen (was double-tap); swipe left/right in full screen = back to the player |
| `017-step16-colour-unification.py` | 16 | colours: every green (icons, chips, switches, rings) now uses the progress-bar colour (white; dark ink on the light theme) |
| `018-step17-swipe-page-navigation.py` | 17 | swipe navigation: left/right swipe moves between the main pages (loops); inside a sub page (album / artist / playlist) a swipe either way goes back to its main page |
| `019-step18-lyrics-size.py` | 18 | lyrics size: the old 75% look is the new 100% (scale = pct x 0.75); range 75-200 %; saved old values are converted once |
| `020-step19-artist-filter.py` | 19 | artist filter: filter by singer / lyricist / music director, plus "add this list to queue / playlist" |
| `021-step20-lyrics-parser-word-highlight.py` | 20 | lyric card: parseLyrics (word / line / plain), word highlight, no fake timing for plain lyrics |
| `022-step21-track-details.py` | 21 | track details: Singer(s), tappable names with a role, clean lyrics preview, Show lyrics always visible |
| `023-step22-album-tabs-move-to.py` | 22 | albums: tabs All / Movie / Artist / Single, long-press "Move to" (stored as albumKind in user.json) |
| `024-step23-sleep-timer.py` | 23 | sleep timer: End of this track, End of next track, 5 min, 15 min, Custom |
| `025-step24-tabs-mini-player-person-page.py` | 24 | tabs above the mini player, search-row filter (80/20), person page = sub page for swipe-back |
| `026-step25-search-v2-toggles.py` | 25 | search v2: Song / Album / Artist / Playlist toggles under the search bar (top bar and queue panel); no Format row in track details |
| `027-step26-back-button-playlist-new.py` | 26 | phone back button, playlist "+ New", player background, labels |
| `028-step27-artist-page-popup-search.py` | 27 | artist page: popup search button above the tabs, solid tabs, tab swipe on the list |
| `029-step30b-solid-backgrounds.py` | 30b | no transparent backgrounds: every tinted / see-through fill becomes a solid colour, no blur, no dimmed fan buttons |
| `030-step28-failed-file-cleanup.py` | 28 | part 40: a song whose file cannot be opened is deleted from library.db (bridge.js audioFailed) |
| `031-step29-pull-down-filter-popup.py` | 29 | part 40: pull-down search on Home only, pull-down on Artists opens the filter popup, filter popup + song filter styles |
| `032-step30-tag-edit-screen.py` | 30 | part 41: tag edit screen (Title, Singer(s), Album, Year, Music director, Lyricist, Genre) -> libStore.edit (edits only, the file is never changed) |
| `033-step21-media-notification.py` | 21 | notification + lock screen player (native MediaSession + foreground service; no-op on the web) |
| `034-step99-raw-colours-to-tokens.py` | 99 | part 47: remaining raw colours in CSS -> tokens (outside the theme block; semantic colours stay raw) |
| `035-step32-home-pull-down-search.py` | 32 | Home: pull-down search (inline, filters the Home list in place) + rows = art, title, Add to playlist, Add next (+), three-dot |
| `036-step35-queue-playing-first.py` | 35 | queue: playing song is the FIRST row on open (spacer lets it sit at the top even near the end), bigger trash button, |
| `037-step36-queue-save-button-pinned-row.py` | 36 | queue: save button hides again when you scroll back (only a new pull-up brings it back); search button sits next to the down arrow (same look); |
| `038-step37-select-mode.py` | 37 | (a) edit-tags feature removed; (b) HOLD a track row = select mode (professional multi-select, whole app): selected rows get a blue border, |
| `039-step38-select-bar-polish.py` | 38 | (a) unfilled track #636863 in dark; (b) Playlists: pull-down = New playlist (no search there); (c) select bar "N track(s)" + select in the top search results; |
| `040-step39-select-bar-scope.py` | 39 | (a) select bar belongs to the page it was started on: leaving that page / sub page / opening the player or queue ends it; (b) Albums > Single rows show the album name |
| `041-step40-select-bar-popup.py` | 40 | (a) the select bar was inside the player overlay (invisible on pages): move it to the phone root, top of the screen, slide-down pop-up; |
| `042-step41-select-bar-layout.py` | 41 | select bar pushes the page down instead of covering it; Settings groups use the track-row colour |
| `043-step42-settings-round-3.py` | 42 | Settings round 3: rows removed (Home row buttons, Crossfade, Clear queue, Open player, Songs, Favorites, Add songs, Add music folder, Check library, folder rows); |
| `044-step44-storage-namespace.py` | 44 | primary storage namespace: org.yo.music (localStorage backup key); the old aura.state.v1 copy is migrated once |
| `045-step46-dark-only.py` | 46 | dark only: the light theme is gone (no top-bar theme button, no Theme row in Settings; applyTheme always applies dark) |
| `046-step47-page-order.py` | 47 | page order: Home, Playlists, ALBUMS, ARTISTS (was Artists, Albums). The logical page ids stay (artist = 2, album = 3) so no |
| `047-step48-settings-side-swipe-back.py` | 48 | Settings side pages (Lyrics, Sleep timer options): swipe right = back (the page follows the finger) |
| `048-step49-gesture-tour.py` | 49 | practical gesture tour (tour.js) replaces the old "Gesture guide" sheet |
| `049-step50-exact-file-size.py` | 50 | exact file size: every track carries its real byte size (collected by the scan, `size` in LibraryEngine.ui); |
| `050-step52-removed-gestures.py` | 52 | removed on request: two-finger swipe (top search bar), pull-down search, the round filter buttons (Album/Single, All/Singer/...) |
| `051-step53-favorites-playlist.py` | 53 | Favorites as a playlist + star button in the player (one tap, Instagram-like). |
| `052-step54-user-data-persistence-fix.py` | 54 | user data must survive closing the app: the 400 ms save delay lost the last change when the app was swiped away. |
| `053-step55-pull-down-search-all-pages.py` | 55 | (a) pull-down / swipe-down is back on Home, Playlists, Albums and Artists (Settings excluded): Home / Albums / Artists open the inline search bar |
| `054-step56-play-this-style.py` | 56 | (a) "Play this" looks exactly like "Queue this" (Artist / Album pages, collection rows); |
| `055-step58-left-handed-mode.py` | 58 | Left-handed mode: Settings > Appearance > "Hand" (Right-handed / Left-handed), saved in settings.hand, mirrors the main controls |
| `056-step59-filter-button-position.py` | 59 | Filter button position (Settings > Appearance > "Filter button": Left / Mid / Right, settings.filterPos, default Mid). |
| `057-step60-filter-fan-line.py` | 60 | Filter button in the Mid position: the options open as a straight horizontal line above the button (not the 90-degree arc), |
| `058-step61-filter-fan-size.py` | 61 | Mid filter fan: bigger option buttons, bigger picked one, bigger label (class pfline on the fan) |
| `059-step62-motion-queue-shuffle.py` | 62 | MOTION + QUEUE SHUFFLE (motion.js). One duration (460 ms) + one curve for mini player <-> player page, queue handle <-> queue page and the |
| `060-step63-left-handed-mini-player.py` | 63 | left-handed mini player: Play/Pause + Next buttons always visible (explicit layout, cannot be squeezed out or hidden), and the |
| `061-step64-tour-polish.py` | 64 | tour polish: the phone back button ends a running tour first; the skip note line on the tour card |
| `062-step65-ui-behaviour-round.py` | 65 | UI + behaviour round: |
| `063-step66-song-sources.py` | 66 | Song Sources (Settings > Library > "Song Sources", side page kind 'src'; replaces the old "Music folders" row + sheet) |
| `064-step67-queue-header-buttons.py` | 67 | Queue: (a) no Shuffle icon in the track rows (Shuffle + Trash stay in the queue header), (b) the down arrow and the search button |
| `065-step68-queue-search-settings-restructure.py` | 68 | Queue search + Add-to-playlist + Settings restructure (files q68_bar.js, q68_content.js, q68_plpage.js, set68.js) |
| `066-step69-stable-player-buttons-playlist-search-add.py` | 69 | (a) stable rounded-square player buttons (y69.css): every control of the full player, the mini player and the queue pinned row is one |
| `067-step70-listening-history.py` | 70 | listening history + statistics (y70.js / y70.css): store.history (count, listened seconds, last played, title / artist / music director / album |
| `068-step71-most-played-and-recovery.py` | 71 | (a) Most Played playlist: pinned automatic card on Playlists + page (view.playlist === 'most') from store.history (y71.js) |
| `069-step72-resume-popup.py` | 72 | (a) Resume pop-up in the player page (y72.js / y72.css): replaces Home > "Continue listening" and the launch toast of step 71. |
| `070-step73-home-redesign.py` | 73 | Home redesign (y73.js / y73.css): greeting with the user's name, two "Play now" cards (Favorites, Most Played), "All songs" with the filters |
| `071-step74-player-button-row-reset-most.py` | 74 | (a) Player button row done properly (y74.css): one colour, vertical Prev / Next, big rounded-square Play / Pause, one axis, fixed row height. |
| `072-step75-listening-statistics.py` | 75 | Listening statistics (y75.js / y75.css): Settings > Library > "Listening statistics" (side page 'ls'), bar chart per day / week / month from the new |
| `073-step76-home-card-navigation.py` | 76 | Home: "Most listened" filter removed (y73.js); the Favorites / Most Played cards: single tap = Play now, double tap = open that playlist's page, |
| `074-step77-home-az-scrubber.py` | 77 (+78 edits in the same feature files) | Home A-Z scroll bar (home-az-scrubber.js / .css): touch + drag the thumb on the right edge, round handle + blue letter bubble (A-Z filter), list dims while dragging |
| `075-step79-plus-hold-fan.py` | 79 | player "+" button: hold and slide to pick, same look as the Mid filter button on Artists (`features/player/plus-hold-fan.js`) |
| `076-step80-resume-cache-settings.py` | 80 | Resume pop-up no longer holds playback + Settings > Library > "Resume cache" list (`features/recovery/resume-cache-settings.js` / `.css`) |
| `077-step81-launch-shuffle.py` | 81 | queue = all playable songs in random order at every launch (`boot()`); Resume cache page gets a live "Now playing" row on top |
| `080-step84-playlist-add-filter.py` | 84 | playlist add mode: "Filter" chip in the Songs / Albums tab row + bottom filter panel (`features/playlists/playlist-add-filter.js` / `.css`): role tabs Music director / Singer / Lyricist, check list of people, selected chips, search pinned at the bottom, live "Show n songs · m albums"; ticks OR inside a role, AND across roles; resets when add mode ends |
| `085-step91-track-tag-edit.py` | 91 | Track details > Edit tags with clear buttons (`features/trackinfo/track-tag-edit.js` / `.css`) |
| `079-step83-loop-sleep-search.py` | 83 | player row = [Loop / Sleep] [+] [Search] [-10] [+10] (`features/player/loop-sleep-search.js` / `.css`): merged loop + sleep button (`#sleepBtn`), search button `#plSearchBtn` + queue `#queueFindBtn`: tap = Find in queue, hold = Find / Search to add; play-now + double tap removed; Search to add: Songs / Albums, Next / End on every row, "Already added" tag, Next / End move queued items (`qPlace`) |
| `078-step82-album-to-playlist.py` | 82 | add whole albums to a playlist: Songs / Albums tabs in Search & Add Tracks, album detail button (card + removed; playlist pages have a bottom + `#ssPlAdd`) (`features/playlists/playlist-add-albums.js` / `.css`) |

## 5. Gotchas

- The live theme CSS is inlined in a step file (see 3), there is no separate theme file.
- Anchors must match **exactly once**. If `base/index.original.html` changes and a step errors, `build.py` names the step file; fix the anchor there.
- Later steps may rewrite text produced by earlier steps; when writing an anchor, search the **built** `index.html` for the exact current text.
- Unicode: shell tools like `cut -c` can split multi-byte characters; inspect with Python.

## 6. Where specific things live (names to grep for)

| Thing | Name / id | Defined in |
|---|---|---|
| Home page render | `renderHome`, `window.__homeQ` (Home filter text) | original + step 32b, rewritten by step 73 |
| Home greeting / cards / filters | `homeGreet`, `homeCardsHTML`, `homeFiltersHTML`, `homeOrder`, `homeBind`, `.hm-card`, `.hm-chip`, `settings.userName`, `settings.homeFilter` | `features/home/home-page.js` + `features/home/home-page.css` (step 73) |
| Home row buttons | `.song-hbtn`, `homeRowAction`, `homeAddNext`, `ICON_PLIST` | step 32a |
| Home pull-down search | `pullKind`, `openPageSearch`, `redrawHome` | steps 29 + 32c |
| Inline search bar | `#subSearch`, `openSubSearch`, `closeSubSearch`, `ctxQ`, `ctxPlaceholder` | step 24 |
| Add to playlist | `openPlaylistPicker(song)` | original |
| Add next (queue) | `addNextFromLibrary(id)` | original |
| Queue open / scroll to playing row | `openQueue`, `scrollQueueToCurrent`, `queueTailInit` | original + step 35 |
| Select mode | `window.__sel`, `selStart`, `selToggle`, `selExit`, `selHold`, `#selBar`, `.song-item.selected` | step 37 |
| Queue now-playing row | `#queueNow`, `#qnPlay`, `#qnNext`, `#qnFill`, `syncQueueNow`, `syncQueueNowAll` | step 36 |
| Queue "Save queue to playlist" | `#queueTail`, `#queueSaveBtn`, `#queueSpacer`, `queueTailShow`, `openPlaylistPickerMany(playlist)` | step 35 (picker from step 19) |
| Player prev / next buttons | `.controls .btn-solid` (`#prevBtn`, `#nextBtn`) | step 35 CSS (`yo-queue-ctl-css`) |
| Settings rows | `#settingRescan #settingAddFiles #settingAddFolder #settingFolders #settingTrash #settingCheck` | step 11 / engine/library-ui.js |
| Plugin calls | `LMP()` / `LocalMusic.*` | `engine/library-bridge.js` |
| Virtual lists | `mountVList`, `songRowsHTML`, `rowOpts`, `vMeasure` | `engine/library-ui.js` |

## 7. Settings keys added recently

The Background colour / Player background settings rows (`bgDark`, `bgLight`, `playerBgDark`, `playerBgLight`) were **removed**: the dark colours are fixed in CSS (step 30). Old saved values of those keys are ignored.

## 8. Return trip

1. Edit sources under `web/src/`.
2. `python3 web/build.py` (rebuilds `web/index.html` and checks every inline script).
3. Update `docs/WEB-ROUTE-GUIDE.md` (step index + names) and `docs/PENDING-TASKS.md`.
4. Zip the whole `yo/` folder as `yo-kit.zip`, then run `./build-apk.sh` on Linux.

## Appendix A. Detailed step notes (older notes, sorted by step number)

Longer descriptions written while the steps were built. The one-line summary of every step is in the index in section 4.

| Step | What it does |
|---|---|
| 1 | inline `engine/library-store.js` before the main script |
| 2 | base CSS for the engine |
| 3 | replace `loadNativeLibrary` with `engine/library-bridge.js` |
| 4 | persistence: `user.json` in the plugin (localStorage = backup) |
| 5, 5b | missing-file row state; boot/save fixes |
| 6 | `engine/library-ui.js` block (virtual lists, confirmations, trash) before `openSongSheet` |
| 7 | sorted views / grouped data from store caches |
| 8 | Home native empty + scanning states |
| 9, 10 | album detail remove/delete; song sheet remove/delete |
| 11 | Settings: add songs / folders / trash / rescan |
| 12 | playback never lands on a missing file |
| 13 | system volume + haptics (`features/system/system-volume.js`), app name "yo" |
| 13 (2nd) | search: store index, debounced queue search, lazy queue |
| 14 | boot |
| 15 | lyric card: hold 1.3 s = full screen, swipe to exit |
| 16 | colours: no green, `--yo-ink` / `--yo-on` |
| 17 | swipe navigation between main pages (`SWIPE_NAV`) |
| 18 | lyrics size (`lyricPct2`, 75-200 %) |
| 19 | artist filter (`role::key` chips) |
| 20 | lyrics parse/build (`buildLyrics`, `syncLyrics`, `wordHL`) |
| 21 | track details (`EDIT_TEXT`, `applyArtistFilter`, `showLyricsFor`) |
| 21 (2nd) | notification + lock-screen player (`features/system/media-notification.js`) |
| 22 | albums tabs: All / Album / Single / Artist |
| 23 | sleep timer |
| 24 | tabs above mini player, search-row filter, **sub-search bar (`#subSearch`)**, person page |
| 25 | search v2: Song / Album / Artist / Playlist toggles |
| 26 | phone back button, playlist "+ New", player background, labels |
| 27 | artist page popup search + tabs |
| 28 | unopenable file -> removed from library.db |
| 29 | pull-down gesture (`pullKind`, `openPageSearch`), filter popup styles |
| 30b | no transparent backgrounds |
| 30 | tag edit screen (UI removed again in step 37); **the live `yo-theme-css` block**. Dark theme colours are fixed there: page `--bg` **#3b3636**, player screen + art card **#242424** (queue panel follows the page colour) |
| **32 (a-c)** | **Home: pull-down inline search + rows [art][title][playlist][+ next][more]** |
| **35** | **Queue: playing row first on open + spacer, bigger trash, pull-up "Save queue to playlist"; player prev/next = vertical rounded rectangles; Home: Recently played removed** |
| **36** | **Queue: save button hides on scroll back, search button beside the down arrow, pinned now-playing row (art, title, progress, play/pause, next); list starts at the next song** |
| **37** | **Edit tags removed; hold a row = select mode (✕ + count left, Add to playlist / Add to queue right, blue border on selected rows); the playing song cannot be removed from the queue** |
| 38 | dark unfilled track #636863; Playlists pull-down = New playlist; select bar "N tracks" + select in top search results; queue now-row swipe/double-tap; Home row buttons setting (`homeRowBtns`, off) |
| 39 | select bar tied to the page it started on (page / sub page change, player or queue open ends it); Albums > Single rows show album name (`songRowsHTML(list,{album:true})`) |
| 40 | select bar moved to the phone root (it was inside the player overlay), top pop-up; Home hides greeting / now-playing card / Play all while the search bar is open |
| 41 | select bar pushes the dashboard down (no overlap); Settings groups use the track-row colour (`--d-surface`) |
| 42 | Settings round 3: removed Home row buttons, Crossfade, Clear queue, Open player, Songs, Favorites, Add songs, Add music folder, Check library, folder rows; Lyrics row -> side page (`#setSide`, kind `ly`); Sleep "Timer options" side page (kind `sl`, keys `sleepOpts` / `sleepCustom`, max 6, feeds picker + player fan `SLEEP_FAN`); storage card = tracks + total size |
| 44 | primary storage namespace `org.yo.music` (`APP_ID`, `org.yo.music.state.v1`, old `aura.state.v1` copied once); app id / icons for the APK live in `linux/app-template/` of the kit |
| 45 (cleanup) | steps 31, 33, 34, 43 (Background colour + Player background Settings rows, colour picker, hex chips) deleted from `web/src/steps/`; dark page bg fixed `#3b3636`, dark player bg fixed `#242424` in the step 30 CSS |
| 46 (dark only) | light theme removed: top-bar theme button, Settings > Theme row and `case 'theme'` deleted; `applyTheme()` always applies dark and clears a saved `light: true`. The old `.phone.light` CSS rules stay in the file but never match |
| 47 | page order Home, Playlists, **Albums, Artists**: page ids unchanged (artist 2, album 3); `POS = [0,1,3,2,4]` maps id -> position, CSS `order` on `.page[data-page]`, swipe maths in `pagerEnd`, `FAN_PAGES = [0,1,3,2]` |
| 48 | Settings side pages (Lyrics, Sleep options): swipe right = back, page follows the finger (`#setSide` pointer handlers) |
| 49 | practical gesture tour `YoTour` (`features/tour/gesture-tour.js`): coach overlay `#yoTour` on the real app, polls app state to detect each gesture (34 steps in topics pages / player / queue / library), "Skip step" always works, steps with no content are skipped with a toast, intro has a topic chooser, the end has a Quick list sheet, first launch offers the tour once (`settings.tourOffered`); opened by Settings > Gesture guide (`openGestureGuide`) |
| 50 | exact file size: Kotlin `LibraryEngine.ui()` sends `size` (= `loc.size` from the scan), `engine/library-bridge.js` keeps `size` / `bitrate`, Track details row "File size" (`exactSize`), storage card sums real sizes |
| 51 | Settings storage card: the "App data … available" line removed; side-page swipe-back fixed for touch (`touch-action: pan-y` on `.set-side` and all its children, the scrolling body had been taking the horizontal pan) |
| 52 | removed on request: two-finger swipe (top search bar), pull-down search, round filter buttons (Album/Single, role) and the song filter button. Patch step 52 in `web/src/steps/`; the tour no longer has those steps |
| 53 | Favorites as a playlist + player star: `#favBtn` (title row, right end, centred on the art/lyrics round button by CSS grid maths, above the seek bar; plain star, gold + pop when on). Pinned "Favorites" card on Playlists (`favCardHTML`), Favorites row in both playlist pickers (`favRowHTML`), "Remove from Favorites" in the Favorites page row menu. Storage unchanged (`store.favorites`). Names: `favBtn`, `syncFavBtn`, `ICON_STAR` |
| 54 | user data survives closing the app: `persistNow()` (immediate) + flush on `visibilitychange` / `pagehide` / `blur` when a change is waiting in the 400 ms delay; the star saves at once. Star colour = seek-bar fill colour (`var(--hi)`). Kotlin side: `UserStore.kt` also writes `data.db` (settings, favorites, recents, playlists + playlist_tracks, extra keys, track_info snapshot) on every save and restores from it when `user.json` and `.bak` are gone; `loadUser.exists` is true if any copy exists |
| 55 | pull-down / swipe-down is back on Home, Playlists, Albums, Artists (`pullKind`, pages 0-3, not Settings): Home / Albums / Artists open the inline search bar above the mini player, Playlists list opens "New playlist" (38b); the ✕ (`#ssClose`, class `ss-close`) now sits above the nav button, outside the bar; round filter buttons `#ssFilter` (Artists: All / Singer / Lyricist / Music director) and `#ssFilterA` (Albums: Album / Single) are back above the nav button, hold + slide + release to pick like the nav button (`bindFilterFan`), tap = next choice. CSS block `yo-subsearch-css`. The tour has no steps for these yet |
| 56 | "Play this" restyled to match "Queue this" (CSS `yo-p56-css`); Playlist / Favorites page: Select button (`plSelect`, `selBegin`) + Delete in the select bar (`selDelete`, removes chosen songs from that playlist only, `persistNow()`); scans no longer prune favorites / playlists (`scanBusy` + `scanQuietUntil` in `engine/library-bridge.js`; Kotlin `scan()` / `forget()` no longer call `dropIds`); `saveUserNative` retries up to 5x, `UserStore.save()` retries 3x (tmp -> fsync -> rename) |
| 57 | ROOT CAUSE of favorites / playlists lost on relaunch: the UI prefetches `loadUser()` before `open()`; the plugin returned the unread empty defaults with `exists:true`, the UI adopted them and the next save wrote them over user.json. Fix: `UserStore.loaded` flag, `loadUser` / `saveUser` call `user.load()` first when needed; `loadUserNative` never lets an empty plugin copy replace UI data and now runs even if the library did not open. Albums / Artists cards: round play button styled exactly like the round + button (`yo-p56-css`) |
| 58 | Left-handed mode: Settings > Appearance > "Hand" (`settings.hand`, `right` / `left`, saved with the other settings); `applySettingsAll` toggles `.phone.lefty`; CSS block `yo-lefty-css` mirrors the nav button + menu, mini player, search-bar buttons, queue buttons and card play / + buttons. Playlist "Select" button removed: hold a song to select (select bar Delete as before) |
| 59 | Filter button position: Settings > Appearance > "Filter button" (`settings.filterPos` left / mid / right, default mid), independent of `settings.hand`; `applySettingsAll` sets `phone.dataset.fpos`; CSS `yo-fpos-css` aligns the closed `.subsearch` row. Lefty CSS (`yo-lefty-css`) now flips the row only while the search bar is open. Mini player in left-handed mode also right-aligns its title text |
| 60 | Filter button, Mid position: `initHoldFan` option `line` -> options open as a straight row above the button (`lineMode`, `LSTEP`, `LRISE`); pick = nearest option by x once the finger is above the dead zone. Left / Right positions keep the 90-degree arc |
| 61 | Mini player order: right-handed (default) art, title + artist, play / pause, next; left-handed play / pause, next, art, title + artist (CSS `order` in `yo-lefty-css`). Mid filter fan: bigger buttons (70px), picked option scales 1.3x, bigger label (`yo-pfline-css`, class `pfline`); `LSTEP` 78, `LRISE` 112 |
| **62** | **Motion + queue shuffle (`features/motion/motion.js`): one 460 ms / one curve for mini player <-> player page and queue handle <-> queue page (clip-path expand + flying cover, interruptible); Shuffle button left of the drag handle in every queue row and left of the trash button in the queue header; riffle (FLIP) shuffle animation, playing song goes to row 0 and keeps playing** |
| **63** | **Left-handed mini player: buttons forced visible, swipe mirrored (left = next, right = previous)** |
| 65 | Player: star (`#favBtn`) replaced by a three-dot track menu `#trackMenuBtn` (`openTrackMenu`: Favorites, Add to playlist, Details, Go to album / artist, remove / delete). Player `+` (`#queueAddBtn`): single click = `plusAction` (Settings > Playback > "+ button", `settings.plusTap` = `queue` / `next`), double click = Add to playlist sub page `#plPage` (`openPlPage`, `closePlPage`, closed by back / Escape-less back button / closePlayer). Albums: one plain page (no Single tab, no filter button `#ssFilterA`, no Move to); `albumBuckets()` returns every album as a card, even a 1-track one. Artist + Album cards lose the round `+`, and are slightly smaller (`yo-r65-css`). Tour: Album filter / Move-to steps removed |
| 66 | **Song Sources** (Settings > Library, replaces the old "Music folders" row): side page kind `src` (`srcSideHTML`, `srcLoad`, `srcApply`, `srcScanStorage`, state `SRC`). Sections: Scan phone storage (plugin `scanStorage`), Include folders (= remembered folders: `addFolder` / `removeFolder`), Exclude folders (`addExcludedFolder` / `removeExcludedFolder`); `listSources` returns `{include:[{uri,path}], exclude:[{key,path}], access}`. Every change runs a full scan. Back button, swipe-back (step 48) and the phone back button work as for the other side pages. Kotlin: `FolderFilter.kt` (longest folder wins, tie = Include), `PhoneSource` filters every scan and forces a full read when the rules changed, rules saved in SharedPreferences `exclude_folders` |
| 67 | Queue: no Shuffle icon in track rows (header keeps Shuffle + Trash); down arrow + search button fade in after the opening animation (CSS delay); faster open for long queues (no per-row compositor layer, content-visibility, delegated row gestures, rows built one frame after the animation starts) |
| 68 | **Queue search + Add to playlist + Settings restructure** (`features/queue/queue-search-bar.js`, `features/queue/queue-search-content.js`, `features/queue/queue-playlist-page.js`, `features/settings/settings-pages.js`): player `+` single click = queue opens with the search-to-add bar, every library result has [Next] / [End]; double click = Add to playlist page whose rows are check boxes (tap again = remove from that playlist, stays open until Back / Done). Queue search button: single click = plain search inside the queue (mode `find`), double click = search library + play now (mode `play`). Pinned filter row `#queueFilters` under the search bar (does not scroll); a filter with 0 results folds away (`.gone`). Settings = main list + sub pages (`ap pb ly sp sl src dt`, back stack `__sideStack`, `backSettingsSide`); search lists matching rows of every page (`SETREG`); storage card now on Song Sources. The `plusTap` setting is gone from the UI |
| 69 | **(a) Stable rounded-square player buttons** (`features/player/player-buttons.css + features/playlists/playlist-search-add.css`, CSS block `yo-y69-css`, last in `<head>`): all 10 full-player controls (`#mainControls`: volume, previous, play / pause, next, art-lyrics; `#extraActions`: sleep, +, loop, -10, +10) are one square (`--pb`, 58px, max 14.6vw) with one radius (`--pb-r` 16px) on a 5-column grid, icons centred by grid (measured offset 0.00 px). Play / pause no longer morphs circle <-> square, press = colour only (no scale), swipe-nudge animations off, the sleep timer stays a square (time under the icon). Mini player (`#miniPlayBtn`, `#miniNextBtn`) and queue pinned row (`#qnPlay`, `#qnNext`) = 46px squares, radius 16px. **(b) Playlist Search & Add Tracks** (`features/playlists/playlist-search-add.js`): `renderPlaylist` is wrapped, every user playlist page and Favorites gets `#plAddTracks` under the Play / Queue row; pull-down on a playlist page opens the inline search bar (as before: filters that playlist); the button switches the bar to the music library (`window.__plAdd` = playlist id, results in `#plAddBox`, rows `.pa-row`, + button `.pa-add`); + adds the track to THAT playlist (`plAddTarget()`, `persistNow()`), turns into a tick; "Done adding" / the bar's X leaves the mode. Not run on a phone |
| 70 | **Listening history + statistics** (`features/history/listening-history.js`, `features/history/listening-history.css`): `store.history[id] = {id, title, artist, musicDirector, album, count, totalSec, last}` (saved with the user data; `history` is in `KNOWN_USER_KEYS` + `mergeState`). Counting rule: a play counts after >= 30 s or >= 50 % of the track (the smaller) has really played; `totalSec` = real listened seconds (1 s tick while `isPlaying`); repeat-one counts again after `ended`; cap 5,000 records; written every 15 s while playing + on pagehide / blur. Home: "Listening" box (`histHomeHTML`, `histHomeBind`, `histRefresh`, state `HL`) with chips Most played / Recent / Least played / Listening time / Artist / Music director (artist and director chips group by name, tap a name = its tracks, back chip), 10 rows + Show all, tap a row = play that list. Settings > Clear listening history clears `store.history` too. Not run |
| 71 | **(a) Most Played playlist** (`features/recovery/most-played-and-recovery.js`): pinned card after Favorites (`mostCardHTML`, injected into `favCardHTML`), page `view.playlist === 'most'` (wrapper `renderPlaylistAuto`), top 50 of `store.history` by plays (tie: listened time, last played), icon-only Play / Queue, no add / remove, never stored in `store.playlists`. **(b) Uncompleted track recovery cache**: `store.recovery = [{id,title,artist,album,pos,dur,t}]` (max 15, newest first, 7-day expiry in `mergeState` + `recPrune`), saved by `recSave()` on pause (`pausePlayback` wrapper), track change (`loadSong` wrapper), page hidden / `pagehide` / `blur`, and a 10 s timer while playing; entry removed when the track ends or passes 95 %; < 5 s is never cached. Home "Continue listening" (`recHomeHTML`, `recHomeBind`, `recResume`: loads the track and seeks to `pos`), x removes one entry, 3 rows + Show all, a toast 5 s after launch offers the newest. "Clear listening history" also clears the cache. Not run |
| 72 | **(a) Resume pop-up in the player page** (`features/recovery/resume-popup.js`, `features/recovery/resume-popup.css`, CSS block `yo-y72-css`): replaces Home > "Continue listening" (`recHomeHTML()` / `recHomeBind()` calls and the 5 s launch toast of step 71 are removed by step 72; the two functions stay defined but are unused). `loadSong` is wrapped (loads paused, then `startPlayback()`), `startPlayback` is wrapped: a track with an entry in `store.recovery` (pos >= 5 s) is held and `#rsPop` (child of `#mediaCard`, bottom centre, just above the play button) shows `#rsBtn` "Resume 1:23" whose `.rs-fill` fills over 6 s (`RS_MS`, CSS animation `rsFill`). Tap = `seekTo(pos)` + play (entry kept). No tap after 6 s, or play pressed = play from 0:00 and the entry is removed (`persistNow`). Another track loaded = pop-up cancelled, entry kept. A track loaded paused (app start) is armed (`rsArm`): the pop-up shows when play is pressed. Opens the player if it is closed. Names: `rsEl rsShow rsHide rsFinish rsArm rsGo`. Not run on a phone. Step 3 (player button row) of the current request is still pending |
| 73 | **Home redesign** (`features/home/home-page.js`, `features/home/home-page.css`, CSS block `yo-y73-css`): `renderHome` is rewritten by step 73 anchors. Removed from Home: the hero card (kicker "Now playing" / "Continue listening"), the "Play all" button, the "Listening" box (`histHomeHTML()` / `histHomeBind()` are no longer called; they and `histRefresh` stay defined and null-safe, history counting of step 70 keeps running) and the old sort pill (`SORTS`, `store.settings.sort` are no longer used by Home). New: greeting `homeGreet()` = "Good morning / afternoon / evening, <name>" (05-12 / 12-17 / 17-22 h) and "Hey <name>" at night (22-05 h); name = `store.settings.userName`, default **Tenith** (no Settings row for it yet). Two cards `#homeList .hm-card`, `data-hm-play="fav"` (plays `favSongs()`) and `"most"` (plays `mostSongs()`), both through `playCollection(list, false)`; an empty list shows a toast. "All songs" list under filter buttons `.hm-chip` `data-hm-f`: **Most listened** (play count desc, then listened time; songs never played follow in A-Z), **A-Z** (title order, cached per library version via `libStore.sortedIds('title')`), **Shuffle** (random order kept until the button is pressed again, `HM.ids`, `homeShuffleIds(true)`); choice saved as `store.settings.homeFilter` (`most` / `az` / `shuffle`, default `az`). While the Home search bar is open (`hs`) the greeting, cards and filters are hidden and the list is filtered as before. Names: `homeGreet homeName homeFilter homeAZ homeOrder homeShuffleIds homeCardsHTML homeFiltersHTML homeBind HM HM_FILTERS`. Not run on a phone |
| 74 | **Player button row + reset row** (`features/player/player-button-row.css`, `features/settings/reset-most-listened.js`, CSS block `yo-y74-css`): `#mainControls` is a 5-column grid (`--pb` | `--pk-w` | `--pp` | `--pk-w` | `--pb`), fixed height, all centred on one axis. Prev / Next = vertical rounded rectangles (56 x 80, radius 20), Play / Pause = rounded square 88 x 88 (radius 28, never changes shape), volume + lyrics toggles = 58 px rounded squares. Every button in both rows uses one colour (`--btn` / `--on-btn`), press feedback only. Short screens (max-height 680) use smaller sizes. Settings > Data & reset gets **Reset most-listened data** (`resetMostData()`, confirm sheet, clears `store.history` only; favorites, playlists, recents and the resume cache stay). Headless check 390x800 and 360x640: same centre line for all 5 buttons, identical rects paused / playing. Not run on a phone |
| 74 | player button row (`features/player/player-button-row.css`; Play/Pause = `var(--hi)` #949191 with `var(--on-hi)` #121412 icon), Settings "Reset most-listened data" (`features/settings/reset-most-listened.js`) |
| 75 | Listening statistics (`features/history/listening-statistics.js` / `features/history/listening-statistics.css`): side page kind `ls` under Settings > Library. Chart Day (7 days) / Week (8 weeks) / Month (6 months) from `store.daily` ({'YYYY-MM-DD': seconds}, 400 days kept, filled by `dailyAdd()` called from the step 70 tick, so it only counts from this version on); lists use `store.history` (all time) with the old filters Most played / Recent / Least played / Listening time / Artist / Music director, tap a group to drill in, tap a track to play. "Reset most-listened data" (Data & reset and at the bottom of the page) and "Clear listening history" also clear `store.daily`. Names: `dailyAdd`, `LS`, `lsChartHTML`, `lsListHTML`, `lsSideHTML`, `.ls-*` |
| 76 | Home: "Most listened" filter removed (filters now A–Z / Shuffle; an old saved `most` = A–Z). Favorites / Most Played cards: single tap = Play now (280 ms wait for a 2nd tap), double tap = open that playlist's page (`features/home/home-card-navigation.js`: `homeOpenPlaylist`, `window.__fromHome`, `openView` + `updateUI` wrappers). Swipe right, the page's back button and the phone back button return to Home when the page was opened from a card; leaving any other way forgets it |
| 99 | leftover raw colours -> tokens |
| 78 | **A-Z bar on every list page + statistics layout** (edits in `features/home/home-az-scrubber.js/.css`, `features/history/listening-statistics.js/.css`, no new step file): the bar now works on Home, Playlists, Albums, Artists and their detail pages (playlist, album, artist); it only shows when the page scrolls. The round handle is removed; bubble + line use `--play` / `--on-play` (the app's cream, was blue `#4c8bf5`). Bubble shows `#` for digits / symbols / other scripts and shows nothing when the list is not alphabetical (Shuffle, playlist order). `mountVList` is wrapped to keep `el.__yoSongs`. Statistics: avg label no longer sits on the bars (legend line instead), Total + Best day / week / month footer, filter chips in a 3 x 2 grid, bottom padding. Settings page has no bar. Browser-checked on Home only; not run on a phone |
| 79 | **Player `+` = hold and slide** (`features/player/plus-hold-fan.js`, `steps/075-step79-plus-hold-fan.py`): `initHoldFan(queueAddBtn, PLUS_FAN, …, { line: () => true })` = straight row of 3 round-square options above the button (CSS `.pfline`, same as the Artists Mid filter). 1 Search to add (queue + search bar, `setAddBarOpen(true,'add')`), 2 Add to playlist (`openPlPage()`), 3 Album next (`plusAlbumNext()`: the playing track's album, via `groupAlbums()` + `queueNextAll`; "Unknown Album" is refused). Tap and double tap (`clickPair`) still work; a capture-phase click guard swallows the click that follows a hold / slide. Button title / aria-label updated. Toasts are disabled in this app (`showToast` returns at once), so Album next gives no message. Not run on a phone |
| 80 | **Resume pop-up non-blocking + Resume cache page** (`features/recovery/resume-popup.js` edited in place, `features/recovery/resume-cache-settings.js/.css`, `steps/076-step80-resume-cache-settings.py`, CSS block `yo-y80-css`): the pop-up (`#rsPop`) shows while the track already plays from 0:00; tap `#rsBtn` = `rsResume()` seeks to the saved position, no tap = `rsHide()` after 6 s and the `store.recovery` entry stays (it is replaced as the track plays, removed at the end / 95 %). Settings > Library > "Resume cache" (`#settingResumeCache`, side page `rc`, `rcSideHTML`): up to 15 rows of cover, title, artist, `stopped / full` time, progress bar and an x button (`data-rcs-del`, document-level listener, `persistNow()` + `renderSettings()`). Headless-browser checked, not on a phone. |
| 81 | **Launch shuffle + live Resume cache row** (`steps/077-step81-launch-shuffle.py`, `features/recovery/resume-cache-settings.js/.css` edited in place): `boot()` Fisher-Yates shuffles `playlist` (all `playable` songs) before the first track is loaded; autoplay is unchanged (NATIVE never auto-starts). Settings > Library > Resume cache: top row `.rcs-live` = the track loaded in the player (`Now playing` / `Paused`), time and bar follow `currentTime` / `duration` on a 1 s tick (`setInterval` in `resume-cache-settings.js`, only while side page `rc` is open; `recSave()` refreshes the playing track's cache entry in memory); its older cache entry is not listed (the live row replaces it); a track change redraws the page. Headless-browser checked, not on a phone. |
| 82 | **Add albums to a playlist** (`features/playlists/playlist-add-albums.js/.css`, `steps/078-step82-album-to-playlist.py`, CSS block `yo-y82-css`): (a) playlist page > Search & Add Tracks has Songs / Albums tabs (`window.__plAddTab`, `plAddFill` is wrapped, `paAlbumsFor(q)` filters by album / artist / music director and skips unknown album names, capped at `PA_ALB_MAX` = 80); the + on an album row (`.pa-alb .pa-add`, capture-phase click on `#plAddBox`) adds every playable track not yet in the playlist (album order, Favorites keeps the first track first), turns into a tick and shows "n already added" / "all added". (b) Albums page: `renderAlbums` is wrapped; the detail gets `#albAddPl` (Add to playlist) beside Play / Queue, every `.album-card` gets `.album-add` next to its play button; both call `openAlbumPicker(a)` = `openPlaylistPickerMany(a.songs)` with the album name in the sheet subtitle. Headless-browser checked, not on a phone. |
