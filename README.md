# 奇异点 / Oddot — 《奇点前夜》 Eve of the Singularity

Teaser films for 奇异点 (English: Oddot), built with Cinetic Studio. Everything on screen is
drawn in code in the V2-2 「青摺 Aizuri」 look of the mark and the redesigned app.

- Finished films and notes: `deliverables/` (start with `deliverables/SUMMARY.md`). The `.mp4`
  files are built locally and are not committed.
- Source: `film/`. Rebuild everything with `./film/build.sh` (it ends by measuring the four
  files and fails if one misses the delivery spec), review the exports with `./film/qa.sh`
  (frame strips, audio envelopes and measured timecodes land in `deliverables/qa/`).
- Needs the Cinetic Studio skill and its Python environment, and `ffmpeg`.

| file | what |
| :--- | :--- |
| `film/core.py` | palette (the app's own tokens), type, paper grain |
| `film/mark.py` | the V2-2 mark from its published geometry, on any rectangle |
| `film/ui.py`, `film/nature.py` | the redesigned app's print grammar and its living pictures, redrawn |
| `film/fragments.py`, `film/sources.py` | the eight source fragments and the app / agent marks |
| `film/scenes_a1.py` … `scenes_a6.py`, `scenes_work.py` | the six acts |
| `film/timeline.py`, `film/film.py` | the two cuts and the picture renderer |
| `film/audio.py`, `film/voice.py` | score edit, synthesized foley, voice stem, master and mux |
| `film/qa.py`, `film/verify.py` | measurements from the exported files |
