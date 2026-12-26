#!/usr/bin/env bash
# One command rebuilds every v2 deliverable from source:  ./film/build.sh
# Needs the Cinetic Studio skill (stage.py, lettering.py), its Python environment and ffmpeg.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-$HOME/.local/share/cinetic-studio/.venv/bin/python}"
export CINETIC_SCRIPTS="${CINETIC_SCRIPTS:-$HOME/.claude/skills/cinetic-studio/scripts}"
[ -f audio/src/kv-arena.mp3 ] || ./audio/fetch.sh
mkdir -p work ../deliverables
quiet() { grep -v Fontconfig >&2 || true; }
for spec in "main zh jarvis-promo-zh" "main en jarvis-promo-en" \
            "social zh jarvis-social-15s" "social en jarvis-social-15s-en"; do
  set -- $spec
  echo "== $3 ($1, $2)"
  "$PY" film.py --cut "$1" --lang "$2" --out "work/$3.picture.mp4" 2> >(quiet)
  "$PY" audio.py --cut "$1" --lang "$2" --picture "work/$3.picture.mp4" --out "../deliverables/$3.mp4" \
        --log "work/$3.cues.json" --matches "work/$3.matches.json" 2> >(quiet)
done
"$PY" verify.py ../deliverables/jarvis-promo-zh.mp4 ../deliverables/jarvis-promo-en.mp4 \
      ../deliverables/jarvis-social-15s.mp4 ../deliverables/jarvis-social-15s-en.mp4
