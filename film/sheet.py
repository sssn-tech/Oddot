#!/usr/bin/env python
"""Contact sheet of chosen frames straight from the scene functions (no encode).

  python sheet.py --cut main --lang zh --beats 0 0.5 2 4 --out work/sheet.png
  python sheet.py --cut main --lang en --frames 1730 1731 1732 --cols 3 --out work/sheet.png
"""
import argparse

import cv2
import numpy as np

from core import BEAT, FPS
from film import frame_image, make_scene

ap = argparse.ArgumentParser()
ap.add_argument("--cut", default="main")
ap.add_argument("--lang", default="zh")
ap.add_argument("--frames", nargs="*", type=int, default=[])
ap.add_argument("--beats", nargs="*", type=float, default=[])
ap.add_argument("--range", nargs=3, type=int, metavar=("FIRST", "LAST", "STEP"))
ap.add_argument("--cols", type=int, default=3)
ap.add_argument("--width", type=int, default=640)
ap.add_argument("--out", required=True)
a = ap.parse_args()
scene, samples, seconds, starts = make_scene(a.cut, a.lang)
frames = list(a.frames) + [round(b * BEAT * FPS) for b in a.beats]
if a.range:
    frames += list(range(a.range[0], a.range[1] + 1, a.range[2]))
cuts = set(starts[1:])
tiles = []
for f in frames:
    img = cv2.cvtColor(frame_image(scene, samples, cuts, f), cv2.COLOR_RGB2BGR)
    h = round(a.width * img.shape[0] / img.shape[1])
    t = cv2.resize(img, (a.width, h), interpolation=cv2.INTER_AREA)
    cv2.putText(t, f"{f}  {f / FPS:.2f}s  b{f / FPS / BEAT:.2f}", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                (40, 60, 230), 1, cv2.LINE_AA)
    tiles.append(t)
while len(tiles) % a.cols:
    tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite(a.out, np.vstack([np.hstack(tiles[i:i + a.cols]) for i in range(0, len(tiles), a.cols)]))
