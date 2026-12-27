#!/usr/bin/env bash
# One command rebuilds every deliverable of 《奇点前夜》 from source:  ./film/build.sh
# Needs the Cinetic Studio skill (stage.py, lettering.py), its Python environment and ffmpeg.
#   ./film/build.sh            all four films
#   ./film/build.sh main zh    one of them (cut: main | social, language: zh | en)
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-$HOME/.local/share/cinetic-studio/.venv/bin/python}"
export CINETIC_SCRIPTS="${CINETIC_SCRIPTS:-$HOME/.claude/skills/cinetic-studio/scripts}"
[ -f audio/src/kv-arena.mp3 ] || ./audio/fetch.sh
mkdir -p work/out ../deliverables
quiet() { grep -v Fontconfig >&2 || true; }
name() { case "$1-$2" in main-zh) echo qiyidian-promo-zh;; main-en) echo qiyidian-promo-en;;
                         social-zh) echo qiyidian-social-15s;; social-en) echo qiyidian-social-15s-en;; esac; }
if [ $# -eq 2 ]; then specs=("$1 $2"); else specs=("main zh" "main en" "social zh" "social en"); fi
built=()
for spec in "${specs[@]}"; do
  set -- $spec
  n=$(name "$1" "$2")
  built+=("../deliverables/$n.mp4")
  echo "== $n ($1, $2)"
  "$PY" film.py --cut "$1" --lang "$2" --out "work/out/$n.picture.mp4" 2> >(quiet)
  "$PY" audio.py --cut "$1" --lang "$2" --picture "work/out/$n.picture.mp4" --out "../deliverables/$n.mp4" \
        --log "work/out/$n.cues.json" --matches "work/out/$n.matches.json" --wav "work/out/$n.wav" 2> >(quiet)
done
"$PY" verify.py "${built[@]}"
