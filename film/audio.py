#!/usr/bin/env python
"""Score edit, synthesized foley and the final mux for 《奇点前夜》.

Music: "Arena" by KV (CC BY 4.0), 128 BPM. The kick's transient on the first downbeat sits at
0.0490 s in the source (measured on the 1.5-8 kHz band over 44 beats, spread 0.05 ms).
All foley is synthesized here from noise and short sweeps; nothing else is sampled.

The bed is assembled sample by sample rather than with a stock cut, because three things in it
are the film: the vacuum under the raw voice, the tape stop on the half beat where the lid
comes down, and the return of the same bar at full tempo on the frame the private cloud takes
over. For the ending the score steps back (8 dB down and dulled) and a synthesized drum carries
the folds, the dot and the mark; the same drum, far off, is under the first frame. The master
is levelled with one linear gain (and a peak limiter only if a peak needs it), so the silences
stay silent.

  python audio.py --cut main --lang zh --picture work/x.picture.mp4 --out ../deliverables/x.mp4
"""
import argparse
import json
import math
import re
import subprocess as sp
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d, uniform_filter1d

import scenes_a1 as a1
import scenes_a2 as a2
import scenes_a3 as a3
import scenes_a4 as a4
import scenes_a5 as a5
import scenes_a6 as a6
import timeline as tl
import voice
from core import BEAT, FPS, ROOT, beat_frame, beat_s, st

RATE = 48000
MUSIC = str(ROOT / "audio/src/kv-arena.mp3")
KICK0 = 0.0490        # source time of the first downbeat's transient
PRE = 0.002           # every segment starts this far ahead of its beat, under a 2 ms fade-in
SFX = ROOT / "work/sfx"
TAPE = 0.62           # seconds the platter takes to stop
VOICE_DB = -6.5       # peak of the voice before the master (about -20.7 LUFS on its own)
LUFS = -14.5
CEILING = -1.9        # dBTP allowed before the encoder


def src_t(bar, beat=1.0):
    """Source time of the transient on (bar, beat), both 1-based."""
    return KICK0 + ((bar - 1) * 4 + (beat - 1)) * BEAT


@lru_cache(maxsize=1)
def track():
    raw = sp.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", MUSIC, "-f", "f32le", "-ar", str(RATE),
                           "-ac", "2", "pipe:1"])
    return np.frombuffer(raw, "<f4").reshape(-1, 2).astype(np.float64)


# ---------------------------------------------------------------- the bed
def _lay(bus, dest_s, source_s, length_s, fade_out=0.004):
    """Copy source audio so that source_s plays at dest_s. Starts PRE early under a short
    fade-in and stops PRE before its end, so the next segment's transient is never doubled."""
    x = track()
    a = int(round((source_s - PRE) * RATE))
    n = int(round(length_s * RATE))
    seg_ = x[a:a + n].copy()
    k = int(PRE * RATE)
    seg_[:k] *= np.linspace(0.0, 1.0, k)[:, None]
    m = int(fade_out * RATE)
    seg_[-m:] *= np.linspace(1.0, 0.0, m)[:, None]
    d = int(round((dest_s - PRE) * RATE))
    lo, hi = max(0, d), min(len(bus), d + len(seg_))
    bus[lo:hi] += seg_[lo - d:hi - d]


def _tape_stop(bus, dest_s, source_s, dur=TAPE):
    """The platter loses its drive: playback rate falls from 1 to 0 over dur seconds."""
    x = track()
    n = int(dur * RATE)
    tau = np.arange(n) / RATE
    rate = (1 - tau / dur) ** 1.7
    pos = source_s * RATE + np.concatenate([[0.0], np.cumsum(rate)[:-1]])
    idx = np.arange(len(x))
    y = np.stack([np.interp(pos, idx, x[:, ch]) for ch in (0, 1)], 1)
    y *= ((1 - tau / dur) ** 0.55)[:, None]
    d = int(round(dest_s * RATE))
    bus[d:d + n] += y[:max(0, min(n, len(bus) - d))]
    return dur


def _vacuum(bus, t0, t_hold, t_open, depth_db=-11.5, fc=460.0, floor_db=0.0):
    """Pull the music out from under the voice: low-passed and far away from t0, opening up
    again between t_hold and t_open."""
    a, c = int(t0 * RATE), int(t_open * RATE)
    x = bus[a:c]
    lp = signal.sosfiltfilt(signal.butter(2, fc, "low", fs=RATE, output="sos"), x, axis=0)
    t = np.arange(c - a) / RATE + t0
    drop = np.clip((t - t0) / 0.045, 0, 1)
    rise = np.clip((t - t_hold) / (t_open - t_hold), 0, 1)
    rise = rise * rise * (3 - 2 * rise)
    w = (1 - drop) + drop * rise ** 1.6                 # 1 = the open sound
    g = 10 ** ((depth_db * drop * (1 - rise ** 1.3)) / 20)
    bus[a:c] = (lp * (1 - w[:, None]) + x * w[:, None]) * g[:, None]


def bed_main(seconds):
    n = round(seconds * RATE)
    bus = np.zeros((n, 2))
    B = BEAT
    _lay(bus, 0.0, src_t(21), 32 * B)                                  # drop, then the breakdown
    _vacuum(bus, 16 * B, 27.5 * B, 32 * B)
    _lay(bus, 32 * B, src_t(30), 28 * B)                               # three bars of build, the drop
    _lay(bus, 60 * B, src_t(45), (tl.CUT_B - 60) * B, fade_out=0.0005)  # ...cut on the half beat
    _tape_stop(bus, tl.CUT_B * B, src_t(45, 1 + tl.CUT_B - 60))
    back, dawn = beat_s(tl.RESUME_B), beat_s(tl.DAWN_B)                # on a frame boundary from here on
    _lay(bus, back, src_t(45, 3), dawn - back)                         # the same bar, at full speed
    _lay(bus, dawn, src_t(54), seconds - dawn + PRE, fade_out=0.5)     # morning, the last chord
    return bus


# ---------------------------------------------------------------- synthesis
def _env(n, attack, decay):
    t = np.arange(n) / RATE
    return np.minimum(1, t / max(attack, 1e-5)) * np.exp(-np.maximum(0, t - attack) / decay)


def _band(x, lo, hi):
    return signal.sosfilt(signal.butter(2, [lo, hi], "bandpass", fs=RATE, output="sos"), x)


def synth():
    rng = np.random.default_rng(7)
    out = {}
    n = int(0.05 * RATE)                       # tick: a dry, tiny contact
    out["tick"] = (_band(rng.standard_normal(n), 2500, 9000) * _env(n, 0.0004, 0.006)
                   + 0.5 * np.sin(2 * np.pi * 2100 * np.arange(n) / RATE) * _env(n, 0.0004, 0.004))
    n = int(0.11 * RATE)                       # pop: a soft downward blip for things that land
    t = np.arange(n) / RATE
    f = 250 + 520 * np.exp(-t / 0.012)
    out["pop"] = (np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.001, 0.022)
                  + 0.25 * _band(rng.standard_normal(n), 3000, 8000) * _env(n, 0.0003, 0.003))
    n = int(0.62 * RATE)                       # whoosh: air that peaks at 0.42 s, then is gone
    t = np.arange(n) / RATE
    noise = rng.standard_normal(n)
    swept = np.zeros(n)
    for lo, hi, w in ((300, 900, 0.0), (900, 2600, 0.5), (2600, 7000, 1.0)):
        swept += _band(noise, lo, hi) * np.exp(-((t - (0.30 + 0.12 * w)) / 0.11) ** 2)
    out["whoosh"] = swept * np.minimum(1, (0.62 - t) / 0.12)
    n = int(0.3 * RATE)                        # thump: a low, short weight under a hard cut
    t = np.arange(n) / RATE
    f = 44 + 70 * np.exp(-t / 0.03)
    out["thump"] = np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.002, 0.07)
    n = int(0.5 * RATE)                        # air: a breath that opens and closes
    t = np.arange(n) / RATE
    out["air"] = _band(rng.standard_normal(n), 1200, 6000) * np.sin(np.pi * t / 0.5) ** 2
    n = int(1.4 * RATE)                        # shimmer: bright dust settling under the mark
    out["shimmer"] = _band(rng.standard_normal(n), 5000, 14000) * _env(n, 0.03, 0.35)
    n = int(1.0 * RATE)                        # riser: air that climbs and stops dead
    t = np.arange(n) / RATE
    noise = rng.standard_normal(n)
    rise = np.zeros(n)
    for lo, hi, w in ((250, 800, 0.15), (800, 2400, 0.5), (2400, 6500, 0.82), (6500, 12000, 1.0)):
        rise += _band(noise, lo, hi) * np.exp(-((t - (0.25 + 0.72 * w)) / 0.34) ** 2)
    out["riser"] = rise * (t / 1.0) ** 2.0 * np.minimum(1, (1.0 - t) / 0.006)
    n = int(0.6 * RATE)                        # boom: the weight of a launch
    t = np.arange(n) / RATE
    f = 36 + 86 * np.exp(-t / 0.045)
    out["boom"] = (np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.003, 0.17)
                   + 0.18 * _band(rng.standard_normal(n), 700, 4000) * _env(n, 0.0005, 0.012))
    n = int(0.34 * RATE)                       # slice: one clean stroke when a seam is cut
    t = np.arange(n) / RATE
    f = 1500 + 4200 * np.exp(-t / 0.05)
    out["slice"] = (0.6 * np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.001, 0.055)
                    + _band(rng.standard_normal(n), 5000, 13000) * _env(n, 0.0008, 0.07))
    n = int(0.30 * RATE)                       # stamp: a seal pressed onto paper
    t = np.arange(n) / RATE
    f = 58 + 60 * np.exp(-t / 0.02)
    out["stamp"] = (np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.0015, 0.055)
                    + 0.55 * _band(rng.standard_normal(n), 700, 3200) * _env(n, 0.0004, 0.014))
    n = int(0.20 * RATE)                       # fold: a sheet turned over and pressed flat
    t = np.arange(n) / RATE
    air = _band(rng.standard_normal(n), 1400, 6500) * np.exp(-((t - 0.035) / 0.022) ** 2)
    body = np.sin(2 * np.pi * 118 * t) * _env(n, 0.002, 0.03)
    tap = _band(rng.standard_normal(n), 900, 4000) * _env(n, 0.0004, 0.008)
    k = int(0.062 * RATE)
    y = 0.55 * air
    y[k:] += (0.9 * body + 0.8 * tap)[: n - k]
    out["fold"] = y
    n = int(0.42 * RATE)                       # heart: one slow double beat, felt more than heard
    t = np.arange(n) / RATE
    y = np.zeros(n)
    for at, g, fr in ((0.0, 1.0, 50.0), (0.17, 0.72, 44.0)):
        k = int(at * RATE)
        m = n - k
        tt = np.arange(m) / RATE
        y[k:] += g * np.sin(2 * np.pi * (fr + 18 * np.exp(-tt / 0.03)) * tt) * _env(m, 0.006, 0.065)
    out["heart"] = y
    n = int(0.15 * RATE)                       # lid: the click of a laptop closing
    t = np.arange(n) / RATE
    out["lid"] = (0.9 * _band(rng.standard_normal(n), 1800, 5200) * _env(n, 0.0003, 0.0045)
                  + np.sin(2 * np.pi * (92 + 40 * np.exp(-t / 0.012)) * t) * _env(n, 0.0012, 0.024)
                  + 0.10 * _band(rng.standard_normal(n), 300, 1400) * _env(n, 0.004, 0.022))
    out["lid"] *= np.minimum(1, (0.15 - t) / 0.03)
    n = int(0.55 * RATE)                       # shing: a thin edge of light
    t = np.arange(n) / RATE
    f = 2300 + 2900 * (1 - np.exp(-t / 0.05))
    out["shing"] = (np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.002, 0.11)
                    + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / RATE) * _env(n, 0.002, 0.07)
                    + 0.4 * _band(rng.standard_normal(n), 6000, 13000) * _env(n, 0.004, 0.09))
    n = int(1.2 * RATE)                        # rush: a hall taken at speed, stopping dead
    t = np.arange(n) / RATE
    noise = rng.standard_normal(n)
    y = np.zeros(n)
    for lo, hi, w in ((90, 300, 0.3), (300, 1200, 0.6), (1200, 5000, 0.85), (5000, 11000, 1.0)):
        y += _band(noise, lo, hi) * np.exp(-((t - (0.5 + 0.7 * w)) / 0.42) ** 2)
    out["rush"] = y * (t / 1.2) ** 1.6 * np.minimum(1, (1.2 - t) / 0.005)
    n = int(0.28 * RATE)                       # suck: the air leaving a room
    t = np.arange(n) / RATE
    f = 2600 * np.exp(-t / 0.07) + 160
    out["suck"] = (_band(rng.standard_normal(n), 300, 5000) * np.exp(-t / 0.06)
                   + 0.5 * np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.002, 0.05))
    n = int(0.9 * RATE)                        # taiko: a big drum, hit once, in a hall
    t = np.arange(n) / RATE
    noise = rng.standard_normal(n)
    f = 50 + 74 * np.exp(-t / 0.035)
    out["taiko"] = (np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.0015, 0.20)
                    + 0.30 * np.sin(2 * np.pi * np.cumsum(f * 2.31) / RATE) * _env(n, 0.001, 0.05)
                    + 0.42 * _band(noise, 160, 1600) * _env(n, 0.0004, 0.022)
                    + 0.10 * _band(noise, 90, 700) * _env(n, 0.012, 0.30))
    n = int(1.8 * RATE)                        # taiko_big: the same drum, struck to be the dot
    t = np.arange(n) / RATE
    noise = rng.standard_normal(n)
    f = 42 + 80 * np.exp(-t / 0.05)
    out["taiko_big"] = (np.sin(2 * np.pi * np.cumsum(f) / RATE) * _env(n, 0.002, 0.42)
                        + 0.55 * np.sin(2 * np.pi * 31 * t) * _env(n, 0.02, 0.55)
                        + 0.26 * np.sin(2 * np.pi * np.cumsum(f * 2.31) / RATE) * _env(n, 0.001, 0.07)
                        + 0.50 * _band(noise, 140, 1500) * _env(n, 0.0005, 0.03)
                        + 0.14 * _band(noise, 80, 600) * _env(n, 0.02, 0.60))
    SFX.mkdir(parents=True, exist_ok=True)
    for name, x in out.items():
        x = x / np.max(np.abs(x)) * 0.9
        wavfile.write(SFX / f"{name}.wav", RATE, (x * 32767).astype(np.int16))
    # room: the tone of a meeting room, so the pause is a pause in a room and not a mute
    n = int(7.0 * RATE)
    t = np.arange(n) / RATE
    pink = signal.sosfilt(signal.butter(1, 420, "low", fs=RATE, output="sos"), rng.standard_normal((n, 2)), axis=0)
    room = signal.sosfilt(signal.butter(2, [90, 2600], "bandpass", fs=RATE, output="sos"), pink, axis=0)
    room += 0.05 * np.sin(2 * np.pi * 100 * t)[:, None] * room.std()
    room *= (np.minimum(1, t / 0.10) * np.minimum(1, (7.0 - t) / 0.9))[:, None]
    room = room / np.abs(room).max() * 0.9
    wavfile.write(SFX / "room.wav", RATE, (room * 32767).astype(np.int16))


HIT = {"tick": 0.5, "pop": 1.5, "whoosh": 420.0, "thump": 4.0, "air": 250.0, "shimmer": 30.0, "riser": 994.0,
       "boom": 5.0, "slice": 1.5, "stamp": 2.0, "fold": 63.0, "heart": 8.0, "lid": 0.6, "shing": 3.0,
       "rush": 1195.0, "suck": 1.0, "taiko": 2.0, "taiko_big": 2.5}
LEN = {"tick": 0.05, "pop": 0.11, "whoosh": 0.62, "thump": 0.3, "air": 0.5, "shimmer": 1.4, "riser": 1.0,
       "boom": 0.6, "slice": 0.34, "stamp": 0.30, "fold": 0.20, "heart": 0.42, "lid": 0.15, "shing": 0.55,
       "rush": 1.2, "suck": 0.28, "taiko": 0.9, "taiko_big": 1.8}


def cue(name, beat, db, action, pan=0.0, speed=1.0, frame=None):
    f = beat_frame(beat) if frame is None else frame
    return st.Cue(str(SFX / f"{name}.wav"), f, HIT[name], 0.0, LEN[name], db, action,
                  pan=float(np.clip(pan, -1, 1)), speed=speed)


VOICE_LP = 450.0     # Hz: above this the words are gone; the pitch, the timing and the pause stay


def voice_file(lang):
    """The supplied stem (pause set to 1.80 s), heard as if through a meeting-room door: what
    remains is the pitch of the voice, its timing and the pause, not the words. The words are
    on screen; they are not meant to be followed by ear (the stem is synthetic and the film
    does not want its artefacts heard)."""
    sr, x = voice.stem(lang)
    assert sr == RATE
    x = signal.sosfilt(signal.butter(2, [90, 2600], "bandpass", fs=RATE, output="sos"), x, axis=0)
    x = signal.sosfiltfilt(signal.butter(4, VOICE_LP, "low", fs=RATE, output="sos"), x, axis=0)
    rng = np.random.default_rng(3)
    n = int(0.6 * RATE)
    tail = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / (0.11 * RATE))[:, None]
    tail[: int(0.018 * RATE)] = 0
    tail = signal.sosfilt(signal.butter(2, 900, "low", fs=RATE, output="sos"), tail, axis=0)
    tail /= np.sqrt((tail ** 2).sum(0))
    wet = np.stack([signal.fftconvolve(x[:, ch], tail[:, ch])[: len(x)] for ch in (0, 1)], 1)
    y = x + 0.34 * wet
    y[-int(0.25 * RATE):] *= np.linspace(1, 0, int(0.25 * RATE))[:, None]
    y = y / np.abs(y).max() * 0.9
    out = SFX / f"voice-{lang}.wav"
    SFX.mkdir(parents=True, exist_ok=True)
    wavfile.write(out, RATE, (y * 32767).astype(np.int16))
    return str(out), len(y) / RATE


# ---------------------------------------------------------------- cue sheets
def cues_main(lang):
    q = []
    v = voice.info(lang)
    # the sheet opens: the same drum the dot will be struck with, far off; four light flaps
    q.append(cue("taiko", 0, -17, "a folded sheet", speed=1.04))
    for j, b in enumerate(a6.OPEN_LAND):
        q.append(cue("fold", b, -15 - 0.6 * j, f"the sheet opens {j + 1}", pan=(0.15, 0.45, 0.35, -0.45)[j],
                     speed=1.32 + 0.05 * j))
    q.append(cue("pop", a1.OPENED + 0.25, -17, "the message under the photo", pan=-0.2))
    for i, b in enumerate((3, 4, 5, 6, 7, 8, 8.5)):            # seven cuts through the frame
        q.append(cue("slice", b, -15, f"source {i + 2} cut in",
                     pan=(0.35, 0.4, -0.4, -0.15, 0.3, 0.45, -0.3)[i], speed=1.05 + 0.05 * i))
    for i in range(4):
        q.append(cue("tick", 10 + 0.5 * i, -13, f"macro cut {i + 1}", speed=1.3 + 0.08 * i))
    q += [cue("thump", 12, -9, "the gutter opens"), cue("thump", 14, -11, "no one can")]
    for i in range(1, 8):
        q.append(cue("pop", 12 + 0.5 * i, -17, f"panels trade places {i}", pan=(-0.5, 0.5, -0.2, 0.3, 0.2, -0.3, 0.4)[i - 1],
                     speed=0.9 + 0.04 * i))
    q += [cue("suck", 16, -12, "the music is pulled out"),
          st.Cue(str(SFX / "room.wav"), beat_frame(16), 0.0, 0.0, 6.2, -27.0, "room tone", tail=0.8),
          cue("tick", 18, -17, "reads as agreed"),
          cue("air", 16 + a2.OPEN_B + 0.3, -20, "the row opens into the recording", speed=1.5),
          cue("pop", 20, -17, "listen to it", speed=0.9),
          cue("pop", tl.VOICE_AT + v["pause"][1] / BEAT, -15, "the pause, measured", pan=-0.25),
          cue("pop", 16 + a2.TONE_B, -17, "the tone, marked", pan=0.15, speed=1.15),
          cue("whoosh", 16 + a2.BOARD_B + 0.2, -19, "the whiteboard beside it", pan=0.4, speed=1.3),
          cue("thump", 25, -10, "what it meant"), cue("tick", 26, -15, "still unresolved"),
          cue("pop", 28, -16, "not just transcription"), cue("pop", 29, -17, "real understanding", speed=0.9)]
    q.append(cue("whoosh", 32.15, -15, "through the lens", pan=-0.3))
    for i in range(8):
        q.append(cue("tick", 32 + 0.14 * i + 0.95, -15, f"clue {i + 1} in its place", speed=1 + 0.05 * i,
                     pan=-0.45 if i % 2 == 0 else -0.05))
    q += [cue("pop", 32.5, -15, "the deadline", pan=0.4), cue("stamp", 34.5, -14, "what is still open", pan=0.4),
          cue("pop", 36, -14, "it asks"), cue("slice", 36.3, -22, "the hesitation, underlined", speed=1.25),
          cue("tick", 36.75, -15, "the question"),
          cue("pop", 38.0, -14, "one task"), cue("tick", 38.6, -17, "its evidence"),
          cue("thump", 40, -12, "closer"),
          cue("tick", 36 + a3.OPEN_AT, -13, "the scope menu opens", pan=0.25),
          cue("pop", 36 + a3.OPEN_AT + 0.06, -18, "three answers", pan=0.25, speed=1.1),
          cue("tick", 36 + a3.POINT[3][0], -23, "do A?", pan=0.2, speed=1.2),
          cue("tick", 36 + a3.POINT[5][0], -23, "do B?", pan=0.2, speed=1.25),
          cue("tick", 36 + a3.KEEP_AT, -13, "keep both", pan=0.25),
          cue("pop", 36 + a3.KEEP_AT + 0.06, -18, "the menu closes", pan=0.25, speed=0.95),
          cue("riser", 44, -11, "towards the press")]
    q += [cue("stamp", 44, -8, "the seal button, pressed", pan=0.35), cue("boom", 44, -13, "the press")]
    for i in range(8):
        q.append(cue("pop", 45 + a4.HOP_B[i], -21, f"source {i + 1} leaves the row", speed=1.25 + 0.04 * i,
                     pan=(-0.4, 0.4, -0.3, 0.3, -0.2, 0.2, -0.5, 0.5)[i]))
        q.append(cue("tick", 45 + a4.HOP_LAND[i], -15, f"source {i + 1} lands and hooks on", speed=0.95 + 0.06 * i,
                     pan=(-0.4, 0.4, -0.3, 0.3, -0.2, 0.2, -0.5, 0.5)[i]))
    q += [cue("boom", 48, -9, "launch"), cue("whoosh", 51.25, -8, "through the lens", speed=0.72),
          cue("slice", 51.31, -10, "the wings part on the gutter"), cue("thump", 52, -12, "Work"),
          cue("pop", 53, -13, "Codex", pan=-0.4), cue("pop", 53.5, -13, "Claude", pan=0.4, speed=1.08),
          cue("pop", 54, -13, "Gemini", pan=-0.4, speed=1.16), cue("pop", 54.5, -13, "DeepSeek", pan=0.4, speed=1.24),
          cue("thump", 55, -11, "the board")]
    for i in range(4):
        q.append(cue("tick", 55.25 + 0.25 * i, -14, f"review {i + 1} signed", speed=1.1 + 0.06 * i, pan=0.3))
    q += [cue("thump", 56.5, -11, "build"), cue("pop", 57.5, -13, "Demo A", pan=-0.3),
          cue("pop", 58.5, -13, "Demo B", pan=0.3, speed=1.1), cue("pop", 59.5, -14, "both"),
          cue("thump", 60, -11, "test")]
    for i in range(6):
        q.append(cue("tick", 60 + 0.25 * i, -13, f"test {i + 1} passes", speed=1.2 + 0.05 * i, pan=-0.3 + 0.1 * i))
    # ---- off the grid: the lid, the click, the way out
    c0, k = beat_frame(tl.CUT_B), tl.SHUT_F
    q += [cue("suck", 0, -13, "the lens pulls back", frame=c0 + 1),
          cue("tick", 0, -20, "fingers on the lid", frame=c0 + round(a5.T_TOUCH * FPS), speed=0.6),
          cue("heart", 0, -13, "a heartbeat", frame=c0 + round(0.62 * FPS)),
          cue("lid", 0, -8, "the lid shuts", frame=k),
          cue("shing", 0, -12, "a line of seal red", frame=k + 1),
          cue("whoosh", 0, -12, "the plane is out and up", frame=k + round(0.30 * FPS), pan=0.15, speed=1.1),
          cue("air", 0, -18, "over the night, turning for the node", frame=k + round(0.70 * FPS), pan=0.25, speed=0.8),
          cue("whoosh", 0, -15, "through the node", frame=k + round(1.08 * FPS), pan=0.05, speed=1.2),
          cue("rush", tl.RESUME_B, -15, "the night air", speed=0.90),
          cue("rush", tl.RESUME_B, -10, "down the hall", speed=1.3)]
    q += [cue("boom", tl.RESUME_B, -10, "the bar comes back")]
    for i in range(6):
        q.append(cue("tick", tl.RESUME_B + 0.25 * i, -13, f"test {i + 7} passes", speed=1.5 + 0.05 * i,
                     pan=0.1 * i))
    R, D = tl.RESUME_B, tl.DAWN_B
    q += [cue("pop", R + 1.5, -13, "all twelve"), cue("thump", R + 2, -11, "acceptance"),
          cue("stamp", R + 2, -14, "Demo A accepted", pan=-0.2), cue("stamp", R + 3, -14, "Demo B accepted", pan=0.2),
          cue("thump", R + 5, -12, "everything done"), cue("thump", R + 6, -12, "ready"),
          cue("air", D, -17, "morning"), cue("pop", D, -14, "Demo A", pan=-0.3),
          cue("pop", D + 0.25, -14, "Demo B", pan=0.3, speed=1.1), cue("tick", D + 0.75, -16, "steps"),
          cue("tick", D + 1.0, -16, "time", speed=1.1), cue("tick", D + 1.25, -17, "verified", speed=1.2),
          cue("pop", D + 2, -14, "Demo A, in use", pan=-0.2), cue("pop", D + 3.5, -14, "Demo B, in use", pan=0.2, speed=1.1),
          cue("stamp", tl.PICK_B, -8, "the click: Demo B is chosen", pan=0.3),
          cue("tick", tl.PICK_B, -12, "the click", pan=0.3, speed=0.8),
          cue("thump", D + 6, -13, "the choice is made")]
    for j in range(1, 4):
        q.append(cue("tick", D + 2 + 0.4 * j + 0.05, -21, f"tap A{j + 1}", pan=-0.25, speed=0.9))
    q.append(cue("tick", D + 3.5 + 0.4 + 0.05, -21, "tap B2", pan=0.25))
    for i in range(4):                     # each fold lighter and quicker, each drum heavier and lower
        q.append(cue("fold", D + 8 + i, -10 - 1.5 * i, f"fold {i + 1}: 1/{2 ** (i + 1)}",
                     pan=(-0.45, 0.35, 0.45, 0.15)[i], speed=1.0 + 0.19 * i))
        q.append(cue("taiko", D + 8 + i, -10 + 0.8 * i, f"drum {i + 1}", pan=(-0.12, 0.08, 0.12, 0.04)[i],
                     speed=1.06 - 0.05 * i))
    q += [cue("taiko_big", tl.DOT_B, -4, "the dot: the drum"), cue("stamp", tl.DOT_B, -9, "the dot", pan=0.2),
          cue("shimmer", tl.DOT_B, -22, "the dot"),
          cue("taiko", 0, -9, "the mark appears", frame=tl.MORPH_F, speed=0.94),
          cue("shimmer", 0, -21, "the name", frame=tl.MORPH_F + 6)]
    f, seconds = voice_file(lang)
    q.append(st.Cue(f, beat_frame(tl.VOICE_AT), 0.0, 0.0, seconds, VOICE_DB, "muffled voice", tail=0.2))
    return q


# ---------------------------------------------------------------- mix and master
END_DUCK_DB = -8.0    # the score under the folds and the mark: the drums carry the ending
END_DUCK_LP = 1800.0  # Hz: and it is dulled, so the strokes of the drum stand clear of it


def duck_ending(bus):
    """From just before the first flap lifts to the end, the score steps back and goes dull."""
    t0 = beat_s(tl.FOLD_B) - 0.12
    a = int(t0 * RATE)
    if a >= len(bus):
        return bus
    x = bus[a:]
    lp = signal.sosfiltfilt(signal.butter(2, END_DUCK_LP, "low", fs=RATE, output="sos"), x, axis=0)
    t = np.arange(len(x)) / RATE
    u = np.clip(t / 0.40, 0, 1)
    u = u * u * (3 - 2 * u)
    g = 10 ** (END_DUCK_DB * u / 20)
    bus[a:] = (x * (1 - 0.6 * u)[:, None] + lp * (0.6 * u)[:, None]) * g[:, None]
    return bus


def mix(seconds, bed, cues):
    """Bed at a fixed working level, every cue at its own peak. No fades but the bed's own."""
    n = round(seconds * RATE)
    bus = np.array(bed, dtype="f8", copy=True)
    loud = np.sqrt(np.mean(bus[np.abs(bus).max(1) > 1e-4] ** 2))
    bus *= 10 ** (-16 / 20) / loud                       # the sounding parts of the bed at -16 dB RMS
    bus = duck_ending(bus)
    for c in cues:
        y, hit = c.sound(fps=FPS)
        k = round((c.frame / FPS - hit) * RATE)
        a, b = max(0, k), min(n, k + len(y))
        if a < b:
            bus[a:b] += y[a - k:b - k]
    return bus.astype("f4")


def measure(bus):
    """(integrated LUFS, true peak dBTP, LRA) of a stereo float array."""
    r = sp.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "pipe:0",
                "-af", "ebur128=peak=true", "-f", "null", "-"], input=bus.astype("<f4").tobytes(),
               capture_output=True)
    s = r.stderr.decode(errors="replace")
    s = s[s.rfind("Summary:"):]
    return (float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1)),
            float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", s).group(1)),
            float(re.search(r"LRA:\s+(-?[\d.]+) LU", s).group(1)))


def limit(x, ceiling_db, look=0.004, release=0.09):
    """A look-ahead peak limiter: gain only ever moves where a peak would cross the ceiling."""
    c = 10 ** (ceiling_db / 20)
    peak = np.abs(x).max(axis=1)
    need = np.minimum(1.0, c / np.maximum(peak, 1e-9))
    L = max(2, int(look * RATE))
    g = minimum_filter1d(need, size=L, origin=-(L // 2))
    coef = 1 - math.exp(-1 / (release * RATE))
    out = np.empty_like(g)
    cur = 1.0
    for i in range(len(g)):                             # instant attack, slow release
        cur = g[i] if g[i] < cur else cur + (1.0 - cur) * coef
        out[i] = cur
    out = np.minimum(uniform_filter1d(out, size=L), g)
    return x * out[:, None]


def master(bus, lufs=LUFS, ceiling=CEILING):
    """One linear gain to the target; limit only the peaks that need it."""
    i0, tp0, lra = measure(bus)
    y = bus * 10 ** ((lufs - i0) / 20)
    log = dict(premix_lufs=i0, premix_dbtp=tp0, lra=lra, gain_db=round(lufs - i0, 2), limited=False)
    i1, tp1, _ = measure(y)
    c = ceiling
    for _ in range(4):
        if tp1 <= ceiling + 0.05:
            break
        y = limit(bus * 10 ** ((lufs - i0) / 20), c - 0.3)
        i1, tp1, _ = measure(y)
        y = y * 10 ** ((lufs - i1) / 20)
        i1, tp1, _ = measure(y)
        log["limited"] = True
        c -= 0.4
    log.update(master_lufs=i1, master_dbtp=tp1)
    return y.astype("f4"), log


def mux(picture, output, bus):
    output = Path(output).resolve()
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        pending = Path(tmp) / output.name
        sp.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(Path(picture).resolve()), "-f", "f32le",
                "-ar", str(RATE), "-ac", "2", "-i", "pipe:0", "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                "-ar", str(RATE), "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", str(pending)],
               input=bus.astype("<f4").tobytes(), check=True)
        pending.replace(output)


def build(name, lang="zh"):
    synth()
    seconds = tl.cut(name, lang)[1]
    bed = bed_main(seconds)
    cues = cues_main(lang)
    total = round(seconds * FPS)
    cues = [c for c in cues if 0 <= c.frame < total]
    return seconds, bed, cues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", default="main")
    ap.add_argument("--lang", default="zh")
    ap.add_argument("--picture", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--log", help="write the cue sheet and the mastering record here")
    ap.add_argument("--matches", help="write cue/master cross-correlation results here")
    ap.add_argument("--wav", help="also write the master as a WAV (for inspection)")
    a = ap.parse_args()
    seconds, bed, cues = build(a.cut, a.lang)
    st._check_picture(a.picture, seconds, FPS)
    bus, rec = master(mix(seconds, bed, cues))
    mux(a.picture, a.out, bus)
    if a.wav:
        wavfile.write(a.wav, RATE, np.clip(bus, -1, 1))
    if a.log:
        Path(a.log).write_text(json.dumps(dict(master=rec, cues=[vars(c) for c in cues]), default=str, indent=2),
                               encoding="utf8")
    if a.matches:
        found = st.sync_cues(str(a.out), cues, fps=FPS)
        Path(a.matches).write_text(json.dumps(found, indent=2), encoding="utf8")
    print(json.dumps({"out": str(a.out), "cues": len(cues), **rec}))


if __name__ == "__main__":
    main()
