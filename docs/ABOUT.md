# yo — full kit (ABOUT)

yo is an Android music player: an HTML/JS UI in a **Capacitor 6** WebView plus a **Kotlin** library engine
(plugin `LocalMusic`). App id **`org.yo.music`**, launcher name **`yo`**. This zip is the complete kit: everything
needed to change the UI and build the APK on Linux (x86_64). Nothing else is required except internet on the first build.

This file has two parts: **A. Guide** (for you) and **B. Prompt** (paste it, with the zip, into an AI assistant to continue work).

---

## A. Guide

### A1. What is in the zip

```
yo/
├── README.md              start here: what this is, quick start
├── setup-linux.sh         ONCE: JDK 17, Node, Android SDK (needs sudo for system packages). --check only reports
├── build-apk.sh           builds the APK (9 steps, logs to build/build.log)
├── install.sh             called by build-apk.sh (Kotlin engine + plugin + manifest). Do NOT run by hand first
├── docs/                  all documentation
│   ├── ABOUT.md           this file (guide + prompt)
│   ├── APP-TOUR.md        full app gesture map + what the tour still needs
│   ├── SETUP-ORDER.md     short run order + changelog of the last update
│   ├── PENDING-TASKS.md   what is done / untested / pending
│   ├── WEB-ROUTE-GUIDE.md which web file holds what, step index, names to grep
│   ├── WEB-RULES.md       working rules + plugin contract for the web part
│   └── tasks/             NEXT-TASKS.md (current request list), FUTURE-TASKS-ARCHIVE.md (finished task specs)
├── linux/app-template/    package.json, capacitor.config.json (@APP_ID@/@APP_NAME@ placeholders), icons/ (launcher + status-bar icons)
├── android/               Kotlin library engine (template package com.aura.music.library; re-packaged to org.yo.music.library)
└── web/                   the app UI
    ├── index.html         BUILT output (what the APK loads). Never hand-edit
    ├── build.py           python3 web/build.py: base page + steps -> index.html, then a syntax check
    └── src/               base/ (the user's page), engine/ (library JS), features/ (one folder per feature), steps/ (one file per step)
```

### A2. Build the APK (Linux)

```
unzip yo-kit.zip && cd yo
chmod +x *.sh
./setup-linux.sh            # once
./build-apk.sh --clean      # first build of this id (--clean regenerates build/app/android)
./build-apk.sh --install    # later builds; phone plugged in, USB debugging on. Uninstalls an existing org.yo.music first, then installs fresh
```

Output: `dist/yo-<version>-debug.apk`. Signed release: `./build-apk.sh --release` (keys in `~/.aura-music/keys`: **back them up**).
If a step fails, send `build/build.log`.

### A3. Change the UI

`web/index.html` is generated. Edit the source, regenerate, then rebuild the APK:

```
python3 web/build.py
```

Route guide (which file holds what, step map, names to grep): `docs/WEB-ROUTE-GUIDE.md`. Working rules: `docs/WEB-RULES.md`.

### A4. Current look (dark only, fixed colours, no Settings rows)

| Thing | Value | Where |
|---|---|---|
| Dark theme page background | `#3b3636` | step 30 CSS in `web/src/steps/` (search `dark theme:`) |
| Dark theme player screen + art card | `#242424` | same block |
| Light theme | **removed**: the app is dark only (no theme button, no Theme row; step 46) | `web/src/steps/` |

The Settings rows "Background colour" and "Player background" (colour picker, hex chip, Update / Reset) and their code
were removed. To change those colours, edit the two CSS lines in step 30 and regenerate.

### A5. First run on the phone

- Allow "Music and audio" when asked; the library scans once.
- Data lives in `Android/data/org.yo.music/files/` (aura-library, aura-ui, aura-art, aura-lyrics).
- `org.yo.music` is a new app next to `com.aura.music`; it starts empty. Uninstall the old one when done.
- "INSTALL_FAILED_UPDATE_INCOMPATIBLE": uninstall the old build first (debug and release keys differ).

### A6. Common problems

| Message | Fix |
|---|---|
| `cannot stat .../linux/app-template/package.json` | use this kit (it ships the file; the script also writes a default if missing) |
| `build/app/android was made for 'com.aura.music'` | handled automatically now: the old folder is deleted and regenerated |
| Java is not 17 | `./setup-linux.sh` (build-apk.sh finds JDK 17 itself if installed) |
| Gradle download fails | check internet / proxy, run again (it resumes) |

---

## B. Prompt (paste into an AI assistant together with this zip)

> You are continuing work on **yo**, an Android music player (Capacitor 6 WebView UI + Kotlin plugin `LocalMusic`,
> app id `org.yo.music`). I attached the full kit `yo/`. Read `docs/ABOUT.md`, then `docs/WEB-ROUTE-GUIDE.md` and `docs/WEB-RULES.md` before editing.
>
> Rules:
> 1. `web/index.html` is generated. Never hand-edit it. Edit `web/src/base/index.original.html`, `web/src/engine/`, `web/src/features/` or
>    a step file in `web/src/steps/` (prefer a new last step), then run `python3 web/build.py`. Every anchor must match exactly once.
> 2. `python3 web/build.py` also syntax-checks every inline script with `node --check`.
> 3. Do not invent `LocalMusic` plugin methods (contract in `docs/WEB-RULES.md`). Kotlin lives in `android/`; `install.sh` re-packages it.
> 4. The app is dark only (no light theme, no theme toggle). Keep fixed colours: page bg `#3b3636`, player bg `#242424`. No Settings rows for them.
> 5. If you add a step or feature, update `docs/WEB-ROUTE-GUIDE.md` (step map, names) and `docs/WEB-RULES.md` (shipped list).
> 6. Run `bash -n` on any `.sh` you touch. You cannot build the APK; I build it on Linux with `./build-apk.sh`.
> 7. Return the whole kit as `yo-kit.zip` with `yo/` at the top, same layout. Reply with: what changed, files / steps,
>    commands you ran, and what you could not test.
>
> My request: <write the change here>
