# yo kit update — app id `org.yo.music`

Unzip this over your existing yo kit folder (same layout; replaces the files listed below).

## Run order (Linux, x86_64)

1. `chmod +x *.sh`
2. `./setup-linux.sh`            once: JDK 17, Node, Android SDK (needs sudo for system packages). `--check` only reports.
3. `./build-apk.sh --clean`      first build with the new id (`--clean` because `build/app/android` was made for com.aura.music).
   It runs by itself, in this order: preflight -> scaffold -> npm + `cap add android` -> `install.sh` (Kotlin engine,
   plugin, manifest) -> icons + Gradle settings -> `cap sync` -> Gradle -> APK checks.
   Do NOT run `install.sh` by hand first; `build-apk.sh` calls it at the right moment.
4. `./build-apk.sh --install`   later builds (phone plugged in, USB debugging on).
   APK: `dist/yo-<version>-debug.apk`. For a signed release use `--release` (back up `~/.aura-music/keys`).

## What changed

| File | Change |
|---|---|
| `build-apk.sh` | default app id `org.yo.music`; installs `ic_stat_yo` status-bar icon; checks the APK for the Android/data folder code |
| `linux/app-template/icons/` | launcher icons + `BG_COLOR.txt` (#36492E) made from the new logo; `drawable-*/ic_stat_yo.png` |
| `android/src/main/kotlin/com/aura/music/library/LocalMusicPlugin.kt` | data folders now in `Android/data/org.yo.music/files/` (see `dataRoot`) |
| `web/` | colour rows show the hex as text (step 43); storage key `org.yo.music.state.v1` (step 44) |
| `setup-linux.sh`, `install.sh` | unchanged |

`install.sh` puts the Kotlin code in the package of MainActivity (+ `.library`), so with `org.yo.music` it becomes
`org.yo.music.library` by itself; the `com/aura/music/library` folder in this kit is only the template.

## After install on the phone

- Allow "Music and audio" when asked; the library then scans once.
- Data lives in `Android/data/org.yo.music/files/` (aura-library, aura-ui, aura-art, aura-lyrics).
- `org.yo.music` is a new app: it installs next to `com.aura.music` and starts empty. Uninstall the old one when you are done.

## Update: clean installs

- `./build-apk.sh --install` now upgrades in place (`adb install -r`): favorites, playlists, settings and the library stay. Only if Android refuses the upgrade (other signing key) is the app uninstalled; its data folder is copied to `backup/` first and pushed back after the install (best effort).
- If `build/app/android` was made for another app id, `build-apk.sh` deletes it and regenerates it by itself (`--clean` is no longer needed for that).
