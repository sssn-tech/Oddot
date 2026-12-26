"""The supplied voice stem of each language: its envelope for the picture, its timing for the cut.

The waveform on screen is this recording's own envelope and the playhead is the recording's own
clock, so the pause you see is the pause you hear.
"""
from functools import lru_cache

import numpy as np
from scipy.io import wavfile

from core import ROOT

N = 64          # bars across the clip


def path(lang):
    return ROOT / f"audio/voice/{lang}.wav"


@lru_cache(maxsize=4)
def info(lang):
    sr, x = wavfile.read(path(lang))
    x = x.astype(np.float64)
    m = x.mean(1) if x.ndim > 1 else x
    m = m / np.abs(m).max()
    hop = int(sr * 0.01)
    rms = np.array([np.sqrt(np.mean(m[i:i + hop] ** 2)) for i in range(0, len(m) - hop, hop)])
    on = rms > 0.06 * rms.max()
    idx = np.flatnonzero(on)
    first, last = idx[0] * 0.01, (idx[-1] + 1) * 0.01
    # the longest silence inside the speech is the pause the film is about
    best, a = (0, 0), None
    for i in range(idx[0], idx[-1] + 1):
        if not on[i] and a is None:
            a = i
        if on[i] and a is not None:
            if i - a > best[1] - best[0]:
                best = (a, i)
            a = None
    span = last + 0.12
    edges = np.linspace(0, span / 0.01, N + 1).astype(int)
    env = np.array([rms[p:max(q, p + 1)].max() for p, q in zip(edges, edges[1:])])
    env = env / env.max()
    env = np.where(env < 0.10, 0.03, env ** 0.8)      # the pause reads as a gap
    return dict(seconds=len(m) / sr, span=span, env=env, first=first, last=last,
                pause=(best[0] * 0.01, best[1] * 0.01))
