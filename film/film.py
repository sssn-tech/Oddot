#!/usr/bin/env python
"""Jarvis promo films. Picture renderer and timelines.

  python film.py --cut main --lang en --out work/main-en.mp4
  python film.py --cut social --lang zh --still 0 120 480 --out work/stills
"""
import argparse
import json
import subprocess as sp
from functools import partial
from pathlib import Path

import cv2
import numpy as np
import skia

import core
from core import BEAT, FPS, H, W, st, to_rgb
from copy_deck import DECKS
from scenes_a import s_connectors, s_dream, s_hook
from scenes_b import (s_deadline, s_finished, s_handoff, s_match, s_pair, s_tap, s_todos,
                      s_work)
from scenes_c import s_end, s_review

# (start beat, scene, [(fast window in local beats)])
MAIN = [
    (0, s_hook, []),
    (8, s_connectors, []),
    (16, s_dream, []),
    (24, s_todos, []),
    (28, s_deadline, [(1.0, 2.0)]),
    (32, s_tap, [(2.9, 4.0)]),
    (36, s_handoff, [(0.0, 0.4)]),
    (40, s_work, [(0.0, 0.5)]),
    (44, s_pair, []),
    (48, s_match, [(1.0, 2.0)]),
    (52, s_finished, []),
    (56, s_review, []),
    (64, s_end, []),
]
MAIN_SECONDS = 35.0

SOCIAL = [
    (0, partial(s_hook, short=True), []),
    (8, s_todos, []),
    (12, s_tap, [(2.9, 4.0)]),
    (16, s_work, [(0.0, 0.5)]),
    (20, partial(s_match, stop=True), [(1.0, 2.0)]),
    (24, partial(s_end, step=1.0, rest=2.3), []),
]
SOCIAL_SECONDS = 15.0

CUTS = {"main": (MAIN, MAIN_SECONDS), "social": (SOCIAL, SOCIAL_SECONDS)}


def beat_frame(b):
    return round(b * BEAT * FPS)


def make_scene(cut, lang):
    timeline, seconds = CUTS[cut]
    L = DECKS[lang]
    surface = skia.Surface(W, H)
    starts = [beat_frame(s) for s, _, _ in timeline]

    def index(frame):
        i = 0
        for j, f0 in enumerate(starts):
            if frame >= f0:
                i = j
        return i

    def scene(t, frame):
        c = surface.getCanvas()
        c.clear(skia.ColorBLACK)
        i = index(frame)
        s, fn, _ = timeline[i]
        # scene time is measured from the latched cut frame, so a cut never shows a negative beat
        b = max(0.0, (t - starts[i] / FPS) / BEAT)
        fn(c, b, L)
        return to_rgb(surface)

    def samples(t):
        frame = int(round(t * FPS))
        i = index(frame)
        s, _, fast = timeline[i]
        b = (t - starts[i] / FPS) / BEAT
        return 12 if any(a <= b < z for a, z in fast) else 1

    return scene, samples, seconds, starts


def encode(scene, out, seconds, samples, cuts, crf):
    """Same Rec.709 pipeline as Cinetic's stage.render, with a long GOP so that no forced
    keyframe re-quantizes the picture in the middle of the final stationary hold."""
    vf = ("scale=in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,"
          "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    p = sp.Popen(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt",
                  "rgb24", "-video_size", f"{W}x{H}", "-framerate", str(FPS), "-i", "pipe:0",
                  "-an", "-vf", vf, "-color_range", "tv", "-colorspace", "bt709",
                  "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264",
                  "-threads", "4", "-preset", "medium", "-crf", str(crf), "-g", "600",
                  "-movflags", "+faststart", str(out)], stdin=sp.PIPE)
    cuts = set(cuts)
    try:
        for i in range(round(seconds * FPS)):
            p.stdin.write(st.expose(scene, i, FPS, samples, 0.42, i in cuts).tobytes())
    finally:
        p.stdin.close()
        if p.wait():
            raise RuntimeError("Picture encoder failed.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", choices=CUTS, default="main")
    ap.add_argument("--lang", choices=DECKS, default="en")
    ap.add_argument("--out", required=True)
    ap.add_argument("--still", nargs="*", type=int)
    ap.add_argument("--crf", type=int, default=15)
    a = ap.parse_args()
    scene, samples, seconds, starts = make_scene(a.cut, a.lang)
    if a.still is not None:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        for f in a.still:
            img = st.expose(scene, f, FPS, samples)
            cv2.imwrite(str(out / f"{a.cut}-{a.lang}-{f:05d}.png"), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
        return
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    encode(scene, out, seconds, samples, starts[1:], a.crf)
    print(json.dumps({"picture": str(out), "seconds": seconds, "cuts": starts}))


if __name__ == "__main__":
    main()
