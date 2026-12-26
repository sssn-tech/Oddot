#!/usr/bin/env python
"""Contact sheet of chosen frames straight from the scene function (no encode)."""
import argparse
import cv2
import numpy as np
from core import FPS, st
from film import make_scene

ap = argparse.ArgumentParser()
ap.add_argument("--cut", default="main"); ap.add_argument("--lang", default="en")
ap.add_argument("--frames", nargs="+", type=int, required=True)
ap.add_argument("--cols", type=int, default=3); ap.add_argument("--width", type=int, default=640)
ap.add_argument("--out", required=True)
a = ap.parse_args()
scene, samples, seconds, starts = make_scene(a.cut, a.lang)
tiles = []
for f in a.frames:
    img = cv2.cvtColor(st.expose(scene, f, FPS, samples), cv2.COLOR_RGB2BGR)
    h = round(a.width * img.shape[0] / img.shape[1])
    t = cv2.resize(img, (a.width, h), interpolation=cv2.INTER_AREA)
    cv2.putText(t, f"{f}  {f/FPS:.2f}s", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.rectangle(t, (0, 0), (a.width - 1, h - 1), (60, 60, 60), 1)
    tiles.append(t)
while len(tiles) % a.cols:
    tiles.append(np.zeros_like(tiles[0]))
rows = [np.hstack(tiles[i:i + a.cols]) for i in range(0, len(tiles), a.cols)]
cv2.imwrite(a.out, np.vstack(rows))
