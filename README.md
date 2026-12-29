# 奇异点 — 《奇点前夜》

The Chinese teaser film for 奇异点, built with Cinetic Studio. Everything on screen is drawn in
code in the V2-2 「青摺 Aizuri」 look of the mark and the redesigned app.

- Read the [delivery notes](deliverables/SUMMARY.md) and [QA results](deliverables/qa/).
  The build writes `deliverables/qiyidian-promo-zh.mp4` locally.
- Source: `film/`. Rebuild with `./film/build.sh` (it writes the compressed delivery file
  directly and ends by measuring it; it fails if the file misses the delivery spec), review the
  export with `./film/qa.sh` (frame strips, audio envelopes and measured timecodes land in
  `deliverables/qa/`).
- Needs the Cinetic Studio skill and its Python environment, and `ffmpeg`.

| file | what |
| :--- | :--- |
| `film/core.py` | palette (the app's own tokens), type, paper grain |
| `film/mark.py` | the V2-2 mark from its published geometry, on any rectangle |
| `film/ui.py`, `film/nature.py` | the redesigned app's print grammar and its living pictures, redrawn |
| `film/fragments.py`, `film/sources.py` | the eight source fragments (the whiteboard photo is drawn in marker), the two demo screens, the app / agent marks |
| `film/scenes_a1.py` … `scenes_a6.py`, `scenes_work.py` | the six acts |
| `film/timeline.py`, `film/film.py` | the cut, and the renderer with its delivery encode |
| `film/audio.py`, `film/voice.py` | score edit, synthesized foley, voice stem, master and mux |
| `film/qa.py`, `film/verify.py` | measurements from the exported file |
| `film/fonts/` | Inter, Noto Sans SC, DejaVu Sans Mono and Long Cang (whiteboard handwriting), with their licences |

## What belongs in Git

Keep the rendering code, input assets, licences, notes and QA evidence on `sssn_promo`.
Keep all MP4 files local, including previews and intermediate renders. Git ignores the
extension in any letter case. To enable the checks for this branch in a new clone, run
these commands from the repository root.

```sh
git config --file "$(git rev-parse --git-common-dir)/promo-hooks.conf" core.hooksPath .githooks
git config --local includeIf.onbranch:sssn_promo.path ./promo-hooks.conf
```

The commit hook checks staged paths, including files added with `git add -f`. The push
hook checks the entire history being pushed to `sssn_promo`, including earlier commits
that added an MP4 and later removed it.
