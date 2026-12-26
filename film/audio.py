#!/usr/bin/env python
"""Score edit, synthesized foley and the final mux for the Jarvis promo films.

Music: "Arena" by KV (CC BY 4.0), 128 BPM, first downbeat at 0.0531 s in the source.
All foley is synthesized here from noise and short sweeps; nothing else is sampled.

  python audio.py --cut main --lang en --picture work/main-en.mp4 --out ../deliverables/x.mp4
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

from core import BEAT, FPS, ROOT, W, st
from film import CUTS, beat_frame
from scenes_a import CARD_BEATS, CONN_FINAL, _card_xy

RATE = 48000
MUSIC = str(ROOT / "audio/src/kv-arena.mp3")
ZERO, BAR = 0.0531, 4 * 60 / 128.0
SFX = ROOT / "work/sfx"


def bar(n):
    """Source time of the downbeat of bar n (1-based)."""
    return ZERO + (n - 1) * BAR


# ---------------------------------------------------------------- synthesis
def _env(n, attack, decay):
    t = np.arange(n) / RATE
    return np.minimum(1, t / max(attack, 1e-5)) * np.exp(-np.maximum(0, t - attack) / decay)


def _band(x, lo, hi):
    sos = signal.butter(2, [lo, hi], "bandpass", fs=RATE, output="sos")
    return signal.sosfilt(sos, x)


def synth():
    rng = np.random.default_rng(7)
    out = {}
    # tick: a dry, tiny contact
    n = int(0.05 * RATE)
    out["tick"] = (_band(rng.standard_normal(n), 2500, 9000) * _env(n, 0.0004, 0.006)
                   + 0.5 * np.sin(2 * np.pi * 2100 * np.arange(n) / RATE) * _env(n, 0.0004, 0.004))
    # pop: a soft, short downward blip for things that land
    n = int(0.11 * RATE)
    t = np.arange(n) / RATE
    f = 250 + 520 * np.exp(-t / 0.012)
    out["pop"] = (np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.001, 0.022)
                  + 0.25 * _band(rng.standard_normal(n), 3000, 8000) * _env(n, 0.0003, 0.003))
    # click: press and release of a mouse button
    n = int(0.14 * RATE)
    c = np.zeros(n)
    for at, g, lo in ((0.0, 1.0, 1800), (0.062, 0.55, 2600)):
        k = int(at * RATE)
        m = n - k
        c[k:] += g * _band(rng.standard_normal(m), lo, 7000) * _env(m, 0.0002, 0.0035)
        c[k:] += g * 0.6 * np.sin(2 * np.pi * 180 * np.arange(m) / RATE) * _env(m, 0.0005, 0.012)
    out["click"] = c
    # whoosh: air that rises to its peak at 0.42 s, then is gone
    n = int(0.62 * RATE)
    t = np.arange(n) / RATE
    noise = rng.standard_normal(n)
    swept = np.zeros(n)
    for lo, hi, w in ((300, 900, 0.0), (900, 2600, 0.5), (2600, 7000, 1.0)):
        gate = np.exp(-((t - (0.30 + 0.12 * w)) / 0.11) ** 2)
        swept += _band(noise, lo, hi) * gate
    out["whoosh"] = swept * np.minimum(1, (0.62 - t) / 0.12)
    # thump: a low, short weight under a hard cut
    n = int(0.3 * RATE)
    t = np.arange(n) / RATE
    f = 44 + 70 * np.exp(-t / 0.03)
    out["thump"] = np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.002, 0.07)
    # air: a breath that opens and closes
    n = int(0.5 * RATE)
    t = np.arange(n) / RATE
    out["air"] = _band(rng.standard_normal(n), 1200, 6000) * np.sin(np.pi * t / 0.5) ** 2
    # shimmer: bright dust that settles under the signature
    n = int(1.4 * RATE)
    out["shimmer"] = _band(rng.standard_normal(n), 5000, 14000) * _env(n, 0.03, 0.35)
    SFX.mkdir(parents=True, exist_ok=True)
    for name, x in out.items():
        x = x / np.max(np.abs(x)) * 0.9
        wavfile.write(SFX / f"{name}.wav", RATE, (x * 32767).astype(np.int16))


HIT = {"tick": 0.5, "pop": 1.5, "click": 0.4, "whoosh": 420.0, "thump": 4.0, "air": 250.0,
       "shimmer": 30.0}
LEN = {"tick": 0.05, "pop": 0.11, "click": 0.14, "whoosh": 0.62, "thump": 0.3, "air": 0.5,
       "shimmer": 1.4}


def cue(name, beat, db, action, pan=0.0, speed=1.0):
    return st.Cue(str(SFX / f"{name}.wav"), beat_frame(beat), HIT[name], 0.0, LEN[name], db,
                  action, pan=float(np.clip(pan, -1, 1)), speed=speed)


def panx(x):
    return (x - W / 2) / (W / 2) * 0.55


# ---------------------------------------------------------------- cue sheets
def scene_cues(name, s0):
    q = []
    if name == "hook":
        q += [cue("tick", s0 + 4, -15, "Jarvis"), cue("thump", s0 + 5, -12, "doesn't lands")]
    elif name == "connectors":
        for i, b in enumerate(CARD_BEATS):
            q.append(cue("pop", s0 + b, -15, f"card {i + 1}", pan=panx(_card_xy(i)[0]),
                         speed=0.92 + 0.045 * i))
        q.append(cue("thump", s0 + CONN_FINAL, -11, "whole day"))
    elif name == "dream":
        for b in (0, 1, 2, 3):
            q.append(cue("air", s0 + b + 0.12, -22 + b, "memory ring opens"))
        for i, b in enumerate((4, 4.5, 5, 5.5)):
            q.append(cue("tick", s0 + b, -17, "word", speed=1 + 0.06 * i))
    elif name == "todos":
        for i in range(3):
            q.append(cue("pop", s0 + i, -12, f"to-do row {i + 1}", speed=1 + 0.12 * i))
    elif name == "deadline":
        q += [cue("tick", s0 + 1, -14, "deadline row framed"),
              cue("air", s0 + 2.15, -20, "underline draws")]
    elif name == "tap":
        q += [cue("click", s0 + 2, -8, "paper plane pressed", pan=0.4),
              cue("whoosh", s0 + 4, -11, "zoom through the plane")]
    elif name == "handoff":
        q += [cue("tick", s0 + 1, -14, "task chip framed", pan=-0.3),
              cue("pop", s0 + 2, -14, "hand off button appears", pan=0.25, speed=1.15),
              cue("click", s0 + 3, -8, "hand off pressed", pan=0.25)]
    elif name == "work":
        q += [cue("pop", s0 + 0, -14, "left prompt", pan=-0.3),
              cue("pop", s0 + 0.5, -14, "right prompt", pan=0.3, speed=1.12)]
    elif name == "pair":
        for i, b in enumerate((0.25, 0.5, 0.75, 1.0)):
            q.append(cue("tick", s0 + b, -15, f"table row {i + 1}", pan=-0.4, speed=1 + 0.05 * i))
        q.append(cue("pop", s0 + 1.5, -13, "total framed", pan=-0.2, speed=1.2))
        for i, b in enumerate((2.25, 2.5, 2.75, 3.0, 3.25)):
            q.append(cue("tick", s0 + b, -15, f"check line {i + 1}", pan=0.4, speed=1.1 + 0.05 * i))
        q.append(cue("pop", s0 + 3.5, -13, "sum framed", pan=0.5, speed=1.3))
    elif name == "match":
        q += [cue("tick", s0 + 0, -14, "left total framed", pan=-0.1),
              cue("tick", s0 + 0.5, -14, "right total framed", pan=0.35, speed=1.1),
              cue("whoosh", s0 + 2, -13, "totals fly together"),
              cue("thump", s0 + 2, -8, "one answer lands")]
    elif name == "finished":
        q += [cue("tick", s0 + 1, -14, "not a draft")]
    elif name == "review":
        q += [cue("air", s0 + 1.2, -21, "the day fills in"),
              cue("tick", s0 + 5, -16, "stays on your Mac")]
    elif name == "end":
        q += [cue("shimmer", s0 + 0, -19, "mark unfurls")]
    return q


MAIN_SCENES = [("hook", 0), ("connectors", 8), ("dream", 16), ("todos", 24), ("deadline", 28),
               ("tap", 32), ("handoff", 36), ("work", 40), ("pair", 44), ("match", 48),
               ("finished", 52), ("review", 56), ("end", 64)]
SOCIAL_SCENES = [("hook", 0), ("todos", 8), ("tap", 12), ("work", 16), ("match", 20), ("end", 24)]

# (destination frame, source seconds). Every cut lands on a downbeat of the same four-bar loop.
MAIN_EDIT = [(0, bar(27)), (beat_frame(24), bar(41)), (beat_frame(64), bar(55))]
SOCIAL_EDIT = [(0, bar(31)), (beat_frame(8), bar(45)), (beat_frame(24), bar(55))]


def build(cut):
    synth()
    seconds = CUTS[cut][1]
    edit, scenes = (MAIN_EDIT, MAIN_SCENES) if cut == "main" else (SOCIAL_EDIT, SOCIAL_SCENES)
    bed = st.music_cut(MUSIC, edit, seconds, FPS)
    cues = [c for name, s0 in scenes for c in scene_cues(name, s0)]
    total = round(seconds * FPS)
    cues = [c for c in cues if c.frame < total]
    return seconds, bed, cues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", default="main")
    ap.add_argument("--picture", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lufs", type=float, default=-14.5)
    ap.add_argument("--log")
    a = ap.parse_args()
    seconds, bed, cues = build(a.cut)
    out = Path(a.out)
    if out.exists():
        out.unlink()
    if a.log and Path(a.log).exists():
        Path(a.log).unlink()
    st.finish(a.picture, str(out), seconds, FPS, bed, cues, fade=0.9 if a.cut == "main" else 0.12,
              lufs=a.lufs, log=a.log)
    print(json.dumps({"out": str(out), "cues": len(cues)}))


if __name__ == "__main__":
    main()
