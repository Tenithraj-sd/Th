# Offline Player (Flutter) — Windows 11

Flutter rewrite of the Offline Player: same look, gestures, menus, shortcuts and features, now on a Flutter UI with the
**libmpv** engine (via `media_kit`) instead of VLC + Electron. No VLC install needed.

## Get the .exe - fully on GitHub (Codespaces), nothing installed on your PC

**One-time setup (5 minutes)**
1. github.com -> **New repository** -> name `offline-player` -> Private -> *Create repository*.
2. On the new repo page click **Code -> Codespaces -> Create codespace on main**. Wait until the terminal appears.
3. Drag `offline_player_flutter.zip` from your PC into the Codespace **Explorer** panel (left side), then in the terminal:
   ```bash
   unzip -q offline_player_flutter.zip && cp -r offline_player/. . && rm -rf offline_player offline_player_flutter.zip
   bash tools/cs.sh setup
   ```

**Every build**
```bash
bash tools/cs.sh check     # ~1 min: pub get + analyze + tests (finds code errors)
bash tools/cs.sh build     # check -> push -> GitHub's Windows runner builds -> exe lands in ./dist  (~10-15 min)
```
When it says DONE: Explorer -> `dist` -> right-click `OfflinePlayer-Setup.exe` (and the portable zip) -> **Download**.
Publish a downloadable release page instead: `bash tools/cs.sh release v1.0.0`.

If the build fails the log's failing lines are printed - paste them to Claude. If `git push` complains about *workflow*, run
`GITHUB_TOKEN= gh auth login --scopes workflow --web` once, then `gh auth setup-git`, and re-run the build.
The build can also be started by hand: repo -> **Actions -> Build Windows exe -> Run workflow**, then `bash tools/cs.sh fetch`.

**Alternative:** on a Windows 11 PC with Flutter + Visual Studio 2022 (C++ workload) double-click `build.bat`.

> A Windows exe can't be compiled on Linux, so the Codespace only edits/checks the code and GitHub's free Windows runner compiles it.

## What is included
Drag & drop (files, folders, subtitles), paste links/magnets (Ctrl+V), gestures (click = play/pause, double-click sides = ±10 s with
arrow animation, double-click centre = fullscreen, wheel = volume), full shortcut chart with rebinding (K), hidden top menu,
playlist (swipe to remove, press & hold to reorder), speed / aspect panels, skip Intro/Recap/Preview/Credits and Next episode,
resume ("Continue from"), screenshot & crop (Shift+S), rename/edit title (F2), subtitle appearance, audio/subtitle sync,
audio device, always on top, custom colours, single instance + "Open with".
Magnet / .torrent streaming uses the bundled WebTorrent engine through a portable `node.exe` that the build adds.

## Removed on purpose
Effects & Filters (equalizer / video adjustments) and Codec information.

## Layout
```
lib/core   controller (all playback logic), keys, util, torrent, single_instance
lib/ui     home (page + gestures), controls, panels, menubar, dialogs, keys_dialog, frame_crop, common
assets/torrent   sidecar.mjs + torrent.bundle.mjs
tools      scaffold_windows.ps1, package_windows.ps1, cs.sh (Codespaces helper)
.devcontainer   Codespace definition (installs Flutter automatically)
.github/workflows/build-windows.yml   the Windows build
installer  offline_player.iss (Inno Setup)
```
