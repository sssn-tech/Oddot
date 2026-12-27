"""Act three: everything is drawn through one lens, and then the product asks one question.

Eight clues pass through the dreaming lens and come out printed in one ink, aligned on a grid
of paper gutters: the project, the countdown to its review, and the one thing still open.
The product does not guess. It asks, and offers a single task with the seal paper-plane
button of a to-do row. The screens are staged in the redesigned app's print grammar.
"""
import math


import mark
import nature as na
import sources as so
import ui
from core import (BEAT, DAY, MONO, PAPER, SEAL, W, Headline, beat_f, clamp, draw_text, eio, eo,
                  fill, fit_size, land, mix, pointer, pop, rect, rrect, stroke, text_w)

K = 2.4
TH = DAY
GAP = ui.GUTTER * K
LEFT = (150.0, 258.0, 1122.0, 968.0)
RT = (1122.0 + GAP, 258.0, 1770.0, 598.0)
RB = (1122.0 + GAP, 598.0 + GAP, 1770.0, 968.0)
LENS = (LEFT[0] + 92.0, LEFT[1] + 112.0)
COLS = (LEFT[0] + 78.0, LEFT[0] + 548.0)
ROW_Y = [LEFT[1] + 268.0 + 118.0 * i for i in range(4)]


def _ground(c):
    c.clear(0xFF000000 | (PAPER[0] << 16) | (PAPER[1] << 8) | PAPER[2])


def slot(i):
    return COLS[i % 2], ROW_Y[i // 2]


def _start(i):
    ang = -2.2 + i * (2 * math.pi / 8)
    return W / 2 + 1150 * math.cos(ang), 430 + 640 * math.sin(ang)


def countdown(seconds):
    left = max(0, 18 * 3600 + 42 * 60 + 7 - int(seconds))
    return f"{left // 3600:02d}:{left // 60 % 60:02d}:{left % 60:02d}"


def s_gather(c, b, L, depart=0.14, trip=0.95, flag_b=2.5, rate=1.0):
    """Through the lens, onto the grid. rate 2 does it in half the time."""
    _ground(c)
    k = L["k"]
    t = b * rate
    f = beat_f(b)
    sc, al = land(b, nframes=9, amount=0.03)
    hit = 0.0
    fly = []
    for i, key in enumerate(so.ORDER):
        u = (t - depart * i) / trip
        if 0 < u < 1:
            hit = max(hit, math.exp(-abs(u - 0.5) * 9))
        fly.append((i, key, u))
    for box, fill_ in ((LEFT, "surface"), (RT, "field"), (RB, "surface")):
        ui.surface(c, TH, *box, fill_=fill_, radius=ui.PANE * K, lw=ui.RULE * K, alpha=al)
    l, tp, r, bt = LEFT
    ui.register(c, l + 44, tp + 38, scale=K, alpha=al, grow=clamp(f / 12 + 0.2))
    for i, key, u in fly:                    # on their way in, still in their own colours
        if 0 <= u < 0.5:
            v = eio(u / 0.5)
            x0, y0 = _start(i)
            so.icon(c, key, mix(x0, LENS[0], v), mix(y0, LENS[1], v), mix(64, 26, v), alpha=clamp(u * 12))
    na.horizon(c, LENS[0], LENS[1], 12.0 * (1 + 0.08 * hit), 2.0 + b * BEAT * 1.4, TH, alpha=al, orbits=1.0,
               halo=False)
    draw_text(c, L["project"], 58 * k, l + 176, tp + 100, weight=640, alpha=al, align=0)
    ui.tag(c, TH, L["context"], l + 178, tp + 160, size=25, alpha=al, radius=4 * K, pad=14, h=42)
    c.drawRect(rect(l + 44, tp + 204, r - 44, tp + 204 + ui.RULE * K), fill(TH["rule"], al))
    for i, key, u in fly:                    # out of the lens, printed, into its slot
        if u < 0.5:
            continue
        v = eo(clamp((u - 0.5) / 0.5), 3.2)
        x1, y1 = slot(i)
        x, y = mix(LENS[0], x1, v), mix(LENS[1], y1, v)
        so.icon(c, key, x, y, mix(26, 56, v), alpha=1.0, mono=1.0)
        if u >= 0.86:
            g = eo(clamp((u - 0.86) / 0.3), 3)
            fact = L["src"][key][2]
            hot = key == "zoom"
            size = fit_size(fact, 33 * k, (392 if i % 2 == 0 else 326) - (28 if hot else 0))
            tx = x1 + 46
            if hot:                           # the clue that matters
                c.drawRect(rect(tx, y1 - 9, tx + 18 * g, y1 + 9), fill(SEAL, g))
                tx += 28
            c.save()
            c.clipRect(rect(tx - 4, y1 - 40, tx + 400 * g, y1 + 40), True)
            draw_text(c, fact, size, tx, y1, weight=560 if hot else 500, alpha=g, align=0)
            c.restore()
    # ---- the deadline
    pr, pa = pop(t, 0.5, 10)
    if pa > 0:
        l2, t2, r2, b2 = RT
        s = 44.0
        c.drawRRect(rrect(l2 + 44, t2 + 44, l2 + 44 + s * 1.5, t2 + 44 + s * 1.5, ui.SMALL * K), fill(TH["selected"], pa))
        ui.glyph(c, "calendar", l2 + 44 + s * 0.75, t2 + 44 + s * 0.75, s, TH["accent"], pa)
        draw_text(c, L["review"], 40 * k, l2 + 132, t2 + 76, weight=620, alpha=pa, align=0)
        draw_text(c, L["left"], 27, l2 + 48, t2 + 172, weight=500, color=TH["secondary"], alpha=pa, align=0)
        draw_text(c, countdown(b * BEAT * 1.0 + 0.0), 96, l2 + 44, t2 + 252 + (1 - pr) * 10, weight=560, alpha=pa,
                  align=0, font=MONO, tracking=-0.02)
    # ---- what is still open
    pr, pa = pop(t, flag_b, 10)
    if pa > 0:
        l3, t3, r3, b3 = RB
        ui.surface(c, TH, *RB, fill_=None, radius=ui.PANE * K, edge=SEAL, lw=3.2, alpha=pa)
        c.drawRect(rect(l3 + 48, t3 + 60, l3 + 72, t3 + 84), fill(SEAL, pa))
        draw_text(c, L["conflict"], 48 * k, l3 + 92, t3 + 72, weight=640, color=SEAL, alpha=pa, align=0)
        y = t3 + 214 + (1 - pr) * 10
        size = 38 * k
        wa, wb = text_w(L["conflict_a"], size, 560) + 44, text_w(L["conflict_b"], size, 560) + 44
        fit = min(1.0, (r3 - l3 - 96 - 84) / (wa + wb))
        size, wa, wb = size * fit, wa * fit, wb * fit
        ui.tag(c, TH, L["conflict_a"], l3 + 48, y, size=size, fill_="well", color="ink", weight=560,
               radius=ui.SMALL * K, pad=22 * fit, h=76, alpha=pa)
        x = l3 + 48 + wa + 42
        pen = stroke(SEAL, 5.0, pa, cap="square")          # not equal
        c.drawLine(x - 17, y - 9, x + 17, y - 9, pen)
        c.drawLine(x - 17, y + 9, x + 17, y + 9, pen)
        c.drawLine(x - 10, y + 22, x + 10, y - 22, pen)
        ui.tag(c, TH, L["conflict_b"], x + 42, y, size=size, fill_="selected", color="ink", weight=560,
               radius=ui.SMALL * K, pad=22 * fit, h=76, alpha=pa)
    hl = L["gather"] if rate == 1.0 else [(g[0], 0.0) for g in L["gather"]]
    Headline(hl, 92 * k, 150).draw(c, b)


# ---------------------------------------------------------------- the one question
TASK = (232.0, 644.0, 1688.0, 812.0)
BTN = (1546.0, 728.0)
BTN_SIZE = 112.0
EV_Y = 906.0
EV_STEP = 76.0
# The second framing: a hard cut closer to the row and its button (z = 1).
ZOOM_B = 1.22
PIVOT = (W / 2, 728.0)
SHIFT_B = (0.0, -96.0)


def lay(x, y, z=0.0):
    """A point of the ask layout in framing z (0 wide, 1 close)."""
    k = 1 + (ZOOM_B - 1) * z
    return PIVOT[0] + (x - PIVOT[0]) * k + SHIFT_B[0] * z, PIVOT[1] + (y - PIVOT[1]) * k + SHIFT_B[1] * z


def zoom(z):
    return 1 + (ZOOM_B - 1) * z


def _push(c, z):
    k = zoom(z)
    c.translate(PIVOT[0] + SHIFT_B[0] * z, PIVOT[1] + SHIFT_B[1] * z)
    c.scale(k, k)
    c.translate(-PIVOT[0], -PIVOT[1])


def evidence_x(i):
    return W / 2 - 3.5 * EV_STEP + i * EV_STEP + 120


def task_row(c, L, alpha=1.0, press=0.0, hover=0.0, glyph=1.0, button=1.0, bar=1.0, dy=0.0, z=0.0):
    """A to-do row of the app: checkbox, source mark, the task, and the seal dispatch button."""
    if alpha <= 0:
        return
    k = L["k"]
    c.save()
    _push(c, z)
    l, t, r, b = TASK
    t, b = t + dy, b + dy
    ui.surface(c, TH, l, t, r, b, fill_="well", radius=8 * K, lw=ui.RULE * K, alpha=alpha)
    if bar > 0:
        c.drawRect(rect(l, t + 26, l + 3 * K, b - 26), fill(TH["accent"], alpha * bar))
    cy = (t + b) / 2
    c.save()
    c.translate(l + 74, cy)
    c.scale(K, K)
    ui.checkbox(c, TH, 0, 0, 18, alpha)
    c.restore()
    mark.draw_mark(c, l + 124, cy - 34, 68, alpha)
    title = L["task"]
    size = fit_size(title, 40 * k, 950)
    draw_text(c, title, size, l + 222, cy - 26, weight=620, alpha=alpha, align=0)
    x = l + 222
    ui.glyph(c, "calendar", x + 16, cy + 36, 32, TH["secondary"], alpha)
    draw_text(c, L["task_due"], 28, x + 42, cy + 36, weight=500, color=TH["secondary"], alpha=alpha, align=0)
    x += 42 + text_w(L["task_due"], 28, 500) + 34
    ui.glyph(c, "people", x + 16, cy + 36, 32, TH["secondary"], alpha)
    draw_text(c, L["task_to"], 28, x + 42, cy + 36, weight=500, color=TH["secondary"], alpha=alpha, align=0)
    if button > 0:
        bx, by = BTN[0], BTN[1] + dy
        if hover > 0:
            hs = BTN_SIZE / 2 + 9
            c.drawRRect(rrect(bx - hs, by - hs, bx + hs, by + hs, 7 * K + 6), stroke(TH["ink"], 1.5 * K, alpha * hover))
        ui.plane_button(c, TH, bx, by, size=BTN_SIZE, press=press, alpha=alpha * button, glyph_alpha=glyph)
    ui.glyph(c, "more", r - 52, cy, 40, TH["secondary"], alpha)
    c.restore()


def evidence(c, L, alpha=1.0, upto=8, dy=0.0, skip=(), z=0.0, lit=-1):
    if alpha <= 0:
        return
    c.save()
    _push(c, z)
    s = L["evidence"]
    draw_text(c, s, 28, evidence_x(0) - 60, EV_Y + dy, weight=520, color=TH["secondary"], alpha=alpha, align=1)
    for i, key in enumerate(so.ORDER[:upto]):
        if key in skip:
            continue
        up = 10.0 if i == lit else 0.0
        so.icon(c, key, evidence_x(i), EV_Y + dy - up, 52 * (1.12 if i == lit else 1.0), alpha=alpha, mono=1.0)
    c.restore()


def ask_lines(c, L, b, alpha=1.0, a_b=0.0, b_b=0.75, z=0.0):
    k = L["k"]
    pr, pa = pop(b, a_b, 9)
    draw_text(c, L["ask_a"], 52 * k, W / 2, mix(392, 232, z) + (1 - pr) * 12, weight=500, color=TH["secondary"],
              alpha=pa * alpha)
    pr, pa = pop(b, b_b, 9)
    size = fit_size(L["ask_b"], 78 * k, 1700, 640)
    draw_text(c, L["ask_b"], size, W / 2, mix(506, 346, z) + (1 - pr) * 14, weight=640, alpha=pa * alpha,
              blur=(1 - pr) * 4)


def identity(c, L, b, alpha=1.0, y=250.0, energy=0.52):
    """The mark and the name, as the product signs a message."""
    name = L["brand"]
    s = 72.0
    w = s + 22 + text_w(name, 46, 640)
    x = W / 2 - w / 2
    mark.draw_live(c, x, y - s / 2, s, 1.35 * b * BEAT * 2.0 + 1.0, energy, alpha)
    draw_text(c, name, 46, x + s + 22, y, weight=640, alpha=alpha, align=0)


def pointer_at(b, glide_b, arrive_b, z=0.0):
    gp = eio(clamp((b - glide_b) / (arrive_b - glide_b)))
    bx, by = lay(BTN[0], BTN[1], z)
    k = zoom(z)
    return mix(1480, bx + 10 * k, gp) + 60 * math.sin(gp * math.pi), mix(1130, by + 14 * k, gp), gp


def s_ask(c, b, L, glide_b=4.4, arrive_b=7.5, task_b=2.4, ev_b=3.1, short=False, z=0.0, off=0.0):
    """It does not guess. One line, one task, one button. z=1 is the closer framing the cut
    lands on for the press; off is how much of the scene had already played."""
    _ground(c)
    t = b + off
    f = beat_f(b)
    if z < 0.5:
        identity(c, L, t, 1.0 if off else land(b, nframes=8, amount=0.0)[1])
    if short:
        ask_lines(c, L, t, 1.0, 0.0, 0.25, z=z)
    else:
        ask_lines(c, L, t, z=z)
    pr, pa = pop(t, task_b, 10)
    x, y, gp = pointer_at(t, glide_b, arrive_b, z)
    kick = (1 - eo(clamp((f + 1) / 8), 3)) * (1.0 if off else 0.0)      # the punch-in settles
    if pa > 0:
        c.save()
        c.translate(W / 2, 640)
        c.scale(1 + 0.03 * kick, 1 + 0.03 * kick)
        c.translate(-W / 2, -640)
        task_row(c, L, alpha=pa, hover=clamp((gp - 0.92) / 0.08), dy=(1 - pr) * 22, z=z)
        c.restore()
    er, ea = pop(t, ev_b, 10)
    lit = int((t - 4.0) * 4) % 8 if (z > 0.5 and t >= 4.0 and not short) else -1
    evidence(c, L, alpha=ea, upto=int(clamp((t - ev_b) * 4 + 0.999, 0, 1) * 8), dy=(1 - er) * 10, z=z, lit=lit)
    if t >= glide_b:
        pointer(c, x, y, scale=3.0)
