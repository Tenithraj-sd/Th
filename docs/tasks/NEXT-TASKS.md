# docs/tasks/NEXT-TASKS.md: the next round of changes for yo

Rules are the same as before: read `docs/ABOUT.md`, `docs/WEB-ROUTE-GUIDE.md` and `docs/WEB-RULES.md`; never hand-edit `web/index.html`; add a new last step file to `web/src/steps/` with its JS / CSS under `web/src/features/<feature>/`; rebuild with `python3 web/build.py` (it syntax-checks every inline script); update the MD files; return a checkpoint zip.

## 1. Resume pop-up in the player page (replaces "Continue listening" on Home): DONE in step 72

- When a track that has an unfinished entry in the recovery cache is loaded, show a "Resume" pop-up inside the player page itself, over the album art card, just above the play/pause button.
- The Resume button shows a 6-second progress fill in its background (a countdown that fills or drains over 6 seconds).
- If the user taps Resume within 6 seconds, the track continues from the saved position.
- If the user does not tap it, the pop-up closes after 6 seconds, the track plays from the start, and that track is removed (forgotten) from the 15-track recovery cache.
- Remove the "Continue listening" section and its list from Home. Remove the launch toast too.

## 2. Home page redesign: DONE in step 73 (built, not run on a phone)

- Remove the "Continue listening" section and the "Listening" (listening statistics) list from Home.
- Greeting at the top with the user's name, for example "Hey Tenith" (use the correct time-of-day greeting if it fits).
- Two cards under the greeting:
  - "Play now: Favorites" plays the Favorites playlist.
  - "Play now: Most Played" plays the Most Played playlist.
- Below the cards, the "All songs" list with filter buttons: Most listened, A-Z, Shuffle.

## 3. Player page button row, done properly: DONE in step 74 (built, checked in a headless browser, not on a phone)

- The Previous and Next buttons are vertical rectangles with rounded corners.
- All the buttons in the row use only one colour.
- Play/Pause is a rounded square and is bigger than it is now, like the larger size it had in the earlier version.
- The whole row is perfectly aligned: same baseline, even spacing, icons centred, no shifting while playing or during page transitions.

## 4. Listening statistics with charts (new screen): DONE in step 75 (built, checked in a headless browser, not on a phone). The Settings row "Reset most-listened data" is DONE in step 74 (and repeated on the statistics page)

- Build the most-listened statistics like the system Screen Time screen: a bar chart (for example listening time per day or per week) plus progress bars for the top tracks, artists and music directors.
- Place it in the same UI style as Settings (a sub page reached from Settings, for example "Listening statistics").
- Data comes from the existing listening history (`store.history`); add per-day listening totals if they are needed for the chart.
- Keep the existing sort and filter options: most played, recently played, least played, total listening time, artist, music director.

## Notes for the assistant

- Items 1 and 2 change step 70 and step 71 behaviour: the Home "Listening" box and the "Continue listening" row are removed, but the history and the recovery cache data stay.
- Build first; the user will test on the phone. Say clearly what was not tested.
