"""Act one: one project, eight fragments. The frame is cut in half, and in half again.

It opens on a small folded sheet that opens out into the first fragment, the photo of the
whiteboard. Then every hard cut slices a tile off the picture and drops another app into it,
clockwise, until three halvings have made eight equal panels that share nothing but their
gutters. Then the panels shuffle, and no arrangement fits.
"""
import math

import fragments as fr
import scenes_a6 as a6
from core import H, PAPER, W, Headline, beat_f, clamp, eo, fill, mix, rect, snapshot

G = 20.0                                   # the paper gutter
XS = [(0.0, 465.0), (485.0, 950.0), (970.0, 1435.0), (1455.0, 1920.0)]
HALF = [(0.0, 950.0), (970.0, 1920.0)]
ROWS = [(0.0, 530.0), (550.0, 1080.0)]
FULL = (0.0, 0.0, float(W), float(H))
# (beat in, key, where it enters from)
ENTER = [(0.0, "wechat", None), (3.0, "wecom", "r"), (4.0, "feishu", "b"), (5.0, "zoom", "b"),
         (6.0, "calendar", "r"), (7.0, "github", "r"), (8.0, "notion", "r"), (8.5, "gmail", "r")]
TOP = ["wechat", "calendar", "wecom", "github"]
BOTTOM = ["zoom", "gmail", "feishu", "notion"]
BORN = {k: b for b, k, _ in ENTER}


def layout(stage):
    """Panel rectangles after `stage` cuts (0..7)."""
    if stage == 0:
        return dict(wechat=FULL)
    lay = dict(wechat=(0, 0, 950, 1080), wecom=(970, 0, 1920, 1080))
    if stage >= 2:
        lay.update(wecom=(970, 0, 1920, 530), feishu=(970, 550, 1920, 1080))
    if stage >= 3:
        lay.update(wechat=(0, 0, 950, 530), zoom=(0, 550, 950, 1080))
    if stage >= 4:
        lay.update(wechat=(0, 0, 465, 530), calendar=(485, 0, 950, 530))
    if stage >= 5:
        lay.update(wecom=(970, 0, 1435, 530), github=(1455, 0, 1920, 530))
    if stage >= 6:
        lay.update(feishu=(970, 550, 1435, 1080), notion=(1455, 550, 1920, 1080))
    if stage >= 7:
        lay.update(zoom=(0, 550, 465, 1080), gmail=(485, 550, 950, 1080))
    return lay


OPENED = 2.0                               # the beat the folded sheet is fully open
_OPEN = {}


def opening(L):
    """The first picture as it stands when the sheet has opened."""
    key = L["code"]
    if key not in _OPEN:
        _OPEN[key] = snapshot(lambda cv: s_mosaic(cv, OPENED, L))
    return _OPEN[key]


def s_open(c, b, L):
    """The first shot: the closing fold of the film, opened (scenes_a6.s_unfold)."""
    a6.s_unfold(c, b, L, opening(L), fr.dot_on_stage())


def s_mosaic(c, b, L, off=0.0, rate=1.0):
    """The eight cuts. off: beats already played when this cut begins; rate 2 plays the same
    cuts in half the time (the 15 s film)."""
    t = (b + off) * rate
    c.clear(0xFF000000 | (PAPER[0] << 16) | (PAPER[1] << 8) | PAPER[2])
    stage = max(i for i, (b0, _, _) in enumerate(ENTER) if t >= b0 - 1e-6)
    lay = layout(stage)
    b0, new, side = ENTER[stage]
    f = beat_f((t - b0) / rate)
    wipe = eo(clamp((f + 1) / 5.0), 2.6) if side else 1.0
    for key, box in lay.items():
        p = (t - BORN[key]) / rate * (1.0 if rate == 1.0 else 1.6)
        if key != new or not side:
            sc = 1.0
            if key == new:           # the first picture lands on frame zero
                sc = 1 + 0.05 * (1 - eo(clamp((f + 1) / 9.0), 4))
            fr.panel(c, L, key, box, p, scale=sc)
            continue
        l, tt, r, bb = box
        c.save()                     # the new tile slides in behind its own cut
        if side == "r":
            edge = mix(r + G, l, wipe)
            c.clipRect(rect(edge, tt, r, bb), True)
            c.translate(edge - l, 0)
        else:
            edge = mix(bb + G, tt, wipe)
            c.clipRect(rect(l, edge, r, bb), True)
            c.translate(0, edge - tt)
        fr.panel(c, L, key, box, p, scale=1 + 0.06 * (1 - eo(clamp((f + 1) / 9.0), 4)))
        c.restore()


# (key, focus in the panel as fractions, zoom, drift)
MACRO = [("wechat", (0.50, 0.50), 2.5, (-1, 0)), ("zoom", (0.40, 0.62), 2.6, (1, 0)),
         ("github", (0.42, 0.66), 2.3, (-1, 0)), ("calendar", (0.66, 0.56), 2.9, (0, -1))]


def s_macro(c, b, L, i=0):
    """Half a beat each: the same scraps, far too close."""
    key, (fx, fy), k, (dx, dy) = MACRO[i]
    f = beat_f(b)
    kk = k * (1 + 0.05 * (1 - eo(clamp((f + 1) / 7.0), 3)))
    fr.panel(c, L, key, FULL, 3.0 + b, zoom=(fx + dx * 0.0016 * f, fy + dy * 0.0016 * f, kk))


# Swaps of (row, column) pairs, one every half beat: the panels never settle.
SWAPS = [((0, 0), (1, 2)), ((0, 3), (1, 1)), ((0, 1), (0, 2)), ((1, 0), (1, 3)), ((0, 2), (1, 0)),
         ((0, 0), (0, 3)), ((1, 1), (1, 2)), ((0, 1), (1, 3))]
JOG = [(-26, 18, -12, 30), (20, -30, 26, -16)]         # how far each column sits off the grid


def s_pile(c, b, L, off=0.0, short=False):
    """All of it at once. The middle gutter opens for the line; the panels keep trading places."""
    t = b + off
    k = L["k"]
    c.clear(0xFF000000 | (PAPER[0] << 16) | (PAPER[1] << 8) | PAPER[2])
    grid = [list(TOP), list(BOTTOM)]
    n = int(t * 2 + 1e-6)
    for (r0, c0), (r1, c1) in SWAPS[:max(0, n)]:
        grid[r0][c0], grid[r1][c1] = grid[r1][c1], grid[r0][c0]
    f = beat_f(t)
    open_ = eo(clamp((f + 1) / 5.0), 3.0)
    band = 132.0 * open_                       # half height of the paper band
    since = beat_f(t - n / 2.0)
    kick = 1 - eo(clamp((since + 1) / 7.0), 3)
    for r in range(2):
        for q in range(4):
            key = grid[r][q]
            l, rr = XS[q]
            jog = JOG[r][q] * open_ * (1 + 0.5 * math.sin(n * 1.7 + q))
            if r == 0:
                box = (l, -band + jog - 40, rr, 530 - band + jog)
            else:
                box = (l, 550 + band + jog, rr, 1080 + band + jog + 40)
            fr.panel(c, L, key, box, 3.0 + t, scale=1 + 0.05 * kick)
    c.drawRect(rect(0, 540 - band + 8, W, 540 + band - 8), fill(PAPER, open_))
    if short:
        hl = Headline(L["pile_a"], 118 * k, 540)
    else:
        hl = Headline(L["pile_a"], 118 * k, 540) if t < 1.98 else Headline(L["pile_b"], 118 * k, 540)
    c.save()
    c.clipRect(rect(0, 540 - band + 8, W, 540 + band - 8), True)
    hl.draw(c, t if (short or t < 1.98) else t - 2.0, nframes=7, lift=12)
    c.restore()
