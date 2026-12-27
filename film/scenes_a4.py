"""Act four, first half: one press, and the paper plane takes everything with it.

The seal button is pressed on the downbeat. Its glyph lifts off, folds into a real plane with
a seal nose, and the eight sources hook on behind it. It rides the current, comes at the lens
until its two wings fill the frame, and the wings part like paper doors: the fold between
them is the gutter of the Work split.
"""
import math

import numpy as np

import nature as na
import plane
import scenes_a3 as a3
import scenes_work as sw
import sources as so
from core import (DAY, H, PAPER, SEAL, T1, T3, W, Headline, beat_f, clamp, ein, eio, eo, fill, mix,
                  pointer, rect, rrect, seg, smooth, stroke)

SIZE = 300.0
T_LENS = 6.5                       # the wings fill the frame (path time)
T_OPEN = 7.0                       # the doors are fully open: Work
KEYS = [(0.0, 0, 20, 1250), (1.2, 472, -118, 1500), (2.4, 453, -154, 1800),
        (3.5, -297, -163, 1900), (4.6, -663, -52, 1700), (5.3, -470, 150, 1480),
        (5.9, -120, 185, 900), (6.5, 0, -45, 168), (7.0, 0, -52, 128)]
PATH = plane.Path3(KEYS)
TOP_F, TOP_UP = np.array([0.0, -0.97, -0.24]), np.array([0.0, 0.24, -0.97])
END_PX = SIZE * plane.F / 1250.0
Z = 1.0                                                     # the press plays in the close framing
BTN = a3.lay(a3.BTN[0], a3.BTN[1], Z)
BTN_SIZE = a3.BTN_SIZE * a3.zoom(Z)
GLYPH_PX = (18.0 / 31.0 * BTN_SIZE) / 1.79 * 0.92          # stage px per model unit on the button
# where each source waits around the plane before the launch (stage x, y, depth)
HOME = [(612, 742, 1330), (736, 846, 1380), (884, 900, 1300), (1042, 896, 1360), (1192, 842, 1300),
        (1316, 740, 1380), (520, 620, 1420), (1404, 616, 1420)]
PULL = [0.20, 0.34, 0.48, 0.62, 0.76, 0.90, 1.04, 1.18]
SLOT = [0.50 + 0.30 * i for i in range(8)]
SPAN = 3.0                         # beats of wake behind the plane


def _ground(c):
    c.clear(0xFF000000 | (PAPER[0] << 16) | (PAPER[1] << 8) | PAPER[2])


def _kick(t):
    """The launch is a kick, not a glide."""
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


def tail_of(pos, fwd, up, bank=0.0):
    """Camera-space point where the trail leaves a plane in this pose."""
    ff, r, n = plane.basis(fwd, up, bank)
    return np.asarray(pos, float) + SIZE * (-0.62 * ff - 0.04 * n)


def _tail(t):
    return tail_of(*pose_at(max(0.0, t)))


def _history(t, span, n=90):
    """Where the tail has been, newest first, cut where it passes behind the lens."""
    taus = np.linspace(0.0, span, n)
    pts = np.array([_tail(t - tau) for tau in taus])
    keep = pts[:, 2] > plane.ZN * 1.6
    if not keep[0]:
        first = int(np.argmax(keep)) if keep.any() else n
        pts, taus = pts[first:], taus[first:]
        keep = keep[first:]
    last = len(keep) if keep.all() else int(np.argmin(keep))
    return pts[:last], taus[:last]


def trail(c, pts, alpha=1.0, color=SEAL, width=5.0):
    """A seal line down the wake, thinning as it ages."""
    if len(pts) < 3:
        return
    xy = plane.project(pts)
    k = plane.F / pts[:, 2]
    n = len(xy)
    for i in range(n - 1):
        u = i / (n - 1)
        w = max(0.8, width * float(k[i]) * (1 - u) ** 0.8)
        a = alpha * (1 - u) ** 1.3
        if a <= 0.01:
            continue
        c.drawLine(float(xy[i][0]), float(xy[i][1]), float(xy[i + 1][0]), float(xy[i + 1][1]),
                   stroke(color, w, a, cap="round"))


def cargo(c, t, span=SPAN, intro=None, tail=None, night=False, scale=1.0, alpha=1.0):
    """The eight sources. Before launch (intro, beats) they leave the evidence row one by one
    and hook on; after it they are pulled into the wake."""
    tw = _tail(t)
    if tail is None and tw[2] > plane.ZN:
        tail = plane.project(tw[None])[0]
    items = []
    for i, key in enumerate(so.ORDER):
        home = plane.unproject(*HOME[i])
        pull = smooth(seg(t, PULL[i], PULL[i] + 0.9))
        slot = _tail(t - SLOT[i] * span / SPAN)
        ang = math.radians((90 if i % 2 else -90) + (-28, 22, 30, -24, 16, -20, 26, -14)[i])
        wide = 70.0 * (1 + 2.2 * smooth(seg(t, 5.3, 6.45)))
        slot = slot + np.array([math.cos(ang), math.sin(ang), 0.0]) * wide
        p = home + (slot - home) * pull
        items.append((float(p[2]), key, p, pull, i))
    for zc, key, p, pull, i in sorted(items, reverse=True):
        if zc < plane.ZN * 2:
            continue
        xy = plane.project(p[None])[0]
        k = plane.F / zc
        a = alpha
        if intro is not None:           # still on its way from the row
            b0 = 0.25 * i
            u = eo(clamp(beat_f(intro - b0) / 13), 3.0)
            x0, y0 = a3.lay(a3.evidence_x(i), a3.EV_Y, Z)
            xy = np.array([mix(x0, xy[0], u), mix(y0, xy[1], u) - 60 * math.sin(math.pi * u)])
            k = mix(52.0 * a3.zoom(Z) / 60.0, k, u)
            hook = clamp(beat_f(intro - b0 - 0.2) / 9)
        else:
            hook = 1.0
        if tail is not None and hook > 0 and pull < 0.999:
            c.drawLine(float(xy[0]), float(xy[1]), float(mix(xy[0], tail[0], hook)),
                       float(mix(xy[1], tail[1], hook)), stroke(SEAL, 2.0, 0.75 * a * (1 - pull) ** 0.5))
        so.icon(c, key, float(xy[0]), float(xy[1]), 60.0 * k * scale, alpha=a, mono=1.0,
                edge=(196, 206, 197) if not night else (82, 113, 135))


def _plane(c, t, **kw):
    p, f, up, bank = pose_at(t)
    lift = smooth(seg(t, 0.0, 0.6))
    return plane.draw(c, p, f, up, SIZE, bank=bank, fold=0.45 + 0.55 * lift,
                      dihedral=0.15 * math.sin(t * 2.1) * (1 - smooth(seg(t, 5.2, 6.0))), **kw)


# ---------------------------------------------------------------- the press
def _heading(u):
    a = np.array([math.cos(math.radians(-45)), math.sin(math.radians(-45)), 0.0])
    z = pose_at(0.0)[1]
    v = a + (z - a) * u
    return v / np.linalg.norm(v)


def s_press(c, b, L, zoom_b=0.5, end_b=4.0, hook_b=1.0, rate=1.0, lines=True):
    """The press lands on the downbeat. The glyph folds up and rises while the eight sources
    hook on. The last frame is the first frame of the flight."""
    _ground(c)
    b = b * rate
    f = beat_f(b / rate)
    press = clamp(1 - abs(f - 3) / 4) if 0 <= f < 8 else 0.0
    z = ein(clamp((b - zoom_b) / (end_b - zoom_b)), 2.7)
    off = 0.2
    lift = smooth(seg(b, off, end_b))
    ui_a = 1 - smooth(seg(b, 0.35, 1.25))
    # ---- what was on the page folds away
    if ui_a > 0:
        if lines:
            a3.ask_lines(c, L, 9.0, ui_a, z=Z)
        l, t = a3.lay(a3.TASK[0], a3.TASK[1], Z)
        r, bt = a3.lay(a3.TASK[2], a3.TASK[3], Z)
        fold = smooth(seg(b, 0.25, 1.05))
        c.save()
        c.clipRect(rect(mix(l - 4, BTN[0] - BTN_SIZE / 2, fold), t - 10, r + 10, bt + 10), True)
        a3.task_row(c, L, alpha=ui_a, press=press, glyph=0.0 if b >= off else 1.0,
                    button=1.0 if b < off else 0.0, z=Z)
        c.restore()
    sx = mix(BTN[0], W / 2, eio(z))
    sy = mix(BTN[1], H / 2 + plane.F * 20 / 1250.0, eio(z)) - 120 * math.sin(math.pi * clamp(lift)) * (1 - z)
    if f >= 0 and b < 1.6:              # the seal's imprint spreads from the press
        p = clamp(f / 24)
        hs = BTN_SIZE / 2 + 130 * eo(p)
        c.drawRRect(rrect(BTN[0] - hs, BTN[1] - hs, BTN[0] + hs, BTN[1] + hs, 20 + 34 * eo(p)),
                    stroke(SEAL, 5.0 * (1 - p) + 0.6, 0.9 * (1 - p)))
    if b >= off:
        tile = 1 - smooth(seg(b, off, off + 0.7))
        if tile > 0:                     # the seal tile goes with the nose
            hs = BTN_SIZE / 2 * tile
            c.drawRRect(rrect(sx - hs, sy - hs, sx + hs, sy + hs, 20 * tile), fill(SEAL, 1.0))
    px_ = GLYPH_PX * (1 + 1.35 * lift) * (END_PX / (GLYPH_PX * 2.35)) ** z
    zc = SIZE * plane.F / px_
    pos = plane.unproject(sx, sy, zc)
    head = _heading(smooth(seg(b, off + 0.2 * (end_b - off), end_b)))
    hover = (1 - z) * lift * 0.10 * math.sin(b * math.pi * 2)
    tail = plane.project(tail_of(pos, head, (0.0, 0.0, -1.0), hover)[None])[0]
    if ui_a > 0:
        a3.evidence(c, L, alpha=ui_a, upto=0, z=Z)
    cargo(c, 0.0, intro=(b - hook_b), tail=tail)
    if b >= off:
        plane.draw(c, pos, head, (0.0, 0.0, -1.0), SIZE, bank=hover,
                   fold=0.06 + 0.39 * smooth(seg(b, off, off + 0.9)),
                   flat=1 - smooth(seg(b, off + 0.15, off + 1.0)), seal=smooth(seg(b, off + 0.2, off + 1.1)),
                   flat_rgb=plane.FIELD if b > off + 0.25 else (248, 244, 236))
    if b < 0.9:
        x, y, _ = a3.pointer_at(99.0, 0.0, 1.0, Z)
        away = smooth(seg(b, 0.35, 0.9))
        pointer(c, x + 90 * away, y + 130 * away, scale=3.0, press=press)


# ---------------------------------------------------------------- the flight
def view_a(c, L, t):
    """Launch, the long turn, and the run at the lens, inside the current."""
    na.aurora(c, W / 2, 548.0, W * 0.47, H * 0.44, 4.2 + t * 0.6, DAY, alpha=0.85 * (1 - smooth(seg(t, 5.4, 6.3))),
              strike=0.12 * math.exp(-max(0.0, t) / 0.6))
    span = SPAN * (1 - 0.5 * smooth(seg(t, 4.9, 6.3)))
    pts, _ = _history(t, span)
    trail(c, pts)
    cargo(c, t, span)
    world = _plane(c, t)
    for tip in (plane.TIP_L, plane.TIP_R):          # two hairlines off the wingtips
        seg_ = [world[tip]]
        for tau in np.linspace(0.04, 0.42, 10):
            p, f, up, bank = pose_at(max(0.0, t - tau))
            w = plane.place(plane.model(), p, *plane.basis(f, up, bank), SIZE)
            seg_.append(w[tip])
        seg_ = np.array(seg_)
        if (seg_[:, 2] < plane.ZN * 1.5).any():
            continue
        xy = plane.project(seg_)
        for i in range(len(xy) - 1):
            c.drawLine(float(xy[i][0]), float(xy[i][1]), float(xy[i + 1][0]), float(xy[i + 1][1]),
                       stroke(T3, 2.0, 0.6 * (1 - i / len(xy))))


def doors(c, L, t, behind):
    """The plane has filled the lens. Its wings slide apart; the fold between them is the gutter."""
    u = seg(t, T_LENS, T_OPEN)
    gap = (W / 2 + 90) * ein(u, 2.0)
    if gap > 0.5:
        c.save()
        c.clipRect(rect(W / 2 - gap, 0, W / 2 + gap, H), True)
        behind(c)
        c.restore()
    if u < 1:
        for sgn in (-1, 1):
            c.save()
            if sgn < 0:
                c.clipRect(rect(-10, 0, W / 2 - gap, H), True)
            else:
                c.clipRect(rect(W / 2 + gap, 0, W + 10, H), True)
            c.translate(sgn * gap, 0)
            c.drawRect(rect(-200, 0, W + 200, H), fill(T1))
            _plane(c, t, lattice=1.0, edge=0.0)
            c.restore()
            x = W / 2 + sgn * gap
            c.drawRect(rect(x - 6, 0, x + 6, H), fill(PAPER))
            c.drawRect(rect(x - 7.5, 0, x - 6, H), fill(T3, 0.8))
            c.drawRect(rect(x + 6, 0, x + 7.5, H), fill(T3, 0.8))


def s_flight(c, b, L, rate=2.0, head=True):
    """b in beats; the path runs seven path-beats, rate of them per beat."""
    _ground(c)
    t = b * rate
    if t < T_LENS:
        view_a(c, L, t)
        if head and 0.5 <= b:
            hl = Headline(L["carry"], 84 * L["k"], 246)
            hl.draw(c, b - 0.5, alpha=1 - smooth(seg(t, 4.6, 5.4)))
    else:
        doors(c, L, t, lambda cv: sw.wide(cv, L, -1.0, stage=0, run=0.0, clock=L["eve"], focus="codex"))
