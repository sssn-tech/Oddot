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

import voice
from core import BEAT, FPS, ROOT, st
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


def voice_stem(lang):
    """The supplied muffled voice, set in a small room, ready to sit under the quiet bars.
    Sample 0 of the output is sample 0 of the stem, so picture and voice share one clock."""
    sr, x = wavfile.read(voice.path(lang))
    assert sr == RATE
    x = x.astype(np.float64) / 32768.0
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    x = signal.sosfilt(signal.butter(2, [110, 2600], "bandpass", fs=RATE, output="sos"), x, axis=0)
    rng = np.random.default_rng(3)
    n = int(0.22 * RATE)
    tail = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / (0.05 * RATE))[:, None]
    tail[: int(0.012 * RATE)] = 0
    tail /= np.sqrt((tail ** 2).sum(0))
    wet = np.stack([signal.fftconvolve(x[:, ch], tail[:, ch])[: len(x)] for ch in (0, 1)], 1)
    y = x + 0.22 * wet
    y[-int(0.25 * RATE):] *= np.linspace(1, 0, int(0.25 * RATE))[:, None]
    y = y / np.abs(y).max() * 0.9
    out = SFX / f"voice-{lang}.wav"
    SFX.mkdir(parents=True, exist_ok=True)
    wavfile.write(out, RATE, (y * 32767).astype(np.int16))
    return str(out), len(y) / RATE


VOICE_DB = -6.0          # peak of the voice before the master; it sits just above the breakdown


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
    if name == "sources":      # two long cuts (picture, video), six one-beat cuts, four macro crops
        q += [cue("click", s0, -14, "a photo lands", pan=-0.2), cue("pop", s0 + 0.5, -15, "where to look"),
              cue("pop", s0 + 2, -14, "a recording plays", pan=0.2)]
        for i in range(6):
            q.append(cue("tick", s0 + 4 + i, -13, f"source {i + 3}", speed=1 + 0.05 * i,
                         pan=-0.3 + 0.12 * i))
        for i in range(4):
            q.append(cue("tick", s0 + 10 + 0.5 * i, -13, f"macro cut {i + 1}", speed=1.3 + 0.08 * i))
    elif name == "quick":      # 15 s cut: half a beat per source
        for i in range(8):
            q.append(cue("tick", s0 + 0.5 * i, -13, f"source {i + 1}", speed=1 + 0.05 * i,
                         pan=-0.35 + 0.1 * i))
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
        for i, b in enumerate((1.0, 1.5, 2.0, 2.5)):
            q += [cue("tick", s0 + b, -13, f"pair {i + 1} plugs in (left)", pan=-0.4, speed=0.95 + 0.08 * i),
                  cue("tick", s0 + b, -15, f"pair {i + 1} plugs in (right)", pan=0.4, speed=1.2 + 0.08 * i)]
    elif name == "transcript":
        q.append(cue("tick", s0 + 2, -16, "reads as agreed"))
    elif name == "listen":
        q += [cue("pop", s0, -16, "the pause, marked", pan=-0.3),
              cue("pop", s0 + 2, -16, "the tone, marked", pan=0.2, speed=1.15)]
    elif name == "truth":
        q.append(cue("thump", s0, -10, "what it meant"))
        if kw.get("head", True):
            q.append(cue("tick", s0 + 2, -16, "real understanding"))
    elif name == "weave":
        taut = kw.get("taut", 2.0)
        q += [cue("whoosh", s0 + 0.6, -14, "one ribbon leaves", pan=0.3),
              cue("thump", s0 + taut, -10, "pulled taut"), cue("tick", s0 + taut, -13, "pulled taut")]
    elif name == "context":
        q.append(cue("pop", s0, -13, "project"))
        for i in range(8):
            q.append(cue("tick", s0 + 0.5 + 0.25 * i, -14, f"fact {i + 1}", speed=1 + 0.05 * i, pan=-0.2))
    elif name == "todos":
        for i in range(3):
            q.append(cue("pop", s0 + i, -12, f"to-do row {i + 1}", speed=1 + 0.12 * i))
        q.append(cue("tick", s0 + 2.5, -14, "the note from the audio", pan=-0.3))
    elif name == "tap":
        press = kw.get("press", 0.0)
        q.append(cue("click", s0 + press, -8, "paper plane pressed", pan=0.4))
        for i in range(8):
            q.append(cue("tick", s0 + kw.get("hook", 1.0) + kw.get("gap", 0.25) * i, -14,
                         f"scrap {i + 1} hooks on", speed=0.95 + 0.06 * i,
                         pan=(-0.5, 0.5, -0.5, 0.5, -0.5, 0.5, 0.1, -0.2)[i]))
        q.append(cue("riser", s0 + kw.get("end", 4.0), -11, "lift"))
    elif name == "flight":
        rate = kw.get("rate", 1.0)
        q += [cue("boom", s0, -7, "launch"),
              cue("whoosh", s0 + 6.5 / rate, -7, "through the lens", speed=0.72),
              cue("slice", s0 + 6.62 / rate, -9, "the wings part on the seam"),
              cue("thump", s0 + 7.0 / rate, -14, "Work is open"),
              cue("pop", s0 + 7.5 / rate, -13, "left prompt", pan=-0.3),
              cue("pop", s0 + 7.75 / rate, -13, "right prompt", pan=0.3, speed=1.12)]
    elif name == "agents":     # five stages; rate 3 packs them into one bar
        r = kw.get("rate", 1.0)
        q += [cue("thump", s0, -12, "debate"), cue("thump", s0 + 3 / r, -10, "decided"),
              cue("pop", s0 + 3.2 / r, -13, "plan B wins"), cue("thump", s0 + 10 / r, -12, "accept"),
              cue("pop", s0 + 10.75 / r, -12, "accepted", speed=1.25),
              cue("whoosh", s0 + 12 / r, -13, "down to one number")]
        if r == 1.0:
            for i in range(12):
                q.append(cue("tick", s0 + 5 + 0.25 * i, -16, f"piece {i + 1} built",
                             pan=-0.45 if i % 2 == 0 else 0.45, speed=1 + 0.03 * i))
            for i in range(6):
                q.append(cue("tick", s0 + 8 + 0.3 * i, -15, f"test wave {i + 1}", pan=-0.3,
                             speed=1.4 + 0.06 * i))
        else:
            q += [cue("tick", s0 + 5 / r, -14, "build", speed=1.1), cue("tick", s0 + 8 / r, -14, "test", speed=1.5)]
    elif name == "done":
        q.append(cue("thump", s0, -11, "the deliverable"))
        for i in range(3):
            q.append(cue("pop", s0 + 0.5 + 0.5 * i, -13, f"bar {i + 1}", pan=0.2 + 0.1 * i, speed=1 + 0.1 * i))
        q.append(cue("tick", s0 + 2, -13, "verified", pan=-0.25))
        for i in range(8):
            q.append(cue("tick", s0 + 2.5 + 0.1 * i, -18, f"source bead {i + 1}",
                         pan=-0.4 + 0.11 * i, speed=1.1 + 0.04 * i))
    elif name == "review":
        q += [cue("air", s0 + 0.6, -21, "the day fills in"), cue("tick", s0 + 1, -17, "stays on your Mac")]
    elif name == "end":
        lock = kw.get("lock", 1.0)
        q += [cue("air", s0 + lock * 0.5, -20, "threads close"),
              cue("thump", s0 + lock, -11, "the mark locks"),
              cue("shimmer", s0 + lock, -19, "the mark locks")]
    return q


MAIN_SCENES = [("sources", 0, {}), ("pile", 12, {}), ("enter", 16, {}), ("transcript", 20, {}),
               ("listen", 24, {}), ("truth", 28, {}), ("weave", 32, {}), ("context", 36, {}),
               ("todos", 40, {}), ("tap", 44, {}), ("flight", 48, {}), ("agents", 56, {}),
               ("done", 68, {}), ("review", 72, {}), ("end", 76, {})]
SOCIAL_SCENES = [("quick", 0, {}), ("pile", 4, dict(extras=4, gap=0.25, second=False)),
                 ("truth", 7, dict(head=False)), ("weave", 8, dict(taut=1.0)),
                 ("tap", 9.5, dict(press=0.5, hook=0.8, gap=0.2, end=2.5)),
                 ("flight", 12, dict(rate=2.0)), ("agents", 16, dict(rate=3.0)), ("done", 20, {}),
                 ("end", 24, {})]
VOICE_AT = {"main": 20.0, "social": 7.0}     # beat on which the voice stem starts

# (destination frame, source seconds). Bars 21-38 run uncut: four bars of the drop, the
# breakdown, the build and the second drop. Then the last two bars and the natural tail.
MAIN_EDIT = [(0, bar(21)), (beat_frame(72), bar(55))]
# 15 s: two bars of the drop, the last bar of the build, three bars of the drop, then the
# closing bar and the tail chord.
SOCIAL_EDIT = [(0, bar(23)), (beat_frame(8), bar(32)), (beat_frame(12), bar(33)),
               (beat_frame(24), bar(56))]
DUCKS = {"main": [(beat_frame(54.5), 0.2, 0.3, 3.0)], "social": [(beat_frame(15.25), 0.15, 0.25, 3.0)]}


def voice_cue(cut, lang):
    """Main film: the whole stem from the transcript shot on. 15 s cut: only the phrase after
    the pause, under the one-beat reversal."""
    f, seconds = voice_stem(lang)
    frame = beat_frame(VOICE_AT[cut])
    if cut == "main":
        return st.Cue(f, frame, 0.0, 0.0, seconds, VOICE_DB, "muffled voice", tail=0.2)
    a = voice.info(lang)["pause"][1] - 0.03
    return st.Cue(f, frame, a * 1000, a, min(1.3, seconds - a), VOICE_DB - 1, "muffled voice (phrase)",
                  tail=0.25)


def build(cut, lang="zh"):
    synth()
    seconds = CUTS[cut][1]
    edit, scenes = (MAIN_EDIT, MAIN_SCENES) if cut == "main" else (SOCIAL_EDIT, SOCIAL_SCENES)
    bed = st.music_cut(MUSIC, edit, seconds, FPS)
    cues = [c for name, s0, kw in scenes for c in scene_cues(name, s0, **kw)]
    cues.append(voice_cue(cut, lang))
    total = round(seconds * FPS)
    cues = [c for c in cues if c.frame < total]
    return seconds, bed, cues


def ducks(cut, lang):
    """The score steps back a little while someone is speaking."""
    d = list(DUCKS[cut])
    if cut == "main":
        v = voice.info(lang)
        mid = VOICE_AT[cut] + (v["pause"][1] + v["last"]) / 2 / BEAT
        d.append((beat_frame(mid), 1.6, 1.6, 4.0))
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", default="main")
    ap.add_argument("--lang", default="zh")
    ap.add_argument("--picture", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lufs", type=float, default=-14.5)
    ap.add_argument("--log")
    ap.add_argument("--matches", help="write cue/master cross-correlation results here")
    a = ap.parse_args()
    seconds, bed, cues = build(a.cut, a.lang)
    out = Path(a.out)
    if out.exists():
        out.unlink()
    if a.log and Path(a.log).exists():
        Path(a.log).unlink()
    st.finish(a.picture, str(out), seconds, FPS, bed, cues, ducks=ducks(a.cut, a.lang),
              fade=1.2 if a.cut == "main" else 0.12, lufs=a.lufs, log=a.log)
    if a.matches:
        found = st.sync_cues(str(out), cues, fps=FPS)
        Path(a.matches).write_text(json.dumps(found, indent=2), encoding="utf8")
    print(json.dumps({"out": str(out), "cues": len(cues)}))


if __name__ == "__main__":
    main()
