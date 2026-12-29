#!/usr/bin/env bash
# Review the delivered film from the exported file:
#   Cinetic review.py (web delivery preset, cue evidence, strips around every cut) and tempo.py
#   into film/work/qa/, then qa.py (frame strips, audio envelopes and measured timecodes of the
#   lid sequence and the closing folds) into deliverables/qa/.          ./film/qa.sh
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-$HOME/.local/share/cinetic-studio/.venv/bin/python}"
S="${CINETIC_SCRIPTS:-$HOME/.claude/skills/cinetic-studio/scripts}"
export CINETIC_SCRIPTS="$S"
n=qiyidian-promo-zh
rm -rf work/qa && mkdir -p work/qa
read -r seconds cuts < <("$PY" -c "
from film import make_scene
s = make_scene('main', 'zh')
print(s[2], ' '.join(str(f) for f in s[3][1:]))" 2>/dev/null)
last=$("$PY" -c "print(round($seconds*60)-8)")
"$PY" "$S/review.py" "../deliverables/$n.mp4" --fps 60 --size 1920x1080 --seconds "$seconds" \
      --max-peak -1 --web --auto --cues "work/out/$n.matches.json" --frame $cuts $last \
      --out "work/qa/$n" > "work/qa/$n.log" 2>&1 || { echo "review failed: $n"; tail -5 "work/qa/$n.log"; }
"$PY" - "$n" <<'PYEOF'
import json, sys
name = sys.argv[1]
r = json.load(open(f"work/qa/{name}/report.json"))
a = r["audio"]
runs = r["inspect"]["low_motion_runs"]
end = max((b for a_, b in runs), default=0)
hold = next(((a_, b) for a_, b in runs if b == end), (0, 0))
print(f"{name}: errors {len(r['errors'])} {r['errors']} | {r['frames']} frames {r['fps']} fps | "
      f"audio offset {a['offset_ms']} ms | {a['integrated_lufs']} LUFS | {a['true_peak_dbtp']} dBTP | "
      f"last low-motion run f{hold[0]}-{hold[1]} = {(hold[1] - hold[0] + 1) / 60:.3f} s")
PYEOF
"$PY" "$S/tempo.py" "../deliverables/$n.mp4" --out "work/qa/$n.pace.json" --tail 1.4 2>/dev/null | sed -n '1,8p'
"$PY" qa.py 2> >(grep -v Fontconfig >&2 || true) > work/qa/qa.log
"$PY" verify.py "../deliverables/$n.mp4"
