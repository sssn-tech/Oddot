"""Eight fragments of one project, each in the medium of the app it lives in.

A picture in WeChat, a screen recording in WeCom, a nudge in Feishu, raw meeting audio in Zoom,
a deadline in Calendar, a pull request on GitHub, a note in Notion, a spreadsheet attached in
Gmail. Everything is vector, staged example content (not captures of those apps), printed in
the film's four inks on paper.

The two phone layouts at the top are the story's subject: the old flow and the new design on
the whiteboard. The sketch, the recording and the two finished demos all draw from them.
"""
import math

import numpy as np

import sources as so
import ui
import voice
from core import (DAY, MONO, PAPER, SEAL, T1, T2, T3, T4, clamp, draw_text, fill, lerp_rgb, mix,
                  poly_path, pop, rect, rrect, settle, stroke, text_w)

SURF = DAY["surface"]
FIELD = DAY["field"]
WELL = DAY["well"]
RULE = DAY["rule"]
TONE = dict(wechat=T1, calendar=T3, wecom=T4, github=T2, zoom=T3, gmail=T1, feishu=T2, notion=T4)
DARK = {k: v in (T3, T4) for k, v in TONE.items()}


# ---------------------------------------------------------------- the two designs
def phone_new(c, x, y, w, h, *, a=1.0, ink=T4, soft=T1, mid=T2, paper=SURF, accent=T3, k=1.0,
              tap=None, frame=True, edge=RULE, build=1.0):
    """The new design from the whiteboard: one result card first, two shortcuts, one action.
    build 0..1 assembles it block by block."""
    if a <= 0:
        return
    r = w * 0.085
    if frame:
        c.drawRRect(rrect(x, y, x + w, y + h, r), fill(paper, a))
        c.drawRRect(rrect(x + 1, y + 1, x + w - 1, y + h - 1, r - 1), stroke(edge, max(1.2, w * 0.008), a))
    c.drawRRect(rrect(x + w * 0.40, y + h * 0.028, x + w * 0.60, y + h * 0.042, h * 0.007), fill(mid, a))

    def blk(i, n=5):
        return clamp(build * n - i)

    b = blk(0)
    if b > 0:       # the result card
        c.drawRRect(rrect(x + w * 0.08, y + h * 0.085, x + w * 0.92, y + h * (0.085 + 0.315 * b), w * 0.05),
                    fill(ink, a))
        if b > 0.8:
            c.drawRRect(rrect(x + w * 0.15, y + h * 0.135, x + w * 0.52, y + h * 0.158, h * 0.008), fill(mid, a))
            c.drawRRect(rrect(x + w * 0.15, y + h * 0.205, x + w * 0.70, y + h * 0.270, h * 0.012), fill(paper, a))
            c.drawRRect(rrect(x + w * 0.15, y + h * 0.315, x + w * 0.44, y + h * 0.340, h * 0.008), fill(accent, a))
    for j, (l_, r_) in enumerate(((0.08, 0.48), (0.52, 0.92))):
        b = blk(1 + j)
        if b > 0:
            c.drawRRect(rrect(x + w * l_, y + h * 0.435, x + w * r_, y + h * (0.435 + 0.175 * b), w * 0.04),
                        fill(soft, a))
            if b > 0.8:
                c.drawRRect(rrect(x + w * (l_ + 0.05), y + h * 0.470, x + w * (l_ + 0.17), y + h * 0.520, w * 0.02),
                            fill(accent, a))
                c.drawRRect(rrect(x + w * (l_ + 0.05), y + h * 0.560, x + w * (r_ - 0.07), y + h * 0.580, h * 0.007),
                            fill(mid, a))
    b = blk(3)
    if b > 0:
        for j in range(2):
            yy = y + h * (0.665 + 0.075 * j)
            c.drawRRect(rrect(x + w * 0.08, yy, x + w * (0.08 + 0.84 * b), yy + h * 0.048, w * 0.02),
                        fill(WELL if paper == SURF else lerp_rgb(paper, soft, 0.5), a))
            c.drawRRect(rrect(x + w * 0.13, yy + h * 0.017, x + w * (0.13 + (0.44 - 0.1 * j) * b), yy + h * 0.031,
                              h * 0.006), fill(mid, a))
    b = blk(4)
    if b > 0:
        hot = 1.0 if tap == "cta" else 0.0
        c.drawRRect(rrect(x + w * 0.08, y + h * 0.855, x + w * (0.08 + 0.84 * b), y + h * 0.935, w * 0.035),
                    fill(lerp_rgb(accent, ink, hot), a))
        if b > 0.8:
            c.drawRRect(rrect(x + w * 0.38, y + h * 0.887, x + w * 0.62, y + h * 0.903, h * 0.007), fill(paper, a))


def phone_old(c, x, y, w, h, *, a=1.0, ink=T4, soft=T1, mid=T2, paper=SURF, accent=T3, rows=5,
              tap=None, frame=True, edge=RULE, build=1.0, summary=False):
    """The old flow: a title, a list of steps, a tab bar. rows=4 with a summary line is the
    careful update of it."""
    if a <= 0:
        return
    r = w * 0.085
    if frame:
        c.drawRRect(rrect(x, y, x + w, y + h, r), fill(paper, a))
        c.drawRRect(rrect(x + 1, y + 1, x + w - 1, y + h - 1, r - 1), stroke(edge, max(1.2, w * 0.008), a))
    c.drawRRect(rrect(x + w * 0.40, y + h * 0.028, x + w * 0.60, y + h * 0.042, h * 0.007), fill(mid, a))
    n = rows + 2
    if clamp(build * n) > 0:
        c.drawRRect(rrect(x + w * 0.08, y + h * 0.075, x + w * 0.46, y + h * 0.105, h * 0.01), fill(ink, a))
    top = 0.135
    if summary and clamp(build * n - 0.5) > 0:
        c.drawRRect(rrect(x + w * 0.08, y + h * 0.135, x + w * 0.92, y + h * 0.235, w * 0.035), fill(soft, a))
        c.drawRRect(rrect(x + w * 0.13, y + h * 0.165, x + w * 0.52, y + h * 0.185, h * 0.007), fill(ink, a))
        c.drawRRect(rrect(x + w * 0.13, y + h * 0.198, x + w * 0.38, y + h * 0.213, h * 0.006), fill(accent, a))
        top = 0.26
    span = (0.865 - top) / rows
    for i in range(rows):
        b = clamp(build * n - 1 - i)
        if b <= 0:
            continue
        yy = y + h * (top + span * i)
        hh = h * span * 0.82
        hot = tap == i
        c.drawRRect(rrect(x + w * 0.08, yy, x + w * (0.08 + 0.84 * b), yy + hh, w * 0.03),
                    fill(soft if hot else (WELL if paper == SURF else lerp_rgb(paper, soft, 0.45)), a))
        if b > 0.8:
            c.drawRRect(rrect(x + w * 0.12, yy + hh * 0.22, x + w * 0.12 + hh * 0.56, yy + hh * 0.78, w * 0.018),
                        fill(accent if hot else mid, a))
            c.drawRRect(rrect(x + w * 0.30, yy + hh * 0.28, x + w * (0.70 - 0.06 * (i % 3)), yy + hh * 0.44,
                              h * 0.006), fill(ink, a))
            c.drawRRect(rrect(x + w * 0.30, yy + hh * 0.58, x + w * (0.56 + 0.05 * (i % 2)), yy + hh * 0.70,
                              h * 0.005), fill(mid, a))
    if clamp(build * n - rows - 1) > 0:
        for j in range(4):
            cx_ = x + w * (0.2 + 0.2 * j)
            c.drawRRect(rrect(cx_ - w * 0.035, y + h * 0.905, cx_ + w * 0.035, y + h * 0.945, w * 0.012),
                        fill(ink if j == 0 else mid, a))


def sketch(c, x, y, w, h, *, a=1.0, ink=T4, draw=1.0, mark=SEAL, question=1.0):
    """The new design as it stands on the whiteboard: marker strokes, slightly off square."""
    if a <= 0:
        return
    pen = stroke(ink, max(2.0, w * 0.014), a, cap="round")
    rng = np.random.default_rng(4)

    def box_(l, t, r, b, i):
        if draw * 6 < i:
            return
        j = lambda: float(rng.uniform(-0.008, 0.008)) * w
        pts = [(x + w * l + j(), y + h * t + j()), (x + w * r + j(), y + h * t + j()),
               (x + w * r + j(), y + h * b + j()), (x + w * l + j(), y + h * b + j())]
        p = poly_path(pts)
        c.drawPath(p, pen)

    box_(0.0, 0.0, 1.0, 1.0, 0)            # the phone
    box_(0.09, 0.08, 0.91, 0.40, 1)        # result first
    box_(0.09, 0.44, 0.47, 0.61, 2)
    box_(0.53, 0.44, 0.91, 0.61, 3)
    box_(0.09, 0.86, 0.91, 0.94, 4)
    if draw * 6 >= 2:
        for i in range(3):                 # a scribble for the headline number
            yy = y + h * (0.17 + 0.065 * i)
            c.drawLine(x + w * 0.17, yy, x + w * (0.72 - 0.16 * i), yy + h * 0.006, pen)
    if draw * 6 >= 5:
        for j in range(2):
            yy = y + h * (0.68 + 0.075 * j)
            c.drawLine(x + w * 0.10, yy, x + w * (0.78 - 0.2 * j), yy, pen)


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
def f_wechat(c, L, box, p, a=1.0):
    s, ox, oy = _fit(box, 900, 640, top=box_top(box))
    c.save()
    c.translate(ox, oy)
    c.scale(s, s)
    name, ini, msg = L["f_img"]
    pr, al = pop(p, 0.0, 9)
    _avatar(c, 112, 60, 76, ini, T3, al * a)
    draw_text(c, name, 30, 170, 34, weight=520, color=T3, alpha=al * a, align=0)
    # the photo: a whiteboard, the new design drawn on it
    c.save()
    c.translate(170, 72)
    c.scale(0.94 + 0.06 * pr, 0.94 + 0.06 * pr)
    c.drawRRect(rrect(0, 0, 560, 420, 26), fill(SURF, al * a))
    c.drawRRect(rrect(1.5, 1.5, 558.5, 418.5, 24.5), stroke(RULE, 3.0, al * a))
    c.drawRRect(rrect(26, 24, 534, 396, 10), stroke(T2, 2.4, 0.55 * al * a))
    sketch(c, 192, 44, 176, 330, a=al * a, draw=clamp(p * 2.2 + 0.25))
    na = al * a * clamp(p * 2 - 0.4)
    draw_text(c, L["f_img_note"], 27, 392, 110, weight=560, color=T3, alpha=na, align=0)
    c.drawLine(388, 124, 374, 150, stroke(T3, 3.0, na, cap="round"))
    c.drawLine(56, 330, 150, 330, stroke(T2, 3.0, 0.7 * al * a, cap="round"))
    c.drawLine(56, 350, 122, 350, stroke(T2, 3.0, 0.7 * al * a, cap="round"))
    ui.tag(c, DAY, L["f_img_badge"], 536, 34, size=20, fill_=T4, color=PAPER, alpha=al * a, align=1.0,
           radius=6)
    c.restore()
    tr, ta = pop(p, 0.75, 9)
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
