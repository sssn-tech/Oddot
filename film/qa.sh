#!/usr/bin/env bash
# Review every delivered film from the exported files: Cinetic review.py (delivery preset, cue
# evidence, strips around every cut) and tempo.py. Writes into work/qa/.   ./film/qa.sh
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-$HOME/.local/share/cinetic-studio/.venv/bin/python}"
S="${CINETIC_SCRIPTS:-$HOME/.claude/skills/cinetic-studio/scripts}"
export CINETIC_SCRIPTS="$S"
rm -rf work/qa && mkdir -p work/qa
for spec in "main jarvis-promo-zh 39.4" "main jarvis-promo-en 39.4" \
            "social jarvis-social-15s 15" "social jarvis-social-15s-en 15"; do
  set -- $spec
  cuts=$("$PY" -c "from film import make_scene; print(' '.join(str(f) for f in make_scene('$1','en')[3][1:]))" 2>/dev/null)
  last=$("$PY" -c "print(round($3*60)-8)")
  "$PY" "$S/review.py" "../deliverables/$2.mp4" --fps 60 --size 1920x1080 --seconds "$3" \
        --max-peak -1 --web --auto --cues "work/$2.matches.json" --frame $cuts $last \
        --out "work/qa/$2" > "work/qa/$2.log" 2>&1 || { echo "review failed: $2"; tail -5 "work/qa/$2.log"; }
  "$PY" "$S/tempo.py" "../deliverables/$2.mp4" --out "work/qa/$2.pace.json" --tail 2.0 \
        2>/dev/null | sed -n '1,8p'
done
