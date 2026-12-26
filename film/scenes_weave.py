"""Act two, second half: six threads go in, one ribbon comes out, and the context lines up.

The image is the mark's own name run backwards: a prism that gathers colours into one band.
"""
import math

import skia

import mark
import sources as so
import threads as th
from core import (GREY, H, PRISM, SKY, W, Headline, accent_shader, beat_f, clamp, draw_text, eo,
                  fill, glow, land, mix, pop, rect, seg, settle, smooth, stroke, text)

LINES = [so.COLOR[k] for k in so.ORDER for _ in range(3)]   # three threads per source


# ------------------------------------------------------------------ the time that was heard
def s_heard(c, b, L):
    """A punch-in on what the audio gave up: a deadline nobody typed."""
    k = L["k"]
    f = beat_f(b)
    path = th.spline([(-40, 560), (W + 40, 560)], 90)
    th.strand(c, path, "wave", SKY, width=74, alpha=0.5, t=f * 9.0, stroke=2.2, grain=1.6)
    size = 252 * k
    tt = text(L["heard"], size, 650)
    l, _, r, _ = tt.ink
    fit = min(1.0, 1540 / (r - l))
    p = eo(clamp((f + 1) / 9), 4)
    veil = fill((0, 0, 0), 0.82)
    veil.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 50))
    w2 = (r - l) * fit / 2
    c.drawRect(rect(W / 2 - w2 - 40, 560 - size * 0.5, W / 2 + w2 + 40, 560 + size * 0.5), veil)
    draw_text(c, L["heard"], size, W / 2, 560, weight=650, shader=accent_shader(l, r),
              scale=fit * (1 + 0.12 * (1 - p)), alpha=clamp((f + 2.5) / 3))
    pr, pa = pop(b, 0.5, 10)
    if pa > 0:
        cap = L["from_audio"]
        tc = text(cap, 46 * k, 500)
        wc = tc.ink[2] - tc.ink[0]
        x0 = W / 2 - (64 + 20 + wc) / 2
        y = 792 + (1 - pr) * 14
        so.icon(c, L, "zoom", x0 + 32, y, 64, pa)
        draw_text(c, cap, 46 * k, x0 + 84, y, weight=500, color=GREY, alpha=pa, align=0)


# ------------------------------------------------------------------ the loom
ORB = (884.0, 600.0)
ORB_R = 118.0
ROW_Y = [300 + 120 * i for i in range(6)]


def _in_path(i, taut):
    """From a source pill at the left to the orb."""
    y = ROW_Y[i]
    x0 = 372.0
    ang = math.atan2(y - ORB[1], -1.9 * ORB_R)
    x1, y1 = ORB[0] + ORB_R * 0.72 * math.cos(ang), ORB[1] + ORB_R * 0.72 * math.sin(ang)
    slack = (1 - taut) * (46 if i % 2 else -46)
    return th.spline([(x0, y), (mix(x0, x1, 0.38), mix(y, y1, 0.2) + slack),
                      (mix(x0, x1, 0.74), mix(y, y1, 0.78) - slack * 0.6), (x1, y1)], 110)


def s_weave(c, b, L, taut_b=2.0, groups=None):
    """Six grains of thread in. One band out."""
    k = L["k"]
    f = beat_f(b)
    taut = eo(clamp(beat_f(b - taut_b) / 7), 3.0) if b >= taut_b else 0.0
    hit = math.exp(-max(0.0, beat_f(b - taut_b)) / 9.0) if b >= taut_b else 0.0
    for i, key in enumerate(so.ORDER):
        path = _in_path(i, taut)
        th.strand(c, path, so.KIND[key], so.COLOR[key], width=17.0, alpha=0.9,
                  fade=(1.0, 0.25 + 0.5 * (1 - taut)), t=f * (5.0 + 3.0 * taut), stroke=2.3,
                  grain=1.15)
        th.parallel(c, path, so.COLOR[key], width=9.0 * (1 - 0.4 * taut), lines=3,
                    alpha=0.9, fade=(0.0, 1.0), stroke=1.5)
        u = (b * 0.5 + i * 0.17) % 1.0
        q = th.point(path, u)
        th.spark(c, q[0], q[1], 4.5, so.COLOR[key], 0.8 * math.sin(u * math.pi))
        sc, al = land(b - 0.08 * i, nframes=9, amount=0.05)
        so.pill(c, L, key, 120, ROW_Y[i], h=78 * sc, alpha=al if b >= 0.08 * i else 0.0,
                lit=0.35 + 0.65 * taut, align=0.0)
    # the single ribbon that leaves
    head = eo(clamp((f + 2) / 30), 2.2)
    wide = 30 + 22 * taut + 10 * hit
    out = th.spline([(ORB[0] + ORB_R * 0.6, ORB[1]), (1240, ORB[1] - 30 * (1 - taut)),
                     (1620, ORB[1] + 26 * (1 - taut)), (W + 80, ORB[1])], 190)
    th.ribbon(c, out, width=wide, lines=18, twist=2.6, t=-f * 0.20, spin=1.0, head=head,
              alpha=0.92, line_colors=LINES, stroke=1.7 + 0.5 * taut, taper=0.07, glow=0.0)
    th.ribbon(c, out, width=wide * 1.3, lines=2, twist=2.6, t=-f * 0.20, spin=1.0, head=head,
              alpha=0.10 + 0.3 * hit, stroke=14, taper=0.07, colors=PRISM[:5])
    if head < 1:
        q = th.point(out, head)
        th.spark(c, q[0], q[1], 11, (190, 200, 255), 1 - head * 0.5)
    for j in range(3):
        u = (b * 0.75 + j / 3) % 1.0
        if u < head:
            q = th.point(out, u)
            th.spark(c, q[0], q[1], 5, (220, 225, 255), 0.7)
    glow(c, ORB[0], ORB[1], ORB_R * 2.6, (120, 130, 255), 0.30 * hit)
    mark.orb(c, ORB[0], ORB[1], ORB_R * (1 + 0.10 * hit) * (0.8 + 0.2 * settle(clamp((f + 1) / 14))),
             1.05 + b * (1.2 + 1.6 * taut), alpha=clamp((f + 2.5) / 4), bright=0.9 + 0.9 * hit)
    if groups is None:
        Headline(L["weave"], 88 * k, 146, accent=1).draw(c, b, accent_at=taut_b)
    else:
        if isinstance(groups, str):     # a deck key, at double tempo (the 15 s cut)
            groups = [(g, bb * 0.5) for g, bb in L[groups]]
        Headline(groups, 100 * k, 150, accent=1).draw(c, b, accent_at=groups[1][1], nframes=7)


# ------------------------------------------------------------------ the context, lined up
SPINE_X = 404.0
HEAD_Y = 292.0
FACT_Y = [414 + 104 * i for i in range(6)]


def spine(c, b, y0=-60.0, y1=H + 60.0, alpha=1.0, x=SPINE_X, head=1.0):
    path = th.spline([(x, y0), (x + 10 * math.sin(b * 0.9), (y0 + y1) / 2), (x, y1)], 150)
    th.ribbon(c, path, width=22, lines=18, twist=3.4, t=-beat_f(b) * 0.16, spin=1.0, head=head,
              alpha=0.9 * alpha, line_colors=LINES, stroke=1.5, taper=0.05)
    return path


def s_context(c, b, L):
    """The same six scraps, now one readable thing: who asked, by when, with what."""
    k = L["k"]
    f = beat_f(b)
    leave = smooth(seg(b, 3.45, 4.0))
    spine(c, b, head=eo(clamp((f + 2) / 12), 2.0))
    pr, pa = pop(b, 0.0, 9)
    tt = text(L["project"], 84 * k, 650)
    l, _, r, _ = tt.ink
    draw_text(c, L["project"], 84 * k, SPINE_X + 74, HEAD_Y, weight=650, align=0,
              shader=accent_shader(l, r), alpha=pa, dy=(1 - pr) * 16)
    for i, key in enumerate(so.ORDER):
        b0 = 0.5 + 0.5 * i
        ff = beat_f(b - b0)
        if ff < -0.5:
            continue
        p = eo(clamp((ff + 1) / 8), 3.6)
        a = clamp((ff + 2.5) / 3)
        y = mix(FACT_Y[i], HEAD_Y, leave)
        a *= 1 - leave
        rgb = so.COLOR[key]
        c.drawCircle(SPINE_X, y, 6.5 + 5 * (1 - p), fill(rgb, a))
        glow(c, SPINE_X, y, 30 * (1 - p) + 12, rgb, 0.5 * a)
        c.drawLine(SPINE_X + 12, y, SPINE_X + 12 + 50 * p, y, stroke(rgb, 2.4, 0.8 * a))
        c.save()
        c.clipRect(rect(SPINE_X + 8, y - 60, SPINE_X + 8 + (W - SPINE_X) * p, y + 60), True)
        dx = (1 - p) * -90
        so.icon(c, L, key, SPINE_X + 112 + dx, y, 70, a)
        draw_text(c, L["src"][key][2], 58 * k, SPINE_X + 170 + dx, y, weight=520, align=0, alpha=a)
        c.restore()
    Headline(L["context"], 88 * k, 146, accent=1).draw(c, b)
