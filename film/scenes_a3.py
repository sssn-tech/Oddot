"""Act three: everything is drawn through one lens, and then the product asks one question.

Eight clues pass through the dreaming lens and come out printed in one ink, aligned on a grid
of paper gutters: the project, the countdown to its review, and the one thing still open.
The product does not guess. It asks, and offers a single task with the seal paper-plane
button of a to-do row. The screens are staged in the redesigned app's print grammar.
"""
import math

import skia

import mark
import nature as na
import sources as so
import ui
from core import (BEAT, DAY, MONO, PAPER, SEAL, T4, W, Headline, baseline_for, beat_f, clamp, draw_text,
                  eio, eo, fill, fit_size, land, lerp_rgb, mix, pointer, pop, rect, rrect, stroke, text, text_w,
                  tick)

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
# The scope of the task, as a select control: what was asked, preset to the default answer.
CHIP = (1194.0, 694.0, 1466.0, 762.0)
MENU = (1118.0, 778.0, 1586.0, 1042.0)
MENU_ROW = 82.0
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


def scope_chip(c, L, alpha=1.0, dy=0.0, open_=0.0, flash=0.0):
    """The select control on the row: the default answer, its tag, a chevron. open_ 0..1 is
    the menu opening (the control looks pressed in); flash rings it once when the choice is
    confirmed."""
    if alpha <= 0:
        return
    l, t, r, b = CHIP
    t, b = t + dy, b + dy
    cy = (t + b) / 2
    ui.surface(c, TH, l, t, r, b, fill_="selected" if open_ > 0.5 else "field", radius=ui.SMALL * K,
               edge="outline", lw=mix(ui.RULE * K, 2.6, open_), alpha=alpha)
    if flash > 0:
        g = 1 - flash
        c.drawRRect(rrect(l - 4 - 10 * g, t - 4 - 10 * g, r + 4 + 10 * g, b + 4 + 10 * g, ui.SMALL * K + 4 + 10 * g),
                    stroke(TH["ink"], 2.6, alpha * flash))
    size = 34.0
    draw_text(c, L["scope"], size, l + 24, cy, weight=640, alpha=alpha, align=0)
    x = l + 24 + text_w(L["scope"], size, 640) + 14
    ui.tag(c, TH, L["scope_tag"], x, cy, size=21, fill_="well", color="secondary", weight=560, radius=4 * K,
           pad=10, h=34, alpha=alpha)
    c.save()
    c.translate(r - 32, cy + 2)
    c.scale(1.0, 1.0 - 2.0 * open_)                       # the chevron turns over as it opens
    ui.glyph(c, "chevron", 0, 0, 30, TH["secondary"], alpha)
    c.restore()


def menu_row_y(i):
    return MENU[1] + 12 + MENU_ROW * (i + 0.5)


def scope_menu(c, L, alpha=1.0, hover=-1, chosen=0, grow=1.0):
    """The open menu under the control: three answers, the default ticked."""
    if alpha <= 0:
        return
    l, t, r, b = MENU
    k = 0.94 + 0.06 * grow
    c.save()
    c.translate((l + r) / 2, t)
    c.scale(k, k)
    c.translate(-(l + r) / 2, -t)
    sh = fill(T4, 0.16 * alpha)
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18.0))
    c.drawRRect(rrect(l + 6, t + 14, r - 6, b + 10, ui.PANE * K), sh)
    ui.surface(c, TH, l, t, r, b, fill_="surface", radius=ui.PANE * K, edge="outline", lw=ui.RULE * K,
               alpha=alpha)
    for i, (head, sub) in enumerate(L["scope_opts"]):
        y = menu_row_y(i)
        if i == hover:
            c.drawRRect(rrect(l + 10, y - MENU_ROW / 2 + 4, r - 10, y + MENU_ROW / 2 - 4, ui.SMALL * K),
                        fill(TH["selected"], alpha))
        if i == chosen:
            tick(c, l + 44, y, 10.5, TH["ink"], alpha, width=4.0)
        draw_text(c, head, 34, l + 78, y - 13, weight=640, alpha=alpha, align=0)
        draw_text(c, sub, 24, l + 78, y + 23, weight=500, color=TH["secondary"], alpha=alpha, align=0)
        if i == 0:
            ui.tag(c, TH, L["scope_tag"], r - 30, y - 13, size=20, fill_="well", color="secondary", weight=560,
                   radius=4 * K, pad=9, h=32, alpha=alpha, align=1.0)
        if i < len(L["scope_opts"]) - 1:
            c.drawRect(rect(l + 78, y + MENU_ROW / 2, r - 24, y + MENU_ROW / 2 + ui.RULE * K), fill(TH["rule"], alpha))
    c.restore()


def task_row(c, L, alpha=1.0, press=0.0, hover=0.0, glyph=1.0, button=1.0, bar=1.0, dy=0.0, z=0.0,
             chip_open=0.0, chip_flash=0.0):
    """A to-do row of the app: checkbox, source mark, the task, its scope, and the seal
    dispatch button."""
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
    size = fit_size(title, 40 * k, CHIP[0] - 40 - (l + 222))
    draw_text(c, title, size, l + 222, cy - 26, weight=620, alpha=alpha, align=0)
    x = l + 222
    ui.glyph(c, "calendar", x + 16, cy + 36, 32, TH["secondary"], alpha)
    draw_text(c, L["task_due"], 28, x + 42, cy + 36, weight=500, color=TH["secondary"], alpha=alpha, align=0)
    x += 42 + text_w(L["task_due"], 28, 500) + 34
    ui.glyph(c, "people", x + 16, cy + 36, 32, TH["secondary"], alpha)
    draw_text(c, L["task_to"], 28, x + 42, cy + 36, weight=500, color=TH["secondary"], alpha=alpha, align=0)
    scope_chip(c, L, alpha, dy=dy, open_=chip_open, flash=chip_flash)
    if button > 0:
        bx, by = BTN[0], BTN[1] + dy
        if hover > 0:
            hs = BTN_SIZE / 2 + 9
            c.drawRRect(rrect(bx - hs, by - hs, bx + hs, by + hs, 7 * K + 6), stroke(TH["ink"], 1.5 * K, alpha * hover))
        ui.plane_button(c, TH, bx, by, size=BTN_SIZE, press=press, alpha=alpha * button, glyph_alpha=glyph)
    ui.glyph(c, "more", r - 52, cy, 40, TH["secondary"], alpha)
    c.restore()


def evidence(c, L, alpha=1.0, upto=8, dy=0.0, skip=(), z=0.0, t=None):
    """The eight sources the task rests on. t (beats since the row began to fill) lets each
    one drop into its place with a small squash and a settle, a quarter beat apart."""
    if alpha <= 0:
        return
    c.save()
    _push(c, z)
    s = L["evidence"]
    draw_text(c, s, 28, evidence_x(0) - 60, EV_Y + dy, weight=520, color=TH["secondary"], alpha=alpha, align=1)
    for i, key in enumerate(so.ORDER[:upto]):
        if key in skip:
            continue
        x, y, sx, sy, rot, a = evidence_x(i), EV_Y + dy, 1.0, 1.0, 0.0, alpha
        if t is not None:
            f = beat_f(t - 0.125 * i)
            if f < 0:
                continue
            u = clamp(f / 9)                       # falls in from above, turning a little
            y -= 46 * (1 - eo(u, 2.2)) ** 1.6
            rot = (-14 if i % 2 else 12) * (1 - eo(u, 3))
            a *= clamp(f / 3)
            g = f - 9                              # lands: squash, then a damped settle
            if g >= 0:
                w = math.exp(-g / 5.5) * math.cos(g * 0.55)
                sx, sy = 1 + 0.16 * w, 1 - 0.16 * w
        c.save()
        c.translate(x, y + 26 * (1 - sy))
        c.rotate(rot)
        c.scale(sx, sy)
        so.icon(c, key, 0.0, 0.0, 52, alpha=a, mono=1.0)
        c.restore()
    c.restore()


def ask_lines(c, L, b, alpha=1.0, a_b=0.0, b_b=0.75, z=0.0, hot_b=0.3):
    """What it heard, with the hesitation itself in seal red and underlined; then the question."""
    k = L["k"]
    pr, pa = pop(b, a_b, 9)
    s, hot = L["ask_a"], L["ask_hot"]
    size = 56 * k
    cy = mix(392, 232, z) + (1 - pr) * 12
    if pa * alpha > 0:
        plain, bold = text(s, size, 500), text(s, size, 640)        # CJK advances do not change with weight
        i0 = s.index(hot)
        i1 = i0 + len(hot)
        l_, _, r_, _ = plain.ink
        ox, oy = W / 2 - (l_ + r_) / 2, baseline_for(cy, size)
        c.save()
        c.translate(ox, oy)
        a = pa * alpha
        c.drawPath(plain.path(0, i0), fill(TH["secondary"], a))
        c.drawPath(plain.path(i1), fill(TH["secondary"], a))
        h = eo(clamp(beat_f(b - hot_b) / 10), 3)
        c.drawPath(bold.path(i0, i1), fill(lerp_rgb(TH["secondary"], SEAL, h), a))
        if h > 0:
            x0, _, x1, y1 = bold.span(i0, i1)
            c.drawRect(rect(x0, y1 + 10, x0 + (x1 - x0) * h, y1 + 16), fill(SEAL, a))
        c.restore()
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


# The hand at work, in beats of the ask: onto the control, open it, look at A and at B, keep
# the default, then to the button. (beat, x, y) in the wide layout; it moves between keys.
CHIP_AT = ((CHIP[0] + CHIP[2]) / 2 + 8, (CHIP[1] + CHIP[3]) / 2 + 10)
POINT = [(2.85, 1500.0, 1150.0), (3.80, *CHIP_AT), (4.40, *CHIP_AT),
         (4.62, 1300.0, menu_row_y(1) + 8), (4.86, 1300.0, menu_row_y(1) + 8),
         (5.06, 1316.0, menu_row_y(2) + 8), (5.24, 1316.0, menu_row_y(2) + 8),
         (5.46, 1290.0, menu_row_y(0) + 8), (5.90, 1290.0, menu_row_y(0) + 8),
         (7.05, BTN[0] + 10, BTN[1] + 14)]
OPEN_AT, KEEP_AT = 4.12, 5.62            # the two clicks: open the menu; keep the default


def hand_at(t, z=0.0):
    """(x, y, press) of the pointer at beat t of the ask, on stage in framing z."""
    if t <= POINT[0][0]:
        x, y = POINT[0][1:]
    elif t >= POINT[-1][0]:
        x, y = POINT[-1][1:]
    else:
        for (t0, x0, y0), (t1, x1, y1) in zip(POINT[:-1], POINT[1:]):
            if t0 <= t < t1:
                u = eio((t - t0) / (t1 - t0))
                arc = 34 * math.sin(math.pi * u) if math.hypot(x1 - x0, y1 - y0) > 300 else 0.0
                x, y = mix(x0, x1, u) + arc, mix(y0, y1, u)
                break
    press = 0.0
    for at in (OPEN_AT, KEEP_AT):
        f = beat_f(t - at)
        if -3 < f < 6:
            press = max(press, clamp(1 - abs(f) / 4))
    sx, sy = lay(x, y, z)
    return sx, sy, press


def s_ask(c, b, L, task_b=2.0, ev_b=2.6, short=False, z=0.0, off=0.0, **_):
    """It does not guess. What it heard, the question, one task with its scope preset to the
    default answer (both), and the menu that lets you settle it otherwise. z=1 is the closer
    framing the cut lands on; off is how much of the scene had already played."""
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
    x, y, press = hand_at(t, z)
    kick = (1 - eo(clamp((f + 1) / 8), 3)) * (1.0 if off else 0.0)      # the punch-in settles
    fo = beat_f(t - OPEN_AT)
    fk = beat_f(t - KEEP_AT)
    open_ = eo(clamp((fo + 1) / 7), 3) if fo >= -1 and fk < 0 else 0.0
    shut = 1 - eo(clamp(fk / 6), 3) if fk >= 0 else 1.0
    flash = clamp(1 - fk / 16) if 0 <= fk < 16 else 0.0
    gb = (t - POINT[-2][0]) / (POINT[-1][0] - POINT[-2][0])
    on_btn = clamp((gb - 0.92) / 0.08) if t > POINT[-2][0] else 0.0
    er, ea = pop(t, ev_b, 10)
    if pa > 0:
        c.save()
        c.translate(W / 2, 640)
        c.scale(1 + 0.03 * kick, 1 + 0.03 * kick)
        c.translate(-W / 2, -640)
        task_row(c, L, alpha=pa, hover=on_btn, dy=(1 - pr) * 22, z=z, chip_open=open_ * shut, chip_flash=flash)
        c.restore()
    evidence(c, L, alpha=ea, z=z, t=t - ev_b)
    if fo >= -1 and shut > 0:
        _, hy = lay(0, menu_row_y(0), z)
        rows = [abs(y - lay(0, menu_row_y(i) + 8, z)[1]) for i in range(3)]
        hover = min(range(3), key=lambda i: rows[i]) if t > POINT[2][0] + 0.12 else -1
        c.save()
        _push(c, z)
        scope_menu(c, L, alpha=clamp((fo + 1) / 3) * shut, hover=hover, chosen=0, grow=open_ * shut)
        c.restore()
    if t >= POINT[0][0]:
        pointer(c, x, y, scale=3.0, press=press)
