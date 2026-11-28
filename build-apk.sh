#!/usr/bin/env bash
# yo: build the Android APK on Linux.   Run ./setup-linux.sh once first.
#
#   ./build-apk.sh [--release] [--install] [--clean] [--app-id ID] [--app-name NAME] [--out DIR]
#     (default)        debug APK, signed with the Android debug key: installs on any phone with "install unknown apps" allowed
#     --release        optimised APK signed with YOUR key (~/.aura-music/keys, created on first use: BACK IT UP, you cannot
#                      update the app on a phone without it)
#     --install        after the build, `adb install -r` it on a connected phone (USB debugging on)
#     --clean          delete build/app/android first (regenerated from scratch)
#     --app-id ID      Android application id (default org.yo.music). Changing it later makes Android treat it as a NEW app
#     --app-name NAME  name under the icon (default "yo")
#     --out DIR        where the finished APK goes (default ./dist)
# Steps: preflight -> project scaffold (Capacitor 6) -> npm install -> cap add android -> install.sh (Kotlin library
# engine + plugin + manifest + Gradle) -> cap sync -> Gradle -> APK checks. Everything is logged to build/build.log.
# Re-running is safe: every step is idempotent.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"; cd "$HERE"
HOME_DIR="${AURA_HOME:-$HOME/.aura-music}"
# shellcheck disable=SC1091
[ -f "$HOME_DIR/env.sh" ] && . "$HOME_DIR/env.sh"

MODE=debug; INSTALL=0; CLEAN=0; APP_ID="org.yo.music"; APP_NAME="yo"; OUT="$HERE/dist"
while [ $# -gt 0 ]; do
  case "$1" in
    --release) MODE=release ;;
    --install) INSTALL=1 ;;
    --clean) CLEAN=1 ;;
    --app-id) shift; APP_ID="${1:-}" ;;
    --app-name) shift; APP_NAME="${1:-}" ;;
    --out) shift; OUT="$(mkdir -p "${1:-}" && cd "$1" && pwd)" ;;
    -h|--help) sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "ERROR: unknown option: $1 (see --help)" >&2; exit 1 ;;
  esac; shift
done
echo "$APP_ID" | grep -Eq '^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$' || { echo "ERROR: --app-id must look like com.example.app (lowercase letters, digits, _ ; at least two parts)" >&2; exit 1; }
case "$APP_NAME" in *'"'*|*'\'*|*'&'*|*'|'*|*'<'*|*'>'*|*"'"*|'') echo "ERROR: --app-name must not be empty or contain \" ' \\ & | < >" >&2; exit 1 ;; esac

BUILD="$HERE/build/app"; LOG="$HERE/build/build.log"
mkdir -p "$HERE/build" "$OUT"
exec > >(tee -a "$LOG") 2>&1
echo "=== yo build  $(date '+%F %T')  mode=$MODE  appId=$APP_ID ==="

step() { printf '\n[%s] %s\n' "$1" "$2"; }
die()  { printf '\nBUILD FAILED at: %s\n' "$*" >&2; printf 'Full log: %s\n' "$LOG" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

# ───────────────── 1. preflight ─────────────────
step 1/9 "Checking the tools"
[ "$(uname -s)" = Linux ] || die "this script is for Linux"
# Gradle 8.2 / Capacitor 6 need JDK 17. If the default java is something else (e.g. 21), look for an installed JDK 17
# and use it for this build; if there is none, run ./setup-linux.sh once (needs sudo) and load what it wrote.
jdk_major() { "$1" -version 2>&1 | grep -m1 ' version "' | sed 's/.* version "\([0-9]*\)\(\.\([0-9]*\)\)\{0,1\}.*/\1 \3/' | awk '{ if ($1==1) print $2; else print $1 }'; }
find_jdk17() {
  local c
  for c in "${JAVA_HOME:-}" /usr/lib/jvm/java-17-openjdk* /usr/lib/jvm/java-17* /usr/lib/jvm/temurin-17* /usr/lib/jvm/jdk-17* /usr/lib/jvm/*17*openjdk* /usr/lib/jvm/default-java "$HOME"/.sdkman/candidates/java/17* "$HOME"/.jdks/*17* /opt/jdk-17* /opt/java/openjdk; do
    [ -n "$c" ] && [ -x "$c/bin/javac" ] && [ -x "$c/bin/java" ] || continue
    [ "$(jdk_major "$c/bin/java")" = "17" ] && { echo "$c"; return 0; }
  done
  return 1
}
use_jdk() { export JAVA_HOME="$1"; export PATH="$1/bin:$PATH"; hash -r; }
CUR=""; if have java && have javac; then CUR="$(jdk_major "$(command -v java)")"; fi
if [ "$CUR" != "17" ]; then
  if J17="$(find_jdk17)"; then
    echo "  default java is ${CUR:-missing}; using the JDK 17 found at $J17"
    use_jdk "$J17"
  else
    echo "  no JDK 17 found (default java: ${CUR:-none}). Running ./setup-linux.sh to install it (needs sudo)..."
    [ -t 0 ] || die "no JDK 17 and no terminal to ask for sudo. Run ./setup-linux.sh yourself, then ./build-apk.sh again"
    bash "$HERE/setup-linux.sh" --yes || die "setup-linux.sh failed (see above)"
    # shellcheck disable=SC1091
    [ -f "$HOME_DIR/env.sh" ] && . "$HOME_DIR/env.sh"
    J17="$(find_jdk17)" || die "JDK 17 still not found after setup. Install it (Debian/Ubuntu: sudo apt install openjdk-17-jdk) and re-run"
    use_jdk "$J17"
  fi
fi
have java && have javac || die "JDK not found. Run ./setup-linux.sh"
JV="$(jdk_major "$(command -v java)")"
[ "$JV" = "17" ] || die "Java ${JV:-?} is active but Gradle 8.2 (Capacitor 6) needs JDK 17. Set JAVA_HOME to a JDK 17 or run ./setup-linux.sh"
have node && have npm || die "Node/npm not found. Run ./setup-linux.sh"
[ "$(node -p 'process.versions.node.split(".")[0]')" -ge 18 ] || die "Node $(node -v) is too old (need 18+). Run ./setup-linux.sh"
SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
[ -n "$SDK" ] && [ -d "$SDK" ] || die "ANDROID_HOME is not set / not a folder. Run ./setup-linux.sh (it writes $HOME_DIR/env.sh)"
[ -d "$SDK/platforms/android-34" ] || die "Android platform 34 missing in $SDK. Run ./setup-linux.sh"
BT="$(ls -d "$SDK"/build-tools/34.* 2>/dev/null | sort -V | tail -1 || true)"; [ -n "$BT" ] || die "Android build-tools 34 missing in $SDK. Run ./setup-linux.sh"
[ -f "$SDK/licenses/android-sdk-license" ] || die "Android SDK licenses not accepted. Run ./setup-linux.sh"
export ANDROID_HOME="$SDK" ANDROID_SDK_ROOT="$SDK"
echo "  JDK $JV | Node $(node -v) | SDK $SDK | build-tools $(basename "$BT")"
[ -f "$HERE/web/index.html" ] && [ -f "$HERE/install.sh" ] && [ -d "$HERE/android/src/main/kotlin" ] || die "run this from the unzipped yo folder (web/index.html, install.sh, android/ expected)"

# ───────────────── 2. (no tests in this kit) ─────────────────
step 2/9 "Nothing to test here (APK-only kit)"

# ───────────────── 3. project scaffold ─────────────────
step 3/9 "Preparing the Capacitor project in build/app"
[ "$CLEAN" = 1 ] && { echo "  --clean: removing build/app/android"; rm -rf "$BUILD/android"; }
mkdir -p "$BUILD/www"
# package.json / capacitor.config.json normally come from the original kit (linux/app-template/). The update zip does not
# contain them, so when they are missing they are written here (Capacitor 6, webDir www).
TPL="$HERE/linux/app-template"
if [ -f "$TPL/package.json" ]; then cp "$TPL/package.json" "$BUILD/package.json"
else
  echo "  linux/app-template/package.json not found: writing a default one"
  cat > "$BUILD/package.json" <<'PKGEOF'
{
  "name": "yo",
  "version": "1.0.0",
  "private": true,
  "description": "yo music player (Capacitor Android)",
  "dependencies": {
    "@capacitor/android": "^6.1.0",
    "@capacitor/app": "^6.0.0",
    "@capacitor/core": "^6.1.0"
  },
  "devDependencies": {
    "@capacitor/cli": "^6.1.0"
  }
}
PKGEOF
fi
if [ -f "$TPL/capacitor.config.json" ]; then sed "s|@APP_ID@|$APP_ID|g; s|@APP_NAME@|$APP_NAME|g" "$TPL/capacitor.config.json" > "$BUILD/capacitor.config.json"
else
  echo "  linux/app-template/capacitor.config.json not found: writing a default one"
  printf '{\n  "appId": "%s",\n  "appName": "%s",\n  "webDir": "www",\n  "android": { "allowMixedContent": false }\n}\n' "$APP_ID" "$APP_NAME" > "$BUILD/capacitor.config.json"
fi
cp "$HERE/web/index.html" "$BUILD/www/index.html"
echo "  www/index.html = $(wc -c < "$BUILD/www/index.html") bytes"

# ───────────────── 4. npm + Android platform ─────────────────
step 4/9 "npm install + Capacitor Android platform"
cd "$BUILD"
# npm is the slow part: skip it when node_modules already matches package.json (stamp file), otherwise prefer the local cache
if [ -x node_modules/.bin/cap ] && [ -f .pkg.stamp ] && cmp -s package.json .pkg.stamp; then
  echo "  node_modules up to date (skipping npm install)"
else
  npm install --no-audit --no-fund --no-progress --prefer-offline --fetch-retries=5 --fetch-timeout=120000 --loglevel=error || die "npm install (internet?)"
  cp package.json .pkg.stamp
fi
npx --no-install cap telemetry off >/dev/null 2>&1 || true
if [ -d android/app/src/main ]; then
  EXIST_ID="$(sed -n 's/.*applicationId[[:space:]]*"\([^"]*\)".*/\1/p' android/app/build.gradle | head -1)"
  if [ -n "$EXIST_ID" ] && [ "$EXIST_ID" != "$APP_ID" ]; then
    echo "  build/app/android was made for '$EXIST_ID', not '$APP_ID': deleting it and creating a new one"
    rm -rf android; npx --no-install cap add android || die "cap add android"
  else
    echo "  android/ already exists (kept; use --clean to regenerate)"
  fi
else
  npx --no-install cap add android || die "cap add android"
fi
[ -d android/app/src/main ] || die "Capacitor did not create android/app/src/main"
cd "$HERE"

# ───────────────── 5. install the library engine ─────────────────
step 5/9 "Installing the Kotlin library engine + plugin (install.sh)"
bash "$HERE/install.sh" "$BUILD" || die "install.sh (see its message above; nothing is half-written, rollback info is in build/app/aura-install-backup-*)"

# ───────────────── 6. Gradle settings ─────────────────
step 6/9 "App icon + Gradle settings"
ICONS="$HERE/linux/app-template/icons"; RES="$BUILD/android/app/src/main/res"
if [ -d "$ICONS/mipmap-xxxhdpi" ] && [ -d "$RES" ]; then
  for d in mdpi hdpi xhdpi xxhdpi xxxhdpi; do
    mkdir -p "$RES/mipmap-$d"; rm -f "$RES/mipmap-$d"/ic_launcher*.webp
    cp "$ICONS/mipmap-$d/ic_launcher.png" "$ICONS/mipmap-$d/ic_launcher_round.png" "$ICONS/mipmap-$d/ic_launcher_foreground.png" "$RES/mipmap-$d/"
  done
  mkdir -p "$RES/values" "$RES/mipmap-anydpi-v26"
  printf '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">%s</color>\n</resources>\n' "$(tr -d '[:space:]' < "$ICONS/BG_COLOR.txt")" > "$RES/values/ic_launcher_background.xml"
  for n in ic_launcher ic_launcher_round; do
    printf '<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@color/ic_launcher_background"/>\n    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n</adaptive-icon>\n' > "$RES/mipmap-anydpi-v26/$n.xml"
  done
  echo "  app icon installed (linux/app-template/icons)"
  # the launcher name: cap add android writes it once, so refresh it on every build
  SX="$RES/values/strings.xml"
  if [ -f "$SX" ]; then
    sed -i "s|\(<string name=\"app_name\">\)[^<]*|\1$APP_NAME|; s|\(<string name=\"title_activity_main\">\)[^<]*|\1$APP_NAME|" "$SX"
    echo "  app name: $APP_NAME"
  fi
else echo "  (no icon folder: default Capacitor icon kept)"; fi
# notification / lock screen player icons (play, pause, previous, next, small status icon)
DRW="$HERE/android/src/main/res/drawable"
if [ -d "$DRW" ] && [ -d "$RES" ]; then
  mkdir -p "$RES/drawable"; cp "$DRW"/*.xml "$RES/drawable/"
  echo "  notification icons copied ($(ls "$DRW"/*.xml | wc -l) drawables)"
else echo "  (no notification icons found: the notification falls back to Android's built-in ones)"; fi
# small status icon from the logo (drawable-*/ic_stat_yo.png), only when the kit does not ship its own ic_stat_yo.xml
if [ -d "$RES" ] && [ ! -f "$DRW/ic_stat_yo.xml" ] && [ -d "$ICONS/drawable-xxxhdpi" ]; then
  for d in mdpi hdpi xhdpi xxhdpi xxxhdpi; do mkdir -p "$RES/drawable-$d"; cp "$ICONS/drawable-$d/ic_stat_yo.png" "$RES/drawable-$d/"; done
  echo "  status-bar icon ic_stat_yo installed from the logo"
fi
printf 'sdk.dir=%s\n' "$SDK" > "$BUILD/android/local.properties"
GP="$BUILD/android/gradle.properties"; touch "$GP"
if grep -q '^org.gradle.jvmargs' "$GP"; then sed -i 's|^org.gradle.jvmargs.*|org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8|' "$GP"; else echo 'org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8' >> "$GP"; fi
grep -q '^android.useAndroidX' "$GP" || echo 'android.useAndroidX=true' >> "$GP"
grep -q '^android.nonTransitiveRClass' "$GP" || echo 'android.nonTransitiveRClass=true' >> "$GP"
chmod +x "$BUILD/android/gradlew"
echo "  local.properties + gradle.properties written"

# ───────────────── 7. cap sync ─────────────────
step 7/9 "Copying the web app into the Android project (cap sync)"
( cd "$BUILD" && npx --no-install cap sync android ) || die "cap sync"

# ───────────────── 8. Gradle build ─────────────────
step 8/9 "Gradle build ($MODE). The first run downloads Gradle + Android libraries and can take 5-15 minutes"
cd "$BUILD/android"
# Slow / flaky network: Gradle's wrapper gives up after 10 s by default. Use 5 min, the smaller "-bin" distribution, and retry.
WP="gradle/wrapper/gradle-wrapper.properties"
if [ -f "$WP" ]; then
  sed -i 's|^networkTimeout=.*|networkTimeout=300000|' "$WP"; grep -q '^networkTimeout=' "$WP" || echo 'networkTimeout=300000' >> "$WP"
  sed -i 's|\(gradle-[0-9.]*\)-all\.zip|\1-bin.zip|' "$WP"
fi
n=0; until ./gradlew --version >/dev/null 2>&1; do
  n=$((n+1)); [ "$n" -lt 4 ] || die "could not download Gradle after 4 tries (check your internet/proxy: can you open https://services.gradle.org/distributions/ in a browser? Then run ./build-apk.sh again, it resumes)"
  echo "  Gradle download failed, retry $n/3 in 5 s..."; sleep 5
done
if [ "$MODE" = release ]; then TASK=:app:assembleRelease; else TASK=:app:assembleDebug; fi
./gradlew "$TASK" --console=plain --warning-mode=summary || die "Gradle $TASK (the first error above is the one to read; if it mentions Kotlin, send build/build.log)"
cd "$HERE"
VER="$(node -p "require('$BUILD/package.json').version")"
APKDIR="$BUILD/android/app/build/outputs/apk/$MODE"
if [ "$MODE" = release ]; then
  RAW="$(ls "$APKDIR"/*-unsigned.apk 2>/dev/null | head -1 || true)"; [ -n "$RAW" ] || die "no unsigned release APK in $APKDIR"
  KEYS="$HOME_DIR/keys"; KS="$KEYS/aura-release.jks"; PWF="$KEYS/aura-release.pass"
  if [ ! -f "$KS" ]; then
    echo "  creating your release key in $KEYS (BACK THIS FOLDER UP: without it you cannot update the app)"
    mkdir -p "$KEYS"; chmod 700 "$KEYS"
    head -c 48 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 24 > "$PWF"; chmod 600 "$PWF"
    keytool -genkeypair -keystore "$KS" -alias aura -keyalg RSA -keysize 2048 -validity 10000 -storepass "$(cat "$PWF")" -keypass "$(cat "$PWF")" -dname "CN=Aura Music, O=Aura, C=US" >/dev/null 2>&1 || die "keytool could not create the key"
  fi
  ALIGNED="$BUILD/aura-aligned.apk"; rm -f "$ALIGNED"
  "$BT/zipalign" -p -f 4 "$RAW" "$ALIGNED" || die "zipalign"
  FINAL="$OUT/yo-$VER-release.apk"
  "$BT/apksigner" sign --ks "$KS" --ks-key-alias aura --ks-pass "file:$PWF" --key-pass "file:$PWF" --out "$FINAL" "$ALIGNED" || die "apksigner"
  "$BT/apksigner" verify "$FINAL" >/dev/null || die "apksigner verify"
  rm -f "$ALIGNED"
else
  RAW="$APKDIR/app-debug.apk"; [ -f "$RAW" ] || die "no debug APK at $RAW"
  FINAL="$OUT/yo-$VER-debug.apk"; cp "$RAW" "$FINAL"
fi

# ───────────────── 9. checks on the finished APK ─────────────────
step 9/9 "Checking the APK"
echo "  file    : $FINAL ($(du -h "$FINAL" | cut -f1))"
echo "  sha256  : $(sha256sum "$FINAL" | cut -d' ' -f1)"
BADGE="$("$BT/aapt2" dump badging "$FINAL" 2>/dev/null || true)"
grep -E "^package:|^sdkVersion:|^targetSdkVersion:|uses-permission: name='android.permission.(READ_MEDIA_AUDIO|READ_EXTERNAL_STORAGE)'" <<<"$BADGE" | sed 's/^/  /' || true
FAILS=0
# (here-strings and counted greps, not `| grep -q`: with pipefail an early-exiting grep makes the writer die of SIGPIPE and the check would fail by mistake)
grep -q "name='$APP_ID'" <<<"$BADGE" || { echo "  CHECK FAILED: package name is not $APP_ID"; FAILS=$((FAILS+1)); }
grep -q "READ_MEDIA_AUDIO" <<<"$BADGE" || { echo "  CHECK FAILED: READ_MEDIA_AUDIO permission missing (the app could not read music on Android 13+)"; FAILS=$((FAILS+1)); }
for P in FOREGROUND_SERVICE FOREGROUND_SERVICE_MEDIA_PLAYBACK POST_NOTIFICATIONS; do
  grep -q "uses-permission: name='android.permission.$P'" <<<"$BADGE" || { echo "  CHECK FAILED: $P permission missing (notification / lock screen player)"; FAILS=$((FAILS+1)); }
done
NSVC="$(unzip -p "$FINAL" 'classes*.dex' 2>/dev/null | grep -ac "MediaNotifService" || true)"
[ "${NSVC:-0}" -gt 0 ] || { echo "  CHECK FAILED: MediaNotifService not found in the APK"; FAILS=$((FAILS+1)); }
NPLUG="$(unzip -p "$FINAL" 'classes*.dex' 2>/dev/null | grep -ac "LocalMusicPlugin" || true)"
if [ "${NPLUG:-0}" -gt 0 ]; then echo "  OK      : the Kotlin LocalMusicPlugin is inside the APK"; else echo "  CHECK FAILED: LocalMusicPlugin not found in the APK"; FAILS=$((FAILS+1)); fi
NIDX="$(unzip -l "$FINAL" 2>/dev/null | grep -c "assets/public/index.html" || true)"
if [ "${NIDX:-0}" -gt 0 ]; then echo "  OK      : web app (index.html) is inside the APK"; else echo "  CHECK FAILED: assets/public/index.html missing"; FAILS=$((FAILS+1)); fi
# data folder: the plugin must use Android/data/<appId>/files (LocalMusicPlugin.kt "dataRoot"); only a warning (minified builds rename it)
NROOT="$(unzip -p "$FINAL" 'classes*.dex' 2>/dev/null | grep -ac "dataRoot" || true)"
if [ "${NROOT:-0}" -gt 0 ]; then echo "  OK      : data goes to Android/data/$APP_ID/files"; else echo "  WARNING : dataRoot not found in the APK: the library may be stored in the private folder instead of Android/data/$APP_ID (is the kit's LocalMusicPlugin.kt the new one?)"; fi
[ "$FAILS" = 0 ] || die "$FAILS APK check(s) failed (above)"

if [ "$INSTALL" = 1 ]; then
  echo; echo "Installing on the connected phone…"
  have adb || die "adb not found (run ./setup-linux.sh)"
  adb get-state >/dev/null 2>&1 || die "no phone found: plug it in, enable USB debugging, accept the prompt on the phone, check 'adb devices'"
  # UPGRADE IN PLACE: `adb install -r` keeps the app's data (Android/data/$APP_ID: favorites, playlists, settings, library.db, data.db).
  # The app is only uninstalled when Android refuses the upgrade (different signing key); its data folder is then copied to
  # ./backup/ first and pushed back after the install (best effort: newer Android versions may not let adb see that folder).
  if adb install -r "$FINAL"; then
    echo "  installed over the old version: your data was kept"
  else
    echo "  upgrade refused (usually: the installed app was signed with another key)."
    if adb shell pm list packages 2>/dev/null | tr -d '\r' | grep -qx "package:$APP_ID"; then
      BK="$HERE/backup/$APP_ID-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$BK"
      if adb pull "/sdcard/Android/data/$APP_ID/files" "$BK" >/dev/null 2>&1 && [ -n "$(ls -A "$BK" 2>/dev/null)" ]; then echo "  data copied to $BK"; else echo "  could not copy the data folder (the phone does not let adb read it); backup folder is empty"; fi
      adb uninstall "$APP_ID" >/dev/null 2>&1 || die "adb uninstall $APP_ID"
      adb install -r "$FINAL" || die "adb install"
      if [ -d "$BK/files" ] && adb push "$BK/files/." "/sdcard/Android/data/$APP_ID/files/" >/dev/null 2>&1; then echo "  data put back on the phone"; else echo "  data NOT put back automatically; the copy stays in $BK"; fi
    else
      die "adb install failed"
    fi
  fi
  adb shell monkey -p "$APP_ID" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1 && echo "  app started on the phone"
fi

echo
echo "DONE.  APK: $FINAL"
echo "Put it on the phone: adb install -r '$FINAL'   (or copy the file to the phone and open it)."
echo "Then follow the first-run checklist in docs/ABOUT.md. If anything fails, send build/build.log."
