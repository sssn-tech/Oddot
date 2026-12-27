"""Act two: the transcript says yes. The recording says something else.

The music is pulled out. Read as text, the sentence is an agreement. Read as sound, with its
1.8 second pause and its reluctant voice, and set against the whiteboard photo, it is an open
disagreement. The waveform is the envelope of the voice stem that is actually playing and
the playhead runs on that recording's clock.

The screens follow the redesigned app's print grammar (paper surfaces, hairline rules, the
register strip, the four-trace voice bar); they are staged, not captured.
"""
import math

import skia

import fragments as fr
import nature as na
import sources as so
import ui
import voice
from core import (BEAT, DAY, H, MONO, PAPER, SEAL, T4, W, Headline, beat_f, clamp, draw_text, eo,
                  fill, land, lerp_rgb, mix, pop, rect, rrect, settle, smooth, stroke, text_w)

K = 2.4                                    # px per point in these shots
CARD = (210.0, 236.0, 1710.0, 1004.0)
HEAD_Y = 150.0
TH = DAY


def _ground(c):
    c.clear(0xFF000000 | (PAPER[0] << 16) | (PAPER[1] << 8) | PAPER[2])


def _card(c, box, alpha=1.0, fill_="surface", focused=False):
    ui.surface(c, TH, *box, fill_=fill_, radius=ui.PANE * K, lw=ui.RULE * K, alpha=alpha,
               focused=focused)


def _avatar(c, x, y, s, ini, a, on=False):
    c.drawRRect(rrect(x - s / 2, y - s / 2, x + s / 2, y + s / 2, s * 0.24),
                fill(T4 if on else TH["selected"], a))
    draw_text(c, ini, s * 0.46, x, y, weight=600, color=PAPER if on else T4, alpha=a)


# ---------------------------------------------------------------- what the transcript says
def s_transcript(c, b, L, vb=0.0, short=False):
    """Read as text, the sentence is an agreement."""
    _ground(c)
    k = L["k"]
    sc, al = land(b, nframes=9, amount=0.035)
    l, t, r, bt = CARD
    c.save()
    c.translate(W / 2, (t + bt) / 2)
    c.scale(sc, sc)
    c.translate(-W / 2, -(t + bt) / 2)
    _card(c, CARD, al)
    ui.register(c, l + 44, t + 40, scale=K, alpha=al, grow=clamp(beat_f(b) / 10 + 0.2))
    so.icon(c, "zoom", l + 76, t + 106, 60, al)
    draw_text(c, L["t_title"], 40, l + 124, t + 104, weight=620, alpha=al, align=0)
    x = l + 124 + text_w(L["t_title"], 40, 620) + 22
    ui.tag(c, TH, L["t_kind"], x, t + 106, size=25, alpha=al, radius=4 * K, pad=14, h=44)
    c.drawRect(rect(l + 44, t + 156, r - 44, t + 156 + ui.RULE * K), fill(TH["rule"], al))
    rows = L["t_rows"]
    ys = (t + 250, t + 404, t + 566)
    for i, (name, ini, tc, line) in enumerate(rows):
        key = i == 1
        y = ys[i]
        a = al * (1.0 if key else 0.62)
        if key:
            ui.surface(c, TH, l + 32, y - 84, r - 32, y + 84, fill_="well", radius=ui.RADIUS * K,
                       lw=ui.RULE * K, alpha=al)
        _avatar(c, l + 92, y, 72 if key else 56, ini, a, on=key)
        draw_text(c, name, 27, l + 150, y - (36 if key else 26), weight=560, color=TH["secondary"], alpha=a, align=0)
        draw_text(c, tc, 22, l + 150 + text_w(name, 27, 560) + 18, y - (36 if key else 26) + 1, weight=400,
                  color=TH["caption"], alpha=a, align=0, font=MONO)
        size = 62 * k if key else 36 * k
        tw = text_w(line, size, 620 if key else 480)
        fit = min(1.0, (r - l - 230) / tw)
        draw_text(c, line, size * fit, l + 150, y + (20 if key else 16), weight=620 if key else 480,
                  color=TH["ink"] if key else TH["caption"], alpha=a, align=0)
    pr, pa = pop(b, 0.4 if short else 2.0, 10)
    if pa > 0:
        s = L["t_verdict"]
        w = text_w(s, 34, 600) + 110
        x1, y = r - 52, bt - 62 + (1 - pr) * 12
        ui.surface(c, TH, x1 - w, y - 34, x1, y + 34, fill_="field", radius=ui.SMALL * K, lw=ui.RULE * K,
                   alpha=pa)
        ui.check_disc(c, TH, x1 - w + 40, y, 19, alpha=pa, k=settle(pr))
        draw_text(c, s, 34, x1 - w + 74, y, weight=600, color=TH["jade"], alpha=pa, align=0)
    c.restore()
    hl = [(g[0], 0.0) for g in L["t_head"]] if short else L["t_head"]
    Headline(hl, 92 * k, HEAD_Y).draw(c, b)


# ---------------------------------------------------------------- what the recording says
WAVE_L, WAVE_R = 300.0, 1620.0
WAVE_Y = 634.0
HMAX = 116.0


def _bx(i, w_r=WAVE_R):
    return WAVE_L + (i + 0.5) * (w_r - WAVE_L) / voice.N


def voicebar(c, box, L, energy, phase, alpha=1.0, label=None, live=True):
    """The app's voice bar: a status tile, the word, four traces of the same wave."""
    l, t, r, bt = box
    ui.surface(c, TH, l, t, r, bt, fill_="field", radius=ui.RADIUS * K, edge="outline", lw=ui.RULE * K,
               alpha=alpha)
    cy = (t + bt) / 2
    s = (bt - t) * 0.50
    c.drawRRect(rrect(l + 32, cy - s / 2, l + 32 + s, cy + s / 2, ui.SMALL * K),
                fill(TH["selected"], alpha * (0.56 + 0.40 * clamp(energy))))
    ui.glyph(c, "wave", l + 32 + s / 2, cy, s * 0.62, SEAL if live else TH["accent"], alpha)
    label = label or L["listening"]
    draw_text(c, label, 30, l + 32 + s + 22, cy, weight=520, alpha=alpha, align=0)
    x0 = l + 32 + s + 22 + text_w(label, 30, 520) + 30
    na.waves(c, x0, cy - 52, r - 40 - x0, 104, phase, energy, TH, alpha=alpha)


def s_listen(c, b, L, vb=0.0, board_b=3.5, tone_b=2.2, short=False):
    """The same sentence as sound. vb: beats of the recording already played when this cut
    begins."""
    _ground(c)
    k = L["k"]
    lang = L["code"]
    v = voice.info(lang)
    sc, al = land(b, nframes=9, amount=0.035)
    now = (vb + b) * BEAT                              # seconds into the recording
    bp, ba = pop(b, board_b, 9)                        # the whiteboard arrives beside it
    split = smooth(bp) if ba > 0 else 0.0
    l, t, r, bt = CARD
    r1 = mix(r, 1218.0, split)
    w_r = mix(WAVE_R, 1150.0, split)
    _card(c, (l, t, r1, bt), al)
    ui.register(c, l + 44, t + 40, scale=K, alpha=al)
    lvl = voice.level(lang, now)
    na.emblem(c, l + 86, t + 104, 46, 2.0 + b * BEAT * 1.2, TH, energy=clamp(lvl * 1.6), alpha=al)
    title = f"{L['brand']} · {L['reading']}"
    draw_text(c, title, 40, l + 150, t + 104, weight=620, alpha=al, align=0)
    if split < 0.5:
        x = l + 150 + text_w(title, 40, 620) + 24
        so.icon(c, "zoom", x + 22, t + 106, 44, al * (1 - split * 2))
        draw_text(c, "00:12:42", 24, x + 54, t + 107, weight=400, color=TH["caption"], alpha=al * (1 - split * 2),
                  align=0, font=MONO)
    c.drawRect(rect(l + 44, t + 156, r1 - 44, t + 156 + ui.RULE * K), fill(TH["rule"], al))
    # ---- the recording itself: its envelope, bar by bar
    n = voice.N
    edge = clamp(now / v["span"]) * n
    p0, p1 = v["pause"][0] / v["span"] * n, v["pause"][1] / v["span"] * n
    bw = (w_r - WAVE_L) / n * 0.56

    def bx(i):
        return WAVE_L + (i + 0.5) * (w_r - WAVE_L) / n

    for i in range(n):
        e = float(v["env"][i])
        live = 1 + 0.18 * math.sin(b * 9.0 + i * 1.7) * (e > 0.1) * (abs(i - edge) < 3)
        hh = max(bw / 2, HMAX * e * live)
        on = clamp(edge - i + 0.5)
        ink = ui.heat(TH, e if e > 0.1 else 0.2)
        rgb = lerp_rgb(TH["selected"], ink if e > 0.1 else TH["celadon"], on)
        c.drawRRect(rrect(bx(i) - bw / 2, WAVE_Y - hh, bx(i) + bw / 2, WAVE_Y + hh, bw / 2), fill(rgb, al))
    if now < v["span"]:
        x = WAVE_L + edge * (w_r - WAVE_L) / n
        c.drawRect(rect(x - 2, WAVE_Y - HMAX - 34, x + 2, WAVE_Y + HMAX + 34), fill(SEAL, al))
        c.drawRect(rect(x - 8, WAVE_Y - HMAX - 46, x + 8, WAVE_Y - HMAX - 30), fill(SEAL, al))
    # ---- the pause, measured while it lasts
    if now > v["pause"][0]:
        heard = min(now, v["pause"][1]) - v["pause"][0]
        done = now >= v["pause"][1]
        x0 = WAVE_L + p0 * (w_r - WAVE_L) / n + 4
        x1 = WAVE_L + min(edge, p1) * (w_r - WAVE_L) / n - 4
        if x1 > x0 + 6:
            y = WAVE_Y + 84
            pen = stroke(SEAL, 4.0, al, cap="square")
            path = skia.Path()
            path.moveTo(x0, y - 16)
            path.lineTo(x0, y)
            path.lineTo(x1, y)
            path.lineTo(x1, y - 16)
            c.drawPath(path, pen)
            s = L["pause"].format(f"{heard:.1f}")
            lock = settle(clamp((now - v["pause"][1]) / 0.16)) if done else 0.0
            size = 38 * (1 + 0.10 * (1 - lock) * done)
            cx = max(x0 + 150, (x0 + WAVE_L + p1 * (w_r - WAVE_L) / n) / 2)
            ui.tag(c, TH, s, cx, y + 56, size=size, fill_="surface", color=SEAL, weight=640, align=0.5,
                   radius=ui.SMALL * K, pad=22, h=66, edge=SEAL, alpha=al)
    # ---- the tone of what follows
    tr, ta = pop(b, tone_b, 10)
    if ta > 0 and len(v["runs"]) > 2:
        a0 = v["runs"][2][0] / v["span"] * n
        a1 = v["runs"][-1][1] / v["span"] * n
        x0, x1 = WAVE_L + a0 * (w_r - WAVE_L) / n, WAVE_L + a1 * (w_r - WAVE_L) / n
        y = WAVE_Y - HMAX - 30
        c.drawRect(rect(x0, y, x0 + (x1 - x0) * eo(tr, 3), y + 4), fill(TH["ink"], ta * al))
        ui.tag(c, TH, L["tone"], (x0 + x1) / 2, y - 46 - (1 - tr) * 10, size=32, fill_="action", color="on_action",
               weight=600, align=0.5, radius=ui.SMALL * K, pad=20, h=60, alpha=ta * al)
    voicebar(c, (l + 36, bt - 124, r1 - 36, bt - 28), L, clamp(lvl * 1.8), 1.0 + (vb + b) * BEAT * 5.0, al)
    # ---- the second medium: the whiteboard photo, read at the same time
    if ba > 0:
        x0 = mix(W + 40, 1218.0 + ui.GUTTER * K, split)
        box = (x0, t, x0 + (r - 1218.0 - ui.GUTTER * K), bt)
        _card(c, box, ba)
        ui.register(c, box[0] + 40, t + 40, scale=K, alpha=ba)
        so.icon(c, "wechat", box[0] + 70, t + 106, 56, ba)
        draw_text(c, L["src"]["wechat"][0], 36, box[0] + 112, t + 104, weight=620, alpha=ba, align=0)
        c.drawRect(rect(box[0] + 40, t + 156, box[2] - 40, t + 156 + ui.RULE * K), fill(TH["rule"], ba))
        ui.surface(c, TH, box[0] + 40, t + 186, box[2] - 40, bt - 140, fill_="field", radius=ui.RADIUS * K,
                   lw=ui.RULE * K, alpha=ba)
        fr.sketch(c, (box[0] + box[2]) / 2 - 110, t + 216, 220, 392, a=ba, draw=clamp(beat_f(b - board_b) / 14))
        ui.tag(c, TH, L["whiteboard"], (box[0] + box[2]) / 2, bt - 78, size=28, fill_="selected", color="ink",
               weight=600, align=0.5, radius=ui.SMALL * K, pad=16, h=54, alpha=ba)
    hl = [(g[0], 0.0) for g in L["listen"]] if short else L["listen"]
    Headline(hl, 92 * k, HEAD_Y).draw(c, b)


# ---------------------------------------------------------------- what it meant
def s_truth(c, b, L, vb=0.0, chip_b=1.0):
    """The punch-in: a yes that is not sure, and two designs still on the table."""
    _ground(c)
    k = L["k"]
    lang = L["code"]
    now = (vb + b) * BEAT
    lvl = voice.level(lang, now)
    sc, al = land(b, nframes=8, amount=0.03)
    voicebar(c, (470, 236, 1450, 332), L, clamp(lvl * 1.8), 1.0 + (vb + b) * BEAT * 5.0, al,
             label=f"{L['raw']} · 00:12:42", live=False)
    hl = Headline(L["truth"], 156 * k, 548, weight=640)
    hl.draw(c, b, nframes=7, lift=14)
    pr, pa = pop(b, chip_b, 10)
    if pa > 0:
        s = L["unresolved"]
        w = text_w(s, 44, 620) + 110
        y = 760 + (1 - pr) * 14
        ui.surface(c, TH, W / 2 - w / 2, y - 46, W / 2 + w / 2, y + 46, fill_="surface",
                   radius=ui.SMALL * K, edge=SEAL, lw=3.0, alpha=pa)
        c.drawRect(rect(W / 2 - w / 2 + 34, y - 11, W / 2 - w / 2 + 56, y + 11), fill(SEAL, pa))
        draw_text(c, s, 44, W / 2 - w / 2 + 78, y, weight=620, color=SEAL, alpha=pa, align=0)


# ---------------------------------------------------------------- the thesis
ORB = (W / 2, 356.0)
UNIT = 27.0


def orbit_point(i, t, spread=1.0):
    """Where source i rides the lens's orbits at time t (beats)."""
    ang = 0.18
    lane = 2.62 + (i % 4) * 0.39
    th_ = t * 0.55 + i * (2 * math.pi / 8) + 0.4 * (i % 2)
    x = lane * math.cos(th_) / 0.55 * UNIT * 1.9 * spread
    y = lane * math.sin(th_) / 1.38 * UNIT * 1.9 * spread
    ca, sa = math.cos(-ang), math.sin(-ang)
    return ORB[0] + x * ca - y * sa, ORB[1] + x * sa + y * ca, math.sin(th_)


def s_thesis(c, b, L, swap_b=1.0, gather_b=2.0):
    """Not just transcription. The lens that will draw everything in is already turning."""
    _ground(c)
    k = L["k"]
    t = 3.0 + b * BEAT * 1.3
    f = beat_f(b)
    grow = settle(clamp((f + 1) / 16))
    back, front = [], []
    if b >= gather_b:
        for i, key in enumerate(so.ORDER):
            g = eo(clamp(beat_f(b - gather_b - 0.12 * i) / 14), 2.4)
            if g <= 0:
                continue
            x, y, z = orbit_point(i, b, spread=mix(2.6, 1.0, g))
            (front if z > 0 else back).append((key, x, y, g))
    na.aurora(c, W / 2, 548.0, W * 0.47, H * 0.44, t, DAY, alpha=clamp((f + 2.5) / 5))
    for key, x, y, g in back:
        so.icon(c, key, x, y, 46, alpha=g)
    na.horizon(c, ORB[0], ORB[1], UNIT * (0.7 + 0.3 * grow), t, DAY, alpha=clamp((f + 2.5) / 4))
    for key, x, y, g in front:
        so.icon(c, key, x, y, 52, alpha=g)
    if b < swap_b - 0.02:
        Headline(L["thesis_a"], 124 * k, 690, max_w=1120).draw(c, b, nframes=7)
    else:
        Headline(L["thesis_b"], 104 * k, 690, max_w=1120).draw(c, b - swap_b, nframes=7)
