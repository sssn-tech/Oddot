"""The supplied muffled voice stem of each language, with its pause set to exactly 1.80 s.

The stems carry digital silence between the words, so the pause can be lengthened without a
splice: zeros go into the middle of the gap. The waveform on screen is this recording's own
envelope and the playhead runs on its clock, so the pause you see is the pause you hear.
"""
from functools import lru_cache

import numpy as np
from scipy.io import wavfile

from core import ROOT

N = 80              # bars across the clip
PAUSE = 1.80        # seconds: what the film says the pause is
HOP = 0.01


def path(lang):
    return ROOT / f"audio/voice/{lang}.wav"


def _runs(m, sr):
    """Speech runs as (start, end) in hops; gaps shorter than 120 ms are bridged."""
    hop = int(sr * HOP)
    rms = np.array([np.sqrt(np.mean(m[i:i + hop] ** 2)) for i in range(0, len(m) - hop, hop)])
    on = rms > 0.06 * rms.max()
    runs, a = [], None
    for i, o in enumerate(on):
        if o and a is None:
            a = i
        if not o and a is not None:
            runs.append([a, i])
            a = None
    if a is not None:
        runs.append([a, len(on)])
    merged = [runs[0]]
    for r in runs[1:]:
        if r[0] - merged[-1][1] < 12:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    return rms, merged


@lru_cache(maxsize=4)
def stem(lang):
    """(sample rate, float stereo samples) with the long pause set to PAUSE seconds."""
    sr, x = wavfile.read(path(lang))
    x = x.astype(np.float64) / 32768.0
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    _, runs = _runs(x.mean(1), sr)
    a, b = runs[0][1] * HOP, runs[1][0] * HOP            # the pause as supplied
    add = int(round((PAUSE - (b - a)) * sr))
    mid = int(round((a + b) / 2 * sr))
    if add > 0:
        x = np.concatenate([x[:mid], np.zeros((add, 2)), x[mid:]])
    elif add < 0:
        x = np.concatenate([x[:mid + add // 2], x[mid - add + add // 2:]])
    return sr, x


@lru_cache(maxsize=4)
def info(lang):
    sr, x = stem(lang)
    m = x.mean(1)
    m = m / np.abs(m).max()
    rms, runs = _runs(m, sr)
    first, last = runs[0][0] * HOP, runs[-1][1] * HOP
    pause = (runs[0][1] * HOP, runs[1][0] * HOP)
    span = last + 0.14
    edges = np.linspace(0, span / HOP, N + 1).astype(int)
    env = np.array([rms[p:max(q, p + 1)].max() if p < len(rms) else 0.0 for p, q in zip(edges, edges[1:])])
    env = env / env.max()
    env = np.where(env < 0.10, 0.03, env ** 0.8)         # the pause reads as a gap
    level = rms / rms.max()
    return dict(seconds=len(m) / sr, span=span, env=env, first=first, last=last, pause=pause,
                runs=[(a * HOP, b * HOP) for a, b in runs], level=level)


def level(lang, t):
    """Loudness of the stem at t seconds, 0..1 (for the live voice trace)."""
    lv = info(lang)["level"]
    i = t / HOP
    if i < 0 or i >= len(lv) - 1:
        return 0.0
    j = int(i)
    return float(lv[j] * (1 - (i - j)) + lv[j + 1] * (i - j))
