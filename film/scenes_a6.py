"""Act six: morning. Two finished demos, one call left to make; the call is made with one
click, and then the whole frame folds into the mark.

The desk is paper again. Demo A and Demo B sit side by side, as different as the two plans
were, each with what was measured. The pointer picks one and its seal is stamped. Then the
sheet is folded in half, clockwise, four times: 1/2, 1/4, 1/8, 1/16. Every fold turns the
sheet's blank back up and uncovers one tile of the mark that lay under it. The seal of the
choice shows through the paper; the four folds carry it exactly onto the centre of the last
cell, where it becomes the dot.
"""
import math

import numpy as np
import skia

import fragments as fr
import mark
import nature as na
import ui
from core import (BEAT, DAY, FPS, H, PAPER, SEAL, T3, T4, W, Headline, beat_f, beat_frame, clamp,
                  draw_text, ein, eio, eo, fill, lerp_rgb, mix, pointer, poly_path, pop, quad_matrix, rect,
                  rrect, seg, settle, smooth, snapshot, stroke, text_w, tick, warp)

TH = DAY
K = 2.4
U = H * mark.U / mark.S                                    # the gutter of the full-frame mosaic
GEO = mark.converge(0.0, 0.0, float(W), float(H), U)
CENTRE = GEO["centre"]                                     # (1216.875, 691.875)
V1, H1 = W / 2 + U / 2, H / 2 + U / 2                      # the four creases
V2 = GEO["cell"][2] + U / 2
H2 = GEO["cell"][3] + U / 2
SUN0 = (CENTRE[0], CENTRE[1] - H / 2)
SUN_R = 31.0
# The seal of the choice sits where the third and fourth folds carry it onto the dot.
PICK = (2 * V2 - CENTRE[0], 2 * H2 - CENTRE[1])            # (1696.875, 961.875)
DOT_R = mark.dot_radius(H, U)
HEAD = (120.0, 62.0, 1800.0, 240.0)
CARD_A = (120.0, 372.0, 955.0, 1012.0)
CARD_B = (965.0, 372.0, 1800.0, 1012.0)
SEAL_AT = (CARD_B[2] - PICK[0], CARD_B[3] - PICK[1])       # the seal square, from a card's corner
CLICK_B = 1.5                                              # local beat of the click in the close view
ZOOM = 1.46


def _ground(c):
    c.clear(0xFF000000 | (PAPER[0] << 16) | (PAPER[1] << 8) | PAPER[2])


def _touch(c, x, y, t, alpha=1.0):
    """Where a finger is: a small ink tile that lands on each tap."""
    u = t % 1.0
    s = 15.0 * (1 + 0.7 * (1 - eo(clamp(u / 0.35), 3)))
    c.drawRRect(rrect(x - s, y - s, x + s, y + s, 7), fill(T4, 0.30 * alpha))
    c.drawRRect(rrect(x - s, y - s, x + s, y + s, 7), stroke(T4, 2.2, 0.85 * alpha))


def seal_xy(box):
    return box[2] - SEAL_AT[0], box[3] - SEAL_AT[1]


def approve(c, L, box, alpha=1.0, picked=0.0, hover=0.0, press=0.0):
    """The one control on a demo card: choose this one. Picked, its empty seal is stamped."""
    if alpha <= 0:
        return
    cx, cy = seal_xy(box)
    s = L["chosen"] if picked > 0.5 else L["choose"]
    size = 30 * L["k"]
    tw = text_w(s, size, 620)
    l, r = cx - 20 - 18 - tw - 24, cx + 20 + 18
    k = 1 - 0.04 * press
    c.save()
    c.translate(cx, cy)
    c.scale(k, k)
    c.translate(-cx, -cy)
    ui.surface(c, TH, l, cy - 34, r, cy + 34, fill_="surface" if picked > 0.5 else "field", radius=ui.SMALL * K,
               edge=lerp_rgb(TH["outline"], SEAL, picked), lw=mix(ui.RULE * K, 3.2, max(picked, hover * 0.6)),
               alpha=alpha)
    if hover > 0 and picked < 0.5:
        c.drawRRect(rrect(l - 5, cy - 39, r + 5, cy + 39, ui.SMALL * K + 5), stroke(TH["ink"], 2.6, alpha * hover))
    draw_text(c, s, size, cx - 20 - 18, cy, weight=620, color=lerp_rgb(TH["ink"], SEAL, picked), alpha=alpha, align=1)
    if picked > 0:
        g = 20 * (0.55 + 0.45 * settle(picked))
        c.drawRRect(rrect(cx - g, cy - g, cx + g, cy + g, 8), fill(SEAL, alpha))
        tick(c, cx, cy, 9.5 * clamp(picked * 1.6), PAPER, alpha, width=4.2)
    else:
        c.drawRRect(rrect(cx - 18.3, cy - 18.3, cx + 18.3, cy + 18.3, 7), stroke(SEAL, 3.4, alpha))
    c.restore()


def demo_card(c, L, which, box, b, alpha=1.0, tap=0.0, touch=False, picked=0.0, dim=0.0, hover=0.0,
              press=0.0):
    """A finished demo: the screen itself, live, what was measured, and the choice.
    Demo A is the old list, tidied; Demo B is the whiteboard's result-first screen."""
    l, t, r, bt = box
    k = L["k"]
    al = alpha * (1 - 0.58 * dim)
    ui.surface(c, TH, l, t, r, bt, radius=ui.PANE * K, lw=ui.RULE * K, alpha=al)
    if picked > 0:
        c.drawRRect(rrect(l + 2, t + 2, r - 2, bt - 2, ui.PANE * K - 2), stroke(TH["ink"], 4.0, alpha * picked))
    ui.register(c, l + 44, t + 38, scale=K, alpha=al)
    a_ = which == "a"
    px, py, pw, ph = l + 52, t + 84, 262.0, 500.0
    step = int(tap) % 5
    if a_:
        fr.phone_old(c, px, py, pw, ph, rows=4, summary=True, a=al, tap=step if step < 4 else None,
                     paper=TH["field"])
        if touch and step < 4:
            _touch(c, px + pw * 0.72, py + ph * (0.245 + 0.155 * step + 0.062), tap, al)
    else:
        fr.phone_new(c, px, py, pw, ph, a=al, tap="cta" if step >= 3 else None, paper=TH["field"])
        if touch:
            tx, ty = ((0.28, 0.52), (0.72, 0.52), (0.5, 0.24), (0.5, 0.895), (0.5, 0.895))[step]
            _touch(c, px + pw * tx, py + ph * ty, tap, al)
    x0 = l + 362
    draw_text(c, L["demo_a"] if a_ else L["demo_b"], 56 * k, x0, t + 112, weight=660, alpha=al, align=0)
    draw_text(c, L["demo_a_sub"] if a_ else L["demo_b_sub"], 32 * k, x0 + 2, t + 170, weight=500,
              color=TH["secondary"], alpha=al, align=0)
    ui.pill(c, TH, L["open"], r - 44, t + 78, h=30 * K, pad=13 * K, size=13 * K, alpha=al, align=1.0,
            radius=ui.SMALL * K, icon="arrow_up")
    c.drawRect(rect(x0, t + 214, r - 44, t + 214 + ui.RULE * K), fill(TH["rule"], al))
    # ---- steps: how many of the old five are left
    pr, pa = pop(b, 0.75, 9)
    n = 4 if a_ else 3
    draw_text(c, L["m_steps"], 26, x0 + 2, t + 258, weight=520, color=TH["secondary"], alpha=pa * al, align=0)
    draw_text(c, L["a_steps"] if a_ else L["b_steps"], 76, x0, t + 326 + (1 - pr) * 10, weight=620, alpha=pa * al,
              align=0)
    for j in range(5):
        g = eo(clamp(beat_f(b - 0.75 - 0.06 * j) / 8), 3)
        if g <= 0:
            continue
        xx = x0 + 252 + j * 37
        if j < n:
            c.drawRRect(rrect(xx, t + 326 - 14 * g, xx + 28, t + 326 + 14 * g, 5), fill(TH["ink"], al))
        else:
            c.drawRRect(rrect(xx + 1.2, t + 313.2, xx + 26.8, t + 338.8, 4), stroke(TH["outline"], 2.4, al * g))
            c.drawLine(xx + 6, t + 326, xx + 22, t + 326, stroke(TH["outline"], 2.4, al * g))
    # ---- time to finish the flow
    pr, pa = pop(b, 1.0, 9)
    sec = L["a_time"] if a_ else L["b_time"]
    draw_text(c, L["m_time"], 26, x0 + 2, t + 400, weight=520, color=TH["secondary"], alpha=pa * al, align=0)
    draw_text(c, L["m_sec"].format(sec), 52, x0, t + 454 + (1 - pr) * 8, weight=620, alpha=pa * al, align=0)
    bx0, bx1 = x0 + 176, r - 44
    c.drawRRect(rrect(bx0, t + 447, bx1, t + 461, 5), fill(TH["well"], pa * al))
    c.drawRRect(rrect(bx0, t + 447, bx0 + (bx1 - bx0) * sec / 45.0 * eo(pr, 3), t + 461, 5),
                fill(TH["ink"] if not a_ else T3, pa * al))
    # ---- verified
    x = x0 + 18
    for j, s in enumerate((L["m_tests"], L["m_ok"])):
        pr, pa = pop(b, 1.25 + 0.12 * j, 9)
        ui.check_disc(c, TH, x, t + 522, 17, alpha=pa * al, k=settle(pr))
        draw_text(c, s, 27 * k, x + 28, t + 522, weight=560, alpha=pa * al, align=0)
        x += 28 + text_w(s, 27 * k, 560) + 46
    pr, pa = pop(b, 1.5, 9)
    approve(c, L, box, alpha=pa * al, picked=picked, hover=hover, press=press)


def _pill_on_screen(box):
    """Where the seal of a card is in the close view of that card."""
    x, y = seal_xy(box)
    return (W / 2 + (x - (box[0] + box[2]) / 2) * ZOOM, H / 2 + 6 + (y - (box[1] + box[3]) / 2) * ZOOM)


def s_dawn(c, b, L, rise_b=6.0, veil=True, view="both", off=0.0, at=None, show_pointer=True):
    """The night lifts; two demos are on the desk and the decision is yours. view "a" / "b"
    cuts in close on one demo while it is being used; in "b" the pointer comes in and picks
    it, on the beat. off is what had already played (off >= 6: the choice is made)."""
    _ground(c)
    k = L["k"]
    f = beat_f(b)
    t_ = b + off
    if view != "both":                # one demo, close, in use
        box = CARD_A if view == "a" else CARD_B
        other = CARD_B if view == "a" else CARD_A
        bc = warp(b, at, [CLICK_B]) if at is not None else b
        fc = beat_f(bc - CLICK_B)                      # frames since the click
        clicked = view == "b" and fc >= -0.01
        picked = eo(clamp((fc + 1) / 9), 3) if clicked else 0.0
        press = clamp(1 - abs(fc - 2) / 3.5) if view == "b" and -1.5 < fc < 6 else 0.0
        gp = eio(clamp((bc - 0.45) / (CLICK_B - 0.08 - 0.45))) if view == "b" else 0.0
        kk = ZOOM * (1 + 0.03 * (1 - eo(clamp((f + 1) / 8), 3)))
        c.save()
        c.translate(W / 2, H / 2 + 6)
        c.scale(kk, kk)
        c.translate(-(box[0] + box[2]) / 2, -(box[1] + box[3]) / 2)
        demo_card(c, L, "b" if view == "a" else "a", other, 9.0, alpha=0.30, dim=picked)
        using = b * 2.5 if view == "a" else min(b, 0.79) * 2.5
        demo_card(c, L, view, box, 9.0, tap=using, touch=view == "a" or b < 0.8, picked=picked,
                  hover=clamp((gp - 0.9) / 0.1) * (0.0 if clicked else 1.0), press=press)
        if clicked and fc < 26:                        # the stamp's imprint spreads from the press
            p = clamp(fc / 24)
            x, y = seal_xy(box)
            hs = 22 + 96 * eo(p)
            c.drawRRect(rrect(x - hs, y - hs, x + hs, y + hs, 9 + 26 * eo(p)),
                        stroke(SEAL, 4.0 * (1 - p) + 0.5, 0.9 * (1 - p)))
        c.restore()
        if view == "b" and bc >= 0.45:
            tx, ty = _pill_on_screen(box)
            x = mix(W + 30, tx + 8, gp) - 70 * math.sin(gp * math.pi)
            y = mix(H - 250, ty + 10, gp) + 40 * math.sin(gp * math.pi)
            pointer(c, x, y, scale=3.4, press=press)
        return
    chosen = t_ >= 6.0
    rise = smooth(seg(t_, 0.0, rise_b))
    l, t, r, bt = HEAD
    ui.surface(c, TH, l, t, r, bt, fill_="field", radius=ui.PANE * K, lw=ui.RULE * K)
    c.save()
    c.clipRRect(rrect(l + 2, t + 2, r - 2, bt - 2, ui.PANE * K - 2), True)
    sw_, sh_ = 760.0, 178.0
    su, sv = 0.37, 0.50
    sun_xy = (SUN0[0], SUN0[1] + 54.0 * (1 - rise))
    na.sky(c, SUN0[0] - su * sw_, SUN0[1] - sv * sh_, sw_, sh_, 6.0, TH, night=0.20 * (1 - rise), sun=1.0,
           sun_xy=sun_xy, sun_r=SUN_R / sw_, edge=0.10, stars=0.0, moon=0.0)
    c.restore()
    c.drawRRect(rrect(l + 44, t + 50, l + 124, t + 130, ui.SMALL * K), fill(TH["selected"]))
    ui.glyph(c, "calendar", l + 84, t + 90, 50, TH["accent"])
    draw_text(c, L["dawn"], 54 * k, l + 150, t + 76, weight=640, align=0)
    draw_text(c, L["dawn_sub"], 30, l + 152, t + 130, weight=500, color=TH["secondary"], align=0)
    Headline(L["demo_head"], 80 * k, 306).draw(c, t_ - 0.5)
    for which, box, b0 in (("a", CARD_A, 0.0), ("b", CARD_B, 0.25)):
        pr, pa = pop(t_, b0, 10)
        if pa <= 0:
            continue
        c.save()
        c.translate(0, (1 - pr) * 26)
        demo_card(c, L, which, box, t_ - b0, alpha=pa, tap=t_ * 1.6 + (0 if which == "a" else 2.4),
                  picked=1.0 if chosen and which == "b" else 0.0, dim=1.0 if chosen and which == "a" else 0.0)
        c.restore()
    if veil and off == 0 and f < 16:  # the night lifts off the paper like a wiped gradation
        u = eo(clamp((f + 1) / 15), 2.4)
        from core import NIGHT, bokashi
        y = -260 + (1 - u) * (H + 380) - 120
        if y > -120:
            c.drawRect(rect(0, 0, W, max(0.0, y - 260)), fill(NIGHT["paper"]))
            bokashi(c, 0, y - 262, W, y, NIGHT["paper"], 1.0, 0.0)
    if show_pointer and chosen:       # the hand leaves the desk
        g = ein(clamp((t_ - 6.0) / 0.9), 1.8)
        pointer(c, mix(PICK[0] + 6, W + 40, g), mix(PICK[1] + 8, H + 30, g), scale=3.0)


# ---------------------------------------------------------------- the sheet, folded
# what is still unfolded after k folds, and the flap of fold k: (rect, axis, crease, direction)
LIVE = [(0.0, 0.0, float(W), float(H)), (V1 + U / 2, 0.0, float(W), float(H)),
        (V1 + U / 2, H1 + U / 2, float(W), float(H)), (V1 + U / 2, H1 + U / 2, V2 - U / 2, float(H)),
        GEO["cell"]]
FLAP = [((0.0, 0.0, V1, float(H)), "v", V1, 1), ((V1 + U / 2, 0.0, float(W), H1), "h", H1, 1),
        ((V2, H1 + U / 2, float(W), float(H)), "v", V2, -1), ((V1 + U / 2, H2, V2 - U / 2, float(H)), "h", H2, -1)]
FOLD_FRAMES = 18.0
EYE = 3400.0                                             # the lens above the desk, in pixels
SHEET = (251, 248, 241)                                  # the sheet's blank back, lying flat
UNDER = (236, 238, 229)                                  # the same paper turned from the light
SPOT_R = 22.0
_MORNING = {}


def morning(L):
    """The desk as it stood when the sheet began to fold."""
    key = L["code"]
    if key not in _MORNING:
        _MORNING[key] = snapshot(lambda cv: s_dawn(cv, 1.25, L, off=6.0, veil=False, show_pointer=False))
    return _MORNING[key]


def _spot_at(k):
    """Where the seal of the choice is on the sheet after k folds (it moves with folds 3, 4)."""
    return (PICK[0] if k < 3 else CENTRE[0], PICK[1] if k < 4 else CENTRE[1])


_SPOT_A = (1.0, 0.34, 0.30, 0.62, 0.86)                  # how strongly it shows through after k folds


def _spot(c, x, y, a, r=SPOT_R):
    """Seal ink showing through the paper."""
    if a <= 0:
        return
    p = fill(SEAL, a)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 2.2))
    c.drawCircle(x, y, r, p)


def _turn(p):
    """Angle of a flap at progress p: it lifts off slowly and comes down fast."""
    p = clamp(p)
    return math.pi * mix(p * p * (3 - 2 * p), p ** 2.4, 0.5)


def _flap_quad(k, phi):
    """Stage corners of flap k turned by phi about its crease, seen from above through a lens.
    Returned in the order of the flap's own rectangle: top left, top right, bottom right,
    bottom left."""
    (fl, ft, fr_, fb), axis, crease, dirn = FLAP[k]
    co, si = math.cos(phi), math.sin(phi)

    def see(x, y, z):
        s = EYE / (EYE - z)
        return W / 2 + (x - W / 2) * s, H / 2 + (y - H / 2) * s

    def turned(x, y):
        if axis == "v":
            d = (crease - x) * dirn                         # distance from the crease
            return see(crease - dirn * d * co, y, d * si)
        d = (crease - y) * dirn
        return see(x, crease - dirn * d * co, d * si)

    return [turned(fl, ft), turned(fr_, ft), turned(fr_, fb), turned(fl, fb)]


def _stack(c, k, since=99.0, image=None, spot=True):
    """What is still unfolded after k folds: the morning itself before the first fold, the
    blank back of the sheet after it. since: frames since the last fold landed. spot: True
    for the seal of the choice, False for none, or (x, y, alpha, radius) for another red dot
    showing through (the film's first shot)."""
    l, t, r, bt = LIVE[k]
    if k == 0:
        c.drawImage(image, 0, 0)
        return
    # a fold lands on its crease and is then pressed flat, back to the gutter's edge
    ease = (U / 2) * (1 - eo(clamp((since + 1) / 6), 3)) if since < 99 else 0.0
    axis, dirn = FLAP[k - 1][1], FLAP[k - 1][3]
    if axis == "v":
        l, r = (l - ease, r) if dirn > 0 else (l, r + ease)
    else:
        t, bt = (t - ease, bt) if dirn > 0 else (t, bt + ease)
    sh = fill((29, 54, 87), 0.20)
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5.0 + 2.5 * k))
    c.drawRect(rect(l + 2, t + 3 + 1.5 * k, r + 2, bt + 3 + 1.5 * k), sh)
    c.drawRect(rect(l, t, r, bt), fill(SHEET))
    c.drawRect(rect(l + 0.8, t + 0.8, r - 0.8, bt - 0.8), stroke(T3, 1.6, 0.42))
    if isinstance(spot, tuple):
        _spot(c, spot[0], spot[1], spot[2], spot[3])
    elif spot:
        x, y = _spot_at(k)
        _spot(c, x, y, _SPOT_A[k])


def _flap(c, k, p, image, phi=None, spot=True):
    """Fold k (0..3) at progress p: the flap turns over its crease in real perspective, with
    its shadow on what lies under it. phi, if given, is the angle itself (the first shot
    opens the folds); spot=False leaves the seal off the flap."""
    (fl, ft, fr_, fb), axis, crease, dirn = FLAP[k]
    phi = _turn(p) if phi is None else phi
    co, si = math.cos(phi), math.sin(phi)
    quad = _flap_quad(k, phi)
    m = quad_matrix((fl, ft, fr_, fb), quad)
    if m is None:
        return
    # ---- its shadow, straight down
    if axis == "v":
        far = crease - dirn * (crease - (fl if dirn > 0 else fr_)) * dirn * co
        box = (min(far, crease), ft, max(far, crease), fb)
    else:
        far = crease - dirn * (crease - (ft if dirn > 0 else fb)) * dirn * co
        box = (fl, min(far, crease), fr_, max(far, crease))
    if si > 0.02 and (box[2] - box[0]) > 2 and (box[3] - box[1]) > 2:
        sh = fill((29, 54, 87), 0.26 * si ** 0.6)
        sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3.0 + 26.0 * si))
        c.drawRect(rect(*box), sh)
    path = skia.Path()
    path.moveTo(*quad[0])
    for q in quad[1:]:
        path.lineTo(*q)
    path.close()
    c.save()
    c.clipPath(path, True)
    c.concat(m)
    src = rect(fl, ft, fr_, fb)
    if isinstance(spot, tuple):                             # the first shot: red under the flap
        sx, sy, a_back, r_ = spot
        up_spot, inside = False, a_back > 0
    else:
        sx, sy = _spot_at(k)
        inside = spot and fl <= sx <= fr_ and ft <= sy <= fb
        up_spot, a_back, r_ = inside, mix(_SPOT_A[k + 1], _SPOT_A[k], si), SPOT_R
    if phi < math.pi / 2:                                   # the side that was up
        if k == 0:
            c.drawImageRect(image, src, src, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear),
                            skia.Paint(AntiAlias=True))
        else:
            c.drawRect(src, fill(SHEET))
            if up_spot:
                _spot(c, sx, sy, _SPOT_A[k])
        c.drawRect(src, fill(T4, 0.20 * si))                # turning away from the light
    else:                                                   # its other side: blank paper
        c.drawRect(src, fill(lerp_rgb(SHEET, UNDER, si ** 0.8)))
        if inside:
            _spot(c, sx, sy, a_back, r_)
    c.restore()
    c.drawPath(path, stroke(T3, 1.6, 0.30 + 0.45 * si))


# ---------------------------------------------------------------- the first shot: the sheet, opened
OPEN_LAND = (0.5, 1.0, 1.5, 2.0)          # beats on which the four flaps land open (fold 4 first)
OPEN_FRAMES = 14.0                        # the turn of one flap: a half beat less a hair
OPEN_SPOT = (1.0, 0.74, 0.66, 0.58, 0.50) # how strongly the red shows through with k folds left


def s_unfold(c, b, L, image, dot):
    """The film opens on a small folded sheet with something red showing through it. It
    opens, last fold first, in four turns on the half beats, and is the photo of the
    whiteboard; the red is the dot sticker on the new design. It is the closing shot of the
    film played the other way: the same creases, the same cell, the same point."""
    _ground(c)
    x, y, r = dot
    f = b * BEAT * FPS
    lands = [beat_frame(v) for v in OPEN_LAND]   # on the frames of their sounds
    k = 4                                  # folds still closed
    for j, fl in enumerate(lands):
        if f >= fl:
            k = 3 - j
    if k == 0:
        c.drawImage(image, 0, 0)
        return
    turning = None                         # flap k - 1 opens while f is in its turn
    j = 4 - k
    if f > lands[j] - OPEN_FRAMES:
        turning = k - 1
    spot = (x, y, OPEN_SPOT[k if turning is None else k - 1], r * 1.12)
    if turning is None:
        _stack(c, k, 99.0, image, spot=spot)
        return
    p = clamp((f - (lands[j] - OPEN_FRAMES)) / OPEN_FRAMES)
    (fl_, ft, fr_, fb), axis, crease, dirn = FLAP[turning]
    c.save()                               # what stays put, on the far side of the crease
    if axis == "v":
        c.clipRect(rect(crease, 0, W, H) if dirn > 0 else rect(0, 0, crease, H), True)
    else:
        c.clipRect(rect(0, crease, W, H) if dirn > 0 else rect(0, 0, W, crease), True)
    _stack(c, turning, 99.0, image, spot=spot)
    c.restore()
    phi = math.pi - _turn(p)
    _flap(c, turning, p, image, phi=phi, spot=False)
    if phi > math.pi / 2:                  # where the flap still covers the dot, the red shows through it
        c.save()
        c.clipPath(poly_path(_flap_quad(turning, phi)), True)
        _spot(c, x, y, OPEN_SPOT[k], r * 1.12)
        c.restore()


def mosaic(c, k, alpha=1.0):
    """The tiles uncovered so far."""
    for i in range(k):
        l, t, r, b = GEO["tiles"][i]
        c.drawRect(rect(l, t, r, b), fill(mark.TONES[i], alpha))


def lockup(c, L, cx, cy, icon, *, word=1.0, dx=0.0, alpha=1.0, icon_alpha=1.0):
    """The mark with its name, as the approved lockup."""
    return mark.draw_lockup(c, cx, cy, icon, word=word, dx=dx, alpha=alpha, icon_alpha=icon_alpha)[:2]


def lockup_width(L, icon):
    return mark.lockup_size(icon)[0]


ICON = 300.0
LOCK_Y = 418.0
TITLE_Y = 676.0
COMING_Y = 762.0


def rest_frames(morph_f=16.0):
    """Frames from the start of the morph until nothing in the picture moves any more."""
    return morph_f + 6.0


def s_fold(c, b, L, lead=0.75, step=1.0, hold_f=38.0, morph_f=16.0, at=None):
    """Four folds, then the dot, then the mark. lead: beats before the first fold lands.
    step: beats between folds. hold_f: frames the dot fills the frame before it shrinks into
    the mark. at: the beat this shot is cut in on, so that every fold and the dot land on the
    frames of their sounds."""
    _ground(c)
    if at is not None:
        b = warp(b, at, [lead + i * step for i in range(5)])
    tau = (b - lead) / step                   # folds land at tau = 0, 1, 2, 3; the dot at 4
    img = morning(L)
    dur = FOLD_FRAMES / (BEAT * FPS) / step   # the turn of a flap, in tau
    landed = int(clamp(math.floor(tau + 1e-6) + 1, 0, 4))
    if tau < 4.0 - 1e-6:
        k = landed                            # folds done; flap k is the one in the air (if any)
        turning = k < 4 and tau > k - dur
        mosaic(c, k + 1 if turning else k)    # the tile a lifting flap uncovers is already there
        since = beat_f((tau - (k - 1)) * step) if k > 0 else 99.0
        if turning:
            # the part of the sheet that stays: clipped to what the next fold leaves unfolded
            l, t, r, bt = LIVE[k + 1]
            c.save()
            (fl, ft, fr_, fb), axis, crease, dirn = FLAP[k]
            if axis == "v":
                c.clipRect(rect(crease, 0, W, H) if dirn > 0 else rect(0, 0, crease, H), True)
            else:
                c.clipRect(rect(0, crease, W, H) if dirn > 0 else rect(0, 0, W, crease), True)
            _stack(c, k, since, img)
            c.restore()
            _flap(c, k, clamp((tau - (k - dur)) / dur), img)
        else:
            kick = 1 + 0.012 * (1 - eo(clamp((since + 1) / 7), 3))
            l, t, r, bt = LIVE[k]
            c.save()
            c.translate((l + r) / 2, (t + bt) / 2)
            c.scale(kick, kick)
            c.translate(-(l + r) / 2, -(t + bt) / 2)
            _stack(c, k, since, img)
            c.restore()
        return
    # ---- the dot: the seal of the choice, all that is left of the sheet
    f = max(0.0, beat_f((tau - 4.0) * step))
    mosaic(c, 4)
    cx, cy = CENTRE
    grow = settle(clamp((f + 1) / 11))
    l, t, r, bt = GEO["cell"]
    gone = ein(clamp((f + 1) / 6), 1.6)
    if gone < 1:                              # the folded sheet draws in under the seal
        c.save()
        c.translate(cx, cy)
        c.scale(1 - gone, 1 - gone)
        c.translate(-cx, -cy)
        _stack(c, 4, 99.0, img, spot=False)
        c.restore()
    tm = f - hold_f                           # frames into the morph
    m = eio(clamp(tm / morph_f))              # the frame becomes the mark
    icon = ICON
    lw = lockup_width(L, icon)
    ix, iy = W / 2 - lw / 2, LOCK_Y - icon / 2
    if m <= 0:
        c.drawCircle(cx, cy, (DOT_R + U) * grow, fill(PAPER))
        c.drawCircle(cx, cy, mix(SPOT_R, DOT_R, grow), fill(SEAL))
        return
    _ground(c)
    x, y = mix(0.0, ix, m), mix(0.0, iy, m)
    w, h = mix(W, icon, m), mix(H, icon, m)
    u = mix(U, icon * mark.U / mark.S, m)
    mark.draw_mosaic(c, x, y, w, h, u=u, corner=m, dot_r=mix(DOT_R, icon * mark.DOT_R / mark.S, m))
    # the name was under the sheet all along: the right edge uncovers it as the sheet draws in,
    # so the two never overlap
    fw = tm - morph_f * 0.45
    if fw > 0:
        pw = eo(clamp(fw / (morph_f * 0.55)), 3.0)
        c.save()
        c.clipRect(rect(x + w + icon * 0.085, 0, W, H), True)
        lockup(c, L, W / 2, LOCK_Y, icon, word=clamp(fw / 5), dx=(1 - pw) * -30, icon_alpha=0.0)
        c.restore()
    ft = tm - (morph_f - 4)                   # once the sheet has drawn clear of the line below
    if ft > 0:
        pt = eo(clamp(ft / 9), 3.0)
        draw_text(c, L["title"], 66, W / 2, TITLE_Y + (1 - pt) * 14, weight=560, alpha=clamp(ft / 5), tracking=0.06)
    fc = tm - (morph_f - 1)
    if fc > 0:
        pc = eo(clamp(fc / 7), 3.0)           # at rest rest_frames() after the morph began
        draw_text(c, L["coming"], 36, W / 2, COMING_Y + (1 - pc) * 10, weight=520, color=TH["secondary"],
                  alpha=clamp(fc / 5), tracking=0.30)
