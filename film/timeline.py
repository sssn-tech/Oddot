"""The cut of 《奇点前夜》. Every entry is (start beat, scene, [(fast window in local
beats[, shutter samples])]).

128 BPM: one beat is 28.125 frames, one bar 1.875 s. Every cut sits on the grid of the score
except inside the lid sequence, where the music has stopped and the two shots are timed in
whole frames. The score comes back exactly on a frame boundary, and its grid runs from there.
"""
from functools import partial

from core import BEAT, FPS, NIGHT, beat_frame, set_grid
from scenes_a1 import s_macro, s_mosaic, s_open, s_pile
from scenes_a2 import BOARD_B, OPEN_B, s_read, s_thesis, s_truth
from scenes_a3 import s_ask, s_gather
from scenes_a4 import s_flight, s_press
from scenes_a5 import T_ESCAPE, T_LID, s_escape, s_lid
from scenes_a6 import rest_frames, s_dawn, s_fold
from scenes_work import (s_accept, s_board, s_build, s_handover, s_ready, s_test, s_voice, s_work)

P = partial
BF = BEAT * FPS


def frames_to_beats(f):
    return f / BF


STILL_F = 78                     # the lockup stands bit for bit still for 78 frames = 1.300 s


def _rest(seconds):
    """The frame the picture comes to rest on. It is coded as a keyframe; the STILL_F frames
    after it are exact copies of what that keyframe decodes to."""
    return round(seconds * FPS) - STILL_F - 1


def _fold(at, seconds, lead, step, morph_f):
    """The last shot: (hold_f, fast windows). The dot is held just long enough for the lockup to
    come to rest on the keyframe of the final hold; the flaps and the morph are rendered with
    a real shutter."""
    start = beat_frame(at)
    dot = beat_frame(at + lead + 4 * step) - start          # local frame the dot lands on
    rest = _rest(seconds) - start                           # local frame everything is at rest
    hold_f = rest - dot - rest_frames(morph_f)
    assert hold_f >= 12, "no room for the dot"
    m0 = dot + hold_f
    return hold_f, [(0.0, (dot + 3) / BF, 8), ((m0 - 1) / BF, (m0 + morph_f + 1) / BF, 6)]


# ---------------------------------------------------------------- the film
VOICE_AT = 17.25                 # beat on which the voice stem starts
CUT_B = 61.5                     # the half beat on which the lid comes down
RESUME_B = 68.0                  # the beat on which the private cloud picks the bar up again
_cut_f = round(CUT_B * BF)
RESUME_F = round(RESUME_B * BF)  # the score restarts exactly on this frame (8.3 ms off its old grid)
set_grid(RESUME_B, RESUME_F / FPS - RESUME_B * BEAT)
SHUT_F = _cut_f + round(T_LID * FPS)                      # the click: the plane is out on this frame
SHUT_B = frames_to_beats(SHUT_F)
ESC_RATE = T_ESCAPE / ((RESUME_F - SHUT_F) / FPS)
R = RESUME_B
DAWN_B = R + 10.0                # morning: the last twelve beats of the score, then its chord
PICK_B = DAWN_B + 5.0            # the click that settles it
FOLD_B = DAWN_B + 7.25           # the first flap starts turning; it lands on DAWN_B + 8
DOT_B = DAWN_B + 12.0            # the dot, on the last chord

MAIN_SECONDS = 2683 / 60.0       # 44.72 s
_M_HOLD, _M_FAST = _fold(FOLD_B, MAIN_SECONDS, 0.75, 1.0, 16.0)
MORPH_F = beat_frame(DOT_B) + round(_M_HOLD)  # the frame the dot begins to become the mark

WIPE = [(0.0, 0.22, 16)]                # 16 shutter samples: three left stepped copies of a fast slide
MAIN = [
    (0, s_open, [(0.0, 2.0, 12)]),
    (2, P(s_mosaic, off=2.0), []),
    (3, P(s_mosaic, off=3.0), WIPE), (4, P(s_mosaic, off=4.0), WIPE), (5, P(s_mosaic, off=5.0), WIPE),
    (6, P(s_mosaic, off=6.0), WIPE), (7, P(s_mosaic, off=7.0), WIPE), (8, P(s_mosaic, off=8.0), WIPE),
    (8.5, P(s_mosaic, off=8.5), WIPE),
    (10, P(s_macro, i=0), []), (10.5, P(s_macro, i=1), []), (11, P(s_macro, i=2), []),
    (11.5, P(s_macro, i=3), []),
] + [(12 + 0.5 * i, P(s_pile, off=0.5 * i), []) for i in range(8)] + [
    (16, P(s_read, vb=16 - VOICE_AT), [(OPEN_B - 0.05, OPEN_B + 0.9, 16), (BOARD_B - 0.05, BOARD_B + 0.5, 16)]),
    (25, P(s_truth, vb=25 - VOICE_AT), []),
    (28, s_thesis, []),
    (32, s_gather, [(0.0, 2.4, 3)]),
    (36, s_ask, []),
    (40, P(s_ask, z=1.0, off=4.0), []),
    (44, s_press, [(0.2, 4.0, 8)]),
    (48, s_flight, [(0.0, 3.13, 6), (3.13, 3.25, 16), (3.25, 4.0, 10)]),
    (52, s_work, []),
    (53, P(s_voice, agent="codex"), []), (53.5, P(s_voice, agent="claude"), []),
    (54, P(s_voice, agent="gemini"), []), (54.5, P(s_voice, agent="deepseek"), []),
    (55, s_board, []),
    (56.5, P(s_build, off=0.0, view="both"), []), (57.5, P(s_build, off=1.0, view="a"), []),
    (58.5, P(s_build, off=2.0, view="b"), []), (59.5, P(s_build, off=3.0, view="both"), []),
    (60, P(s_test, at=60), []),
    (CUT_B, s_lid, [(0.0, 0.9, 8), (2.05, 2.4, 6)]),
    (SHUT_B, P(s_escape, rate=ESC_RATE), [(0.0, 4.2, 6)]),
    (R, P(s_test, th=NIGHT, remote=True, first=6, caption="lid_a", cap_b=0.5, land_amt=0.0, at=R), []),
    (R + 2, P(s_accept, caption="lid_a", cap_b=-2.0), []),
    (R + 5, s_ready, []),
    (R + 6, P(s_handover, caption="lid_b"), []),
    (DAWN_B, s_dawn, [(0.0, 0.5, 3)]),
    (DAWN_B + 2, P(s_dawn, view="a"), []),
    (DAWN_B + 3.5, P(s_dawn, view="b", at=DAWN_B + 3.5), []),
    (DAWN_B + 6, P(s_dawn, off=6.0), []),
    (FOLD_B, P(s_fold, hold_f=_M_HOLD, at=FOLD_B), _M_FAST),
]


def cut(name="main", lang="zh"):
    """(timeline, seconds)."""
    return MAIN, MAIN_SECONDS


def still_from(name="main"):
    """The frame the picture comes to rest on (the keyframe of the final hold)."""
    return _rest(MAIN_SECONDS)


def protect():
    """(zones, keyframes) for the delivery encode: more bits for the plane's thin lines at
    speed, a fixed fine quantiser for the last dark frames before the lid shuts, and a
    keyframe on the click, where the plane leaves the seam."""
    f, k = beat_frame(48), SHUT_F
    return [(f + 6, f + 98, "b=1.25"), (k - 11, k - 1, "q=10")], [k]


CUTS = ("main",)
