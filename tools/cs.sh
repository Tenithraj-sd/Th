#!/usr/bin/env bash
# Offline Player - GitHub Codespaces helper (everything runs on GitHub, nothing on your PC).
#   bash tools/cs.sh setup     install Flutter + packages (runs automatically when the Codespace is created)
#   bash tools/cs.sh check     flutter pub get + analyze + test   (catches code errors, ~1 min)
#   bash tools/cs.sh build     check -> push -> GitHub's Windows runner builds the exe -> downloads it into ./dist
#   bash tools/cs.sh release v1.0.0   same as build, then publishes a GitHub Release with the files
# A Windows .exe can't be compiled on Linux, so "build" uses GitHub Actions (windows-latest, free) from the same repo.
set -uo pipefail
cd "$(dirname "$0")/.."
FLUTTER_DIR="${FLUTTER_DIR:-$HOME/flutter-sdk}"

# one run at a time (two parallel flutter commands corrupt each other's build folder)
exec 9>"/tmp/offline_player_cs.lock"
flock -n 9 || { printf "\n!! Another cs.sh run is already active - wait for it to finish.\n"; exit 1; }
export PATH="$FLUTTER_DIR/bin:$PATH"

say()  { printf '\n\033[1;36m>> %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31m!! %s\033[0m\n' "$*"; exit 1; }

setup() {
  if [ ! -x "$FLUTTER_DIR/bin/flutter" ]; then
    say "Installing Flutter (stable)"
    git clone --depth 1 -b stable https://github.com/flutter/flutter.git "$FLUTTER_DIR" || fail "Flutter download failed"
  fi
  grep -q 'flutter-sdk/bin' "$HOME/.bashrc" 2>/dev/null || echo "export PATH=\"$FLUTTER_DIR/bin:\$PATH\"" >> "$HOME/.bashrc"
  flutter config --no-analytics >/dev/null 2>&1 || true
  flutter --version
  say "flutter pub get"
  flutter pub get || fail "pub get failed"
  say "Setup done. Next:  bash tools/cs.sh check   |   bash tools/cs.sh build"
}

check() {
  command -v flutter >/dev/null || setup
  say "flutter pub get";  flutter pub get || fail "pub get failed"
  say "flutter analyze";  flutter analyze --no-fatal-infos --no-fatal-warnings || fail "analyze found ERRORS above - fix them first"
  say "flutter test";     flutter test || fail "tests failed"
  say "Code check OK"
}

need_gh() {
  command -v gh >/dev/null || fail "GitHub CLI (gh) is missing - rebuild the Codespace."
  git remote get-url origin >/dev/null 2>&1 || fail "No 'origin' remote. Create the Codespace from your GitHub repo (see README)."
}

build() {
  need_gh
  check
  say "Committing and pushing to GitHub"
  git add -A
  git -c user.name="${GIT_AUTHOR_NAME:-Offline Player}" -c user.email="${GIT_AUTHOR_EMAIL:-build@users.noreply.github.com}" \
      commit -q -m "Build $(date -u +%F\ %T)" --allow-empty
  local sha; sha=$(git rev-parse HEAD)
  local out
  if ! out=$(git push origin HEAD:main 2>&1); then
    echo "$out"
    if echo "$out" | grep -qi "workflow"; then
      fail "Push refused because it changes .github/workflows. Run once:
   GITHUB_TOKEN= gh auth login --scopes workflow --web   (then: gh auth setup-git)
 and run this command again."
    fi
    fail "git push failed"
  fi

  say "Waiting for the Windows build to start"
  local id=""
  for _ in $(seq 1 30); do
    id=$(gh run list --workflow build-windows.yml --commit "$sha" --json databaseId -q '.[0].databaseId' 2>/dev/null || true)
    [ -n "$id" ] && break
    sleep 5
  done
  if [ -z "$id" ]; then
    say "No run started by the push - starting it manually"
    gh workflow run build-windows.yml --ref main || fail "Could not start the workflow. Open the repo > Actions > 'Build Windows exe' > Run workflow, then run:  bash tools/cs.sh fetch"
    sleep 8
    id=$(gh run list --workflow build-windows.yml --limit 1 --json databaseId -q '.[0].databaseId')
  fi
  [ -n "$id" ] || fail "Could not find the build run. Check the repo's Actions tab."
  echo "Run: $(gh run view "$id" --json url -q .url)"

  say "Building on GitHub's Windows runner (about 8-15 minutes)"
  if ! gh run watch "$id" --exit-status --interval 15; then
    say "Build FAILED. Last lines of the failing step:"
    gh run view "$id" --log-failed 2>/dev/null | sed 's/^[^\t]*\t[^\t]*\t[0-9TZ:.-]* //' | tail -90
    fail "Fix the error above, then run:  bash tools/cs.sh build"
  fi
  fetch "$id"
}

fetch() {
  need_gh
  local id="${1:-}"
  [ -n "$id" ] || id=$(gh run list --workflow build-windows.yml --status success --limit 1 --json databaseId -q '.[0].databaseId')
  [ -n "$id" ] || fail "No successful build found yet."
  rm -rf dist && mkdir -p dist
  say "Downloading the exe"
  gh run download "$id" -n OfflinePlayer-Windows -D dist || fail "Download failed - get it from the run page (Artifacts section) instead."
  say "DONE. In the Explorer panel open the 'dist' folder, right-click each file > Download:"
  ls -lh dist
}

release() {
  local tag="${1:-}"; [ -n "$tag" ] || fail "usage: bash tools/cs.sh release v1.0.0"
  build
  say "Publishing release $tag"
  gh release create "$tag" dist/* --title "Offline Player $tag" --notes "Windows 11 build. Run OfflinePlayer-Setup.exe or unzip the portable zip." || fail "Release failed"
}

case "${1:-}" in
  setup)   setup ;;
  check)   check ;;
  build)   build ;;
  fetch)   fetch "${2:-}" ;;
  release) release "${2:-}" ;;
  *) echo "usage: bash tools/cs.sh setup|check|build|fetch|release <tag>"; exit 2 ;;
esac
