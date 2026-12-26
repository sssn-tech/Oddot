"""Act two, first half: Jarvis plugs into every source, and listens to the meeting itself."""
import math

import skia

import fragments as fr
import mark
import sources as so
import threads as th
from core import (ICE, SKY, W, WHITE, Headline, accent_shader, beat_f, chip, clamp, draw_text, eo,
                  fill, glow, land, lerp_rgb, mix, pop, rrect, seg, settle, smooth, stroke, text)

HUB = (W / 2, 628.0)
HUB_R = 172.0
SPOT = dict(feishu=(318, 410), zoom=(226, 628), calendar=(318, 846),
            github=(1602, 410), notion=(1694, 628), gmail=(1602, 846))
PLUG = dict(feishu=1.0, zoom=1.5, calendar=2.0, github=2.5, notion=3.0, gmail=3.5)


def spoke(key, pull=0.0):
    """Centreline from a source pill to the rim of the orb. pull (0..1) draws it taut."""
    x, y = SPOT[key]
    left = x < W / 2
    x0 = x + (128 if left else -128)
    ang = math.atan2(y - HUB[1], x0 - HUB[0])
    x1, y1 = HUB[0] + HUB_R * 0.80 * math.cos(ang), HUB[1] + HUB_R * 0.80 * math.sin(ang)
    sag = (1 - pull) * 0.30 * (1 if left else -1) * (-1 if y < HUB[1] else 1 if y > HUB[1] else 0)
    return th.arc_to((x0, y), (x1, y1), bend=sag, n=110)


def s_enter(c, b, L):
    """The cut to quiet. Six loose ends, one place for them to go."""
    k = L["k"]
    t = beat_f(b)
    live = 0.0
    for key in so.ORDER:
        b0 = PLUG[key]
        grow = 0.46 * eo(clamp((t + 1) / 22), 2.5)
        joined = eo(clamp(beat_f(b - b0) / 9), 3.0) if b >= b0 else 0.0
        path = spoke(key, pull=0.55 * joined)
        head = grow + (1 - grow) * joined
        live += joined / 6
        emph = 1.0 + (0.8 * smooth(seg(b, 3.5, 4.0)) if key == "zoom" else 0.0)
        th.strand(c, path, so.KIND[key], so.COLOR[key], width=19.0 * emph,
                  alpha=0.62 + 0.36 * joined, fade=(1.0, 0.92), t=t * 3.4, head=head, stroke=2.4,
                  grain=1.2)
        if 0 < joined < 1:
            p = th.point(path, 1.0)
            th.spark(c, p[0], p[1], 10 * (1 - joined) + 3, so.COLOR[key], 1 - joined)
        sc, al = land(b, nframes=9, amount=0.05)
        x, y = SPOT[key]
        so.pill(c, L, key, x, y, h=84 * sc, alpha=al, lit=joined)
    sc = 0.72 + 0.28 * settle(clamp((t + 1) / 16))
    beat = 1 + 0.035 * math.exp(-((b * 2) % 1.0) * 5.0) * (b >= 1.0)
    mark.orb(c, HUB[0], HUB[1], HUB_R * sc * beat, 1.05 + b * 0.9, alpha=clamp((t + 2.5) / 4),
             bright=0.7 + 0.6 * live)
    Headline(L["enter"], 132 * k, 190, accent=1).draw(c, b, accent_at=1.0, nframes=7, lift=12)


# ------------------------------------------------------------------ raw audio
PITCH, BW, HMAX = 25.0, 13.0, 205.0
WAVE = (W / 2 - 8, 640.0)


def _bx(i):
    return WAVE[0] + fr.bar_x(i, PITCH)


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


def s_listen(c, b, L):
    """Not a transcript. The sound itself: the held breath, then the time that gets named."""
    k = L["k"]
    sc, al = land(b, nframes=9, amount=0.08)
    heard = clamp(0.02 + b / 4.6)
    said = eo(clamp(beat_f(b - 4.0) / 11), 3.2) if b >= 4.0 else 0.0
    out, run = 0.0, 0.0
    c.save()
    c.translate(WAVE[0], WAVE[1])
    c.scale(sc, sc)
    c.translate(-WAVE[0], -WAVE[1])
    span = [(-40, _bx(0) - 26), (_bx(63) + 26, W + 40)] if out < 1 else [(-40, W + 40)]
    for x0, x1 in span:
        th.strand(c, th.spline([(x0, WAVE[1]), (x1, WAVE[1])], 60), "wave", SKY, width=26,
                  alpha=0.6 * al + 0.3 * out, t=beat_f(b) * 4.0 + run * 2600, stroke=2.0 + out)
    c.save()
    c.translate(WAVE[0], WAVE[1])
    edge = heard * (fr.N_BARS - 1)
    for i in range(fr.N_BARS):
        tail = i >= 37
        wob = 1 + 0.22 * math.sin(b * 9.0 + i * 1.7) * (fr.ENV[i] > 0.1)
        h = max(BW / 2, HMAX * fr.ENV[i] * wob)
        if tail:
            h = mix(h, BW / 2, said)
        h = mix(h, 1.5, out)
        on = clamp(edge - i + 1)
        rgb = lerp_rgb((66, 74, 92), fr.bar_rgb(i), on)
        x = fr.bar_x(i, PITCH)
        a = al * (1 - 0.8 * said if tail else 1) * (1 - out)
        c.drawRRect(rrect(x - BW / 2, -h, x + BW / 2, h, BW / 2), fill(rgb, a))
    if 0 < heard < 1:
        x = fr.bar_x(edge, PITCH)
        c.drawRRect(rrect(x - 2.5, -HMAX - 30, x + 2.5, HMAX + 30, 2.5), fill(WHITE, al))
        glow(c, x, 0, 60, SKY, 0.35 * al)
    c.restore()
    c.restore()
    keep = 1 - out
    # what a transcript drops
    pr, pa = pop(b, 2.0, 10)
    if pa > 0:
        _bracket(c, fr.PAUSE[0], fr.PAUSE[1], WAVE[1] + 64, False, pa * keep)
        chip(c, L["pause"], 38, (_bx(fr.PAUSE[0]) + _bx(fr.PAUSE[1])) / 2, WAVE[1] + 128 + (1 - pr) * 12,
             color=ICE, bg=(30, 32, 40), edge=ICE, alpha=pa * keep)
    pr, pa = pop(b, 3.0, 10)
    if pa > 0:
        _bracket(c, 27, 60, WAVE[1] - HMAX - 44, True, pa * keep, (170, 150, 255))
        chip(c, L["tone"], 38, (_bx(27) + _bx(60)) / 2, WAVE[1] - HMAX - 108 - (1 - pr) * 12,
             color=(214, 200, 255), bg=(40, 34, 70), edge=(150, 130, 255), alpha=pa * keep)
    if said > 0:
        cx = (_bx(37) + _bx(63)) / 2
        size = 116 * k
        tt = text(L["heard"], size, 650)
        l, _, r, _ = tt.ink
        fit = min(1.0, (_bx(63) - _bx(37) - 30) / (r - l))
        draw_text(c, L["heard"], size, cx, WAVE[1], weight=650, shader=accent_shader(l, r),
                  alpha=clamp(said * 1.6), scale=fit * (0.86 + 0.14 * said), blur=(1 - said) * 6)
    # identity: where this came from, and what is doing the listening
    box = so.pill(c, L, "zoom", 96, 306, h=70, alpha=al, lit=1.0, align=0.0)
    pr, pa = pop(b, 1.0, 10)
    chip(c, L["astra"], 32, box[2] + 22, 306, color=(96, 236, 214), bg=(14, 44, 46),
         edge=(46, 220, 196), alpha=pa, align=0.0)
    if b < 4:
        Headline(L["listen"], 92 * k, 150, accent=1).draw(c, b, accent_at=1.0)
    else:
        Headline(L["listen_b"], 92 * k, 150).draw(c, b - 4)
