"""The two cuts of 《奇点前夜》. Every entry is (start beat, scene, [(fast window in local
beats[, shutter samples])]).

128 BPM: one beat is 28.125 frames, one bar 1.875 s. Every cut sits on the grid of the score
except inside the lid sequence, where the music has stopped and the three shots are timed in
whole frames.
"""
from functools import partial

from core import BEAT, FPS, NIGHT, beat_frame
from scenes_a1 import s_macro, s_mosaic, s_pile
from scenes_a2 import s_listen, s_thesis, s_transcript, s_truth
from scenes_a3 import s_ask, s_gather
from scenes_a4 import s_flight, s_press
from scenes_a5 import T_BLACK, T_ESCAPE, T_LID, s_black, s_escape, s_lid
from scenes_a6 import rest_frames, s_dawn, s_fold
from scenes_work import (s_accept, s_board, s_build, s_handover, s_ready, s_test, s_voice, s_work)
import voice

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
    return hold_f, [(0.0, (dot + 3) / BF, 4), ((m0 - 1) / BF, (m0 + morph_f + 1) / BF, 4)]


# ---------------------------------------------------------------- the main film
VOICE_AT = 16.25                 # beat on which the voice stem starts
CUT_B = 61.5                     # the half beat on which the lid comes down
RESUME_B = 73.0                  # the beat on which the private cloud picks the bar up again
_cut_f = round(CUT_B * BF)
BLACK_B = frames_to_beats(_cut_f + round(T_LID * FPS))
ESC_B = frames_to_beats(_cut_f + round((T_LID + T_BLACK) * FPS))
FOLD_B = 90.5                    # the first flap starts turning; it lands on beat 91
DOT_B = 95.0                     # the dot, on the last chord

MAIN_SECONDS = 47.1
_M_HOLD, _M_FAST = _fold(FOLD_B, MAIN_SECONDS, 0.5, 1.0, 16.0)

WIPE = [(0.0, 0.22, 3)]
MAIN = [
    (0, P(s_mosaic, off=0.0), []),
    (2, P(s_mosaic, off=2.0), WIPE), (4, P(s_mosaic, off=4.0), WIPE), (5, P(s_mosaic, off=5.0), WIPE),
    (6, P(s_mosaic, off=6.0), WIPE), (7, P(s_mosaic, off=7.0), WIPE), (8, P(s_mosaic, off=8.0), WIPE),
    (8.5, P(s_mosaic, off=8.5), WIPE),
    (10, P(s_macro, i=0), []), (10.5, P(s_macro, i=1), []), (11, P(s_macro, i=2), []),
    (11.5, P(s_macro, i=3), []),
] + [(12 + 0.5 * i, P(s_pile, off=0.5 * i), []) for i in range(8)] + [
    (16, P(s_transcript, vb=16 - VOICE_AT), []),
    (20, P(s_listen, vb=20 - VOICE_AT), [(3.4, 4.0, 3)]),
    (25, P(s_truth, vb=25 - VOICE_AT), []),
    (28, s_thesis, []),
    (32, s_gather, [(0.0, 2.4, 3)]),
    (36, s_ask, []),
    (40, P(s_ask, z=1.0, off=4.0), []),
    (44, s_press, [(0.2, 4.0, 4)]),
    (48, s_flight, [(0.0, 3.25, 6), (3.25, 4.0, 10)]),
    (52, s_work, []),
    (53, P(s_voice, agent="codex"), []), (53.5, P(s_voice, agent="claude"), []),
    (54, P(s_voice, agent="gemini"), []), (54.5, P(s_voice, agent="deepseek"), []),
    (55, s_board, []),
    (56.5, P(s_build, off=0.0, view="both"), []), (57.5, P(s_build, off=1.0, view="a"), []),
    (58.5, P(s_build, off=2.0, view="b"), []), (59.5, P(s_build, off=3.0, view="both"), []),
    (60, P(s_test, at=60), []),
    (CUT_B, s_lid, [(0.0, 0.7, 8)]),
    (BLACK_B, s_black, []),
    (ESC_B, s_escape, [(0.25, 5.2, 5)]),
    (RESUME_B, P(s_test, th=NIGHT, remote=True, first=6, caption="lid_a", cap_b=0.5, land_amt=0.0,
                 at=RESUME_B), []),
    (75, P(s_accept, caption="lid_a", cap_b=-2.0), []),
    (78, s_ready, []),
    (79, P(s_handover, caption="lid_b"), []),
    (83, s_dawn, [(0.0, 0.5, 3)]),
    (85, P(s_dawn, view="a"), []), (87, P(s_dawn, view="b"), []),
    (89, P(s_dawn, off=6.0), []),
    (FOLD_B, P(s_fold, hold_f=_M_HOLD, at=FOLD_B), _M_FAST),
]


# ---------------------------------------------------------------- 15.000 s
S_CUT_B = 15.5
S_RESUME_B = 22.0
S_LID, S_BLACK = 1.10, 0.45
_s_cut_f = round(S_CUT_B * BF)
S_BLACK_B = frames_to_beats(_s_cut_f + round(S_LID * FPS))
S_ESC_B = frames_to_beats(_s_cut_f + round((S_LID + S_BLACK) * FPS))
S_ESC_RATE = T_ESCAPE / ((round(S_RESUME_B * BF) - (_s_cut_f + round((S_LID + S_BLACK) * FPS))) / FPS)
S_VOICE_AT = 6.0                 # the stem is cut in just before its pause ends
S_FOLD_B = 25.25
S_DOT_B = 27.5
SOCIAL_SECONDS = 15.0
_S_HOLD, _S_FAST = _fold(S_FOLD_B, SOCIAL_SECONDS, 0.25, 0.5, 14.0)


def s_voice_lead(lang):
    """Seconds of the stem skipped in the 15 s film."""
    return voice.info(lang)["pause"][1] - 0.12


def _social(lang):
    lead = s_voice_lead(lang) / BEAT
    return [
        (0, P(s_mosaic, off=0.0, rate=2.0), []),
        (1, P(s_mosaic, off=1.0, rate=2.0), WIPE), (2, P(s_mosaic, off=2.0, rate=2.0), WIPE),
        (2.5, P(s_mosaic, off=2.5, rate=2.0), WIPE), (3, P(s_mosaic, off=3.0, rate=2.0), WIPE),
        (3.5, P(s_mosaic, off=3.5, rate=2.0), WIPE), (4, P(s_mosaic, off=4.0, rate=2.0), WIPE),
        (4.25, P(s_mosaic, off=4.25, rate=2.0), WIPE),
        (4.5, P(s_pile, off=0.0, short=True), []), (5.0, P(s_pile, off=0.5, short=True), []),
        (5.5, P(s_pile, off=1.0, short=True), []),
        (6, P(s_listen, vb=lead, board_b=0.75, tone_b=0.25, short=True), []),
        (7.5, P(s_truth, vb=lead + 1.5, chip_b=0.5), []),
        (9, P(s_ask, glide_b=0.5, arrive_b=1.8, task_b=0.5, ev_b=0.75, short=True, z=1.0), []),
        (11, P(s_press, rate=4.0), [(0.05, 1.0, 6)]),
        (12, P(s_flight, rate=3.5, head=False), [(0.0, 1.86, 8), (1.86, 2.0, 12)]),
        (14, s_work, []),
        (14.5, P(s_test, first=2, at=14.5), []),
        (S_CUT_B, P(s_lid, span=S_LID), [(0.0, 0.7, 8)]),
        (S_BLACK_B, s_black, []),
        (S_ESC_B, P(s_escape, rate=S_ESC_RATE), [(0.15, 3.4, 6)]),
        (S_RESUME_B, P(s_test, th=NIGHT, remote=True, first=6, caption="lid_a", cap_b=0.25, land_amt=0.0,
                       at=S_RESUME_B), []),
        (23.5, P(s_dawn, rise_b=1.2, pick_b=0.6, show_pointer=False, quick=True), [(0.0, 0.5, 3)]),
        (S_FOLD_B, P(s_fold, lead=0.25, step=0.5, hold_f=_S_HOLD, morph_f=14.0, at=S_FOLD_B), _S_FAST),
    ]


def cut(name, lang="zh"):
    """(timeline, seconds) for a cut."""
    if name == "main":
        return MAIN, MAIN_SECONDS
    return _social(lang), SOCIAL_SECONDS


def still_from(name):
    """The frame the picture comes to rest on (the keyframe of the final hold)."""
    return _rest(MAIN_SECONDS if name == "main" else SOCIAL_SECONDS)


CUTS = ("main", "social")
