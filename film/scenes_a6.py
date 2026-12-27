"""Act six: morning. Two finished demos, one call left to make; then the whole frame folds
into the mark.

The desk is paper again. Demo A and Demo B sit side by side with what was measured, and the
last decision is handed back. Then the picture is folded in half, clockwise, four times.
Each fold lays a thicker stack of paper on a smaller area, so each area it leaves behind is
printed one step deeper: 1/2, 1/4, 1/8, 1/16. What remains of the series is the dawn sun,
which the four folds carry exactly onto the centre of the last cell: the dot of the mark.
"""
import math

import numpy as np
import skia

import fragments as fr
import mark
import nature as na
import ui
from core import (BEAT, DAY, FPS, H, INTER, PAPER, SEAL, T1, T2, T3, T4, W, Headline, beat_f, clamp,
                  draw_quad, draw_text, ein, eio, eo, fill, lerp_rgb, lt, mix, pointer, pop, rect,
                  rrect, seg, settle, smooth, snapshot, stroke, text_w, warp)

TH = DAY
K = 2.4
U = H * mark.U / mark.S                                    # the gutter of the full-frame mosaic
GEO = mark.converge(0.0, 0.0, float(W), float(H), U)
CENTRE = GEO["centre"]                                     # (1216.875, 691.875)
V1, H1 = W / 2 + U / 2, H / 2 + U / 2                      # the four creases
V2 = GEO["cell"][2] + U / 2
H2 = GEO["cell"][3] + U / 2
SUN0 = (CENTRE[0], CENTRE[1] - H / 2)                      # where the sun must stand to land on the dot
SUN_R = 31.0
PICK = (2 * V1 - CENTRE[0], 2 * H2 - CENTRE[1])              # the empty seal folds onto the dot as well
DOT_R = mark.dot_radius(H, U)
HEAD = (120.0, 62.0, 1800.0, 240.0)
CARD_A = (120.0, 372.0, 955.0, 1012.0)
CARD_B = (965.0, 372.0, 1800.0, 1012.0)


def _ground(c):
    c.clear(0xFF000000 | (PAPER[0] << 16) | (PAPER[1] << 8) | PAPER[2])


def _touch(c, x, y, t, alpha=1.0):
    """Where a finger is: a small ink tile that lands on each tap."""
    u = t % 1.0
    s = 15.0 * (1 + 0.7 * (1 - eo(clamp(u / 0.35), 3)))
    c.drawRRect(rrect(x - s, y - s, x + s, y + s, 7), fill(T4, 0.30 * alpha))
    c.drawRRect(rrect(x - s, y - s, x + s, y + s, 7), stroke(T4, 2.2, 0.85 * alpha))


def demo_card(c, L, which, box, b, alpha=1.0, tap=0.0, touch=False):
    """A finished demo: the screen itself, live, and what was measured."""
    l, t, r, bt = box
    k = L["k"]
    ui.surface(c, TH, l, t, r, bt, radius=ui.PANE * K, lw=ui.RULE * K, alpha=alpha)
    ui.register(c, l + 44, t + 38, scale=K, alpha=alpha)
    title = L["demo_a"] if which == "a" else L["demo_b"]
    sub = L["demo_a_sub"] if which == "a" else L["demo_b_sub"]
    draw_text(c, title, 58 * k, l + 372, t + 118, weight=660, alpha=alpha, align=0)
    draw_text(c, sub, 34 * k, l + 374, t + 184, weight=500, color=TH["secondary"], alpha=alpha, align=0)
    px, py, pw, ph = l + 56, t + 84, 262.0, 500.0
    step = int(tap) % 5
    if which == "a":
        fr.phone_old(c, px, py, pw, ph, rows=4, summary=True, a=alpha, tap=step if step < 4 else None,
                     paper=TH["field"])
        if touch and step < 4:
            _touch(c, px + pw * 0.72, py + ph * (0.26 + 0.151 * step + 0.062), tap, alpha)
    else:
        fr.phone_new(c, px, py, pw, ph, a=alpha, tap="cta" if step >= 3 else None, paper=TH["field"])
        if touch:
            tx, ty = ((0.28, 0.52), (0.72, 0.52), (0.5, 0.24), (0.5, 0.895), (0.5, 0.895))[step]
            _touch(c, px + pw * tx, py + ph * ty, tap, alpha)
    y = t + 290
    pr, pa = pop(b, 1.0, 9)
    draw_text(c, L["m_steps"], 28, l + 374, y, weight=520, color=TH["secondary"], alpha=pa * alpha, align=0)
    draw_text(c, L["a_steps"] if which == "a" else L["b_steps"], 84, l + 372, y + 78 + (1 - pr) * 10, weight=620,
              alpha=pa * alpha, align=0)
    for j, s in enumerate((L["m_tests"], L["m_ok"])):
        pr, pa = pop(b, 1.5 + 0.5 * j, 9)
        yy = y + 166 + j * 58
        ui.check_disc(c, TH, l + 394, yy, 20, alpha=pa * alpha, k=settle(pr))
        draw_text(c, s, 34 * k, l + 430, yy, weight=560, alpha=pa * alpha, align=0)
    ui.pill(c, TH, L["open"], r - 44, t + 78, h=30 * K, pad=13 * K, size=13 * K, alpha=alpha, align=1.0,
            radius=ui.SMALL * K, icon="arrow_up")


def s_dawn(c, b, L, show_pointer=True, rise_b=6.0, pick_b=3.0, veil=True, view="both", off=0.0,
           quick=False):
    """The night lifts; two demos are on the desk and the decision is yours. view "a" / "b"
    cuts in close on one demo while it is being used; off is what had already played."""
    _ground(c)
    k = L["k"]
    f = beat_f(b)
    t_ = b + off
    if view != "both":                # one demo, close, in use
        box = CARD_A if view == "a" else CARD_B
        kk = 1.46 * (1 + 0.03 * (1 - eo(clamp((f + 1) / 8), 3)))
        c.save()
        c.translate(W / 2, H / 2 + 6)
        c.scale(kk, kk)
        c.translate(-(box[0] + box[2]) / 2, -(box[1] + box[3]) / 2)
        other = CARD_B if view == "a" else CARD_A
        demo_card(c, L, "b" if view == "a" else "a", other, 9.0, alpha=0.30)
        demo_card(c, L, view, box, 9.0, tap=b * 2.5, touch=True)
        c.restore()
        return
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
    if quick:                      # the 15 s film: the whole line at once
        Headline([(g[0], 0.0) for g in L["demo_head"]], 80 * k, 306).draw(c, t_, nframes=6)
    else:
        Headline(L["demo_head"], 80 * k, 306).draw(c, t_ - 0.5)
    for which, box, b0 in (("a", CARD_A, 0.0), ("b", CARD_B, 0.25)):
        pr, pa = pop(t_, b0, 10)
        if pa <= 0:
            continue
        c.save()
        c.translate(0, (1 - pr) * 26)
        demo_card(c, L, which, box, t_ - b0, alpha=pa, tap=t_ * 1.6 + (0 if which == "a" else 2.4))
        c.restore()
    pr, pa = pop(t_, pick_b, 10)
    if pa > 0:                       # the one thing left: an empty seal, bridging the two
        s = L["pick"]
        w = text_w(s, 34 * k, 620) + 118
        bx, cy = PICK[0], PICK[1] + (1 - pr) * 12          # the empty seal: it folds onto the dot too
        x0 = bx - 46
        ui.surface(c, TH, x0, cy - 42, x0 + w, cy + 42, fill_="surface", radius=ui.SMALL * K,
                   edge="outline", lw=ui.RULE * K, alpha=pa)
        c.drawRRect(rrect(bx - 20, cy - 20, bx + 20, cy + 20, 8), stroke(SEAL, 3.4, pa))
        draw_text(c, s, 34 * k, bx + 40, cy, weight=620, alpha=pa, align=0)
    if veil and off == 0 and f < 16:  # the night lifts off the paper like a wiped gradation
        u = eo(clamp((f + 1) / 15), 2.4)
        from core import NIGHT, bokashi
        y = -260 + (1 - u) * (H + 380) - 120
        if y > -120:
            c.drawRect(rect(0, 0, W, max(0.0, y - 260)), fill(NIGHT["paper"]))
            bokashi(c, 0, y - 262, W, y, NIGHT["paper"], 1.0, 0.0)
    if show_pointer and t_ >= 6.0:
        g = eio(clamp((t_ - 6.0) / 1.3))
        pointer(c, mix(1360, PICK[0] + 150, g) + 46 * math.sin(g * math.pi), mix(1150, PICK[1] + 62, g),
                scale=3.0)


# ---------------------------------------------------------------- the folded stacks
def _density(rgb):
    """Ink on paper for every pixel (0 paper .. 1 indigo) and how much of it is seal."""
    x = rgb.astype(np.float32) / 255.0
    lin = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    ls = np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)
    d = np.clip((94.6 - ls) / (94.6 - 22.1), 0, 1)
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    m = np.clip((r - np.maximum(g, b) - 0.16) / 0.22, 0, 1)
    return d * (1 - m), m


_RAMP = [(0.0, PAPER), (0.20, T1), (0.46, T2), (0.74, T3), (1.0, T4)]


def _print(d, m):
    out = np.zeros(d.shape + (3,), np.float32)
    xs = [s for s, _ in _RAMP]
    for ch in range(3):
        out[..., ch] = np.interp(d, xs, [rgb[ch] for _, rgb in _RAMP])
    out = out * (1 - m[..., None]) + np.array(SEAL, np.float32) * m[..., None]
    return np.rint(out).astype(np.uint8)


def _image(rgb):
    rgba = np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)])
    return skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType)


_STACKS = {}


def stacks(L):
    """S0 (the morning as it stood) and the four printed stacks, as full-frame images."""
    key = L["code"]
    if key in _STACKS:
        return _STACKS[key]
    s0 = snapshot(lambda cv: s_dawn(cv, 9.0, L, show_pointer=False, veil=False))
    a0 = np.ascontiguousarray(s0.toarray(colorType=skia.kRGBA_8888_ColorType)[:, :, :3])
    d, m = _density(a0)

    def lay(d0, m0, d1, m1):
        return 1 - (1 - d0) * (1 - 0.82 * d1), np.maximum(m0, m1)

    v1, h1, v2, h2 = int(round(V1)), int(round(H1)), int(round(V2)), int(round(H2))
    imgs = [s0]
    # 1: the left half onto the right
    mir = np.zeros_like(d), np.zeros_like(m)
    n = min(v1, W - v1)
    mir[0][:, v1:v1 + n] = d[:, v1 - n:v1][:, ::-1]
    mir[1][:, v1:v1 + n] = m[:, v1 - n:v1][:, ::-1]
    d, m = lay(d, m, *mir)
    imgs.append(_image(_print(d, m)))
    # 2: the top onto the bottom
    mir = np.zeros_like(d), np.zeros_like(m)
    n = min(h1, H - h1)
    mir[0][h1:h1 + n] = d[h1 - n:h1][::-1]
    mir[1][h1:h1 + n] = m[h1 - n:h1][::-1]
    d, m = lay(d, m, *mir)
    imgs.append(_image(_print(d, m)))
    # 3: the right onto the left
    mir = np.zeros_like(d), np.zeros_like(m)
    n = min(W - v2, v2)
    mir[0][:, v2 - n:v2] = d[:, v2:v2 + n][:, ::-1]
    mir[1][:, v2 - n:v2] = m[:, v2:v2 + n][:, ::-1]
    d, m = lay(d, m, *mir)
    imgs.append(_image(_print(d, m)))
    # 4: the bottom onto the top
    mir = np.zeros_like(d), np.zeros_like(m)
    n = min(H - h2, h2)
    mir[0][h2 - n:h2] = d[h2:h2 + n][::-1]
    mir[1][h2 - n:h2] = m[h2:h2 + n][::-1]
    d, m = lay(d, m, *mir)
    imgs.append(_image(_print(d, m)))
    _STACKS[key] = imgs
    return imgs


# what is still unfolded after k folds, the flap of fold k, its crease and its tile
LIVE = [(0.0, 0.0, float(W), float(H)), (V1 + U / 2, 0.0, float(W), float(H)),
        (V1 + U / 2, H1 + U / 2, float(W), float(H)), (V1 + U / 2, H1 + U / 2, V2 - U / 2, float(H)),
        GEO["cell"]]
FLAP = [((0.0, 0.0, V1, float(H)), "v", V1, 1), ((V1 + U / 2, 0.0, float(W), H1), "h", H1, 1),
        ((V2, H1 + U / 2, float(W), float(H)), "v", V2, -1), ((V1 + U / 2, H2, V2 - U / 2, float(H)), "h", H2, -1)]
FOLD_FRAMES = 13.0
BACK = (229, 233, 222)                                   # the other side of the sheet


def _flap(c, img, k, p):
    """Fold k (0..3) at progress p: the flap turns over its crease."""
    (fl, ft, fr_, fb), axis, crease, dirn = FLAP[k]
    phi = math.pi * eio(p)
    s = 1 + 0.20 * math.sin(phi)
    co = math.cos(phi)
    if axis == "v":
        w = fr_ - fl
        xf = crease - dirn * w * co
        cy, hh = (ft + fb) / 2, (fb - ft) / 2
        free = [(xf, cy - hh * s), (xf, cy + hh * s)]
        hinge = [(crease, ft), (crease, fb)]
        quad = [free[0], hinge[0], hinge[1], free[1]] if dirn > 0 else [hinge[0], free[0], free[1], hinge[1]]
    else:
        h = fb - ft
        yf = crease - dirn * h * co
        cx, hw = (fl + fr_) / 2, (fr_ - fl) / 2
        free = [(cx - hw * s, yf), (cx + hw * s, yf)]
        hinge = [(fl, crease), (fr_, crease)]
        quad = [free[0], free[1], hinge[1], hinge[0]] if dirn > 0 else [hinge[0], hinge[1], free[1], free[0]]
    path = skia.Path()
    path.moveTo(*quad[0])
    for q in quad[1:]:
        path.lineTo(*q)
    path.close()
    if phi < math.pi / 2:                                  # its face, darkening as it lifts
        draw_quad(c, img, quad, src=(fl, ft, fr_, fb))
        c.drawPath(path, fill(T4, 0.16 * math.sin(phi)))
    else:                                                  # its back: washi, the print showing through
        c.drawPath(path, fill(lerp_rgb(BACK, T1, 0.25 * math.sin(phi))))
        draw_quad(c, img, quad, src=(fl, ft, fr_, fb), alpha=0.20)
    c.drawPath(path, stroke(T3, 1.6, 0.5 * math.sin(phi)))


def mosaic(c, k, alpha=1.0):
    """The tiles printed so far."""
    for i in range(k):
        l, t, r, b = GEO["tiles"][i]
        c.drawRect(rect(l, t, r, b), fill(mark.TONES[i], alpha))


def lockup(c, L, cx, cy, icon, *, word=1.0, dx=0.0, alpha=1.0, icon_alpha=1.0):
    """The mark with its name: 奇异点 as the approved lockup, Oddot set plainly in Inter."""
    if L["code"] == "zh":
        return mark.draw_lockup(c, cx, cy, icon, word=word, dx=dx, alpha=alpha, icon_alpha=icon_alpha)[:2]
    size = icon * 0.56
    line = lt.shape(INTER, L["brand"], tracking=-0.025, axes={"wght": 700, "opsz": 32})
    placed = line.place(size, 0.0, 0.0)
    bb = placed.path.computeTightBounds() if hasattr(placed, "path") else None
    path = skia.Path()
    for cl in placed.clusters:
        path.addPath(cl.path)
    bb = path.computeTightBounds()
    w = icon * 1.25 + bb.right()
    x, y = cx - w / 2, cy - icon / 2
    if icon_alpha > 0:
        mark.draw_mark(c, x, y, icon, alpha * icon_alpha)
    if word > 0:
        c.save()
        c.translate(x + icon * 1.25 + dx, cy - (bb.top() + bb.bottom()) / 2)
        c.drawPath(path, fill(T4, alpha * word))
        c.restore()
    return x, y


def lockup_width(L, icon):
    if L["code"] == "zh":
        return mark.lockup_size(icon)[0]
    line = lt.shape(INTER, L["brand"], tracking=-0.025, axes={"wght": 700, "opsz": 32})
    path = skia.Path()
    for cl in line.place(icon * 0.56, 0.0, 0.0).clusters:
        path.addPath(cl.path)
    return icon * 1.25 + path.computeTightBounds().right()


ICON = 300.0
LOCK_Y = 418.0
TITLE_Y = 676.0
COMING_Y = 762.0


def rest_frames(morph_f=16.0):
    """Frames from the start of the morph until nothing in the picture moves any more."""
    return morph_f + 6.0


def s_fold(c, b, L, lead=0.5, step=1.0, hold_f=38.0, morph_f=16.0, at=None):
    """Four folds, then the dot, then the mark. lead: beats before the first fold lands.
    step: beats between folds (0.5 in the 15 s film). hold_f: frames the dot fills the frame
    before it shrinks into the mark. at: the beat this shot is cut in on, so that every fold
    and the dot land on the frames of their sounds."""
    _ground(c)
    if at is not None:
        b = warp(b, at, [lead + i * step for i in range(5)])
    tau = (b - lead) / step                   # folds land at tau = 0, 1, 2, 3; the dot at 4
    imgs = stacks(L)
    dur = FOLD_FRAMES / (BEAT * FPS) / step   # the turn of a flap, in tau
    landed = int(clamp(math.floor(tau + 1e-6) + 1, 0, 4))
    if tau < 4.0 - 1e-6:
        k = landed                            # folds done; flap k is the one in the air (if any)
        mosaic(c, k)
        if k < 4 and tau > k - dur:           # the area the turning flap is leaving, already printed
            l, t, r, bt = GEO["tiles"][k]
            c.drawRect(rect(l, t, r, bt), fill(mark.TONES[k]))
        l, t, r, bt = LIVE[k]
        since = beat_f((tau - (k - 1)) * step) if k > 0 else 99.0
        kick = 1 + 0.014 * (1 - eo(clamp((since + 1) / 7), 3))
        c.save()
        c.clipRect(rect(l, t, r, bt), True)
        c.translate((l + r) / 2, (t + bt) / 2)
        c.scale(kick, kick)
        c.translate(-(l + r) / 2, -(t + bt) / 2)
        c.drawImage(imgs[k], 0, 0)
        c.restore()
        if k < 4 and tau > k - dur:
            _flap(c, imgs[k], k, clamp((tau - (k - dur)) / dur))
        return
    # ---- the dot: what was left of the series
    f = max(0.0, beat_f((tau - 4.0) * step))
    mosaic(c, 4)
    cx, cy = CENTRE
    grow = settle(clamp((f + 1) / 11))
    l, t, r, bt = GEO["cell"]
    gone = ein(clamp((f + 1) / 6), 1.6)
    if gone < 1:
        c.save()
        c.clipRect(rect(l, t, r, bt), True)
        c.translate(cx, cy)
        c.scale(1 - gone, 1 - gone)
        c.translate(-cx, -cy)
        c.drawImage(imgs[4], 0, 0)
        c.restore()
    tm = f - hold_f                           # frames into the morph
    m = eio(clamp(tm / morph_f))              # the frame becomes the mark
    icon = ICON
    lw = lockup_width(L, icon)
    ix, iy = W / 2 - lw / 2, LOCK_Y - icon / 2
    if m <= 0:
        c.drawCircle(cx, cy, (DOT_R + U) * grow, fill(PAPER))
        c.drawCircle(cx, cy, mix(SUN_R, DOT_R, grow), fill(SEAL))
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
        draw_text(c, L["title"], 66 if L["code"] == "zh" else 58, W / 2, TITLE_Y + (1 - pt) * 14, weight=560,
                  alpha=clamp(ft / 5), tracking=0.06 if L["code"] == "zh" else -0.01)
    fc = tm - (morph_f - 1)
    if fc > 0:
        pc = eo(clamp(fc / 7), 3.0)           # at rest rest_frames() after the morph began
        draw_text(c, L["coming"], 36, W / 2, COMING_Y + (1 - pc) * 10, weight=520, color=TH["secondary"],
                  alpha=clamp(fc / 5), tracking=0.30 if L["code"] == "zh" else 0.12)
