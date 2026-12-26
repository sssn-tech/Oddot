"""Six fragments of one project, each in the medium of the app it lives in.

Everything is drawn as vectors in a 1040 x 560 design box centred on the origin, so the same
fragment can be a full shot, a macro crop or a small card. These are staged examples of what
sits in each connected app, not captures of those apps.
"""
import math

import numpy as np
import skia

from core import (CYAN, GREY, ICE, MONO, PERI, PINK, RAISED, SKY, VIOLET, WHITE, clamp, draw_text,
                  fill, lerp_rgb, panel, pop, rect, rrect, settle, stroke, text, baseline_for)

DIM = (168, 168, 174)
INK = (22, 22, 24)
TEAL = (46, 220, 196)


def _grow(c, p, x, y, k=0.14):
    """Scale about (x, y) while an element settles in."""
    s = 1 - k * (1 - p)
    c.translate(x, y)
    c.scale(s, s)
    c.translate(-x, -y)


def _token(c, s, token, size, x, y, rgb, a, weight=560, font=None):
    """Tint one word of an already drawn, left-aligned line."""
    i = s.find(token)
    if a <= 0 or i < 0:
        return
    t = text(s, size, weight, None, font)
    p = fill(rgb, a)
    c.save()
    c.translate(x - t.ink[0], baseline_for(y, size))
    c.drawPath(t.path(i, i + len(token)), p)
    c.restore()


# ------------------------------------------------------------------ Feishu: group chat
def chat(c, L, p, a=1.0, hi=0.0):
    rows = L["f_chat"]
    size = L["f_size"]
    bh = size * 2.05
    widths = [text(m, size, 500).ink[2] - text(m, size, 500).ink[0] + size * 1.5
              for _, _, _, m in rows]
    x0 = -(max(widths) + 96) / 2          # centre the block on its widest bubble
    for i, (name, ini, rgb, msg) in enumerate(rows):
        pr, al = pop(p, 0.5 * i, 10)
        if al <= 0:
            continue
        y = -168 + i * 172
        bx = x0 + 96
        c.save()
        _grow(c, pr, bx, y)
        c.drawCircle(x0 + 34, y, 34, fill(lerp_rgb(rgb, (20, 20, 22), 0.35), al * a))
        draw_text(c, ini, 30, x0 + 34, y, weight=600, alpha=al * a)
        draw_text(c, name, 25, bx + 18, y - bh / 2 - 24, weight=500, color=GREY, alpha=al * a,
                  align=0)
        c.drawRRect(rrect(bx, y - bh / 2, bx + widths[i], y + bh / 2, bh * 0.34),
                    fill(RAISED, al * a))
        draw_text(c, msg, size, bx + size * 0.75, y, weight=500, alpha=al * a, align=0)
        if i == 0:
            _token(c, msg, L["f_chat_key"], size, bx + size * 0.75, y, CYAN, hi * al * a, 500)
        c.restore()


# ------------------------------------------------------------------ Zoom: raw meeting audio
N_BARS = 64
_I = np.arange(N_BARS)


def _envelope():
    e = np.full(N_BARS, 0.07)
    a = (_I >= 2) & (_I <= 19)
    e[a] = 0.50 + 0.36 * np.abs(np.sin(_I[a] * 0.83 + 0.4)) * (0.6 + 0.4 * np.sin(_I[a] * 0.29))
    e[(_I >= 20) & (_I <= 26)] = 0.035            # the held breath
    b = (_I >= 27) & (_I <= 38)
    e[b] = 0.16 + 0.15 * np.abs(np.sin(_I[b] * 1.9))  # hesitant
    e[(_I >= 39) & (_I <= 41)] = 0.05
    f = (_I >= 42) & (_I <= 60)
    e[f] = 0.60 + 0.38 * np.abs(np.sin(_I[f] * 0.61 + 1.1))  # then sure of it
    return e


ENV = _envelope()
PAUSE = (20, 26)      # bar indices of the pause
FIRM = (42, 60)       # bar indices of the phrase that names the time


def bar_x(i, pitch=15.0):
    return (i - (N_BARS - 1) / 2) * pitch


def bar_rgb(i):
    u = i / (N_BARS - 1)
    return lerp_rgb(TEAL, SKY, u / 0.5) if u < 0.5 else lerp_rgb(SKY, VIOLET, (u - 0.5) / 0.5)


def waveform(c, p, a=1.0, *, heard=1.0, hmax=150.0, pitch=15.0, bw=9.0, live=1.0, y=0.0,
             skip=None, playhead=True):
    """Rounded bars like the product's own audio figure. heard (0..1) colours what was played."""
    if a <= 0:
        return
    edge = heard * (N_BARS - 1)
    for i in range(N_BARS):
        if skip and skip[0] <= i <= skip[1]:
            continue
        wob = 1 + live * 0.22 * math.sin(p * 9.0 + i * 1.7) * (ENV[i] > 0.1)
        h = max(bw / 2, hmax * ENV[i] * wob)
        x = bar_x(i, pitch)
        on = clamp(edge - i + 1)
        rgb = lerp_rgb((66, 74, 92), bar_rgb(i), on)
        c.drawRRect(rrect(x - bw / 2, y - h, x + bw / 2, y + h, bw / 2), fill(rgb, a))
    if playhead and 0 < heard < 1:
        x = bar_x(edge, pitch)
        c.drawRRect(rrect(x - 2, y - hmax - 22, x + 2, y + hmax + 22, 2), fill(WHITE, a))


def wave(c, L, p, a=1.0, hi=0.0):
    """A meeting tile row, a clock, and nothing but sound."""
    for i, (ini, rgb) in enumerate(L["f_people"]):
        pr, al = pop(p, 0.12 * i, 9)
        x = -470 + i * 108
        c.drawRRect(rrect(x, -262, x + 92, -196, 16), fill(RAISED, al * a))
        c.drawCircle(x + 46, -229, 21, fill(lerp_rgb(rgb, (20, 20, 22), 0.35), al * a))
        draw_text(c, ini, 20, x + 46, -229, weight=600, alpha=al * a)
        if i == 1:
            c.drawRRect(rrect(x, -262, x + 92, -196, 16), stroke(SKY, 3.0, al * a))
    c.drawCircle(296, -229, 8, fill((255, 69, 58), a * (0.45 + 0.55 * ((p % 1.0) < 0.5))))
    draw_text(c, "00:12:42", 30, 470, -229, weight=500, color=DIM, alpha=a, align=1, font=MONO)
    waveform(c, p, a, heard=clamp(0.10 + 0.38 * p), y=34)


# ------------------------------------------------------------------ Calendar: one hard slot
def cal(c, L, p, a=1.0, hi=0.0):
    cw, gap, x0 = 196.0, 8.0, -506.0
    for k in range(5):
        x = x0 + k * (cw + gap)
        on = k == 3
        draw_text(c, L["f_days"][k], 26, x + 14, -246, weight=500,
                  color=lerp_rgb(GREY, PERI, hi) if on else GREY, alpha=a, align=0)
        draw_text(c, str(21 + k), 44, x + 14, -198, weight=600, alpha=a, align=0)
        c.drawLine(x, -158, x + cw, -158, stroke((255, 255, 255), 1.5, 0.16 * a))
        for j in range(1, 5):
            c.drawLine(x, -158 + j * 104, x + cw, -158 + j * 104,
                       stroke((255, 255, 255), 1.0, 0.07 * a))
    blocks = [(0, -142, -44), (1, 62, 170), (2, -40, 34), (4, 128, 246), (0, 86, 148)]
    for n, (k, t0, t1) in enumerate(blocks):
        pr, al = pop(p, 0.1 * n, 9)
        x = x0 + k * (cw + gap)
        c.drawRRect(rrect(x + 4, t0, x + cw - 4, t1, 12), fill(RAISED, al * a))
        c.drawRRect(rrect(x + 18, t0 + 18, x + 18 + 96, t0 + 26, 4), fill((92, 92, 96), al * a))
    pr, al = pop(p, 0.75, 12)
    x = x0 + 3 * (cw + gap)
    c.save()
    _grow(c, settle(pr), x + cw / 2, 50, 0.2)
    c.drawRRect(rrect(x + 4, -6, x + cw - 4, 118, 14), fill(lerp_rgb(PERI, (20, 20, 40), 0.18), al * a))
    draw_text(c, "10:30", 40, x + 20, 28, weight=650, alpha=al * a, align=0)
    draw_text(c, L["f_event"], L["f_event_size"], x + 20, 82, weight=550, alpha=al * a, align=0)
    c.restore()


# ------------------------------------------------------------------ GitHub: a pull request
def pr(c, L, p, a=1.0, hi=0.0):
    panel(c, -500, -244, 500, 244, 28, alpha=a)
    b = (-456, -216, -346, -166)
    c.drawRRect(rrect(*b, 25), fill((35, 134, 54), a))
    draw_text(c, "Open", 26, (b[0] + b[2]) / 2, -191, weight=600, alpha=a)
    draw_text(c, L["f_pr_title"], 38, -326, -191, weight=600, alpha=a, align=0)
    _token(c, L["f_pr_title"], "#57", 38, -326, -191, VIOLET, hi * a, 600)
    draw_text(c, "feat/weekly-totals  →  main", 23, -456, -130, weight=400, color=GREY, alpha=a,
              align=0, font=MONO)
    c.drawRRect(rrect(-470, -92, 470, 214, 16), fill(INK, a))
    rows = [("@@ dashboard/totals.py", (121, 192, 255), None),
            ("- total = len(rows)", (255, 161, 152), (248, 81, 73)),
            ("+ total = sum(daily.values())", (126, 231, 135), (63, 185, 80)),
            ("+ peak  = max(daily.values())", (126, 231, 135), (63, 185, 80))]
    for i, (s, rgb, band) in enumerate(rows):
        f = (p - 0.25 * i) * 28.125
        if f < 0:
            continue
        y = -52 + i * 68
        u = clamp((f + 1) / 7)
        c.save()
        c.clipRect(rect(-470, y - 34, -470 + 940 * u, y + 34), True)
        if band:
            c.drawRect(rect(-470, y - 32, 470, y + 32), fill(band, 0.17 * a))
        draw_text(c, s, 30, -440, y, weight=400, color=rgb, alpha=a, align=0, font=MONO)
        c.restore()


# ------------------------------------------------------------------ Notion: a note
def note(c, L, p, a=1.0, hi=0.0):
    panel(c, -500, -244, 500, 244, 28, color=(30, 30, 31), alpha=a)
    doc = skia.Path()
    doc.addRRect(rrect(-452, -202, -414, -152, 7))
    c.drawPath(doc, stroke(ICE, 3.0, 0.9 * a))
    for j in range(3):
        c.drawLine(-442, -188 + j * 12, -424 if j < 2 else -432, -188 + j * 12,
                   stroke(ICE, 2.4, 0.8 * a))
    draw_text(c, L["f_note_title"], 44, -392, -177, weight=650, alpha=a, align=0)
    for i, s in enumerate(L["f_note"]):
        pr, al = pop(p, 0.25 + 0.25 * i, 9)
        y = -78 + i * 88
        c.drawRRect(rrect(-452, y - 17, -418, y + 17, 8), stroke(DIM, 2.4, 0.8 * al * a))
        draw_text(c, s, L["f_note_size"], -392, y, weight=450, alpha=al * a, align=0, dy=(1 - pr) * 8)
        if i == 1:
            _token(c, s, L["f_note_key"], L["f_note_size"], -392, y, ICE, hi * al * a, 450)
    c.drawRRect(rrect(-392, 190, -392 + 330, 202, 6), fill((70, 70, 74), 0.8 * a))


# ------------------------------------------------------------------ Gmail: an attachment
def mail(c, L, p, a=1.0, hi=0.0):
    panel(c, -500, -214, 500, 214, 28, alpha=a)
    c.drawCircle(-430, -128, 36, fill(lerp_rgb(PINK, (30, 20, 30), 0.4), a))
    draw_text(c, L["f_mail_ini"], 32, -430, -128, weight=600, alpha=a)
    draw_text(c, L["f_mail_from"], 32, -372, -146, weight=600, alpha=a, align=0)
    draw_text(c, "09:12", 26, 456, -146, weight=450, color=GREY, alpha=a, align=1)
    draw_text(c, L["f_mail_subject"], 40, -372, -92, weight=650, alpha=a, align=0)
    draw_text(c, L["f_mail_body"], 30, -372, -30, weight=400, color=GREY, alpha=a, align=0)
    pr, al = pop(p, 0.5, 11)
    c.save()
    _grow(c, settle(pr), -210, 96, 0.2)
    c.drawRRect(rrect(-372, 48, -30, 144, 20), fill(RAISED, al * a))
    c.drawRRect(rrect(-372, 48, -30, 144, 20), stroke((255, 255, 255), 1.4, 0.12 * al * a))
    f = skia.Path()
    f.moveTo(-346, 68); f.lineTo(-316, 68); f.lineTo(-302, 82); f.lineTo(-302, 124)
    f.lineTo(-346, 124); f.close()
    c.drawPath(f, fill((52, 168, 83), al * a))
    draw_text(c, "orders.csv", 32, -280, 84, weight=600, alpha=al * a, align=0)
    _token(c, "orders.csv", "orders.csv", 32, -280, 84, PINK, hi * al * a, 600)
    draw_text(c, "86 KB", 23, -280, 120, weight=450, color=GREY, alpha=al * a, align=0)
    c.restore()


DRAW = {"feishu": chat, "zoom": wave, "calendar": cal, "github": pr, "notion": note, "gmail": mail}
