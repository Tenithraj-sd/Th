#!/usr/bin/env bash
# yo library engine: installer for a Capacitor Android project.   (PROMPT.md tasks B2-B6)
#
#   bash install.sh [PROJECT_DIR] [--dry-run] [--package com.your.app] [--no-web]
#   bash install.sh [PROJECT_DIR] --rollback <aura-install-backup-DIR>
#
# PROJECT_DIR = the Capacitor project root (contains android/), or the android/ folder itself. Default: .
# What it does (every step is idempotent: a second run changes nothing):
#   1. detects the Android package, MainActivity, old LocalMusicPlugin, Capacitor / SDK / Kotlin facts
#   2. copies the Kotlin engine into  app/src/main/java/<package>/library/  (package line + imports rewritten)
#   3. backs up and removes the old LocalMusicPlugin.java / .kt
#   4. registers LocalMusicPlugin in MainActivity (Java or Kotlin)
#   5. AndroidManifest.xml: READ_MEDIA_AUDIO, READ_EXTERNAL_STORAGE (maxSdkVersion 32), VIBRATE, FOREGROUND_SERVICE(+_MEDIA_PLAYBACK),
#      POST_NOTIFICATIONS, WAKE_LOCK and the MediaNotifService <service> (foregroundServiceType=mediaPlayback)
#   6. Gradle: Kotlin plugin + kotlinOptions, only when the project has no Kotlin yet (Groovy DSL only)
#   7. copies web/index.html over the app's index.html (capacitor.config webDir and android assets/public)
# Every file it changes is first copied to <PROJECT_DIR>/aura-install-backup-<time>/files/ ; --rollback undoes a run.
# Needs: bash, sed, awk, grep, find, cmp, cp, date. No python, no network.

HERE="$(cd "$(dirname "$0")" && pwd)"
PLACEHOLDER_PKG="com.aura.music.library"
KOTLIN_VERSION_DEFAULT="1.9.24"
DRY=0; NOWEB=0; PKG_OVERRIDE=""; ROLLBACK=""; PROJECT=""

die()  { echo "ERROR: $*" >&2; exit 2; }
say()  { echo "$*"; }
WARNS=(); CHANGED=(); CREATED=(); UNCHANGED=(); NOTES=()
warn() { WARNS[${#WARNS[@]}]="$*"; }
note() { NOTES[${#NOTES[@]}]="$*"; }

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --no-web) NOWEB=1 ;;
    --package) shift; PKG_OVERRIDE="${1:-}"; [ -n "$PKG_OVERRIDE" ] || die "--package needs a value" ;;
    --rollback) shift; ROLLBACK="${1:-}"; [ -n "$ROLLBACK" ] || die "--rollback needs the backup folder" ;;
    -h|--help) sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) die "unknown option: $1 (see --help)" ;;
    *) [ -z "$PROJECT" ] || die "more than one project directory given"; PROJECT="$1" ;;
  esac
  shift
done

# ───────────────────────── B2: locate the project ─────────────────────────
[ -n "$PROJECT" ] || PROJECT="."
[ -d "$PROJECT" ] || die "not a directory: $PROJECT"
ROOT="$(cd "$PROJECT" && pwd)"
if   [ -d "$ROOT/android/app/src/main" ]; then ANDROID="$ROOT/android"
elif [ -d "$ROOT/app/src/main" ];        then ANDROID="$ROOT"; ROOT="$(dirname "$ROOT")"
else die "no Android project found in '$ROOT': expected <dir>/android/app/src/main (Capacitor project root) or <dir>/app/src/main (the android folder)"; fi
APP="$ANDROID/app"; MAIN="$APP/src/main"
MANIFEST="$MAIN/AndroidManifest.xml"
rel() { local p="$1"; case "$p" in "$ROOT"/*) echo "${p#$ROOT/}" ;; *) echo "$p" ;; esac; }

# ───────────────────────── rollback mode ─────────────────────────
if [ -n "$ROLLBACK" ]; then
  B="$ROLLBACK"; [ -d "$B" ] || B="$ROOT/$ROLLBACK"
  [ -d "$B/files" ] || [ -f "$B/INSTALLED.txt" ] || die "'$ROLLBACK' is not an aura-install-backup folder"
  if [ -f "$B/INSTALLED.txt" ]; then
    while IFS= read -r f; do
      [ -n "$f" ] || continue
      if [ "$DRY" = 1 ]; then say "would delete  $f"; else rm -f "$ROOT/$f"; say "deleted      $f"; d="$(dirname "$ROOT/$f")"; rmdir "$d" 2>/dev/null; fi
    done < "$B/INSTALLED.txt"
  fi
  if [ -d "$B/files" ]; then
    ( cd "$B/files" && find . -type f | sed 's#^\./##' ) | while IFS= read -r f; do
      if [ "$DRY" = 1 ]; then say "would restore $f"; else mkdir -p "$(dirname "$ROOT/$f")"; cp -p "$B/files/$f" "$ROOT/$f"; say "restored     $f"; fi
    done
  fi
  say "Rollback $( [ "$DRY" = 1 ] && echo '(dry run) ' )done. The backup folder was kept: $B"
  exit 0
fi

[ -f "$MANIFEST" ] || die "AndroidManifest.xml not found at $(rel "$MANIFEST")"
SRCKT="$HERE/android/src/main/kotlin/com/aura/music/library"
[ -d "$SRCKT" ] || die "the Kotlin sources are not next to install.sh (expected $SRCKT): run install.sh from the unzipped yo folder"
[ -f "$HERE/web/index.html" ] || [ "$NOWEB" = 1 ] || die "web/index.html missing next to install.sh (or pass --no-web)"

# helpers to read facts out of source files
pkg_of()   { sed -n 's/^[[:space:]]*package[[:space:]][[:space:]]*\([A-Za-z0-9_.]*\).*/\1/p' "$1" | head -1; }
find_src() { find "$MAIN/java" "$MAIN/kotlin" -type f \( -name "$1" \) 2>/dev/null | sort; }
first_of() { head -1; }

MAIN_ACT=""
for f in $(find_src 'MainActivity.java' ; find_src 'MainActivity.kt'); do
  if grep -q "BridgeActivity" "$f"; then MAIN_ACT="$f"; break; fi
done
[ -n "$MAIN_ACT" ] || die "no MainActivity extending BridgeActivity under $(rel "$MAIN")/java or /kotlin. Register the plugin by hand: registerPlugin(LocalMusicPlugin.class) before super.onCreate()"
MAIN_PKG="$(pkg_of "$MAIN_ACT")"
OLD_LIST="$(find_src 'LocalMusicPlugin.java'; find_src 'LocalMusicPlugin.kt')"
OLD_PKG=""; [ -n "$OLD_LIST" ] && OLD_PKG="$(pkg_of "$(echo "$OLD_LIST" | head -1)")"

# gradle files (Groovy DSL only is edited)
ROOT_GRADLE="$ANDROID/build.gradle"; APP_GRADLE="$APP/build.gradle"
KTS=0; { [ -f "$ANDROID/build.gradle.kts" ] || [ -f "$APP/build.gradle.kts" ]; } && KTS=1
gfile() { [ -f "$1" ] && cat "$1" 2>/dev/null; }
ALLGRADLE="$(gfile "$ROOT_GRADLE"; gfile "$APP_GRADLE"; gfile "$ANDROID/build.gradle.kts"; gfile "$APP/build.gradle.kts"; gfile "$ANDROID/variables.gradle")"
NAMESPACE="$(echo "$ALLGRADLE" | sed -n 's/^[[:space:]]*namespace[[:space:]=]*["'"'"']\([^"'"'"']*\)["'"'"'].*/\1/p' | head -1)"
APPID="$(echo "$ALLGRADLE" | sed -n 's/^[[:space:]]*applicationId[[:space:]=]*["'"'"']\([^"'"'"']*\)["'"'"'].*/\1/p' | head -1)"
gnum() { echo "$ALLGRADLE" | sed -n "s/^[[:space:]]*$1[[:space:]=]*\([0-9][0-9]*\).*/\1/p" | head -1; }
MINSDK="$(gnum minSdkVersion)"; [ -n "$MINSDK" ] || MINSDK="$(gnum minSdk)"
TARGETSDK="$(gnum targetSdkVersion)"; [ -n "$TARGETSDK" ] || TARGETSDK="$(gnum targetSdk)"
COMPILESDK="$(gnum compileSdkVersion)"; [ -n "$COMPILESDK" ] || COMPILESDK="$(gnum compileSdk)"
AGP="$(echo "$ALLGRADLE" | sed -n 's/.*com\.android\.tools\.build:gradle:\([0-9][0-9.]*\).*/\1/p' | head -1)"
HAS_KOTLIN=0; echo "$ALLGRADLE" | grep -Eq "kotlin-android|org\.jetbrains\.kotlin\.android|kotlin-gradle-plugin" && HAS_KOTLIN=1
CAPVER=""
if [ -f "$ROOT/node_modules/@capacitor/android/package.json" ]; then
  CAPVER="$(sed -n 's/.*"version"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$ROOT/node_modules/@capacitor/android/package.json" | head -1)"
fi
[ -n "$CAPVER" ] || { [ -f "$ROOT/package.json" ] && CAPVER="$(sed -n 's/.*"@capacitor\/android"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1 (package.json range)/p' "$ROOT/package.json" | head -1)"; }
WEBDIR=""; CAPCFG=""
for c in capacitor.config.json capacitor.config.ts capacitor.config.js; do [ -f "$ROOT/$c" ] && { CAPCFG="$c"; break; }; done
if [ -n "$CAPCFG" ]; then
  WEBDIR="$(sed -n 's/.*webDir[^A-Za-z]*[:=][[:space:]]*["'"'"']\([^"'"'"']*\)["'"'"'].*/\1/p; s/.*"webDir"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$ROOT/$CAPCFG" | head -1)"
fi

# which package gets the new code: <MainActivity package>.library
BASEPKG="${PKG_OVERRIDE:-$MAIN_PKG}"
[ -n "$BASEPKG" ] || BASEPKG="${NAMESPACE:-$APPID}"
[ -n "$BASEPKG" ] || die "could not detect the app package (no 'package' line in MainActivity, no namespace/applicationId). Pass --package com.your.app"
echo "$BASEPKG" | grep -Eq '^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)+$' || die "'$BASEPKG' is not a valid package name"
NEWPKG="$BASEPKG.library"
PKGPATH="$(echo "$NEWPKG" | tr '.' '/')"
JAVADIR="$MAIN/java"; LIBDIR="$JAVADIR/$PKGPATH"

# ───────────────────────── report (B1 facts) ─────────────────────────
say "Aura library installer$( [ "$DRY" = 1 ] && echo ' (DRY RUN: nothing is written)' )"
say "  project root      : $ROOT"
say "  android folder    : $(rel "$ANDROID")"
say "  MainActivity      : $(rel "$MAIN_ACT")   (package ${MAIN_PKG:-?})"
say "  old plugin        : $( [ -n "$OLD_LIST" ] && echo "$OLD_LIST" | while read -r f; do printf '%s ' "$(rel "$f")"; done || echo none )${OLD_PKG:+ (package $OLD_PKG)}"
say "  new code package  : $NEWPKG"
say "  namespace / appId : ${NAMESPACE:-?} / ${APPID:-?}"
say "  Capacitor         : ${CAPVER:-unknown}"
say "  minSdk/target/cmp : ${MINSDK:-?} / ${TARGETSDK:-?} / ${COMPILESDK:-?}    AGP: ${AGP:-?}"
say "  Kotlin plugin     : $( [ "$HAS_KOTLIN" = 1 ] && echo present || echo 'absent (Java-only project)' )    Gradle DSL: $( [ "$KTS" = 1 ] && echo 'Kotlin DSL (.kts)' || echo Groovy )"
say "  webDir            : ${WEBDIR:-?} (${CAPCFG:-no capacitor.config})"
[ -n "$MINSDK" ] && [ "$MINSDK" -lt 21 ] 2>/dev/null && warn "minSdk $MINSDK is below 21: the engine was only compile-checked for API 21+"
[ -n "$MAIN_PKG" ] && [ -n "$NAMESPACE" ] && [ "$MAIN_PKG" != "$NAMESPACE" ] && note "MainActivity package ($MAIN_PKG) differs from namespace ($NAMESPACE): the new code goes next to MainActivity"
case "$CAPVER" in 3*|4*|5*|"^3"*|"^4"*|"^5"*) warn "Capacitor $CAPVER: the plugin was compile-checked against 6.2.1 only (annotations / ActivityCallback differ in older versions)" ;; esac

# ───────────────────────── backup + write helpers ─────────────────────────
STAMP="$(date +%Y%m%d-%H%M%S)"; BACKUP="$ROOT/aura-install-backup-$STAMP"; BACKUP_USED=0
backup_file() {                # copy an existing file into the backup tree (once)
  local f="$1" r; r="$(rel "$f")"
  [ -f "$f" ] || return 0
  [ -f "$BACKUP/files/$r" ] && return 0
  mkdir -p "$BACKUP/files/$(dirname "$r")"; cp -p "$f" "$BACKUP/files/$r"; BACKUP_USED=1
}
write_if_changed() {           # write_if_changed <tmpfile> <dest>
  local tmp="$1" dest="$2" r; r="$(rel "$2")"
  if [ -f "$dest" ] && cmp -s "$tmp" "$dest"; then UNCHANGED[${#UNCHANGED[@]}]="$r"; return 0; fi
  if [ "$DRY" = 1 ]; then CHANGED[${#CHANGED[@]}]="$r  (would $( [ -f "$dest" ] && echo change || echo create ))"; return 0; fi
  if [ -f "$dest" ]; then backup_file "$dest"; CHANGED[${#CHANGED[@]}]="$r  (changed)"
  else mkdir -p "$BACKUP"; CREATED[${#CREATED[@]}]="$r"; echo "$r" >> "$BACKUP/INSTALLED.txt"; BACKUP_USED=1; CHANGED[${#CHANGED[@]}]="$r  (created)"; fi
  mkdir -p "$(dirname "$dest")"; cp "$tmp" "$dest"
}
TMPD="$(mktemp -d 2>/dev/null || mktemp -d -t aura)"; trap 'rm -rf "$TMPD"' EXIT

# ───────────────────────── B3: Kotlin sources + old plugin ─────────────────────────
for f in "$SRCKT"/*.kt; do
  b="$(basename "$f")"; sed "s/com\.aura\.music\.library/$NEWPKG/g" "$f" > "$TMPD/$b"
  write_if_changed "$TMPD/$b" "$LIBDIR/$b"
done
if [ -n "$OLD_LIST" ]; then
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    [ "$f" = "$LIBDIR/LocalMusicPlugin.kt" ] && continue          # that is the new one
    if [ "$DRY" = 1 ]; then CHANGED[${#CHANGED[@]}]="$(rel "$f")  (old plugin would be removed, backed up first)"
    else backup_file "$f"; rm -f "$f"; CHANGED[${#CHANGED[@]}]="$(rel "$f")  (old plugin removed, copy in backup)"; fi
  done <<< "$OLD_LIST"
fi

# ───────────────────────── B4: register the plugin in MainActivity ─────────────────────────
IS_KT=0; case "$MAIN_ACT" in *.kt) IS_KT=1 ;; esac
IMPORT_LINE="import $NEWPKG.LocalMusicPlugin"; [ "$IS_KT" = 1 ] || IMPORT_LINE="$IMPORT_LINE;"
HAS_REG=0; grep -Eq 'LocalMusicPlugin(\.class|::class)' "$MAIN_ACT" && HAS_REG=1
cp "$MAIN_ACT" "$TMPD/Main.0"
# 4a imports: exactly one, pointing at the new package (the old plugin lived in another package)
n_imp="$(grep -Ec '^[[:space:]]*import[[:space:]]+[A-Za-z0-9_.]*\.LocalMusicPlugin[[:space:];]*$' "$TMPD/Main.0")"
if [ "$n_imp" = 1 ] && grep -Fxq "$IMPORT_LINE" "$TMPD/Main.0"; then cp "$TMPD/Main.0" "$TMPD/Main.1"
else
  grep -Ev '^[[:space:]]*import[[:space:]]+[A-Za-z0-9_.]*\.LocalMusicPlugin[[:space:];]*$' "$TMPD/Main.0" > "$TMPD/Main.1a"
  awk -v imp="$IMPORT_LINE" '
    { lines[NR]=$0 } END {
      last=0; pk=0
      for(i=1;i<=NR;i++){ if (lines[i] ~ /^[[:space:]]*import[[:space:]]/) last=i; if (!pk && lines[i] ~ /^[[:space:]]*package[[:space:]]/) pk=i }
      at = last ? last : pk
      for(i=1;i<=NR;i++){ print lines[i]; if (i==at) { if (!last) print ""; print imp } }
      if (at==0) print imp
    }' "$TMPD/Main.1a" > "$TMPD/Main.1"
fi
# 4b Bundle import when we have to add onCreate
need_oncreate=0
if [ "$HAS_REG" = 0 ] && ! grep -Eq '(void|fun)[[:space:]]+onCreate[[:space:]]*\(' "$TMPD/Main.1"; then need_oncreate=1; fi
cp "$TMPD/Main.1" "$TMPD/Main.2"
if [ "$need_oncreate" = 1 ] && ! grep -Eq '^[[:space:]]*import[[:space:]]+android\.os\.Bundle' "$TMPD/Main.2"; then
  BIMP="import android.os.Bundle"; [ "$IS_KT" = 1 ] || BIMP="$BIMP;"
  awk -v imp="$BIMP" '{ lines[NR]=$0 } END { last=0; pk=0
      for(i=1;i<=NR;i++){ if (lines[i] ~ /^[[:space:]]*import[[:space:]]/) last=i; if (!pk && lines[i] ~ /^[[:space:]]*package[[:space:]]/) pk=i }
      at = last ? last : pk
      for(i=1;i<=NR;i++){ print lines[i]; if (i==at) { if (!last) print ""; print imp } } }' "$TMPD/Main.1" > "$TMPD/Main.2"
fi
# 4c registration
if [ "$HAS_REG" = 1 ]; then cp "$TMPD/Main.2" "$TMPD/Main.3"
elif [ "$need_oncreate" = 0 ]; then                        # onCreate exists: register right before super.onCreate
  if [ "$IS_KT" = 1 ]; then REGL='registerPlugin(LocalMusicPlugin::class.java)'; else REGL='registerPlugin(LocalMusicPlugin.class);'; fi
  awk -v reg="$REGL" '{
      if (!done && $0 ~ /super\.onCreate[[:space:]]*\(/) { ind=$0; sub(/[^[:space:]].*$/, "", ind); print ind reg; done=1 }
      print }' "$TMPD/Main.2" > "$TMPD/Main.3"
  grep -q 'LocalMusicPlugin' "$TMPD/Main.3" && grep -Eq 'LocalMusicPlugin(\.class|::class)' "$TMPD/Main.3" || { warn "MainActivity has onCreate but no super.onCreate(...) call: add registerPlugin(LocalMusicPlugin) before it by hand"; cp "$TMPD/Main.2" "$TMPD/Main.3"; }
else                                                       # no onCreate: add one into the class body
  if [ "$IS_KT" = 1 ]; then
    awk '
      /^[[:space:]]*(open[[:space:]]+)?class[[:space:]]+MainActivity/ && !done {
        if ($0 ~ /\{[[:space:]]*\}[[:space:]]*$/) { sub(/\{[[:space:]]*\}[[:space:]]*$/, "{", $0); print; body(); print "}"; done=1; next }
        if ($0 ~ /\{[[:space:]]*$/) { print; body(); done=1; next }
        if ($0 ~ /BridgeActivity\(\)[[:space:]]*$/) { print $0 " {"; body(); print "}"; done=1; next }
        print; pend=1; next }
      pend && /\{/ { print; body(); pend=0; done=1; next }
      { print }
      function body() { print "    override fun onCreate(savedInstanceState: Bundle?) {"; print "        registerPlugin(LocalMusicPlugin::class.java)"; print "        super.onCreate(savedInstanceState)"; print "    }" }
    ' "$TMPD/Main.2" > "$TMPD/Main.3"
  else
    awk '
      /^[[:space:]]*(public[[:space:]]+)?class[[:space:]]+MainActivity/ && !done {
        if ($0 ~ /\{[[:space:]]*\}[[:space:]]*$/) { sub(/\{[[:space:]]*\}[[:space:]]*$/, "{", $0); print; body(); print "}"; done=1; next }
        if ($0 ~ /\{[[:space:]]*$/) { print; body(); done=1; next }
        print; pend=1; next }
      pend && /\{/ { print; body(); pend=0; done=1; next }
      { print }
      function body() { print "    @Override"; print "    public void onCreate(Bundle savedInstanceState) {"; print "        registerPlugin(LocalMusicPlugin.class);"; print "        super.onCreate(savedInstanceState);"; print "    }" }
    ' "$TMPD/Main.2" > "$TMPD/Main.3"
  fi
  grep -Eq 'LocalMusicPlugin(\.class|::class)' "$TMPD/Main.3" || { warn "could not add onCreate to $(rel "$MAIN_ACT") (unusual class layout): add registerPlugin(LocalMusicPlugin.class) before super.onCreate() by hand"; cp "$TMPD/Main.2" "$TMPD/Main.3"; }
fi
write_if_changed "$TMPD/Main.3" "$MAIN_ACT"

# ───────────────────────── B5a: manifest ─────────────────────────
cp "$MANIFEST" "$TMPD/Man.0"
if ! grep -q 'android.permission.READ_MEDIA_AUDIO' "$TMPD/Man.0"; then
  awk '!d && /<application/ { ind=$0; sub(/[^[:space:]].*$/, "", ind); print ind "<uses-permission android:name=\"android.permission.READ_MEDIA_AUDIO\" />"; d=1 } { print }' "$TMPD/Man.0" > "$TMPD/Man.1"
  grep -q 'READ_MEDIA_AUDIO' "$TMPD/Man.1" || { warn "no <application> tag found in the manifest: add <uses-permission android:name=\"android.permission.READ_MEDIA_AUDIO\" /> by hand"; cp "$TMPD/Man.0" "$TMPD/Man.1"; }
else cp "$TMPD/Man.0" "$TMPD/Man.1"; fi
if ! grep -q 'android.permission.READ_EXTERNAL_STORAGE' "$TMPD/Man.1"; then
  awk '!d && /<application/ { ind=$0; sub(/[^[:space:]].*$/, "", ind); print ind "<uses-permission android:name=\"android.permission.READ_EXTERNAL_STORAGE\" android:maxSdkVersion=\"32\" />"; d=1 } { print }' "$TMPD/Man.1" > "$TMPD/Man.2"
  grep -q 'READ_EXTERNAL_STORAGE' "$TMPD/Man.2" || { warn "add <uses-permission android:name=\"android.permission.READ_EXTERNAL_STORAGE\" android:maxSdkVersion=\"32\" /> to the manifest by hand"; cp "$TMPD/Man.1" "$TMPD/Man.2"; }
elif grep 'android.permission.READ_EXTERNAL_STORAGE' "$TMPD/Man.1" | grep -q 'maxSdkVersion'; then cp "$TMPD/Man.1" "$TMPD/Man.2"
elif grep 'android.permission.READ_EXTERNAL_STORAGE' "$TMPD/Man.1" | grep -q '/>'; then
  sed 's#\(android:name="android.permission.READ_EXTERNAL_STORAGE"\)#\1 android:maxSdkVersion="32"#' "$TMPD/Man.1" > "$TMPD/Man.2"
else warn "READ_EXTERNAL_STORAGE in the manifest spans several lines: add android:maxSdkVersion=\"32\" to it by hand"; cp "$TMPD/Man.1" "$TMPD/Man.2"; fi
if ! grep -q 'android.permission.VIBRATE' "$TMPD/Man.2"; then   # light haptics (normal permission, granted at install)
  awk '!d && /<application/ { ind=$0; sub(/[^[:space:]].*$/, "", ind); print ind "<uses-permission android:name=\"android.permission.VIBRATE\" />"; d=1 } { print }' "$TMPD/Man.2" > "$TMPD/Man.3"
  grep -q 'android.permission.VIBRATE' "$TMPD/Man.3" || { warn "add <uses-permission android:name=\"android.permission.VIBRATE\" /> to the manifest by hand"; cp "$TMPD/Man.2" "$TMPD/Man.3"; }
else cp "$TMPD/Man.2" "$TMPD/Man.3"; fi
# notification + lock screen player: permissions (each added only when missing) and the foreground service
cp "$TMPD/Man.3" "$TMPD/Man.4"
for P in FOREGROUND_SERVICE FOREGROUND_SERVICE_MEDIA_PLAYBACK POST_NOTIFICATIONS WAKE_LOCK; do
  if ! grep -q "android.permission.$P\"" "$TMPD/Man.4"; then      # the closing quote keeps FOREGROUND_SERVICE from matching FOREGROUND_SERVICE_MEDIA_PLAYBACK
    awk -v p="$P" '!d && /<application/ { ind=$0; sub(/[^[:space:]].*$/, "", ind); print ind "<uses-permission android:name=\"android.permission." p "\" />"; d=1 } { print }' "$TMPD/Man.4" > "$TMPD/Man.5"
    if grep -q "android.permission.$P\"" "$TMPD/Man.5"; then cp "$TMPD/Man.5" "$TMPD/Man.4"
    else warn "add <uses-permission android:name=\"android.permission.$P\" /> to the manifest by hand"; fi
  fi
done
if ! grep -q 'MediaNotifService' "$TMPD/Man.4"; then
  awk -v svc="$NEWPKG.MediaNotifService" '!d && /<\/application>/ { ind=$0; sub(/[^[:space:]].*$/, "", ind); print ind "    <service android:name=\"" svc "\" android:exported=\"false\" android:foregroundServiceType=\"mediaPlayback\" />"; d=1 } { print }' "$TMPD/Man.4" > "$TMPD/Man.5"
  if grep -q 'MediaNotifService' "$TMPD/Man.5"; then cp "$TMPD/Man.5" "$TMPD/Man.4"
  else warn "no </application> tag found: add <service android:name=\"$NEWPKG.MediaNotifService\" android:exported=\"false\" android:foregroundServiceType=\"mediaPlayback\" /> inside <application> by hand"; fi
fi
write_if_changed "$TMPD/Man.4" "$MANIFEST"

# ───────────────────────── B5b: Gradle (Kotlin plugin, only for Java-only projects) ─────────────────────────
if [ "$HAS_KOTLIN" = 1 ]; then
  if grep -q "aura-library:kotlin" "$APP_GRADLE" 2>/dev/null; then note "Gradle: Kotlin plugin lines from an earlier run are in place"; else note "Kotlin plugin already present: Gradle files left untouched"; fi
elif [ "$KTS" = 1 ]; then warn "Gradle Kotlin DSL (.kts) found: add the Kotlin Android plugin by hand (classpath org.jetbrains.kotlin:kotlin-gradle-plugin:$KOTLIN_VERSION_DEFAULT; id(\"org.jetbrains.kotlin.android\") in app; kotlinOptions { jvmTarget = \"17\" } matching compileOptions)"
elif [ ! -f "$ROOT_GRADLE" ] || [ ! -f "$APP_GRADLE" ]; then warn "android/build.gradle or android/app/build.gradle not found: add the Kotlin Android plugin by hand"
else
  JVMT="17"; grep -q 'JavaVersion.VERSION_17' "$APP_GRADLE" && JVMT="17"; grep -q 'JavaVersion.VERSION_21' "$APP_GRADLE" && JVMT="21"; grep -q 'JavaVersion.VERSION_11' "$APP_GRADLE" && JVMT="11"
  awk -v kv="$KOTLIN_VERSION_DEFAULT" '!d && /classpath[[:space:]]*["'"'"']com\.android\.tools\.build:gradle/ { print; ind=$0; sub(/[^[:space:]].*$/, "", ind); print ind "classpath \"org.jetbrains.kotlin:kotlin-gradle-plugin:" kv "\" // aura-library:kotlin"; d=1; next } { print }' "$ROOT_GRADLE" > "$TMPD/G.root"
  awk -v jt="$JVMT" '
    !p && /^[[:space:]]*apply[[:space:]]+plugin:[[:space:]]*["'"'"']com\.android\.application["'"'"']/ { print; print "apply plugin: '"'"'kotlin-android'"'"' // aura-library:kotlin"; p=1; next }
    !p && /^[[:space:]]*id[[:space:]]+["'"'"']com\.android\.application["'"'"']/ { print; ind=$0; sub(/[^[:space:]].*$/, "", ind); print ind "id '"'"'kotlin-android'"'"' // aura-library:kotlin"; p=1; next }
    !a && /^android[[:space:]]*\{/ { print; print "    kotlinOptions { jvmTarget = '"'"'" jt "'"'"' } // aura-library:kotlin"; a=1; next }
    { print }' "$APP_GRADLE" > "$TMPD/G.app"
  if grep -q 'aura-library:kotlin' "$TMPD/G.root" && [ "$(grep -c 'aura-library:kotlin' "$TMPD/G.app")" = 2 ]; then
    write_if_changed "$TMPD/G.root" "$ROOT_GRADLE"; write_if_changed "$TMPD/G.app" "$APP_GRADLE"
    note "Gradle: added Kotlin $KOTLIN_VERSION_DEFAULT plugin (jvmTarget $JVMT). Check the versions fit your AGP (${AGP:-?}) / Gradle"
  else warn "could not patch Gradle (unusual layout: no 'com.android.tools.build:gradle' classpath, no 'apply plugin: com.android.application' / android { } block): add by hand: classpath \"org.jetbrains.kotlin:kotlin-gradle-plugin:$KOTLIN_VERSION_DEFAULT\", apply plugin: 'kotlin-android', android { kotlinOptions { jvmTarget = '$JVMT' } }"; fi
fi
# a marker already there (second run) must not be added twice
if [ "$HAS_KOTLIN" = 1 ] && grep -q 'aura-library:kotlin' "$ROOT_GRADLE" 2>/dev/null; then :; fi

# ───────────────────────── B6: web/index.html ─────────────────────────
if [ "$NOWEB" = 1 ]; then note "web/index.html not copied (--no-web)"
else
  copied=0
  put_web() { write_if_changed "$HERE/web/index.html" "$1"; copied=1; }
  [ -n "$WEBDIR" ] && [ -f "$ROOT/$WEBDIR/index.html" ] && put_web "$ROOT/$WEBDIR/index.html"
  [ -f "$MAIN/assets/public/index.html" ] && put_web "$MAIN/assets/public/index.html"
  if [ "$copied" = 0 ]; then
    if [ -n "$WEBDIR" ] && [ -d "$ROOT/$WEBDIR" ]; then put_web "$ROOT/$WEBDIR/index.html"
    else warn "no index.html found to replace (webDir '${WEBDIR:-unknown}', android assets/public missing): copy web/index.html to your web folder by hand, then run: npx cap sync android"; fi
  fi
  if [ -n "$WEBDIR" ] && [ -f "$ROOT/index.html" ] && [ "$WEBDIR" != "." ]; then
    grep -qE '"(vite|webpack|@angular/cli|parcel|react-scripts)"' "$ROOT/package.json" 2>/dev/null && warn "this project uses a bundler: if your SOURCE index.html is $ROOT/index.html (not the '$WEBDIR' build output), replace that file with web/index.html too"
  fi
fi

# ───────────────────────── summary ─────────────────────────
if [ "$DRY" != 1 ] && [ "$BACKUP_USED" = 1 ]; then
  { echo "aura-library install $STAMP"; echo "project: $ROOT"; echo "package: $NEWPKG"; echo; echo "changed:"; for l in "${CHANGED[@]}"; do echo "  $l"; done; } > "$BACKUP/REPORT.txt"
fi
say ""
say "Changed files (${#CHANGED[@]}):"
for l in "${CHANGED[@]}"; do say "  $l"; done
[ ${#CHANGED[@]} -eq 0 ] && say "  none: everything was already installed"
[ ${#UNCHANGED[@]} -gt 0 ] && say "Already up to date (${#UNCHANGED[@]}): $(for l in "${UNCHANGED[@]}"; do printf "%s " "$l"; done)"
for l in "${NOTES[@]}"; do say "NOTE: $l"; done
for l in "${WARNS[@]}"; do say "WARNING: $l"; done
[ "$DRY" != 1 ] && [ "$BACKUP_USED" = 1 ] && say "Backup of every changed file + REPORT.txt: $(rel "$BACKUP")   (undo: bash install.sh \"$ROOT\" --rollback \"$(rel "$BACKUP")\")"
say ""
say "Next: npx cap sync android   then build in Android Studio (Gradle sync). Then the device checks in docs/ABOUT.md."
exit 0
