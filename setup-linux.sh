#!/usr/bin/env bash
# yo: one-time Linux setup. Installs what the APK build needs:
#   JDK 17, Node 18+ (downloaded if the system one is older), Android SDK (cmdline-tools, platform-tools,
#   platform 34, build-tools 34.0.0, licenses accepted).
# Writes ~/.aura-music/env.sh (JAVA_HOME, ANDROID_HOME, PATH); build-apk.sh loads it automatically.
#
#   ./setup-linux.sh [--yes] [--check] [--sdk-dir DIR]
#     --yes              do not ask for confirmation
#     --check            only report what is installed / missing, change nothing
#     --sdk-dir DIR      Android SDK location (default: $ANDROID_HOME, else ~/Android/Sdk)
# Needs: bash, curl (installed if missing), internet, sudo (or root) for system packages.
set -euo pipefail

HOME_DIR="${AURA_HOME:-$HOME/.aura-music}"
NODE_VERSION="20.18.1"
CMDLINE_URL="${CMDLINE_TOOLS_URL:-https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip}"
YES=0; CHECK=0
SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}}"

say()  { printf '%s\n' "$*"; }
step() { printf '\n== %s\n' "$*"; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

while [ $# -gt 0 ]; do
  case "$1" in
    --yes|-y) YES=1 ;;
    --check) CHECK=1 ;;
    --sdk-dir) shift; SDK="${1:-}"; [ -n "$SDK" ] || die "--sdk-dir needs a folder" ;;
    -h|--help) sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "unknown option: $1 (see --help)" ;;
  esac; shift
done

[ "$(uname -s)" = "Linux" ] || die "this script is for Linux (found $(uname -s))"
if [ "$(id -u)" = 0 ] && [ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != root ]; then
  die "do not run this with sudo: the SDK and settings would go to root's home ($HOME) and the build (run as $SUDO_USER) would not find them. Run  ./setup-linux.sh  as your normal user; it asks for sudo itself only for the system packages. (Already did it? Move them:  sudo mv /root/Android /root/.aura-music ~$SUDO_USER/ && sudo chown -R $SUDO_USER: ~$SUDO_USER/Android ~$SUDO_USER/.aura-music  then fix paths: ./setup-linux.sh --yes)"
fi
ARCH="$(uname -m)"
case "$ARCH" in
  x86_64) NODE_ARCH="x64" ;;
  aarch64|arm64) NODE_ARCH="arm64"
    say "WARNING: $ARCH host. Google's Android build tools (aapt2) only ship for x86_64 Linux; the Gradle build will most likely fail here. Build on an x86_64 machine or in an x86_64 container." ;;
  *) die "unsupported CPU: $ARCH" ;;
esac

# ───────── detect what is already there ─────────
java_major() { "$1" -version 2>&1 | grep -m1 ' version "' | sed 's/.* version "\([0-9][0-9]*\)\(\.\([0-9]*\)\)\{0,1\}.*/\1 \3/' | awk '{ if ($1==1) print $2; else print $1 }'; }
find_jdk() {                                   # prints JAVA_HOME of a JDK 17 (javac present), or nothing
  local c
  for c in "${JAVA_HOME:-}" /usr/lib/jvm/java-17-openjdk* /usr/lib/jvm/java-17* /usr/lib/jvm/temurin-17* /usr/lib/jvm/jdk-17* /usr/lib/jvm/default-java "$(dirname "$(dirname "$(readlink -f "$(command -v javac 2>/dev/null || echo /nonexistent)")")" 2>/dev/null)"; do
    [ -n "$c" ] && [ -x "$c/bin/javac" ] && [ -x "$c/bin/java" ] || continue
    [ "$(java_major "$c/bin/java")" = "17" ] && { echo "$c"; return; }
  done
}
node_ok() { have node && have npm && [ "$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)" -ge 18 ]; }
sdk_ok()  { [ -x "$SDK/cmdline-tools/latest/bin/sdkmanager" ]; }
sdk_pkgs_ok() { [ -d "$SDK/platforms/android-34" ] && [ -d "$SDK/build-tools/34.0.0" ] && [ -x "$SDK/platform-tools/adb" ]; }
lic_ok()  { [ -f "$SDK/licenses/android-sdk-license" ]; }

JDK="$(find_jdk || true)"
if [ -x "$HOME_DIR/node/bin/node" ]; then PATH="$HOME_DIR/node/bin:$PATH"; fi

step "What is installed"
say "  JDK 17        : ${JDK:-MISSING}"
if node_ok; then say "  Node >= 18    : $(node -v)"; else say "  Node >= 18    : MISSING (will download Node $NODE_VERSION to $HOME_DIR/node)"; fi
say "  Android SDK   : $SDK  $(sdk_ok && echo '(cmdline-tools present)' || echo '(cmdline-tools MISSING)')"
say "  SDK packages  : $(sdk_pkgs_ok && echo 'platform 34, build-tools 34.0.0, platform-tools present' || echo 'MISSING')"
say "  SDK licenses  : $(lic_ok && echo accepted || echo 'NOT accepted')"
[ "$CHECK" = 1 ] && exit 0

NEED_JDK=0; [ -n "$JDK" ] || NEED_JDK=1
NEED_NODE=0; node_ok || NEED_NODE=1
NEED_SDK=0; sdk_ok && sdk_pkgs_ok && lic_ok || NEED_SDK=1
if [ $((NEED_JDK + NEED_NODE + NEED_SDK)) = 0 ]; then say; say "Everything is already installed."; fi

if [ $((NEED_JDK + NEED_NODE + NEED_SDK)) != 0 ] && [ "$YES" != 1 ]; then
  say; say "This will install what is MISSING above (system packages need sudo; the rest goes to $HOME_DIR and $SDK)."
  if [ -t 0 ]; then read -r -p "Continue? [y/N] " a; case "$a" in y|Y|yes) ;; *) die "cancelled" ;; esac
  else die "not a terminal: re-run with --yes"; fi
fi

# ───────── system packages ─────────
SUDO=""; [ "$(id -u)" = 0 ] || { have sudo && SUDO="sudo" || SUDO="NONE"; }
PM=""; for p in apt-get dnf pacman zypper; do have "$p" && { PM="$p"; break; }; done
run_pm() {
  [ "$SUDO" != "NONE" ] || die "need root for: $*  (install sudo, or run these commands as root yourself)"
  case "$PM" in
    apt-get) $SUDO apt-get update -y >/dev/null; $SUDO apt-get install -y "$@" ;;
    dnf)     $SUDO dnf install -y "$@" ;;
    pacman)  $SUDO pacman -Sy --noconfirm --needed "$@" ;;
    zypper)  $SUDO zypper --non-interactive install "$@" ;;
    *) die "no supported package manager (apt-get, dnf, pacman, zypper). Install JDK 17, curl, unzip and xz by hand, then re-run" ;;
  esac
}
if [ $((NEED_JDK + NEED_NODE + NEED_SDK)) != 0 ]; then
  step "Base tools (curl, unzip, xz)"
  MISS=(); for t in curl unzip xz; do have "$t" || MISS+=("$t"); done
  if [ ${#MISS[@]} -gt 0 ]; then
    case "$PM" in
      apt-get) run_pm curl unzip xz-utils ca-certificates ;;
      *) run_pm curl unzip xz ;;
    esac
  else say "  present"; fi
fi

if [ "$NEED_JDK" = 1 ]; then
  step "JDK 17"
  case "$PM" in
    apt-get) run_pm openjdk-17-jdk-headless ;;
    dnf|zypper) run_pm java-17-openjdk-devel ;;
    pacman) run_pm jdk17-openjdk ;;
    *) run_pm java-17-openjdk-devel ;;
  esac
  JDK="$(find_jdk || true)"
  [ -n "$JDK" ] || die "JDK 17 was installed but not found under /usr/lib/jvm. Set JAVA_HOME to it and re-run"
fi
say "JAVA_HOME = $JDK"

# ───────── Node ─────────
mkdir -p "$HOME_DIR"
if [ "$NEED_NODE" = 1 ]; then
  step "Node $NODE_VERSION (to $HOME_DIR/node)"
  T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
  curl -fL --retry 3 -o "$T/node.tar.xz" "https://nodejs.org/dist/v$NODE_VERSION/node-v$NODE_VERSION-linux-$NODE_ARCH.tar.xz" || die "could not download Node (internet? proxy?)"
  rm -rf "$HOME_DIR/node"; mkdir -p "$HOME_DIR/node"
  tar -xJf "$T/node.tar.xz" -C "$HOME_DIR/node" --strip-components=1
  PATH="$HOME_DIR/node/bin:$PATH"
  node_ok || die "Node download did not work"
fi
say "Node = $(node -v), npm = $(npm -v)"

# ───────── Android SDK ─────────
if [ "$NEED_SDK" = 1 ]; then
  step "Android SDK in $SDK"
  mkdir -p "$SDK"
  if ! sdk_ok; then
    T2="$(mktemp -d)"
    curl -fL --retry 3 -o "$T2/cmd.zip" "$CMDLINE_URL" || die "could not download the Android command-line tools from $CMDLINE_URL (internet? or set CMDLINE_TOOLS_URL to a newer link from https://developer.android.com/studio#command-tools)"
    unzip -q "$T2/cmd.zip" -d "$T2/x"
    mkdir -p "$SDK/cmdline-tools"; rm -rf "$SDK/cmdline-tools/latest"
    mv "$T2/x/cmdline-tools" "$SDK/cmdline-tools/latest"
    rm -rf "$T2"
  fi
  export JAVA_HOME="$JDK" ANDROID_HOME="$SDK" ANDROID_SDK_ROOT="$SDK"
  SM="$SDK/cmdline-tools/latest/bin/sdkmanager"
  say "Accepting licenses…"
  set +o pipefail; yes 2>/dev/null | "$SM" --sdk_root="$SDK" --licenses >/dev/null 2>&1 || true; set -o pipefail
  say "Installing platform-tools, platforms;android-34, build-tools;34.0.0 (a few hundred MB)…"
  "$SM" --sdk_root="$SDK" --install "platform-tools" "platforms;android-34" "build-tools;34.0.0" || die "sdkmanager failed (see the output above)"
  lic_ok || die "licenses are not accepted: run  $SM --sdk_root=$SDK --licenses  and answer y"
  sdk_pkgs_ok || die "SDK packages are still missing after sdkmanager"
fi

# ───────── env file ─────────
step "Writing $HOME_DIR/env.sh"
{
  echo "# written by setup-linux.sh; sourced by build-apk.sh"
  echo "export JAVA_HOME=\"$JDK\""
  echo "export ANDROID_HOME=\"$SDK\""
  echo "export ANDROID_SDK_ROOT=\"$SDK\""
  P="\$JAVA_HOME/bin:\$ANDROID_HOME/cmdline-tools/latest/bin:\$ANDROID_HOME/platform-tools"
  [ -x "$HOME_DIR/node/bin/node" ] && P="$HOME_DIR/node/bin:$P"
  echo "export PATH=\"$P:\$PATH\""
} > "$HOME_DIR/env.sh"
say "done. To use these tools in your own shell:  source $HOME_DIR/env.sh"
say
say "Next:  ./build-apk.sh"
