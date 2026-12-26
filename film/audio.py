#!/usr/bin/env python
"""Score edit, synthesized foley and the final mux for the Jarvis promo films (v2).

Music: "Arena" by KV (CC BY 4.0), 128 BPM, first downbeat at 0.0531 s in the source.
All foley is synthesized here from noise and short sweeps; nothing else is sampled.

  python audio.py --cut main --picture work/main-en.mp4 --out ../deliverables/x.mp4
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

from core import FPS, ROOT, st
from film import beat_frame
from timeline import CUTS

RATE = 48000
MUSIC = str(ROOT / "audio/src/kv-arena.mp3")
ZERO, BAR = 0.0531, 4 * 60 / 128.0
LAG = 0.012   # the score sits 12 ms behind the grid so the first kick clears the fade-in
SFX = ROOT / "work/sfx"


def bar(n):
    """Source time of the downbeat of bar n (1-based)."""
    return ZERO + (n - 1) * BAR - LAG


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
    # riser: air that climbs for two beats and stops dead on the launch
    n = int(1.0 * RATE)
    t = np.arange(n) / RATE
    noise = rng.standard_normal(n)
    rise = np.zeros(n)
    for lo, hi, w in ((250, 800, 0.15), (800, 2400, 0.5), (2400, 6500, 0.82), (6500, 12000, 1.0)):
        rise += _band(noise, lo, hi) * np.exp(-((t - (0.25 + 0.72 * w)) / 0.34) ** 2)
    out["riser"] = rise * (t / 1.0) ** 2.0 * np.minimum(1, (1.0 - t) / 0.006)
    # boom: the weight of the launch itself
    n = int(0.6 * RATE)
    t = np.arange(n) / RATE
    f = 36 + 86 * np.exp(-t / 0.045)
    out["boom"] = (np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.003, 0.17)
                   + 0.18 * _band(rng.standard_normal(n), 700, 4000) * _env(n, 0.0005, 0.012))
    # slice: one clean stroke when the seam is cut
    n = int(0.34 * RATE)
    t = np.arange(n) / RATE
    f = 1500 + 4200 * np.exp(-t / 0.05)
    out["slice"] = (0.6 * np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.001, 0.055)
                    + _band(rng.standard_normal(n), 5000, 13000) * _env(n, 0.0008, 0.07))
    SFX.mkdir(parents=True, exist_ok=True)
    for name, x in out.items():
        x = x / np.max(np.abs(x)) * 0.9
        wavfile.write(SFX / f"{name}.wav", RATE, (x * 32767).astype(np.int16))


HIT = {"tick": 0.5, "pop": 1.5, "click": 0.4, "whoosh": 420.0, "thump": 4.0, "air": 250.0,
       "shimmer": 30.0, "riser": 994.0, "boom": 5.0, "slice": 1.5}
LEN = {"tick": 0.05, "pop": 0.11, "click": 0.14, "whoosh": 0.62, "thump": 0.3, "air": 0.5,
       "shimmer": 1.4, "riser": 1.0, "boom": 0.6, "slice": 0.34}


def cue(name, beat, db, action, pan=0.0, speed=1.0):
    return st.Cue(str(SFX / f"{name}.wav"), beat_frame(beat), HIT[name], 0.0, LEN[name], db,
                  action, pan=float(np.clip(pan, -1, 1)), speed=speed)


# ---------------------------------------------------------------- cue sheets
def scene_cues(name, s0, **kw):
    """Cues for one scene that starts at beat s0."""
    q = []
    if name == "sources":      # six hard cuts, then four macro crops
        for i in range(3):
            q.append(cue("pop", s0 + 0.5 * i, -13, f"chat bubble {i + 1}", pan=-0.2, speed=1 + 0.1 * i))
        q += [cue("air", s0 + 2.12, -19, "meeting audio"), cue("tick", s0 + 4.75, -14, "calendar slot", pan=0.2),
              cue("click", s0 + 6, -13, "pull request", pan=-0.1), cue("pop", s0 + 8, -14, "note"),
              cue("pop", s0 + 9, -14, "attachment", speed=1.25)]
        for i in range(4):
            q.append(cue("tick", s0 + 10 + 0.5 * i, -13, f"macro cut {i + 1}", speed=1 + 0.08 * i))
    elif name == "quick":      # 15 s cut: one beat per source
        for i in range(6):
            q.append(cue("tick", s0 + i, -13, f"source {i + 1}", speed=1 + 0.06 * i,
                         pan=-0.3 + 0.12 * i))
    elif name == "pile":
        q += [cue("whoosh", s0 + 0.05, -13, "cards slam in"), cue("thump", s0, -9, "pile-up")]
        gap = kw.get("gap", 0.5)
        for i in range(kw.get("extras", 6)):
            q.append(cue("pop", s0 + gap + gap * i, -16, f"one more scrap {i + 1}",
                         pan=(-0.5, 0.5, -0.2, 0.3, 0.2, -0.3)[i], speed=0.9 + 0.05 * i))
        if kw.get("second", True):
            q.append(cue("thump", s0 + 2, -11, "no one can"))
    elif name == "enter":
        q.append(cue("air", s0 + 0.1, -19, "quiet"))
        for i, b in enumerate((1.0, 1.5, 2.0, 2.5, 3.0, 3.5)):
            q.append(cue("tick", s0 + b, -13, f"source {i + 1} plugs in", pan=-0.4 if i < 3 else 0.4,
                         speed=0.92 + 0.07 * i))
    elif name == "listen":
        q += [cue("tick", s0 + 1, -17, "Astra chip"), cue("pop", s0 + 2, -14, "the pause", pan=-0.25),
              cue("pop", s0 + 3, -14, "the tone", pan=0.2, speed=1.15),
              cue("thump", s0 + 4, -11, "the time that was said", pan=0.3)]
    elif name == "heard":
        q += [cue("thump", s0, -9, "punch-in"), cue("tick", s0 + 0.5, -16, "from the meeting audio")]
    elif name == "weave":
        taut = kw.get("taut", 2.0)
        q += [cue("whoosh", s0 + 0.6, -14, "one ribbon leaves", pan=0.3),
              cue("thump", s0 + taut, -10, "pulled taut"), cue("tick", s0 + taut, -13, "pulled taut")]
    elif name == "context":
        q.append(cue("pop", s0, -13, "project"))
        for i in range(6):
            q.append(cue("tick", s0 + 0.5 + 0.5 * i, -14, f"fact {i + 1}", speed=1 + 0.06 * i, pan=-0.2))
    elif name == "todos":
        for i in range(3):
            q.append(cue("pop", s0 + i, -12, f"to-do row {i + 1}", speed=1 + 0.12 * i))
        q.append(cue("tick", s0 + 2.5, -14, "deadline from the audio", pan=-0.3))
    elif name == "tap":
        press = kw.get("press", 0.0)
        q.append(cue("click", s0 + press, -8, "paper plane pressed", pan=0.4))
        for i in range(6):
            q.append(cue("tick", s0 + kw.get("hook", 2.0) + kw.get("gap", 0.5) * i, -14,
                         f"scrap {i + 1} hooks on", speed=0.95 + 0.07 * i,
                         pan=(-0.5, 0.5, -0.5, 0.5, 0.1, -0.5)[i]))
        q.append(cue("riser", s0 + kw.get("end", 8.0), -11, "lift"))
    elif name == "flight":
        rate = kw.get("rate", 1.0)
        q += [cue("boom", s0, -7, "launch"),
              cue("whoosh", s0 + 6.5 / rate, -7, "through the lens", speed=0.72),
              cue("slice", s0 + 6.62 / rate, -9, "the wings part on the seam"),
              cue("thump", s0 + 7.0 / rate, -14, "Work is open"),
              cue("pop", s0 + 7.5 / rate, -13, "left prompt", pan=-0.3),
              cue("pop", s0 + 7.75 / rate, -13, "right prompt", pan=0.3, speed=1.12)]
    elif name == "work":
        q.append(cue("thump", s0, -13, "agents start"))
    elif name == "auto":
        q += [cue("thump", s0, -13, "agents start"), cue("whoosh", s0 + 3, -13, "totals fly together"),
              cue("thump", s0 + 3, -8, "one answer lands")]
    elif name == "pair":
        for i, b in enumerate((0.25, 0.5, 0.75, 1.0)):
            q.append(cue("tick", s0 + b, -15, f"table row {i + 1}", pan=-0.4, speed=1 + 0.05 * i))
        q.append(cue("pop", s0 + 1.5, -13, "total framed", pan=-0.2, speed=1.2))
        q.append(cue("thump", s0 + 2, -13, "cut to the checker", pan=0.3))
        for i, b in enumerate((2.25, 2.5, 2.75, 3.0)):
            q.append(cue("tick", s0 + b, -15, f"check line {i + 1}", pan=0.4, speed=1.1 + 0.05 * i))
        q.append(cue("pop", s0 + 3.25, -13, "sum framed", pan=0.5, speed=1.3))
    elif name == "sync":
        q += [cue("tick", s0 + 0, -14, "checker's total framed", pan=0.35),
              cue("tick", s0 + 1, -14, "builder's total framed", pan=-0.1, speed=1.1),
              cue("whoosh", s0 + 3, -13, "totals fly together"),
              cue("thump", s0 + 3, -8, "one answer lands")]
    elif name == "done":
        q.append(cue("thump", s0, -11, "the deliverable"))
        for i in range(3):
            q.append(cue("pop", s0 + 0.5 + 0.5 * i, -13, f"bar {i + 1}", pan=0.2 + 0.1 * i, speed=1 + 0.1 * i))
        q.append(cue("tick", s0 + 2, -13, "verified", pan=-0.25))
        for i in range(6):
            q.append(cue("tick", s0 + 2.5 + 0.125 * i, -18, f"source bead {i + 1}",
                         pan=-0.4 + 0.16 * i, speed=1.1 + 0.05 * i))
    elif name == "review":
        q += [cue("air", s0 + 0.6, -21, "the day fills in"), cue("tick", s0 + 1, -17, "stays on your Mac")]
    elif name == "end":
        lock = kw.get("lock", 1.0)
        q += [cue("air", s0 + lock * 0.5, -20, "threads close"),
              cue("thump", s0 + lock, -11, "the mark locks"),
              cue("shimmer", s0 + lock, -19, "the mark locks")]
    return q


MAIN_SCENES = [("sources", 0, {}), ("pile", 12, {}), ("enter", 16, {}), ("listen", 20, {}),
               ("heard", 26, {}), ("weave", 28, {}), ("context", 32, {}), ("todos", 36, {}),
               ("tap", 40, {}), ("flight", 48, {}), ("work", 56, {}), ("pair", 60, {}),
               ("sync", 64, {}), ("done", 68, {}), ("review", 72, {}), ("end", 76, {})]
SOCIAL_SCENES = [("quick", 0, {}), ("pile", 6, dict(extras=4, gap=0.25, second=False)),
                 ("weave", 8, dict(taut=1.0)), ("tap", 9.5, dict(press=0.5, hook=0.8, gap=0.25, end=2.5)),
                 ("flight", 12, dict(rate=2.0)), ("auto", 16, {}), ("done", 20, {}), ("end", 24, {})]

# (destination frame, source seconds). Bars 21-38 run uncut: four bars of the drop, the
# breakdown, the build and the second drop. Then the last two bars and the natural tail.
MAIN_EDIT = [(0, bar(21)), (beat_frame(72), bar(55))]
# 15 s: two bars of the drop, the last bar of the build, three bars of the drop, then the
# closing bar and the tail chord.
SOCIAL_EDIT = [(0, bar(23)), (beat_frame(8), bar(32)), (beat_frame(12), bar(33)),
               (beat_frame(24), bar(56))]
DUCKS = {"main": [(beat_frame(54.5), 0.2, 0.3, 3.0)], "social": [(beat_frame(15.25), 0.15, 0.25, 3.0)]}


def build(cut):
    synth()
    seconds = CUTS[cut][1]
    edit, scenes = (MAIN_EDIT, MAIN_SCENES) if cut == "main" else (SOCIAL_EDIT, SOCIAL_SCENES)
    bed = st.music_cut(MUSIC, edit, seconds, FPS)
    cues = [c for name, s0, kw in scenes for c in scene_cues(name, s0, **kw)]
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
    ap.add_argument("--matches", help="write cue/master cross-correlation results here")
    a = ap.parse_args()
    seconds, bed, cues = build(a.cut)
    out = Path(a.out)
    if out.exists():
        out.unlink()
    if a.log and Path(a.log).exists():
        Path(a.log).unlink()
    st.finish(a.picture, str(out), seconds, FPS, bed, cues, ducks=DUCKS[a.cut],
              fade=1.2 if a.cut == "main" else 0.12, lufs=a.lufs, log=a.log)
    if a.matches:
        found = st.sync_cues(str(out), cues, fps=FPS)
        Path(a.matches).write_text(json.dumps(found, indent=2), encoding="utf8")
    print(json.dumps({"out": str(out), "cues": len(cues)}))


if __name__ == "__main__":
    main()
