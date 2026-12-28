#!/usr/bin/env bash
# Builds Gentle Shell Desktop with the Sparks and Lightning typing effects.
# Usage: ./install.sh        (needs git and Rust: https://rustup.rs)
set -euo pipefail

UPSTREAM="${GSG_UPSTREAM:-https://github.com/Gentleman-Programming/gentle-shell-gpui.git}"
BASE_COMMIT="affab9f614cb2b8964b98954574345c5d99adeee"
WORK="${GSG_ADDON_DIR:-$HOME/.local/share/gentle-shell-gpui-addons}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCH="$HERE/patches/composer-effects.patch"

command -v git >/dev/null 2>&1 || { echo "error: git is required" >&2; exit 1; }
command -v cargo >/dev/null 2>&1 || { echo "error: cargo is required (https://rustup.rs)" >&2; exit 1; }
[ -f "$PATCH" ] || { echo "error: missing $PATCH" >&2; exit 1; }

if [ ! -d "$WORK/.git" ]; then
  echo "Cloning Gentle Shell Desktop into $WORK"
  git clone --quiet "$UPSTREAM" "$WORK"
fi

cd "$WORK"
git fetch --quiet origin main
git checkout --quiet --force -B addon FETCH_HEAD

if git apply -3 "$PATCH" >/dev/null 2>&1; then
  echo "Effects applied on upstream main ($(git rev-parse --short HEAD))."
else
  echo "Upstream main moved and the patch conflicts; using the pinned base $BASE_COMMIT."
  git checkout --quiet --force -B addon "$BASE_COMMIT"
  git apply -3 "$PATCH"
fi

echo "Building (a few minutes the first time)…"
# The shipping profile: LTO and one codegen unit, as in the official release.
# A plain `--release` build renders theme scenes choppy, and the app needs
# gentle-shell-server beside it to run its agents.
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    cargo --config packaging/windows/cargo-config.toml build --profile dist --locked \
      -p gentle-shell-gpui -p gentle-shell-server
    EXT=".exe"
    ;;
  *)
    cargo build --profile dist --locked -p gentle-shell-gpui -p gentle-shell-server
    EXT=""
    ;;
esac
BIN="$WORK/target/dist/gentle-shell-gpui$EXT"
[ -f "$BIN" ] || { echo "error: build finished without $BIN" >&2; exit 1; }

echo
echo "Done: $BIN"
echo "Start it, then choose Configuration > Appearance > Typing effect:"
echo "  Sparks     orange embers with a star flare"
echo "  Lightning  blue zigzag bolts"
echo
echo "Do not install app updates from Configuration > App: an official update"
echo "replaces this binary and removes the effects. After updating upstream,"
echo "run this script again."
