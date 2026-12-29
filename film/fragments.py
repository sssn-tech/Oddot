"""Eight fragments of one project, each in the medium of the app it lives in.

A picture in WeChat, a screen recording in WeCom, a nudge in Feishu, raw meeting audio in Zoom,
a deadline in Calendar, a pull request on GitHub, a note in Notion, a spreadsheet attached in
Gmail. Everything is vector, staged example content (not captures of those apps), printed in
the film's four inks on paper.

The two phone layouts at the top are the story's subject: the old flow and the new design on
the whiteboard. The sketch, the recording and the two finished demos all draw from them.
"""
import math
from functools import lru_cache

import numpy as np
import skia

import mark
import sources as so
import ui
import voice
from core import (DAY, HAND, MONO, PAPER, SEAL, T1, T2, T3, T4, H, W, clamp, draw_text, fill, lerp_rgb,
                  lt, mix, poly_path, pop, quad_matrix, rect, rrect, settle, stroke, text_w)

SURF = DAY["surface"]
FIELD = DAY["field"]
WELL = DAY["well"]
RULE = DAY["rule"]
TONE = dict(wechat=T1, calendar=T3, wecom=T4, github=T2, zoom=T3, gmail=T1, feishu=T2, notion=T4)
DARK = {k: v in (T3, T4) for k, v in TONE.items()}


# ---------------------------------------------------------------- the two designs
def phone_new(c, x, y, w, h, *, a=1.0, ink=T4, soft=T1, mid=T2, paper=SURF, accent=T3, k=1.0,
              tap=None, frame=True, edge=RULE, build=1.0):
    """The new design from the whiteboard: the result first, on a dark screen, with its
    chart; two shortcuts; one action. It is the film's deepest ink from edge to edge, so that
    next to the old list it reads as a different product at any size.
    build 0..1 assembles it block by block."""
    if a <= 0:
        return
    r = w * 0.085
    if frame:
        c.drawRRect(rrect(x, y, x + w, y + h, r), fill(ink, a))
        c.drawRRect(rrect(x + 1, y + 1, x + w - 1, y + h - 1, r - 1), stroke(edge, max(1.2, w * 0.008), a))
    c.drawRRect(rrect(x + w * 0.40, y + h * 0.028, x + w * 0.60, y + h * 0.042, h * 0.007), fill(accent, a))
    lift = lerp_rgb(ink, accent, 0.55)                       # one step up from the screen

    def blk(i, n=5):
        return clamp(build * n - i)

    b = blk(0)
    if b > 0:       # the result card: a figure and the chart behind it
        c.drawRRect(rrect(x + w * 0.08, y + h * 0.085, x + w * 0.92, y + h * (0.085 + 0.315 * b), w * 0.05),
                    fill(soft, a))
        if b > 0.8:
            c.drawRRect(rrect(x + w * 0.15, y + h * 0.125, x + w * 0.40, y + h * 0.145, h * 0.007), fill(accent, a))
            c.drawRRect(rrect(x + w * 0.15, y + h * 0.180, x + w * 0.47, y + h * 0.262, h * 0.012), fill(ink, a))
            c.drawRRect(rrect(x + w * 0.15, y + h * 0.300, x + w * 0.36, y + h * 0.322, h * 0.007), fill(mid, a))
            for j, hh in enumerate((0.070, 0.115, 0.095, 0.165, 0.210)):   # five rising bars
                bx = x + w * (0.545 + 0.066 * j)
                c.drawRRect(rrect(bx, y + h * (0.365 - hh), bx + w * 0.044, y + h * 0.365, w * 0.010),
                            fill(ink if j == 4 else accent, a))
    for j, (l_, r_) in enumerate(((0.08, 0.48), (0.52, 0.92))):
        b = blk(1 + j)
        if b > 0:
            hot = tap == ("left", "right")[j]
            c.drawRRect(rrect(x + w * l_, y + h * 0.435, x + w * r_, y + h * (0.435 + 0.175 * b), w * 0.04),
                        fill(lerp_rgb(lift, soft, 0.35) if hot else lift, a))
            if b > 0.8:
                c.drawRRect(rrect(x + w * (l_ + 0.05), y + h * 0.470, x + w * (l_ + 0.17), y + h * 0.520, w * 0.02),
                            fill(soft, a))
                c.drawRRect(rrect(x + w * (l_ + 0.05), y + h * 0.560, x + w * (r_ - 0.07), y + h * 0.580, h * 0.007),
                            fill(mid, a))
    b = blk(3)
    if b > 0:
        for j in range(2):
            yy = y + h * (0.675 + 0.070 * j)
            c.drawRRect(rrect(x + w * 0.10, yy, x + w * (0.10 + (0.62 - 0.2 * j) * b), yy + h * 0.016, h * 0.008),
                        fill(lift, a))
    b = blk(4)
    if b > 0:
        hot = 1.0 if tap == "cta" else 0.0
        c.drawRRect(rrect(x + w * 0.08, y + h * 0.845, x + w * (0.08 + 0.84 * b), y + h * 0.935, w * 0.045),
                    fill(lerp_rgb(paper, mid, hot), a))
        if b > 0.8:
            c.drawRRect(rrect(x + w * 0.36, y + h * 0.881, x + w * 0.64, y + h * 0.899, h * 0.008), fill(ink, a))


def phone_old(c, x, y, w, h, *, a=1.0, ink=T4, soft=T1, mid=T2, paper=SURF, accent=T3, rows=5,
              tap=None, frame=True, edge=RULE, build=1.0, summary=False):
    """The old flow, tidied: a title, a step counter, a list of outlined rows to work down, a
    tab bar. It stays on light paper and is all thin lines. rows=4 with the counter is the
    careful update of it."""
    if a <= 0:
        return
    r = w * 0.085
    lw = max(1.2, w * 0.009)
    if frame:
        c.drawRRect(rrect(x, y, x + w, y + h, r), fill(paper, a))
        c.drawRRect(rrect(x + 1, y + 1, x + w - 1, y + h - 1, r - 1), stroke(edge, max(1.2, w * 0.008), a))
    c.drawRRect(rrect(x + w * 0.40, y + h * 0.028, x + w * 0.60, y + h * 0.042, h * 0.007), fill(mid, a))
    n = rows + 2
    if clamp(build * n) > 0:
        c.drawRRect(rrect(x + w * 0.08, y + h * 0.078, x + w * 0.42, y + h * 0.104, h * 0.008), fill(ink, a))
        c.drawRRect(rrect(x + w * 0.78, y + h * 0.078, x + w * 0.92, y + h * 0.104, h * 0.008), stroke(mid, lw, a))
    top = 0.135
    if summary and clamp(build * n - 0.5) > 0:               # the step counter: 1 of 4
        yy = y + h * 0.180
        c.drawLine(x + w * 0.14, yy, x + w * 0.86, yy, stroke(mid, lw, a))
        for j in range(rows):
            cx_ = x + w * (0.14 + 0.72 * j / max(1, rows - 1))
            on = tap is not None and isinstance(tap, int) and j <= tap
            rr_ = w * 0.036
            c.drawCircle(cx_, yy, rr_, fill(ink if (on or (tap is None and j == 0)) else paper, a))
            c.drawCircle(cx_, yy, rr_, stroke(ink if (on or (tap is None and j == 0)) else mid, lw, a))
        top = 0.245
    span = (0.865 - top) / rows
    for i in range(rows):
        b = clamp(build * n - 1 - i)
        if b <= 0:
            continue
        yy = y + h * (top + span * i)
        hh = h * span * 0.80
        hot = tap == i
        x1 = x + w * (0.08 + 0.84 * b)
        if hot:
            c.drawRRect(rrect(x + w * 0.08, yy, x1, yy + hh, w * 0.03), fill(soft, a))
        c.drawRRect(rrect(x + w * 0.08 + lw / 2, yy + lw / 2, x1 - lw / 2, yy + hh - lw / 2, w * 0.03),
                    stroke(ink if hot else mid, lw, a))
        if b > 0.8:
            s_ = hh * 0.34                                   # a box to tick, two lines, a chevron
            bx, by = x + w * 0.135, yy + hh / 2
            c.drawRRect(rrect(bx, by - s_ / 2, bx + s_, by + s_ / 2, w * 0.012),
                        fill(ink, a) if hot else stroke(accent, lw, a))
            c.drawRRect(rrect(x + w * 0.29, yy + hh * 0.30, x + w * (0.66 - 0.06 * (i % 3)), yy + hh * 0.43,
                              h * 0.005), fill(ink if hot else accent, a))
            c.drawRRect(rrect(x + w * 0.29, yy + hh * 0.58, x + w * (0.52 + 0.05 * (i % 2)), yy + hh * 0.68,
                              h * 0.004), fill(mid, a))
            ch = skia.Path()
            ch.moveTo(x + w * 0.825, by - hh * 0.13)
            ch.lineTo(x + w * 0.855, by)
            ch.lineTo(x + w * 0.825, by + hh * 0.13)
            c.drawPath(ch, stroke(mid, lw, a, cap="round"))
    if clamp(build * n - rows - 1) > 0:
        c.drawLine(x + w * 0.06, y + h * 0.885, x + w * 0.94, y + h * 0.885, stroke(mid, lw * 0.8, a))
        for j in range(4):
            cx_ = x + w * (0.2 + 0.2 * j)
            box_ = rrect(cx_ - w * 0.035, y + h * 0.910, cx_ + w * 0.035, y + h * 0.950, w * 0.012)
            c.drawRRect(box_, fill(ink, a) if j == 0 else stroke(mid, lw, a))


# ---------------------------------------------------------------- marker on a whiteboard
# The whiteboard is drawn the way a hand draws: marker lines that bow and wander a little, box
# corners that run on past each other, a phone outline that ends past its own start, and
# handwriting. Every line is built once, in the units of what it draws, and scaled on.
BLUE = T3                                  # the blue marker; the black one is the film's ink, T4
NEW_W, NEW_H = 140.0, 300.0                # the new design, in its own units
OLD_W, OLD_H = 100.0, 210.0                # the old flow


def _dense(pts, step=3.0):
    """Points every `step` units along a polyline."""
    out = [np.asarray(pts[0], float)]
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(1, int(math.hypot(*(b - a)) / step))
        out += [a + (b - a) * j / n for j in range(1, n + 1)]
    return np.array(out)


def _wander(P, rng, amp):
    """Push a dense polyline sideways by slow, smooth noise: a hand that does not quite hold
    its line."""
    d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    k = rng.uniform(0, 2 * math.pi, 3)
    f = (0.55 * np.sin(2 * math.pi * d / 150 + k[0]) + 0.30 * np.sin(2 * math.pi * d / 57 + k[1])
         + 0.15 * np.sin(2 * math.pi * d / 21 + k[2]))
    return P + N * (amp * f)[:, None]


def _stroke_line(a, b, rng, *, over=0.0, bow=1.0, amp=0.6):
    """One stroke from a to b: a little bowed, running on past its ends by about `over`."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = max(1e-6, math.hypot(*(b - a)))
    u = (b - a) / L
    a = a - u * over * rng.uniform(0.2, 0.9)
    b = b + u * over * rng.uniform(0.5, 1.3)
    P = _dense([a, b])
    t = np.linspace(0, 1, len(P))
    n = np.array([-u[1], u[0]])
    P = P + n[None, :] * (rng.uniform(-1, 1) * bow * min(3.0, 0.02 * L) * 4 * t * (1 - t))[:, None]
    return _wander(P, rng, amp)


def _stroke_box(l, t, r, b, rng, *, over=3.0, amp=0.45):
    """A box as four strokes whose corners cross."""
    def j():
        return rng.uniform(-1.1, 1.1)
    tl, tr, br, bl = (l + j(), t + j()), (r + j(), t + j()), (r + j(), b + j()), (l + j(), b + j())
    return [_stroke_line(p, q, rng, over=over, amp=amp) for p, q in ((tl, tr), (tr, br), (br, bl), (bl, tl))]


def _stroke_outline(l, t, r, b, rad, rng, *, amp=0.8, run_on=15.0):
    """A rounded outline in one stroke that ends a little past, and inside, its start."""
    def arc(cx, cy, a0):
        return [(cx + rad * math.cos(math.radians(a0 + 90 * k / 8)),
                 cy + rad * math.sin(math.radians(a0 + 90 * k / 8))) for k in range(9)]
    pts = ([(l + rad, t)] + arc(r - rad, t + rad, -90) + arc(r - rad, b - rad, 0) + arc(l + rad, b - rad, 90)
           + arc(l + rad, t + rad, 180) + [(l + rad + run_on, t + 1.8)])
    return _wander(_dense(pts), rng, amp)


def _stroke_circle(cx, cy, r, rng, amp=0.25):
    a0 = rng.uniform(0, 2 * math.pi)
    ang = a0 + np.linspace(0, 2 * math.pi * 1.1, 36)
    return _wander(np.stack([cx + r * np.cos(ang), cy + r * np.sin(ang)], 1), rng, amp)


def _marker(c, P, rgb, width, a=1.0, prog=1.0):
    """Marker ink along a polyline; prog draws only its first part, as the pen moves."""
    if a <= 0 or prog <= 0:
        return
    if prog < 1:
        P = P[:max(2, int(len(P) * prog))]
    c.drawPath(poly_path(P, close=False), stroke(rgb, width, 0.9 * a, cap="round"))


@lru_cache(maxsize=64)
def _hand_glyphs(s, size):
    line = lt.shape(HAND, s)
    placed = line.place(size, 0.0, 0.0)
    return tuple((g.path, g.path.computeTightBounds()) for g in placed.clusters), line.width(size)


def hand(c, s, size, x, y, rgb=T4, a=1.0, *, seed=0, align=0.0, prog=1.0, weight=0.022):
    """Handwriting in marker: Long Cang, each character at its own small tilt and height, its
    hairlines thickened toward a marker's even weight. (x, y) is on the baseline."""
    if a <= 0 or prog <= 0:
        return
    glyphs, width = _hand_glyphs(s, size)
    rng = np.random.default_rng(seed)
    p = fill(rgb, 0.9 * a)
    p.setStyle(skia.Paint.kStrokeAndFill_Style)
    p.setStrokeWidth(size * weight)
    p.setStrokeJoin(skia.Paint.kRound_Join)
    c.save()
    c.translate(x - width * align, y)
    for i, (path, bb) in enumerate(glyphs):
        rot, dy = rng.normal(0, 2.6), rng.normal(0, 0.035 * size)
        if i >= prog * len(glyphs):
            break
        cx, cy = (bb.left() + bb.right()) / 2, (bb.top() + bb.bottom()) / 2
        c.save()
        c.translate(cx, cy + dy)
        c.rotate(rot)
        c.translate(-cx, -cy)
        c.drawPath(path, p)
        c.restore()
    c.restore()


@lru_cache(maxsize=4)
def _new_strokes(seed=4):
    """The new design as it is drawn on the board, stroke by stroke: (points, width, ink),
    laid out like phone_new: the result card with its figure and rising bars, two shortcuts,
    two lines of text, one action."""
    rng = np.random.default_rng(seed)
    w, h = NEW_W, NEW_H
    S = [(_stroke_outline(0, 0, w, h, 17, rng, amp=0.9), 1.0, T4),
         (_stroke_line((w * 0.41, h * 0.036), (w * 0.59, h * 0.036), rng, amp=0.15), 1.1, T4)]
    S += [(P, 1.0, T4) for P in _stroke_box(w * 0.09, h * 0.08, w * 0.91, h * 0.40, rng)]
    S += [(_stroke_line((w * 0.16, h * 0.128), (w * 0.38, h * 0.128), rng, amp=0.25), 0.8, BLUE),
          (_stroke_line((w * 0.16, h * 0.205), (w * 0.42, h * 0.198), rng, amp=0.25), 2.5, T4),
          (_stroke_line((w * 0.16, h * 0.300), (w * 0.33, h * 0.300), rng, amp=0.25), 0.8, BLUE)]
    for j, hh in enumerate((0.07, 0.115, 0.095, 0.165, 0.21)):
        bx = w * (0.555 + 0.075 * j)
        S.append((_stroke_line((bx, h * 0.366), (bx, h * (0.366 - hh)), rng, amp=0.2, bow=0.4), 2.1, T4))
    for l_, r_ in ((0.09, 0.47), (0.53, 0.91)):
        S += [(P, 1.0, T4) for P in _stroke_box(w * l_, h * 0.44, w * r_, h * 0.61, rng, over=2.5)]
        S += [(_stroke_circle(w * (l_ + 0.095), h * 0.492, w * 0.042, rng), 0.9, BLUE),
              (_stroke_line((w * (l_ + 0.05), h * 0.565), (w * (r_ - 0.08), h * 0.565), rng, amp=0.2), 0.8, BLUE)]
    S += [(_stroke_line((w * 0.10, h * 0.680), (w * 0.74, h * 0.680), rng), 0.9, T4),
          (_stroke_line((w * 0.10, h * 0.755), (w * 0.54, h * 0.755), rng), 0.9, T4)]
    S += [(P, 1.3, T4) for P in _stroke_box(w * 0.09, h * 0.855, w * 0.91, h * 0.935, rng, over=2.5)]
    S.append((_stroke_line((w * 0.36, h * 0.895), (w * 0.64, h * 0.895), rng, amp=0.15), 1.1, T4))
    return S


@lru_cache(maxsize=4)
def _old_strokes(seed=9):
    """The old flow as it is drawn on the board: a title, five steps to work down, a tab bar."""
    rng = np.random.default_rng(seed)
    w, h = OLD_W, OLD_H
    S = [(_stroke_outline(0, 0, w, h, 12, rng, amp=0.7, run_on=11.0), 1.0, T4),
         (_stroke_line((w * 0.40, h * 0.036), (w * 0.60, h * 0.036), rng, amp=0.1), 1.0, T4),
         (_stroke_line((w * 0.11, h * 0.095), (w * 0.46, h * 0.095), rng, amp=0.2), 1.6, T4)]
    top, span = 0.145, 0.142
    for i in range(5):
        y0 = top + span * i
        S += [(P, 0.85, T4) for P in _stroke_box(w * 0.09, h * y0, w * 0.91, h * (y0 + span * 0.78), rng,
                                                  over=2.0, amp=0.3)]
        S.append((_stroke_line((w * 0.20, h * (y0 + span * 0.39)), (w * (0.66 - 0.07 * (i % 3)), h * (y0 + span * 0.39)),
                               rng, amp=0.2), 0.8, BLUE))
    S.append((_stroke_line((w * 0.07, h * 0.895), (w * 0.93, h * 0.895), rng, amp=0.3), 0.8, T4))
    return S


def _draw_strokes(c, S, x, y, w, h, w0, h0, width, a, draw=1.0):
    """Strokes made in a w0 x h0 frame, fitted (uniformly, centred) into x, y, w, h."""
    n = len(S)
    k = min(w / w0, h / h0)
    c.save()
    c.translate(x + (w - w0 * k) / 2, y + (h - h0 * k) / 2)
    c.scale(k, k)
    for i, (P, wf, ink) in enumerate(S):
        _marker(c, P, ink, width * wf, a, prog=clamp(draw * n - i))
    c.restore()


def sketch(c, x, y, w, h, *, a=1.0, draw=1.0):
    """The new design as it stands on the whiteboard, in marker; draw 0..1 draws it stroke by
    stroke."""
    if a <= 0:
        return
    _draw_strokes(c, _new_strokes(), x, y, w, h, NEW_W, NEW_H, 3.1, a, draw)


def sketch_old(c, x, y, w, h, *, a=1.0, draw=1.0):
    if a <= 0:
        return
    _draw_strokes(c, _old_strokes(), x, y, w, h, OLD_W, OLD_H, 2.6, a, draw)


# the photo of the whiteboard, as it sits in the WeChat message
PHOTO_AT = (170.0, 72.0)                    # its corner in the 900 x 640 fragment
PHOTO_W, PHOTO_H = 560.0, 420.0
BOARD_W, BOARD_H = 600.0, 400.0             # the board in its own units
BOARD_Q = ((22.0, 18.0), (542.0, 24.0), (548.0, 366.0), (14.0, 374.0))   # its corners in the photo
NEW_AT = (364.0, 79.0)                      # the new design on the board; its right edge carries the dot
OLD_AT = (64.0, 116.0)
DOT_R = 11.5                                # the red dot sticker, in photo units


@lru_cache(maxsize=1)
def dot_in_photo():
    """Where the red dot sticker sits in the photo: on the point that is the centre of the
    mark when the picture fills the frame, so that the first frame of the film and its last
    share that point."""
    u = H * mark.U / mark.S
    cx, cy = mark.converge(0.0, 0.0, float(W), float(H), u)["centre"]
    s, ox, oy = _fit((0.0, 0.0, float(W), float(H)), 900, 640, top=box_top(None))
    return (cx - ox) / s - PHOTO_AT[0], (cy - oy) / s - PHOTO_AT[1]


def dot_on_stage():
    """(x, y, r) of the sticker on stage when the WeChat panel fills the frame."""
    s, ox, oy = _fit((0.0, 0.0, float(W), float(H)), 900, 640, top=box_top(None))
    x, y = dot_in_photo()
    return ox + (x + PHOTO_AT[0]) * s, oy + (y + PHOTO_AT[1]) * s, DOT_R * s


def _board(c, L, a):
    """The board itself, in its own units: frame, tray, surface, what was erased, what is on it."""
    bw, bh = BOARD_W, BOARD_H
    rim = lerp_rgb(T1, (255, 255, 255), 0.42)
    c.drawRRect(rrect(-11, -11, bw + 11, bh + 11, 7), fill(rim, a))
    c.drawRRect(rrect(-11, -11, bw + 11, bh + 11, 7), stroke(T2, 1.4, 0.85 * a))
    c.drawRect(rect(-11, -11, bw + 11, -8), fill((255, 255, 255), 0.55 * a))          # the lit top of the rim
    # the tray, with a marker and the eraser on it
    c.drawRRect(rrect(-17, bh + 10, bw + 17, bh + 27, 4), fill(lerp_rgb(T1, T2, 0.30), a))
    c.drawRect(rect(-17, bh + 10, bw + 17, bh + 13), fill((255, 255, 255), 0.45 * a))
    c.drawRRect(rrect(396, bh + 12.5, 462, bh + 21.5, 4.5), fill(T4, a))
    c.drawRRect(rrect(460, bh + 12.5, 478, bh + 21.5, 3.0), fill(lerp_rgb(T4, T3, 0.55), a))
    c.drawRRect(rrect(486, bh + 13.0, 546, bh + 21.0, 4.0), fill(T3, a))
    c.drawRRect(rrect(90, bh + 9, 162, bh + 23, 3), fill(lerp_rgb(T1, (255, 255, 255), 0.25), a))
    c.drawRect(rect(92, bh + 18, 160, bh + 23), fill(lerp_rgb(T3, T4, 0.4), a))
    c.drawRRect(rrect(90, bh + 9, 162, bh + 23, 3), stroke(T2, 1.0, 0.8 * a))
    # the surface: lit from the top right, a little cooler toward the far corner
    g = skia.Paint(AntiAlias=True)
    g.setShader(skia.GradientShader.MakeLinear([(0, 0), (bw, bh)], [skia.Color(250, 251, 248), skia.Color(232, 238, 236)]))
    g.setAlphaf(a)
    c.drawRect(rect(0, 0, bw, bh), g)
    c.drawRect(rect(0.5, 0.5, bw - 0.5, bh - 0.5), stroke(T2, 1.2, 0.55 * a))
    # what was there before and was wiped
    hand(c, L["f_wb_ghost"], 30, 452, 46, T2, 0.11 * a, seed=11)
    rng = np.random.default_rng(12)
    for i, (x0, y0, x1) in enumerate(((468, 296, 572), (474, 318, 566), (150, 368, 310), (40, 26, 190))):
        _marker(c, _stroke_line((x0, y0), (x1, y0 + rng.uniform(-4, 4)), rng, amp=1.2), T2, 11.0,
                (0.035 if i < 3 else 0.025) * a)
    # the drawing
    hand(c, L["f_wb_title"], 31, 30, 52, T4, a, seed=1)
    _marker(c, _stroke_line((26, 66), (132, 63), np.random.default_rng(2), amp=0.5, bow=2.0), BLUE, 2.8, a)
    sketch_old(c, OLD_AT[0], OLD_AT[1], OLD_W, OLD_H, a=a)
    hand(c, L["f_wb_old"], 27, OLD_AT[0] + OLD_W / 2, OLD_AT[1] + OLD_H + 36, BLUE, a, seed=3, align=0.5)
    rng = np.random.default_rng(5)                         # the arrow, old to new
    arrow = _stroke_line((OLD_AT[0] + OLD_W + 22, 236), (NEW_AT[0] - 22, 222), rng, bow=2.4, amp=0.5)
    _marker(c, arrow, T4, 3.0, a)
    tip = arrow[-1]
    _marker(c, _stroke_line((tip[0] - 15, tip[1] - 11), tip, rng, amp=0.1), T4, 3.0, a)
    _marker(c, _stroke_line((tip[0] - 14, tip[1] + 12), tip, rng, amp=0.1), T4, 3.0, a)
    hand(c, L["f_img_note"], 33, (OLD_AT[0] + OLD_W + NEW_AT[0]) / 2, 204, BLUE, a, seed=6, align=0.5)
    sketch(c, NEW_AT[0], NEW_AT[1], NEW_W, NEW_H, a=a)
    hand(c, L["f_wb_new"], 27, NEW_AT[0] - 14, NEW_AT[1] + NEW_H - 10, BLUE, a, seed=7, align=1.0)


def whiteboard(c, L, a=1.0):
    """The photo in the message (560 x 420, at the origin): a whiteboard in the meeting room
    with the old flow and the new design on it, and one round red sticker on the new design."""
    if a <= 0:
        return
    c.save()
    c.clipRRect(rrect(0, 0, PHOTO_W, PHOTO_H, 26), True)
    c.drawRect(rect(0, 0, PHOTO_W, PHOTO_H), fill(lerp_rgb(PAPER, T2, 0.26), a))   # the wall
    c.save()
    c.concat(quad_matrix((0, 0, BOARD_W, BOARD_H), BOARD_Q))
    _board(c, L, a)
    c.restore()
    # the light of the room on the gloss: one soft reflection of a ceiling light, falling off
    # toward the corners of the photo
    g = skia.Paint(AntiAlias=True)
    g.setShader(skia.GradientShader.MakeRadial((420, 58), 230, [skia.Color(255, 255, 255, 120), skia.Color(255, 255, 255, 0)]))
    g.setAlphaf(a)
    c.drawRect(rect(0, 0, PHOTO_W, PHOTO_H), g)
    v = skia.Paint(AntiAlias=True)
    v.setShader(skia.GradientShader.MakeRadial((300, 190), 400, [skia.Color(29, 54, 87, 0), skia.Color(29, 54, 87, 0),
                                                                  skia.Color(29, 54, 87, 46)], [0.0, 0.62, 1.0]))
    v.setAlphaf(a)
    c.drawRect(rect(0, 0, PHOTO_W, PHOTO_H), v)
    x, y = dot_in_photo()                                  # the sticker: a vote for the new design
    sh = fill(T4, 0.28 * a)
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 1.4))
    c.drawCircle(x + 0.7, y + 1.3, DOT_R, sh)
    c.drawCircle(x, y, DOT_R, fill(SEAL, a))
    c.restore()
    c.drawRRect(rrect(1.5, 1.5, PHOTO_W - 1.5, PHOTO_H - 1.5, 24.5), stroke(RULE, 3.0, a))


# ---------------------------------------------------------------- panel anatomy
def tag(c, L, key, x, y, *, size=34.0, alpha=1.0, dark=False, mono=0.0, caption=True, icon=None):
    """Icon, app name and the medium of the fragment. Returns the right edge."""
    if alpha <= 0:
        return x
    name, cap = L["src"][key][0], L["src"][key][1]
    isz = min(64.0, size * 1.7) if icon is None else icon
    so.icon(c, key, x + isz / 2, y, isz, alpha, mono=mono, edge=None if dark else RULE)
    ink = PAPER if dark else T4
    sub = lerp_rgb(PAPER, T2, 0.45) if dark else T3
    tx = x + isz + size * 0.38
    draw_text(c, name, size, tx, y, weight=620, color=ink, alpha=alpha, align=0)
    tx += text_w(name, size, 620)
    if caption:
        tx += size * 0.42
        draw_text(c, cap, size * 0.66, tx, y + size * 0.05, weight=500, color=sub, alpha=alpha, align=0)
        tx += text_w(cap, size * 0.66, 500)
    return tx


def _fit(box, w0, h0, pad=0.055, top=0.0):
    """Scale and origin that place a w0 x h0 design inside the panel, below `top` pixels."""
    l, t, r, b = box
    t += top
    pw, ph = (r - l) * (1 - 2 * pad), (b - t) * (1 - 2 * pad * 0.8)
    s = min(pw / w0, ph / h0)
    return s, (l + r) / 2 - w0 * s / 2, (t + b) / 2 - h0 * s / 2


def _avatar(c, x, y, s, ini, rgb, a, ink=PAPER):
    c.drawRRect(rrect(x - s / 2, y - s / 2, x + s / 2, y + s / 2, s * 0.24), fill(rgb, a))
    draw_text(c, ini, s * 0.46, x, y, weight=600, color=ink, alpha=a)


# ---------------------------------------------------------------- WeChat: a picture
BUBBLE_P = 2.25                             # the message under the photo arrives after it opens


def f_wechat(c, L, box, p, a=1.0):
    """The photo arrives whole (the film opens on it, unfolding); the message under it follows."""
    s, ox, oy = _fit(box, 900, 640, top=box_top(box))
    c.save()
    c.translate(ox, oy)
    c.scale(s, s)
    name, ini, msg = L["f_img"]
    _avatar(c, 112, 60, 76, ini, T3, a)
    draw_text(c, name, 30, 170, 34, weight=520, color=T3, alpha=a, align=0)
    c.save()
    c.translate(*PHOTO_AT)
    whiteboard(c, L, a)
    ui.tag(c, DAY, L["f_img_badge"], 536, 34, size=20, fill_=T4, color=PAPER, alpha=a, align=1.0, radius=6)
    c.restore()
    tr, ta = pop(p, BUBBLE_P, 9)
    if ta > 0:
        w = text_w(msg, 34, 500) + 52
        c.drawRRect(rrect(170, 520 + (1 - tr) * 10, 170 + w, 596 + (1 - tr) * 10, 16), fill(SURF, ta * a))
        draw_text(c, msg, 34, 196, 558 + (1 - tr) * 10, weight=500, alpha=ta * a, align=0)
    c.restore()


# ---------------------------------------------------------------- WeCom: a screen recording
def f_wecom(c, L, box, p, a=1.0):
    s, ox, oy = _fit(box, 900, 640, top=box_top(box))
    c.save()
    c.translate(ox, oy)
    c.scale(s, s)
    pr, al = pop(p, 0.0, 9)
    l, t, r, b = 30.0, 20.0, 870.0, 560.0
    c.drawRRect(rrect(l, t, r, b, 26), fill(lerp_rgb(T4, (0, 0, 0), 0.42), al * a))
    c.drawRRect(rrect(l + 1.5, t + 1.5, r - 1.5, b - 1.5, 24.5), stroke(T3, 3.0, al * a))
    # the recorded screen: the old flow, a pointer working down its steps
    step = int((p * 1.6) % 5)
    phone_old(c, 330, 44, 240, 440, a=al * a, tap=step, paper=FIELD, edge=T3)
    yy = 44 + 440 * (0.135 + 0.146 * step + 0.07)
    cur = poly_path([(522, yy), (522, yy + 34), (531, yy + 26), (545, yy + 25)])
    c.drawPath(cur, fill(T4, al * a))
    c.drawPath(cur, stroke(PAPER, 2.4, al * a, cap="round"))
    for j, (x0, w0) in enumerate(((70, 200), (630, 200))):          # neighbouring frames
        phone_old(c, x0 + 30, 96, 140, 256, a=0.32 * al * a, tap=(step + 2 * j + 1) % 5, paper=FIELD, edge=T3)
    c.drawRRect(rrect(l + 28, t + 26, l + 28 + text_w(L["f_vid_label"], 24, 560) + 62, t + 74, 10),
                fill((0, 0, 0), 0.38 * al * a))
    c.drawRect(rect(l + 44, t + 42, l + 60, t + 58), fill(SEAL, al * a * (0.4 + 0.6 * ((p * 2) % 1.0 < 0.5))))
    draw_text(c, L["f_vid_label"], 24, l + 72, t + 50, weight=560, color=PAPER, alpha=al * a, align=0)
    u = clamp(0.30 + 0.07 * p)
    c.drawRRect(rrect(l + 34, b - 46, r - 250, b - 36, 5), fill(T3, al * a))
    c.drawRRect(rrect(l + 34, b - 46, mix(l + 34, r - 250, u), b - 36, 5), fill(PAPER, al * a))
    c.drawRect(rect(mix(l + 34, r - 250, u) - 5, b - 56, mix(l + 34, r - 250, u) + 5, b - 26), fill(PAPER, al * a))
    sec = int(42 + 3 * p)
    draw_text(c, f"00:{sec:02d} / 02:18", 24, r - 34, b - 41, weight=400, color=T1, alpha=al * a, align=1,
              font=MONO)
    ui.glyph(c, "play", 64, 606, 34, PAPER, al * a)
    draw_text(c, L["f_vid_cap"], 30, 96, 606, weight=520, color=PAPER, alpha=al * a, align=0)
    c.restore()


# ---------------------------------------------------------------- Feishu: a group chat
def f_feishu(c, L, box, p, a=1.0):
    rows = L["f_chat"]
    size = L["f_size"]
    ws = [text_w(m, size, 500) + size * 1.5 for _, _, m in rows]
    w0 = max(ws) + 112
    s, ox, oy = _fit(box, w0, 520, top=box_top(box))
    c.save()
    c.translate(ox, oy)
    c.scale(s, s)
    bh = size * 2.0
    for i, (name, ini, msg) in enumerate(rows):
        pr, al = pop(p, 0.33 * i, 9)
        if al <= 0:
            continue
        y = 96 + i * 168
        _avatar(c, 40, y, 76, ini, T4 if i != 1 else T3, al * a)
        draw_text(c, name, 26, 112, y - bh / 2 - 22, weight=520, color=T4, alpha=0.8 * al * a, align=0)
        dx = (1 - pr) * -14
        c.drawRRect(rrect(100 + dx, y - bh / 2, 100 + ws[i] + dx, y + bh / 2, 16), fill(SURF, al * a))
        draw_text(c, msg, size, 100 + size * 0.75 + dx, y, weight=500, alpha=al * a, align=0)
    c.restore()


# ---------------------------------------------------------------- Zoom: raw meeting audio
def f_zoom(c, L, box, p, a=1.0, lang=None):
    s, ox, oy = _fit(box, 900, 520, top=box_top(box))
    c.save()
    c.translate(ox, oy)
    c.scale(s, s)
    pr, al = pop(p, 0.0, 9)
    for i, ini in enumerate(L["f_people"]):
        x = 46 + i * 108
        c.drawRRect(rrect(x - 44, 10, x + 44, 86, 16), fill(lerp_rgb(T3, T4, 0.55), al * a))
        _avatar(c, x, 48, 50, ini, T1, al * a, ink=T4)
        if i == 1:
            c.drawRRect(rrect(x - 44, 10, x + 44, 86, 16), stroke(PAPER, 4.0, al * a))
    c.drawRect(rect(642, 38, 660, 56), fill(PAPER, al * a * (0.4 + 0.6 * ((p * 2) % 1.0 < 0.5))))
    draw_text(c, "00:12:42", 34, 860, 48, weight=500, color=PAPER, alpha=al * a, align=1, font=MONO)
    v = voice.info(lang or L["code"])
    n = voice.N
    heard = clamp(0.06 + 0.2 * p)
    for i in range(n):
        e = float(v["env"][i])
        live = 1 + 0.25 * math.sin(p * 11.0 + i * 1.7) * (e > 0.1)
        hh = max(5.0, 170.0 * e * live)
        x = 26 + (i + 0.5) * (848 / n)
        on = clamp(heard * n - i + 1)
        c.drawRRect(rrect(x - 4.5, 300 - hh, x + 4.5, 300 + hh, 4.5),
                    fill(lerp_rgb(lerp_rgb(T3, T2, 0.55), PAPER, on), al * a))
    c.drawRect(rect(26 + heard * 848 - 2, 104, 26 + heard * 848 + 2, 496), fill(PAPER, al * a))
    c.restore()


# ---------------------------------------------------------------- Calendar: one hard slot
def f_calendar(c, L, box, p, a=1.0):
    s, ox, oy = _fit(box, 900, 560, top=box_top(box))
    c.save()
    c.translate(ox, oy)
    c.scale(s, s)
    cw, gap = 168.0, 10.0
    for k in range(5):
        x = 10 + k * (cw + gap)
        on = k == 3
        draw_text(c, L["f_days"][k], 28, x + 8, 22, weight=600 if on else 500,
                  color=PAPER if on else T1, alpha=a, align=0)
        draw_text(c, str(21 + k), 46, x + 8, 74, weight=620, color=PAPER, alpha=(1.0 if on else 0.75) * a, align=0)
        c.drawRect(rect(x, 112, x + cw, 115), fill(T2, 0.6 * a))
    for n, (k, t0, t1) in enumerate([(0, 136, 226), (1, 300, 404), (2, 190, 262), (4, 380, 500), (0, 330, 392)]):
        pr, al = pop(p, 0.08 * n, 8)
        x = 10 + k * (cw + gap)
        c.drawRRect(rrect(x + 2, t0, x + cw - 2, t1, 12), fill(lerp_rgb(T3, T2, 0.45), al * a))
        c.drawRRect(rrect(x + 18, t0 + 18, x + 104, t0 + 28, 5), fill(T1, 0.8 * al * a))
    pr, al = pop(p, 0.45, 11)
    x = 10 + 3 * (cw + gap)
    c.save()
    k_ = 0.86 + 0.14 * settle(pr)
    c.translate(x + cw / 2, 290)
    c.scale(k_, k_)
    c.translate(-(x + cw / 2), -290)
    c.drawRRect(rrect(x - 4, 216, x + cw + 4, 364, 14), fill(PAPER, al * a))
    draw_text(c, "10:30", 50, x + 14, 262, weight=680, color=T4, alpha=al * a, align=0)
    draw_text(c, L["f_event"], L["f_event_size"], x + 14, 326, weight=560, color=T3, alpha=al * a, align=0)
    c.restore()
    c.restore()


# ---------------------------------------------------------------- GitHub: a pull request
def f_github(c, L, box, p, a=1.0):
    s, ox, oy = _fit(box, 940, 520, top=box_top(box))
    c.save()
    c.translate(ox, oy)
    c.scale(s, s)
    pr, al = pop(p, 0.0, 9)
    c.drawRRect(rrect(0, 0, 940, 520, 26), fill(SURF, al * a))
    c.drawRRect(rrect(1.5, 1.5, 938.5, 518.5, 24.5), stroke(RULE, 3.0, al * a))
    ui.tag(c, DAY, "Open", 40, 62, size=25, fill_=DAY["jade"], color=PAPER, alpha=al * a, weight=600, radius=8,
           pad=18, h=48)
    draw_text(c, L["f_pr_title"], 38, 152, 62, weight=620, alpha=al * a, align=0)
    draw_text(c, "feat/home-redesign  →  main", 23, 40, 122, weight=400, color=T3, alpha=al * a, align=0,
              font=MONO)
    c.drawRRect(rrect(30, 160, 910, 494, 16), fill(WELL, al * a))
    rows = [("@@ app/HomeScreen.tsx", T3, None), ("- <StepList steps={5} />", T4, T1),
            ("+ <ResultCard first />", T4, T2), ("+ <Shortcuts cols={2} />", T4, T2)]
    for i, (text_, rgb, band) in enumerate(rows):
        f = (p - 0.2 * i) * 28.125
        if f < 0:
            continue
        y = 204 + i * 78
        u = clamp((f + 1) / 6)
        c.save()
        c.clipRect(rect(30, y - 36, 30 + 880 * u, y + 36), True)
        if band:
            c.drawRect(rect(30, y - 34, 910, y + 34), fill(band, 0.9 * al * a))
        draw_text(c, text_, 31, 58, y, weight=400, color=rgb, alpha=al * a, align=0, font=MONO)
        c.restore()
    c.restore()


# ---------------------------------------------------------------- Notion: a note
def f_notion(c, L, box, p, a=1.0):
    s, ox, oy = _fit(box, 880, 520, top=box_top(box))
    c.save()
    c.translate(ox, oy)
    c.scale(s, s)
    ui.glyph(c, "doc", 34, 46, 58, PAPER, a, w=4.0)
    draw_text(c, L["f_note_title"], 48, 84, 46, weight=660, color=PAPER, alpha=a, align=0)
    for i, line in enumerate(L["f_note"]):
        pr, al = pop(p, 0.2 + 0.22 * i, 9)
        y = 164 + i * 108
        c.drawRRect(rrect(8, y - 20, 48, y + 20, 9), stroke(T1, 3.2, al * a))
        draw_text(c, line, L["f_note_size"], 84, y, weight=480, color=PAPER, alpha=al * a, align=0,
                  dy=(1 - pr) * 8)
    c.drawRRect(rrect(84, 470, 404, 484, 7), fill(T3, 0.9 * a))
    c.restore()


# ---------------------------------------------------------------- Gmail: an attachment
def f_gmail(c, L, box, p, a=1.0):
    s, ox, oy = _fit(box, 940, 540, top=box_top(box))
    c.save()
    c.translate(ox, oy)
    c.scale(s, s)
    pr, al = pop(p, 0.0, 9)
    c.drawRRect(rrect(0, 0, 940, 540, 26), fill(SURF, al * a))
    c.drawRRect(rrect(1.5, 1.5, 938.5, 538.5, 24.5), stroke(RULE, 3.0, al * a))
    _avatar(c, 74, 78, 76, L["f_mail_ini"], T3, al * a)
    draw_text(c, L["f_mail_from"], 32, 132, 58, weight=620, alpha=al * a, align=0)
    draw_text(c, "09:12", 26, 900, 58, weight=450, color=T3, alpha=al * a, align=1)
    draw_text(c, L["f_mail_subject"], 40, 132, 108, weight=660, alpha=al * a, align=0)
    draw_text(c, L["f_mail_body"], 29, 40, 180, weight=420, color=T3, alpha=al * a, align=0)
    pr2, al2 = pop(p, 0.4, 10)
    c.save()
    k_ = 0.9 + 0.1 * settle(pr2)
    c.translate(470, 370)
    c.scale(k_, k_)
    c.translate(-470, -370)
    c.drawRRect(rrect(40, 232, 900, 508, 18), fill(WELL, al2 * a))
    ui.glyph(c, "doc", 78, 276, 46, T3, al2 * a, w=3.4)
    draw_text(c, L["f_mail_file"], 32, 112, 268, weight=620, alpha=al2 * a, align=0, font=MONO)
    draw_text(c, "86 KB", 24, 880, 268, weight=450, color=T3, alpha=al2 * a, align=1)
    for r_ in range(4):                 # the rows of raw data
        for q in range(6):
            lv = ((r_ * 7 + q * 3) % 5) / 4.0
            x = 62 + q * 137
            y = 318 + r_ * 44
            c.drawRRect(rrect(x, y, x + 126, y + 34, 6),
                        fill([FIELD, T1, T2, T3, T1][int(lv * 4)] if r_ else T4, al2 * a))
    c.restore()
    c.restore()


DRAW = dict(wechat=f_wechat, wecom=f_wecom, feishu=f_feishu, zoom=f_zoom, calendar=f_calendar,
            github=f_github, notion=f_notion, gmail=f_gmail)
_TAG = dict(size=38.0, x=34.0, y=58.0)


def box_top(box):
    """Room the tag takes at the top of a panel."""
    return 96.0


def panel(c, L, key, box, p, *, alpha=1.0, scale=1.0, tag_alpha=1.0, body=True, mono=0.0, zoom=None):
    """One source in its panel: the tile, the tag, the fragment. scale lands the fragment;
    zoom=(fx, fy, k) punches in on a point of the panel (fractions of its size)."""
    l, t, r, b = box
    if alpha <= 0 or r - l < 2 or b - t < 2:
        return
    c.save()
    c.clipRect(rect(l, t, r, b), True)
    c.drawRect(rect(l, t, r, b), fill(TONE[key], alpha))
    if body:
        c.save()
        cx, cy = (l + r) / 2, (t + b) / 2 + 30
        if zoom is not None:
            fx, fy, k = zoom
            c.translate((l + r) / 2, (t + b) / 2)
            c.scale(k, k)
            c.translate(-(l + (r - l) * fx), -(t + (b - t) * fy))
        elif scale != 1.0:
            c.translate(cx, cy)
            c.scale(scale, scale)
            c.translate(-cx, -cy)
        DRAW[key](c, L, box, p, alpha)
        c.restore()
    if tag_alpha > 0:
        if zoom is not None:           # the tag keeps a clean strip of its own tile
            c.drawRect(rect(l, t, r, t + 112), fill(TONE[key], alpha))
        tag(c, L, key, l + _TAG["x"], t + _TAG["y"], size=_TAG["size"], alpha=alpha * tag_alpha,
            dark=DARK[key], mono=mono, caption=(r - l) > 560)
    c.restore()
