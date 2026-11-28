#!/usr/bin/env bash
# One-time setup: Python venv + OFL fonts (Google Fonts) for the anime-ink engine.
set -euo pipefail
ENG="$(cd "$(dirname "$0")/../engine" && pwd)"
VENV="${ANIME_INK_VENV:-$HOME/.venvs/anime-ink}"
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q -r "$ENG/requirements.txt"
mkdir -p "$ENG/fonts" "$ENG/out" "$ENG/cache"
G=https://raw.githubusercontent.com/google/fonts/main/ofl
get() { [ -s "$ENG/fonts/$2" ] || curl -fsSL "$G/$1" -o "$ENG/fonts/$2"; }
get delagothicone/DelaGothicOne-Regular.ttf DelaGothicOne-Regular.ttf
get rubikmonoone/RubikMonoOne-Regular.ttf RubikMonoOne-Regular.ttf
get russoone/RussoOne-Regular.ttf RussoOne-Regular.ttf
get "inter/Inter%5Bopsz,wght%5D.ttf" Inter.ttf
get "oswald/Oswald%5Bwght%5D.ttf" Oswald.ttf
get "unbounded/Unbounded%5Bwght%5D.ttf" Unbounded.ttf
echo "ok: $VENV, fonts in $ENG/fonts"
