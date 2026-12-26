"""Act two, first half: Jarvis plugs into every source, then the reversal.

The transcript of one sentence reads as a yes. The recording of the same sentence, with its
long pause and its low, reluctant voice, says the opposite. The waveform is the envelope of the
voice stem that is actually playing, and the playhead runs on that recording's clock.
"""
import math

import skia

import mark
import sources as so
import threads as th
import voice
from core import (BEAT, GREY, ICE, MONO, SKY, W, WHITE, Headline, accent_shader, beat_f, chip,
                  clamp, draw_text, eo, fill, glow, land, lerp_rgb, pop, rect, rrect, seg, settle,
                  smooth, stroke, text)
from fragments import bar_rgb

HUB = (W / 2, 628.0)
HUB_R = 172.0
SPOT = dict(wechat=(330, 372), feishu=(226, 544), calendar=(226, 716), notion=(330, 888),
            wecom=(1590, 372), zoom=(1694, 544), github=(1694, 716), gmail=(1590, 888))
PLUG = dict(wechat=1.0, wecom=1.0, feishu=1.5, zoom=1.5, calendar=2.0, github=2.0, notion=2.5,
            gmail=2.5)


def spoke(key, pull=0.0):
    """Centreline from a source pill to the rim of the orb. pull (0..1) draws it taut."""
    x, y = SPOT[key]
    left = x < W / 2
    x0 = x + (138 if left else -138)
    ang = math.atan2(y - HUB[1], x0 - HUB[0])
    x1, y1 = HUB[0] + HUB_R * 0.80 * math.cos(ang), HUB[1] + HUB_R * 0.80 * math.sin(ang)
    sag = (1 - pull) * 0.26 * (1 if left else -1) * (-1 if y < HUB[1] else 1)
    return th.arc_to((x0, y), (x1, y1), bend=sag, n=110)


def s_enter(c, b, L):
    """The cut to quiet. Eight loose ends, one place for them to go."""
    k = L["k"]
    t = beat_f(b)
    live = 0.0
    for key in so.ORDER:
        b0 = PLUG[key]
        grow = 0.46 * eo(clamp((t + 1) / 22), 2.5)
        joined = eo(clamp(beat_f(b - b0) / 9), 3.0) if b >= b0 else 0.0
        path = spoke(key, pull=0.55 * joined)
        live += joined / len(so.ORDER)
        emph = 1.0 + (0.8 * smooth(seg(b, 3.5, 4.0)) if key == "zoom" else 0.0)
        th.strand(c, path, so.KIND[key], so.COLOR[key], width=17.0 * emph,
                  alpha=0.62 + 0.36 * joined, fade=(1.0, 0.92), t=t * 3.4,
                  head=grow + (1 - grow) * joined, stroke=2.3, grain=1.15)
        if 0 < joined < 1:
            p = th.point(path, 1.0)
            th.spark(c, p[0], p[1], 10 * (1 - joined) + 3, so.COLOR[key], 1 - joined)
        sc, al = land(b, nframes=9, amount=0.05)
        x, y = SPOT[key]
        so.pill(c, L, key, x, y, h=76 * sc, alpha=al, lit=joined)
    sc = 0.72 + 0.28 * settle(clamp((t + 1) / 16))
    beat = 1 + 0.035 * math.exp(-((b * 2) % 1.0) * 5.0) * (b >= 1.0)
    mark.orb(c, HUB[0], HUB[1], HUB_R * sc * beat, 1.05 + b * 0.9, alpha=clamp((t + 2.5) / 4),
             bright=0.7 + 0.6 * live)
    Headline(L["enter"], 132 * k, 190, accent=1).draw(c, b, accent_at=1.0, nframes=7, lift=12)


# ------------------------------------------------------------------ what the transcript says
def _identity(c, L, al, chip_text, pa=1.0):
    box = so.pill(c, L, "zoom", 96, 306, h=70, alpha=al, lit=1.0, align=0.0)
    chip(c, chip_text, 32, box[2] + 22, 306, color=(96, 236, 214), bg=(14, 44, 46),
         edge=(46, 220, 196), alpha=pa, align=0.0)


def s_transcript(c, b, L, short=False):
    """Read as text, the sentence is an agreement. short: one beat (the 15 s cut)."""
    k = L["k"]
    sc, al = land(b, nframes=9, amount=0.05)
    name, ini, line = L["t_speaker"]
    size = 104 * k
    tt = text(line, size, 560)
    fit = min(1.0, 1620 / (tt.ink[2] - tt.ink[0]))
    y = 612
    c.drawCircle(W / 2 - 150, y - 150, 30, fill(lerp_rgb((127, 123, 255), (20, 20, 22), 0.35), al))
    draw_text(c, ini, 26, W / 2 - 150, y - 150, weight=600, alpha=al)
    draw_text(c, name, 34, W / 2 - 104, y - 150, weight=560, alpha=al, align=0)
    draw_text(c, "00:12:42", 28, W / 2 + 60, y - 148, weight=400, color=GREY, alpha=al, align=0, font=MONO)
    draw_text(c, line, size, W / 2, y, weight=560, alpha=al, scale=fit * sc)
    pr, pa = pop(b, 0.25 if short else 2.0, 10)
    if pa > 0:
        s = L["t_verdict"]
        box = chip(c, s, 46 * k, W / 2 + 26, 806 + (1 - pr) * 14, color=(96, 236, 214),
                   bg=(14, 44, 46), edge=(46, 220, 196), alpha=pa)
        tick = skia.Path()
        x0, y0 = box[0] - 58, 806 + (1 - pr) * 14
        tick.moveTo(x0, y0 + 2)
        tick.lineTo(x0 + 14, y0 + 16)
        tick.lineTo(x0 + 40, y0 - 16)
        pen = stroke((96, 236, 214), 6.0, pa)
        pen.setStrokeCap(skia.Paint.kRound_Cap)
        pen.setStrokeJoin(skia.Paint.kRound_Join)
        c.drawPath(tick, pen)
    _identity(c, L, al, L["t_chip"], al)
    hl = [(g, 0.0) for g, _ in L["t_head"]] if short else L["t_head"]
    Headline(hl, 92 * k, 150, accent=1).draw(c, b, accent_at=0.0 if short else 1.0)


# ------------------------------------------------------------------ what the recording says
PITCH, BW, HMAX = 25.0, 13.0, 205.0
WAVE = (W / 2 - 8, 640.0)


def _bx(i):
    return WAVE[0] + (i - (voice.N - 1) / 2) * PITCH


def _bracket(c, i0, i1, y, up, a, rgb=ICE):
    """A thin clamp over a run of bars."""
    if a <= 0:
        return
    x0, x1 = _bx(i0) - PITCH / 2, _bx(i1) + PITCH / 2
    d = -14 if up else 14
    p = skia.Path()
    p.moveTo(x0, y - d)
    p.lineTo(x0, y)
    p.lineTo(x1, y)
    p.lineTo(x1, y - d)
    pen = stroke(rgb, 2.2, a)
    pen.setStrokeCap(skia.Paint.kRound_Cap)
    pen.setStrokeJoin(skia.Paint.kRound_Join)
    c.drawPath(p, pen)


def s_listen(c, b, L, lead=4.0):
    """The same sentence as sound. lead: beats of the recording that have already played."""
    k = L["k"]
    v = voice.info(L["code"])
    sc, al = land(b, nframes=9, amount=0.08)
    now = (lead + b) * BEAT                       # seconds into the recording
    edge = clamp(now / v["span"]) * (voice.N - 1)
    p0, p1 = (int(round(x / v["span"] * voice.N)) for x in v["pause"])
    c.save()
    c.translate(WAVE[0], WAVE[1])
    c.scale(sc, sc)
    c.translate(-WAVE[0], -WAVE[1])
    for x0, x1 in ((-40, _bx(0) - 26), (_bx(voice.N - 1) + 26, W + 40)):
        th.strand(c, th.spline([(x0, WAVE[1]), (x1, WAVE[1])], 60), "wave", SKY, width=26,
                  alpha=0.6 * al, t=beat_f(b) * 4.0, stroke=2.0)
    for i in range(voice.N):
        live = 1 + 0.16 * math.sin(b * 9.0 + i * 1.7) * (v["env"][i] > 0.1) * (abs(i - edge) < 4)
        h = max(BW / 2, HMAX * v["env"][i] * live)
        on = clamp(edge - i + 1)
        rgb = lerp_rgb((66, 74, 92), bar_rgb(int(i / (voice.N - 1) * 63)), on)
        c.drawRRect(rrect(_bx(i) - BW / 2, WAVE[1] - h, _bx(i) + BW / 2, WAVE[1] + h, BW / 2),
                    fill(rgb, al))
    if now < v["span"]:
        x = _bx(edge)
        c.drawRRect(rrect(x - 2.5, WAVE[1] - HMAX - 30, x + 2.5, WAVE[1] + HMAX + 30, 2.5), fill(WHITE, al))
        glow(c, x, WAVE[1], 60, SKY, 0.35 * al)
    c.restore()
    pr, pa = pop(b, 0.0, 10)                      # the pause has just gone by
    _bracket(c, p0, p1 - 1, WAVE[1] + 64, False, pa)
    chip(c, L["pause"].format(f"{v['pause'][1] - v['pause'][0]:.1f}"), 40, (_bx(p0) + _bx(p1 - 1)) / 2,
         WAVE[1] + 130 + (1 - pr) * 12, color=ICE, bg=(30, 32, 40), edge=ICE, alpha=pa)
    pr, pa = pop(b, 2.0, 10)
    if pa > 0:
        _bracket(c, p1, voice.N - 3, WAVE[1] - HMAX - 44, True, pa, (170, 150, 255))
        chip(c, L["tone"], 40, (_bx(p1) + _bx(voice.N - 3)) / 2, WAVE[1] - HMAX - 110 - (1 - pr) * 12,
             color=(214, 200, 255), bg=(40, 34, 70), edge=(150, 130, 255), alpha=pa)
    _identity(c, L, al, L["astra"], al)
    Headline(L["listen"], 92 * k, 150, accent=1).draw(c, b, accent_at=1.0)


def s_truth(c, b, L, head=True):
    """The punch-in: what the sentence meant. This is what understanding is."""
    k = L["k"]
    f = beat_f(b)
    th.strand(c, th.spline([(-40, 580), (W + 40, 580)], 90), "wave", SKY, width=70, alpha=0.45,
              t=f * 9.0, stroke=2.2, grain=1.6)
    size = 190 * k
    tt = text(L["truth"], size, 650)
    l, _, r, _ = tt.ink
    fit = min(1.0, 1560 / (r - l))
    p = eo(clamp((f + 1) / 9), 4)
    veil = fill((0, 0, 0), 0.84)
    veil.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 50))
    w2 = (r - l) * fit / 2
    c.drawRect(rect(W / 2 - w2 - 40, 580 - size * 0.5, W / 2 + w2 + 40, 580 + size * 0.5), veil)
    draw_text(c, L["truth"], size, W / 2, 580, weight=650, shader=accent_shader(l, r),
              scale=fit * (1 + 0.12 * (1 - p)), alpha=clamp((f + 2.5) / 3))
    pr, pa = pop(b, 0.5, 10)
    if pa > 0:
        cap = L["from_audio"]
        tc = text(cap, 46 * k, 500)
        wc = tc.ink[2] - tc.ink[0]
        x0 = W / 2 - (64 + 20 + wc) / 2
        y = 800 + (1 - pr) * 14
        so.icon(c, L, "zoom", x0 + 32, y, 64, pa)
        draw_text(c, cap, 46 * k, x0 + 84, y, weight=500, color=GREY, alpha=pa, align=0)
    if head and b >= 1.98:
        Headline(L["truth_head"], 92 * k, 150, accent=1).draw(c, max(0.0, b - 2.0))
