#!/usr/bin/env bash
# One command rebuilds every deliverable from source:  ./film/build.sh
# Needs the Cinetic Studio skill (stage.py, lettering.py) and its Python environment.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-$HOME/.local/share/cinetic-studio/.venv/bin/python}"
export CINETIC_SCRIPTS="${CINETIC_SCRIPTS:-$HOME/.claude/skills/cinetic-studio/scripts}"
[ -f audio/src/kv-arena.mp3 ] || ./audio/fetch.sh
mkdir -p work ../deliverables
for spec in "main zh jarvis-promo-zh" "main en jarvis-promo-en" \
            "social zh jarvis-social-15s" "social en jarvis-social-15s-en"; do
  set -- $spec
  echo "== $3 ($1, $2)"
  "$PY" film.py --cut "$1" --lang "$2" --out "work/$3.picture.mp4" 2> >(grep -v Fontconfig >&2)
  "$PY" audio.py --cut "$1" --picture "work/$3.picture.mp4" --out "../deliverables/$3.mp4" \
        --log "work/$3.cues.json" 2> >(grep -v Fontconfig >&2)
done
"$PY" verify.py ../deliverables/jarvis-promo-zh.mp4 ../deliverables/jarvis-promo-en.mp4 \
      ../deliverables/jarvis-social-15s.mp4 ../deliverables/jarvis-social-15s-en.mp4
