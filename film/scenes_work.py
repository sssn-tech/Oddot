"""Act three, shared pieces: the real Work split, the context that flanks it, the deliverable."""
import math

import skia

import threads as th
import sources as so
from core import (ACCENT, BEAT, FPS, GREY, H, W, Headline, Pose, accent_shader, beat_f, clamp,
                  cover, draw_text, eio, eo, fill, glow, image, land, mix, plate, pop, ramp, rrect,
                  settle, stroke, text)
from scenes_weave import LINES

BG = (39, 39, 39)
WORK_SRC = (401, 167, 1878, 1173)
WORK_POSE = dict(cx=W / 2, cy=226, scale=1.05, anchor=(1139.5, 167))
LEFT_NUM = (1047, 922)
RIGHT_NUM = (1771, 616)
L_PANE, R_PANE = (410, 1132), (1148, 1870)
# The English capture shows message times in a Chinese date format; hide just those stamps.
_STAMPS = [(966, 369, 1102, 396), (596, 536, 732, 563), (1731, 369, 1866, 396),
           (1334, 746, 1470, 773)]


def _scrub(c, L):
    if L["code"] == "en":
        for box in _STAMPS:
            cover(c, box, BG)


def work_pose(scale=1.0):
    return Pose(WORK_SRC, WORK_POSE["cx"], WORK_POSE["cy"], WORK_POSE["scale"] * scale,
                anchor=WORK_POSE["anchor"])


def work_plate(c, L, *, bubbles=(1.0, 1.0), written=(0.0, 0.0), alpha=1.0, extra=None):
    """The real Work split. bubbles: the two prompts; written: how far each transcript has run."""
    img = image(f"{L['code']}-work")
    pose = work_pose()

    def inner(c):
        _scrub(c, L)
        cover(c, (L_PANE[0], 236, L_PANE[1], 404), BG, 1 - clamp(bubbles[0]))
        cover(c, (R_PANE[0], 236, R_PANE[1], 404), BG, 1 - clamp(bubbles[1]))
        yl = mix(420, 962, clamp(written[0]))
        yr = mix(420, 800, clamp(written[1]))
        if yl < 961:
            cover(c, (L_PANE[0], yl, L_PANE[1], 962), BG)
        if yr < 799:
            cover(c, (R_PANE[0], yr, R_PANE[1], 800), BG)
        if extra:
            extra(c)

    plate(c, img, pose, inner=inner, alpha=alpha, rsrc=20, border=0)
    return pose


def flank(c, b, alpha=1.0, head=1.0):
    """The delivered context keeps running down both sides of the workspace."""
    for x, ph in ((96.0, 0.0), (W - 96.0, 1.7)):
        path = th.spline([(x, -40), (x + 8 * math.sin(b + ph), H / 2), (x, H + 40)], 120)
        th.ribbon(c, path, width=15, lines=9, twist=3.0, t=-beat_f(b) * 0.2 + ph, spin=1.0,
                  head=head, alpha=0.8 * alpha, line_colors=LINES[::2], stroke=1.4, taper=0.04)


# ------------------------------------------------------------------ the deliverable
CARD = (396.0, 282.0, 1524.0, 950.0)
_TEAL = (46, 220, 196)


def s_done(c, b, L):
    """What lands in front of you: the verified dashboard, not a draft.
    (A staged picture of dashboard.html, built from the totals in the real Work capture.)"""
    k = L["k"]
    f = beat_f(b)
    p = eo(clamp((f + 1) / 11), 3.6)
    l, t, r, bt = CARD
    cx, cy = (l + r) / 2, (t + bt) / 2
    c.save()
    push = 1 + 0.022 * b            # it keeps coming toward you
    c.translate(cx, cy + 20)
    c.scale(push, push)
    c.translate(-cx, -cy - 20)
    c.save()
    c.translate(cx, cy)
    c.scale(0.9 + 0.1 * p, 0.9 + 0.1 * p)
    c.translate(-cx, -cy)
    a = clamp((f + 2.5) / 4)
    c.drawRRect(rrect(l, t, r, bt, 36), fill((30, 30, 32), a))
    c.drawRRect(rrect(l, t, r, bt, 36), stroke((255, 255, 255), 1.4, 0.12 * a))
    for j, rgb in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
        c.drawCircle(l + 44 + j * 30, t + 42, 8.5, fill(rgb, 0.9 * a))
    tw = text(L["done_file"], 30, 560).width
    c.drawRRect(rrect(l + 150, t + 16, l + 150 + tw + 56, t + 68, 14), fill((48, 48, 50), a))
    draw_text(c, L["done_file"], 30, l + 178, t + 42, weight=560, alpha=a, align=0)
    c.drawLine(l, t + 84, r, t + 84, stroke((255, 255, 255), 1.0, 0.09 * a))
    c.restore()
    # the number that both agents agreed on stays put and becomes the total
    tx, ty = mix(W / 2, l + 300, p), mix(590, 540, p)
    size = mix(230.0, 178.0, p)
    tt = text("1,248", 230.0)
    il, _, ir, _ = tt.ink
    draw_text(c, "1,248", 230.0, tx, ty, weight=600, scale=size / 230.0, shader=accent_shader(il, ir))
    draw_text(c, L["done_total"], 36 * k, l + 300, 414, weight=500, color=GREY, alpha=a * p)
    pr, pa = pop(b, 2.0, 10)
    if pa > 0:
        s = L["done_ok"]
        size_c = 32 * k
        tc = text(s, size_c, 560)
        wc = tc.ink[2] - tc.ink[0] + 44 + size_c * 1.2
        x0 = l + 300 - wc / 2
        y = 682 + (1 - pr) * 12
        c.drawRRect(rrect(x0, y - size_c * 0.92, x0 + wc, y + size_c * 0.92, size_c * 0.92),
                    fill((14, 44, 46), pa))
        c.drawRRect(rrect(x0, y - size_c * 0.92, x0 + wc, y + size_c * 0.92, size_c * 0.92),
                    stroke(_TEAL, 1.6, 0.8 * pa))
        tick = skia.Path()
        tick.moveTo(x0 + 22, y + 1)
        tick.lineTo(x0 + 31, y + 10)
        tick.lineTo(x0 + 48, y - 10)
        pen = stroke((96, 236, 214), 3.4, pa)
        pen.setStrokeCap(skia.Paint.kRound_Cap)
        pen.setStrokeJoin(skia.Paint.kRound_Join)
        c.drawPath(tick, pen)
        draw_text(c, s, size_c, x0 + 62, y, weight=560, color=(96, 236, 214), alpha=pa, align=0)
    # three bars, one per period: the split the note asked for
    base, top_v = 800.0, 592.0
    for j, (name, val) in enumerate(L["done_rows"]):
        b0 = 0.5 + 0.5 * j
        g = eo(clamp(beat_f(b - b0) / 12), 3.4) if b >= b0 else 0.0
        x = 1010 + j * 164
        hgt = 310 * val / top_v * g
        if g > 0:
            bar = fill((255, 255, 255), 1.0)
            bar.setShader(skia.GradientShader.MakeLinear(
                [(x, base - 310), (x, base)],
                [skia.ColorSetARGB(255, *ACCENT[min(3, j + 1)]), skia.ColorSetARGB(255, *ACCENT[j])]))
            c.drawRRect(rrect(x - 50, base - hgt, x + 50, base, 14), bar)
            draw_text(c, f"{round(val * g):,}", 38, x, base - hgt - 34, weight=600, alpha=clamp(g * 2))
        draw_text(c, name, 26 * k, x, base + 38, weight=500, color=GREY, alpha=a * p)
    c.drawLine(940, base, 1408, base, stroke((255, 255, 255), 1.4, 0.2 * a * p))
    # every source that went into it, strung along the bottom edge
    y = bt - 46
    edge = eo(clamp(beat_f(b - 2.4) / 16), 2.4) if b >= 2.4 else 0.0
    if edge > 0:
        path = th.spline([(l + 60, y), ((l + r) / 2, y + 3 * math.sin(b * 2)), (r - 60, y)], 90)
        th.ribbon(c, path, width=7, lines=6, twist=2.6, t=-f * 0.2, head=edge, alpha=0.9,
                  line_colors=[so.COLOR[q] for q in so.ORDER], stroke=1.4, taper=0.06)
        for i, key in enumerate(so.ORDER):
            b0 = 2.5 + 0.1 * i
            g = eo(clamp(beat_f(b - b0) / 8), 3.4) if b >= b0 else 0.0
            if g > 0:
                x = l + 130 + i * (r - l - 260) / 7
                c.drawCircle(x, y, 26 * g, fill((30, 30, 32)))
                so.icon(c, L, key, x, y, 42 * (0.6 + 0.4 * g), clamp(g * 2))
    c.restore()
    Headline(L["done"], 78 * k, 150, accent=1).draw(c, b, accent_at=1.0)
