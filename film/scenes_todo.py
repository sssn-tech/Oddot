"""The build: today's list is already in order, and one tap lifts the plane off its button."""
import math

import numpy as np
import skia

import plane
import sources as so
from core import (CUBIC, H, W, Headline, Pose, accent_shader, beat_f, clamp, cover, crop,
                  draw_text, ein, eio, eo, fill, glow, image, mix, plate, pointer, pop, ramp, rect,
                  rrect, seg, smooth, stroke, text)
from scenes_flight import SIZE, cargo, pose_at, tail_of

TODO_SRC = (428, 400, 1851, 742)
TODO_CARD = (448, 420, 1831, 722)
ROW_END = [522, 619, 722]
BTN = (1731.5, 475.0)           # centre of the paper-plane button in the capture
BTN_BG = (43, 56, 65)
TODO_POSE = dict(cx=W / 2, cy=670, scale=1.3)
DATE = dict(zh=(630, 748), en=(630, 778))   # x-range of the first row's date in the capture


def _todo_plate(c, img, pose, height, *, dim=0.0, alpha=1.0, press=0.0, bare=False):
    l, t, r, b = TODO_CARD

    def inner(c):
        if height > 2:
            clip = rrect(l, t, r, t + height, 27)
            c.save()
            c.clipRRect(clip, True)
            c.drawImageRect(img, rect(*TODO_CARD), rect(*TODO_CARD), CUBIC, skia.Paint(AntiAlias=True))
            if dim > 0:
                cover(c, (l, ROW_END[0], r, b), (48, 48, 48), dim)
            c.restore()
            c.drawRRect(clip, stroke((255, 255, 255), 1.0, 0.09))
            px, py = BTN
            if press > 0:
                cover(c, (px - 30, py - 30, px + 30, py + 30), (48, 48, 48))
                crop(c, img, (px - 30, py - 30, px + 30, py + 30), scale=1 - 0.16 * press)
            if bare:    # the glyph has left the button
                c.drawCircle(px, py, 17.5, fill(BTN_BG))

    plate(c, img, pose, inner=inner, border=0, radius=0, alpha=alpha, base=False)


def _pointer_at(pose, gp):
    """The pointer's glide from the lower right to the paper-plane button."""
    sx, sy = pose.pt(*BTN)
    return mix(1500, sx + 4, gp) + 42 * math.sin(gp * math.pi), mix(980, sy + 6, gp)


def s_todos(c, b, L, glide_b=2.8):
    """Three rows, in priority order. The first one carries the time nobody typed."""
    k = L["k"]
    img = image(f"{L['code']}-tasks")
    pose = Pose(TODO_SRC, **TODO_POSE)
    top = TODO_CARD[1]
    h = 0.0
    for i, end in enumerate(ROW_END):
        h = mix(h, end - top, eo(ramp(b, float(i), 9), 4))
    _todo_plate(c, img, pose, h)
    pr, pa = pop(b, 2.5, 11)
    if pa > 0:
        x0, x1 = DATE[L["code"]]
        ax, ay = pose.pt(x0, 505)
        bx, _ = pose.pt(x1, 505)
        pen = stroke((255, 255, 255), 3.0, pa)
        pen.setShader(accent_shader(ax, bx))
        pen.setStrokeCap(skia.Paint.kRound_Cap)
        c.drawLine(ax, ay, mix(ax, bx, pr), ay, pen)
        cx_, cy_ = pose.pt(x1 + 22, 491)
        cap = L["from_audio"]
        size = 30 * k
        tw = text(cap, size, 520)
        w = tw.ink[2] - tw.ink[0]
        box = (cx_, cy_ - 30, cx_ + 44 + 14 + w + 26, cy_ + 30)
        dx = (1 - pr) * -16
        c.drawRRect(rrect(box[0] + dx, box[1], box[2] + dx, box[3], 30), fill((16, 26, 48), pa))
        c.drawRRect(rrect(box[0] + dx, box[1], box[2] + dx, box[3], 30), stroke((63, 160, 255), 1.6, 0.9 * pa))
        so.icon(c, L, "zoom", box[0] + 34 + dx, cy_, 40, pa)
        draw_text(c, cap, size, box[0] + 64 + dx, cy_, weight=520, color=(190, 220, 255), alpha=pa, align=0)
    if b >= glide_b:
        x, y = _pointer_at(pose, eio(clamp((b - glide_b) / (4.0 - glide_b))))
        pointer(c, x, y)
    Headline(L["todos"], 92 * k, 300, accent=1).draw(c, b)


# ------------------------------------------------------------------ one tap, and it lifts
GLYPH_PX = 20.3 / 1.3       # stage pixels per model unit of the glyph, per unit of pose scale
END_PX = SIZE * plane.F / 1250.0


def _heading(u):
    """From the glyph's 45 degrees to the flight's first heading."""
    a = np.array([math.cos(math.radians(-45)), math.sin(math.radians(-45)), 0.0])
    z = pose_at(0.0)[1]
    v = a + (z - a) * u
    return v / np.linalg.norm(v)


def s_tap(c, b, L, press_b=0.0, zoom_b=1.0, end_b=8.0, hook_b=2.0, hook_gap=0.5, title=True,
          glide=0.0):
    """The press lands on the downbeat. The button's glyph folds up and rises while the six
    scraps hook on. The last frame is the first frame of the flight."""
    k = L["k"]
    img = image(f"{L['code']}-tasks")
    z = ein(clamp((b - zoom_b) / (end_b - zoom_b)), 2.7)
    base = Pose(TODO_SRC, **TODO_POSE)
    bx, by = base.pt(*BTN)
    ex, ey = W / 2, H / 2 + plane.F * 20 / 1250.0
    off = press_b + 0.2
    lift = smooth(seg(b, off, end_b))
    zoom = (END_PX / (GLYPH_PX * TODO_POSE["scale"] * 2.35)) ** z
    ax, ay = mix(bx, ex, eio(z)), mix(by, ey, eio(z))
    pose = Pose(TODO_SRC, ax, ay, TODO_POSE["scale"] * zoom, anchor=BTN)
    f = beat_f(b - press_b)
    press = clamp(1 - abs(f - 3) / 4) if 0 <= f < 8 else 0.0
    left = end_b - zoom_b
    ui = 1 - smooth(seg(b, zoom_b + left * 0.74, zoom_b + left * 0.95))
    gone = b >= off
    _todo_plate(c, img, pose, TODO_CARD[3] - TODO_CARD[1], dim=0.62 * eo(ramp(b, 0, 10)),
                press=press, alpha=ui, bare=gone)
    sx, sy = pose.pt(*BTN)
    if f >= 0 and z < 0.3:
        p = clamp(f / 22)
        ring = stroke((90, 170, 255), 3.0 * (1 - p) + 0.6, 0.9 * (1 - p))
        c.drawCircle(sx, sy, pose.scale * (26 + 58 * eo(p)), ring)
    px_ = GLYPH_PX * pose.scale * (1 + 1.35 * lift)
    zc = SIZE * plane.F / px_
    pos = np.array([(sx - W / 2) * zc / plane.F, (sy - H / 2) * zc / plane.F, zc])
    head = _heading(smooth(seg(b, off + 0.2 * (end_b - off), end_b)))
    hover = (1 - z) * lift * 0.10 * math.sin(b * math.pi * 2)
    cargo(c, L, 0.0, intro=(b - hook_b) * 0.5 / hook_gap,
          tail=plane.project(tail_of(pos, head, (0.0, 0.0, -1.0), hover)[None])[0])
    if gone:
        glow(c, sx, sy, px_ * 1.6, (40, 120, 255), 0.22 * smooth(seg(b, off, off + 1.2)) * ui)
        plane.draw(c, pos, head, (0.0, 0.0, -1.0), SIZE, bank=hover,
                   fold=0.06 + 0.39 * smooth(seg(b, off, off + 0.9)),
                   flat=1 - smooth(seg(b, off, off + 1.0)), pleats=px_ > 120)
    if b < press_b + 0.9:
        gp = eio(clamp(b / glide)) if glide > 0 else 1.0
        x, y = _pointer_at(pose, gp)
        away = smooth(seg(b, press_b + 0.35, press_b + 0.9))
        pointer(c, x + 90 * away, y + 120 * away, press=press)
    if title and b < 2.2:
        Headline(L["tap"], 92 * k, 300).draw(c, b, alpha=1 - smooth(seg(b, 1.75, 2.2)))
