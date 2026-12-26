"""The drop: the paper plane takes every scrap of context with it, through the lens, into Work.

It climbs, circles with the six scraps strung along its wake, then comes at the lens top side
up until its two wings fill the frame. The wings part like doors: the fuselage fold is the seam
of the Work split, and the context lands in both panes.
"""
import math

import numpy as np
import skia

import plane
import sources as so
import threads as th
from core import (H, PRISM, W, Headline, beat_f, clamp, col, ein, eo, fill, glow, mix, rect, seg,
                  smooth)
from scenes_weave import LINES
from scenes_work import L_PANE, R_PANE, work_plate, work_pose

SIZE = 300.0
T_LENS = 6.5                       # the wings fill the frame
T_OPEN = 7.0                       # the doors are fully open: Work
KEYS = [(0.0, 0, 20, 1250), (1.2, 472, -118, 1500), (2.4, 453, -154, 1800),
        (3.5, -297, -163, 1900), (4.6, -663, -52, 1700), (5.3, -470, 150, 1480),
        (5.9, -120, 185, 900), (6.5, 0, -45, 168), (7.0, 0, -52, 128)]
PATH = plane.Path3(KEYS)
TOP_F, TOP_UP = np.array([0.0, -0.97, -0.24]), np.array([0.0, 0.24, -0.97])
# where each scrap waits before the plane sweeps it up (stage x, y, depth) and its slot behind
HOME = dict(wechat=(236, 300, 1500), wecom=(1690, 300, 1550), feishu=(150, 570, 1650),
            zoom=(1770, 600, 1450), calendar=(250, 860, 1550), github=(1700, 880, 1650),
            notion=(1040, 965, 1500), gmail=(640, 975, 1700))
SLOT = dict(wechat=0.5, zoom=0.8, wecom=1.1, feishu=1.4, calendar=1.7, github=2.0, notion=2.3,
            gmail=2.6)
SPAN = 3.0                         # beats of wake behind the plane
PULL = dict(zoom=0.20, notion=0.36, wechat=0.52, wecom=0.68, feishu=0.84, calendar=1.0,
            github=1.16, gmail=1.32)


def _kick(t):
    """The launch is a kick, not a glide: the plane jumps ahead of the path on the downbeat
    and gives the lead back over the next two beats."""
    return t + 0.42 * (1 - math.exp(-max(0.0, t) / 0.2)) * (1 - smooth(seg(t, 1.2, 3.2)))


def pose_at(t):
    """The flight path, turning top side to the lens for the final run."""
    p, f, up, bank = PATH.pose(min(_kick(t), T_OPEN))
    s = smooth(seg(t, 5.25, 6.15))
    if s > 0:
        f = f + (TOP_F - f) * s
        f = f / np.linalg.norm(f)
        up = up + (TOP_UP - up) * s
        bank = bank * (1 - s)
    return p, f, up, bank


def _unproject(x, y, z):
    return np.array([(x - W / 2) * z / plane.F, (y - H / 2) * z / plane.F, z])


def tail_of(pos, fwd, up, bank=0.0):
    """Camera-space point where the ribbon leaves a plane in this pose."""
    ff, r, n = plane.basis(fwd, up, bank)
    return np.asarray(pos, float) + SIZE * (-0.62 * ff - 0.04 * n)


def _tail(t):
    """The same point along the flight path at time t (held before launch)."""
    return tail_of(*pose_at(max(0.0, t)))


def _history(t, span, n=120):
    """The wake: where the tail has been, newest first, cut where it passes behind the lens."""
    taus = np.linspace(0.0, span, n)
    pts = np.array([_tail(t - tau) for tau in taus])
    keep = pts[:, 2] > plane.ZN * 1.6
    if not keep[0]:
        first = int(np.argmax(keep)) if keep.any() else n
        pts, taus = pts[first:], taus[first:]
        keep = keep[first:]
    last = len(keep) if keep.all() else int(np.argmin(keep))
    return pts[:last], taus[:last]


def _wake(c, t, span, alpha=1.0):
    pts, taus = _history(t, span)
    if len(pts) < 4:
        return None
    xy = plane.project(pts)
    k = plane.F / pts[:, 2]
    u = taus / max(1e-6, span)
    width = 36.0 * k * np.clip(u / 0.12, 0, 1) ** 0.8 * (1 + 0.9 * u) * np.clip((1 - u) / 0.25, 0, 1) ** 0.5
    th.ribbon(c, xy, width=width, lines=18, twist=3.2 * span / SPAN, t=-beat_f(t) * 0.22, spin=1.0,
              alpha=alpha, line_colors=LINES, stroke=1.8, taper=0.0, back=0.42)
    th.ribbon(c, xy, width=width * 1.25, lines=2, twist=3.2, t=-beat_f(t) * 0.22, alpha=0.16 * alpha,
              stroke=14, taper=0.0, colors=PRISM[:5])
    return pts, taus, xy


def _trails(c, t, world, alpha=1.0):
    """Two short lines of light off the wingtips."""
    for tip in (plane.TIP_L, plane.TIP_R):
        pts = [world[tip]]
        for tau in np.linspace(0.04, 0.5, 14):
            p, f, up, bank = pose_at(max(0.0, t - tau))
            w = plane.place(plane.model(), p, *plane.basis(f, up, bank), SIZE)
            pts.append(w[tip])
        pts = np.array(pts)
        if (pts[:, 2] < plane.ZN * 1.5).any():
            continue
        xy = plane.project(pts)
        pen = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=2.2,
                         StrokeCap=skia.Paint.kRound_Cap, BlendMode=skia.BlendMode.kPlus)
        pen.setShader(skia.GradientShader.MakeLinear(
            [(float(xy[0][0]), float(xy[0][1])), (float(xy[-1][0]), float(xy[-1][1]))],
            [col((190, 236, 255), 0.85 * alpha), col((80, 130, 255), 0.0)]))
        c.drawPath(th.poly(xy), pen)


def cargo(c, L, t, span=SPAN, intro=None, tail=None):
    """Six scraps and their threads. Before launch (intro, in beats) they arrive one by one and
    hook onto the plane; after it they are yanked off their spots and strung along the wake."""
    tw = _tail(t)
    if tail is None and tw[2] > plane.ZN:
        tail = plane.project(tw[None])[0]
    items = []
    for i, key in enumerate(so.ORDER):
        home = _unproject(*HOME[key])
        pull = smooth(seg(t, PULL[key], PULL[key] + 0.95))
        slot = _tail(t - SLOT[key] * span / SPAN)
        ang = math.radians((90 if i % 2 else -90) + (-28, 22, 30, -24, 16, -20, 26, -14)[i])
        wide = 150.0 * (1 + 2.6 * smooth(seg(t, 5.3, 6.45)))
        slot = slot + np.array([math.cos(ang), math.sin(ang), 0.0]) * wide
        items.append((float((home + (slot - home) * pull)[2]), key, home + (slot - home) * pull,
                      pull, i))
    for zc, key, p, pull, i in sorted(items, reverse=True):
        if zc < plane.ZN * 2:
            continue
        arrive, hook = 1.0, 1.0
        if intro is not None:
            b0 = 0.5 * i
            if intro < b0:
                continue
            arrive = eo(clamp(beat_f(intro - b0) / 12), 3.2)
            hook = eo(clamp(beat_f(intro - b0 - 0.2) / 11), 2.4)
        xy = plane.project(p[None])[0]
        xy = xy + (xy - np.array([W / 2, H / 2])) * 0.85 * (1 - arrive)
        k = plane.F / zc
        if pull < 0.999 and tail is not None:
            # still slack: its own grain of thread runs to the tail
            path = th.arc_to(xy, tail, bend=0.16 * (1 - pull) * (1 if i % 2 else -1), n=90)
            th.strand(c, path, so.KIND[key], so.COLOR[key], width=13.0,
                      alpha=0.85 * (1 - pull) ** 0.6, t=beat_f(t if intro is None else intro) * 4.0,
                      stroke=2.0, head=hook)
            if 0 < hook < 1:
                q = th.point(path, hook)
                th.spark(c, q[0], q[1], 7, so.COLOR[key], 1 - hook * 0.6)
        rot = (9, -7, 6, -10, 8, -6, 7, -9)[i] * pull
        so.mini(c, L, key, xy[0], xy[1], w=mix(330.0, 236.0, pull) * k,
                rot=rot + (1 - pull) * (6 if i % 2 else -6), lit=0.5 + 0.5 * pull, t=t, shadow=0.0,
                alpha=clamp(arrive * 3))


def _plane(c, t, **kw):
    p, f, up, bank = pose_at(t)
    lift = smooth(seg(t, 0.0, 0.6))
    return plane.draw(c, p, f, up, SIZE, bank=bank, fold=0.45 + 0.55 * lift,
                      dihedral=0.15 * math.sin(t * 2.1) * (1 - smooth(seg(t, 5.2, 6.0))), **kw)


def view_a(c, L, t):
    """Launch, the long turn, and the run at the lens."""
    span = SPAN * (1 - 0.5 * smooth(seg(t, 4.9, 6.3)))
    _wake(c, t, span)
    cargo(c, L, t, span)
    world = _plane(c, t)
    _trails(c, t, world)


# ---------------------------------------------------------------- the wings open onto Work
BUBBLE = dict(left=((L_PANE[0] + L_PANE[1]) / 2 + 60, 318.0), right=((R_PANE[0] + R_PANE[1]) / 2 + 60, 318.0))
SIDE = dict(wechat="left", feishu="left", calendar="left", notion="left", wecom="right",
            zoom="right", github="right", gmail="right")


def doors(c, L, t):
    """The plane has filled the lens. Its wings slide apart; the fold between them is the seam."""
    u = seg(t, T_LENS, T_OPEN)
    gap = (W / 2 + 90) * ein(u, 2.0)
    pose = work_pose()
    if gap > 0.5:
        c.save()
        c.clipRect(rect(W / 2 - gap, 0, W / 2 + gap, H), True)
        work_plate(c, L, bubbles=(clamp((t - 7.5) / 0.12), clamp((t - 7.75) / 0.12)))
        c.restore()
    if u < 1:
        for sgn in (-1, 1):
            c.save()
            if sgn < 0:
                c.clipRect(rect(-10, 0, W / 2 - gap, H), True)
            else:
                c.clipRect(rect(W / 2 + gap, 0, W + 10, H), True)
            c.translate(sgn * gap, 0)
            _plane(c, t)
            c.restore()
            x = W / 2 + sgn * gap
            glow(c, x, H / 2, 190, (70, 130, 255), 0.30 * (1 - u * 0.6))
            c.drawRect(rect(x - 2.4, 0, x + 2.4, H), fill((214, 236, 255), 0.98))
    # the seam it leaves: bright at the cut, then the quiet divider of the split
    a = 1 - 0.86 * smooth(seg(t, T_OPEN - 0.1, T_OPEN + 0.9))
    if t >= T_LENS:
        glow(c, W / 2, H / 2, 300, (90, 130, 255), 0.42 * (1 - smooth(seg(t, T_LENS, T_OPEN + 0.5))))
        c.drawRect(rect(W / 2 - 1.5, 0, W / 2 + 1.5, H), fill((200, 225, 255), a))
    # the scraps it carried dive into the two prompts
    for i, key in enumerate(so.ORDER):
        side = SIDE[key]
        t1 = 7.5 if side == "left" else 7.75
        j = [q for q in so.ORDER if SIDE[q] == side].index(key)
        t0 = t1 - 0.62 - 0.06 * j
        if not t0 <= t < t1:
            continue
        v = seg(t, t0, t1)
        e = eo(v, 2.4)
        bx, by = pose.pt(*BUBBLE[side])
        x0 = bx + (-470, -150, 150, 430)[j] * (1 if side == "left" else -1) + (-120 if side == "left" else 120)
        x, y = mix(x0, bx, e), mix(H + 180, by, e)
        path = th.spline([(x0, H + 60), (mix(x0, bx, 0.5), mix(H, by, 0.35)), (x, y)], 60)
        th.strand(c, path, so.KIND[key], so.COLOR[key], width=12.0, alpha=0.9 * (1 - v ** 3),
                  t=beat_f(t) * 5.0, stroke=2.0, fade=(0.0, 1.0))
        so.mini(c, L, key, x, y, w=290.0 * (1 - 0.82 * e), rot=(8, -6, 5, -7)[j] * (1 - e),
                lit=1.0, t=t, shadow=0.0, alpha=1 - v ** 4)
    for side, t1 in (("left", 7.5), ("right", 7.75)):
        if t1 <= t < t1 + 0.5:
            bx, by = pose.pt(*BUBBLE[side])
            th.spark(c, bx, by, 16 * (1 - seg(t, t1, t1 + 0.5)) + 2, (150, 190, 255),
                     1 - seg(t, t1, t1 + 0.5))


def s_flight(c, b, L, rate=1.0):
    """b in beats. rate 2 flies the same path in one bar (the 15 s cut)."""
    k = L["k"]
    t = b * rate
    if t < T_LENS:
        view_a(c, L, t)
    else:
        doors(c, L, t)
    if rate == 1.0:
        if 1.0 <= t < 5.5:
            hl = Headline([(g, 0.0 if i == 0 else 1.0) for i, (g, _) in enumerate(L["flight"])],
                          88 * k, 146, accent=0)
            hl.draw(c, t - 1.0, alpha=1 - smooth(seg(t, 5.0, 5.5)))
    elif 1.0 <= t < 5.4:
        hl = Headline([(g, 0.0) for g, _ in L["flight"]], 88 * k, 146, accent=0)
        hl.draw(c, (t - 1.0) / rate, alpha=1 - smooth(seg(t, 4.8, 5.4)))
