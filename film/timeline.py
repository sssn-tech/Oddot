"""The two cuts. Every entry is (start beat, scene, [(fast window in local beats[, samples])]).

128 BPM: one beat is 28.125 frames, one bar 1.875 s. Every cut sits on a beat of the score.
"""
from functools import partial

from scenes_agents import s_agents
from scenes_chaos import s_macro, s_pile, s_source
from scenes_end import s_end, s_review
from scenes_flight import s_flight
from scenes_jarvis import s_enter, s_listen, s_transcript, s_truth
from scenes_todo import s_tap, s_todos
from scenes_weave import s_context, s_weave
from scenes_work import s_done

P = partial

CHAOS = [
    (0, P(s_source, key="wechat"), []),
    (2, P(s_source, key="wecom"), []),
    (4, P(s_source, key="feishu", quick=True), []),
    (5, P(s_source, key="zoom", quick=True), []),
    (6, P(s_source, key="calendar", quick=True), []),
    (7, P(s_source, key="github", quick=True), []),
    (8, P(s_source, key="notion", quick=True), []),
    (9, P(s_source, key="gmail", quick=True), []),
    (10, P(s_macro, i=0), []),
    (10.5, P(s_macro, i=1), []),
    (11, P(s_macro, i=2), []),
    (11.5, P(s_macro, i=3), []),
    (12, s_pile, [(0.0, 0.4, 8), (0.5, 0.75, 6), (1.0, 1.25, 6), (1.5, 1.75, 6),
                  (2.5, 2.75, 6), (3.0, 3.25, 6)]),
]

MAIN = CHAOS + [
    (16, s_enter, []),
    (20, s_transcript, []),         # the voice stem starts here and runs under the next two
    (24, s_listen, []),
    (28, s_truth, []),
    (32, s_weave, []),
    (36, s_context, []),
    (40, s_todos, []),
    (44, s_tap, [(1.6, 4.0, 6)]),
    (48, s_flight, [(0.0, 5.6, 6), (5.6, 8.0, 12)]),
    (56, s_agents, [(11.0, 12.0, 6)]),
    (68, s_done, [(0.0, 0.4, 6)]),
    (72, s_review, []),
    (76, s_end, [(0.0, 1.1, 6)]),
]
MAIN_SECONDS = 39.4

# 15.000 s: eight bars. Eight half-beat sources, the pile, the reversal in two beats, the loom,
# one tap, the flight in one bar, the whole agent board in one bar, the deliverable, the mark.
SOCIAL = [(0.5 * i, P(s_source, key=key, quick=True), []) for i, key in enumerate(
    ["wechat", "wecom", "feishu", "zoom", "calendar", "github", "notion", "gmail"])] + [
    (4, P(s_pile, short=True), [(0.0, 0.25, 8), (0.25, 1.6, 4)]),
    (6, P(s_transcript, short=True), []),
    (7, P(s_truth, head=False), []),
    (8, P(s_weave, taut_b=1.0, groups="enter"), []),
    (9.5, P(s_tap, press_b=0.5, zoom_b=0.75, end_b=2.5, hook_b=0.8, hook_gap=0.2, glide=0.45,
            title=False), [(1.3, 2.5, 6)]),
    (12, P(s_flight, rate=2.0), [(0.0, 2.8, 8), (2.8, 4.0, 14)]),
    (16, P(s_agents, rate=3.0, title="s_work"), [(3.6, 4.0, 6)]),
    (20, s_done, [(0.0, 0.4, 6)]),
    (24, s_end, [(0.0, 1.1, 6)]),
]
SOCIAL_SECONDS = 15.0

CUTS = {"main": (MAIN, MAIN_SECONDS), "social": (SOCIAL, SOCIAL_SECONDS)}
