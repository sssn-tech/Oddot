"""Act one: the wait, the connectors, the dreaming."""
import math

import skia

from core import (ACCENT, BEAT, BLUE, FPS, H, W, WHITE, Headline, Pose, accent_shader, clamp,
                  col, cover, crop, draw_text, eo, fill, image, land, mix, plate, ramp, rect,
                  settle, text, baseline_for)

BG = (39, 39, 39)


# ------------------------------------------------------------------ hook
def s_hook(c, b, L, short=False):
    """An empty composer and a blinking caret. Then the line that answers it."""
    k = L["k"]
    if b < 4:
        img = image(f"{L['code']}-chat")
        sc, al = land(b)
        pose = Pose((556, 925, 1721, 1138), W / 2, 660, 1.42 * sc)

        def inner(c):
            if (b % 1.0) < 0.5:
                c.drawRect(rect(585.5, 966, 588.5, 1000), fill(BLUE))

        plate(c, img, pose, alpha=al, inner=inner, rsrc=41, border=0)
        Headline(L["hook_a_short"] if short else L["hook_a"], 96 * k, 270).draw(c, b)
        return
    bb = b - 4
    if short and bb >= 3.5:
        return
    size = 168 * k
    hl = Headline(L["hook_b"], size, H / 2, accent=1)
    hl.draw(c, bb, accent_at=2.0, nframes=7, lift=0)
    # the caret that was waiting in the field follows the sentence, then gives up
    x = hl.end_x(bb)
    if x is not None and bb < 2.0 and (bb % 1.0) < 0.5:
        x += size * 0.09
        c.drawRect(rect(x, H / 2 - size * 0.46, x + size * 0.045, H / 2 + size * 0.46), fill(BLUE))


# ------------------------------------------------------------------ connectors
_CX = [404, 892, 1380]
_CY = [184, 432, 680, 928]
CARDS = [(x, y, x + 468, y + 229) for y in _CY for x in _CX]
CARD_BEATS = [0, 1, 2, 2.5, 3, 3.5, 4, 4.25, 4.5, 4.75, 5, 5.25]
CONN_FINAL = 6.0
_CS, _GAP = 0.90, 22.0  # the twelve real cards, re-flowed four across for a wide stage


def _card_xy(i):
    cw, ch = 468 * _CS, 229 * _CS
    col_, row = i % 4, i // 4
    x = W / 2 + (col_ - 1.5) * (cw + _GAP)
    y = 640 + (row - 1) * (ch + _GAP)
    return x, y


def s_connectors(c, b, L):
    k = L["k"]
    img = image(f"{L['code']}-connectors")
    for i, (box, b_in) in enumerate(zip(CARDS, CARD_BEATS)):
        f = (b - b_in) * BEAT * FPS
        if f < -0.5:
            continue
        p = clamp((f + 1) / 11)
        x, y = _card_xy(i)
        sc = _CS * mix(0.80, 1.0, settle(p))
        pose = Pose(box, x, y, sc)
        plate(c, img, pose, rsrc=32, border=0, alpha=clamp((f + 2.5) / 3))

    size = 84 * k
    cy = 150
    full = text(L["conn_prefix"] + L["conn_final"], size)
    l, _, r, _ = full.ink
    left = W / 2 - (r - l) / 2  # the prefix keeps this left edge for the whole scene
    prefix = text(L["conn_prefix"], size)
    pl = prefix.ink[0]
    x0 = left - pl
    c.save()
    c.translate(x0, baseline_for(cy, size))
    c.drawPath(prefix.path(), fill(WHITE, clamp((b * BEAT * FPS + 2.5) / 3)))
    c.restore()
    wx = x0 + prefix.width
    if b >= CONN_FINAL:
        word, b_in, final = L["conn_final"], CONN_FINAL, True
    else:
        i = max(j for j, bb in enumerate(CARD_BEATS) if b >= bb)
        word, b_in, final = L["conn_words"][i], CARD_BEATS[i], False
    f = (b - b_in) * BEAT * FPS
    wt = text(word, size)
    p = clamp((f + 1) / (9 if final else 5))
    paint = fill(WHITE, clamp((f + 2.0) / 2.5))
    if final:
        wl, _, wr, _ = wt.ink
        paint.setShader(accent_shader(wl, wr))
    c.save()
    c.translate(wx, baseline_for(cy, size) + (1 - eo(p, 4)) * (22 if final else 10))
    c.drawPath(wt.path(), paint)
    c.restore()


# ------------------------------------------------------------------ dreaming
ME = (1053, 689)
NODES = [(1370, 719), (761, 812), (1235, 401), (1418, 423), (626, 495), (1394, 905), (785, 1000),
         (1539, 689), (481, 711), (1563, 876), (457, 525), (505, 898)]
RSTEPS = [(0.0, 96.0), (1.0, 372.0), (2.0, 512.0), (3.0, 664.0), (4.0, 1250.0)]


def _radius(b):
    r = 0.0
    for b0, target in RSTEPS:
        p = eo(ramp(b, b0, 15), 3.2)
        r = mix(r, target, p)
    return r


def s_dream(c, b, L):
    k = L["k"]
    if b >= 7.5:
        return
    img = image(f"{L['code']}-people")
    pose = Pose((368, 280, 1740, 1098), W / 2, 652, 0.98)
    R = _radius(b)

    def inner(c):
        # nodes swell as the front reaches them
        for i, (nx, ny) in enumerate(NODES):
            d = math.hypot(nx - ME[0], ny - ME[1])
            step = next((b0 for b0, tg in RSTEPS if tg > d + 24), 4.0)
            f = (b - step) * BEAT * FPS - 2 - (i % 3)
            if f < 0:
                continue
            p = clamp(f / 13)
            if p < 1:
                crop(c, img, (nx - 50, ny - 50, nx + 50, ny + 50), circle=True,
                     scale=1 + 0.24 * (1 - settle(p)))
        f = b * BEAT * FPS
        p = clamp(f / 13)
        if p < 1:
            crop(c, img, (ME[0] - 58, ME[1] - 58, ME[0] + 58, ME[1] + 58), circle=True,
                 scale=1 + 0.3 * (1 - settle(p)))

    c.saveLayer(None, None)
    plate(c, img, pose, inner=inner, border=0.10 * ramp(b, 4.0, 14))
    mx, my = pose.pt(*ME)
    rr = max(R * pose.scale, 1.0)
    soft = clamp(1 - 70.0 / rr, 0.0, 0.98)
    m = skia.Paint(AntiAlias=True)
    m.setBlendMode(skia.BlendMode.kDstIn)
    m.setShader(skia.GradientShader.MakeRadial(
        (mx, my), rr, [col((255, 255, 255)), col((255, 255, 255)), col((255, 255, 255), 0)],
        [0.0, soft, 1.0]))
    c.drawPaint(m)
    c.restore()

    if b < 4:
        Headline(L["dream_a"], 78 * k, 130, accent=len(L["dream_a"]) - 2 if L["code"] == "en" else 2).draw(c, b)
    else:
        Headline(L["dream_b"], 78 * k, 130).draw(c, b)
