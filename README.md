# yo

Android music player: an HTML/JS UI in a Capacitor 6 WebView plus a Kotlin library engine (plugin `LocalMusic`). App id `org.yo.music`.

## Quick start (Linux)

```
chmod +x *.sh
./setup-linux.sh            # once: JDK 17, Node, Android SDK
./build-apk.sh --clean      # first build
./build-apk.sh --install    # later builds, phone plugged in with USB debugging
```

Output: `dist/yo-<version>-debug.apk`. If a step fails, send `build/build.log`.

## Change the UI

`web/index.html` is generated, never edit it. Edit `web/src/`, then:

```
python3 web/build.py        # rebuild index.html + syntax-check every inline script
./build-apk.sh              # rebuild the APK
```

## Layout

| Path | What |
|---|---|
| `web/src/base/` | the original page (`index.original.html`) |
| `web/src/engine/` | library engine, JS side (store, bridge, list UI) |
| `web/src/features/<feature>/` | one folder per feature, its JS and CSS together |
| `web/src/steps/` | one Python file per step, run in file-name order; `web/build.py` runs them |
| `web/index.html` | BUILT output the APK loads |
| `android/` | Kotlin library engine (re-packaged by `install.sh`) |
| `linux/app-template/` | `package.json`, Capacitor config, icons |
| `docs/` | `ABOUT.md` (guide + AI prompt), `WEB-ROUTE-GUIDE.md` (where is what), `WEB-RULES.md`, `PENDING-TASKS.md`, `APP-TOUR.md`, `SETUP-ORDER.md`, `tasks/` |

Start with `docs/ABOUT.md`; for the web code, `docs/WEB-ROUTE-GUIDE.md`.
