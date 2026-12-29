#!/usr/bin/env bash
# One command rebuilds 《奇点前夜》 from source:  ./film/build.sh
# The picture is coded once, straight to the delivery file's compression; there is no larger
# master beside it. Needs the Cinetic Studio skill (stage.py, lettering.py), its Python
# environment and ffmpeg.
#   REF=1 ./film/build.sh    also keeps the rendered frames without loss in film/work/out/
#                            (about 2 GB), so qa.sh can measure the delivery against them
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-$HOME/.local/share/cinetic-studio/.venv/bin/python}"
export CINETIC_SCRIPTS="${CINETIC_SCRIPTS:-$HOME/.claude/skills/cinetic-studio/scripts}"
[ -f audio/src/kv-arena.mp3 ] || ./audio/fetch.sh
mkdir -p work/out ../deliverables
quiet() { grep -v Fontconfig >&2 || true; }
n=qiyidian-promo-zh
ref=()
if [ "${REF:-0}" = 1 ]; then ref=(--ref "work/out/$n.ref.mkv"); fi
"$PY" film.py --out "work/out/$n.picture.mp4" "${ref[@]}" 2> >(quiet)
"$PY" audio.py --picture "work/out/$n.picture.mp4" --out "../deliverables/$n.mp4" \
      --log "work/out/$n.cues.json" --matches "work/out/$n.matches.json" --wav "work/out/$n.wav" 2> >(quiet)
"$PY" verify.py "../deliverables/$n.mp4"
