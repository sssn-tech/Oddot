"""Act two (the drop): the planned day, the caught deadline, one tap, agents at work."""
import math

import skia

from core import (ACCENT, BEAT, BLUE, FPS, GREY, H, W, WHITE, Headline, Pose, accent_shader,
                  clamp, col, cover, crop, draw_text, ein, eio, eo, fill, image, land, mix, plate,
                  pointer, ramp, rect, rrect, settle, stroke, text, baseline_for)

BG = (39, 39, 39)

# ------------------------------------------------------------------ to-dos
TODO_SRC = (428, 400, 1851, 742)
TODO_CARD = (448, 420, 1831, 722)
ROW_END = [522, 619, 722]
PLANE = (1731, 474)
TODO_POSE = dict(cx=W / 2, cy=670, scale=1.3)


def _todo_plate(c, img, pose, height, *, dim=0.0, alpha=1.0, press=0.0, extra=None):
    l, t, r, b = TODO_CARD

    def inner(c):
        if height > 2:
            clip = rrect(l, t, r, t + height, 27)
            c.save()
            c.clipRRect(clip, True)
            c.drawImageRect(img, rect(*TODO_CARD), rect(*TODO_CARD),
                            skia.SamplingOptions(skia.CubicResampler.Mitchell()),
                            skia.Paint(AntiAlias=True))
            if dim > 0:
                cover(c, (l, ROW_END[0], r, b), (48, 48, 48), dim)
            c.restore()
            c.drawRRect(clip, stroke((255, 255, 255), 1.0, 0.09))
            if press > 0:
                px, py = PLANE
                cover(c, (px - 30, py - 30, px + 30, py + 30), (48, 48, 48))
                crop(c, img, (px - 30, py - 30, px + 30, py + 30), scale=1 - 0.16 * press)
        if extra:
            extra(c)

    plate(c, img, pose, inner=inner, border=0, radius=0, alpha=alpha, base=False)


def s_todos(c, b, L):
    k = L["k"]
    img = image(f"{L['code']}-tasks")
    pose = Pose(TODO_SRC, **TODO_POSE)
    top = TODO_CARD[1]
    h = 0.0
    for i, end in enumerate(ROW_END):
        h = mix(h, end - top, eo(ramp(b, float(i), 9), 4))
    _todo_plate(c, img, pose, h)
    Headline(L["todos"], 92 * k, 300, accent=1).draw(c, b)


def s_tap(c, b, L):
    """Back on the same list. The pointer finds the paper plane; the tap opens Work."""
    k = L["k"]
    img = image(f"{L['code']}-tasks")
    press_b = 2.0
    zoom_b = 3.0
    z = ein(ramp(b, zoom_b, 0.94 * BEAT * FPS), 3.0)
    scale = TODO_POSE["scale"] * (1 + 9.0 * z)
    px, py = PLANE
    # zoom about the plane button while it travels to the centre of the stage
    base = Pose(TODO_SRC, **TODO_POSE)
    bx, by = base.pt(px, py)
    ax, ay = mix(bx, W / 2, eio(z)), mix(by, H / 2, eio(z))
    pose = Pose(TODO_SRC, ax, ay, scale, anchor=(px, py))
    f = (b - press_b) * BEAT * FPS
    press = clamp(1 - abs(f - 3) / 4) if 0 <= f < 8 else 0.0
    _todo_plate(c, img, pose, TODO_CARD[3] - TODO_CARD[1], dim=0.62 * eo(ramp(b, 0, 10)),
                press=press, alpha=1 - 0.0 * z)
    sx, sy = pose.pt(px, py)
    if f >= 0 and z < 0.2:
        p = clamp(f / 22)
        ring = stroke((90, 170, 255), 3.0 * (1 - p) + 0.6, 0.9 * (1 - p))
        c.drawCircle(sx, sy, pose.scale * (26 + 58 * eo(p)), ring)
    # pointer: glides in, presses, leaves with the zoom
    gp = eio(ramp(b, 0.15, 1.55 * BEAT * FPS))
    x = mix(1500, sx + 4, gp) + 14 * math.sin(gp * math.pi) * 3
    y = mix(980, sy + 6, gp)
    if z < 0.12:
        pointer(c, x, y, press=press)
    if z < 0.35:
        Headline(L["tap"], 92 * k, 300).draw(c, b, alpha=1 - z / 0.35)


# ------------------------------------------------------------------ deadline
def s_deadline(c, b, L):
    k = L["k"]
    zh = L["code"] == "zh"
    dy = -29 if zh else 0
    img = image(f"{L['code']}-chat")
    src = (548, 300 + dy, 1730, 700 + dy)
    row3 = (569, 564 + dy, 1709, 617 + dy)
    sc, al = land(b)
    push = eo(ramp(b, 1.0, 26), 3)
    pose = Pose(src, W / 2, mix(690, 640, push), mix(1.16, 1.30, push) * sc,
                anchor=(1139, mix(500, 566, push) + dy))
    hi = eo(ramp(b, 1.0, 12))

    def inner(c):
        if hi > 0:
            cover(c, (548, 300 + dy, 1730, 563 + dy), BG, 0.66 * hi)
            cover(c, (548, 620 + dy, 1730, 700 + dy), BG, 0.66 * hi * (1 - eo(ramp(b, 2.0, 10))))
            rr = rrect(row3[0] - 2, row3[1] - 1, row3[2] + 2, row3[3] + 2, 12)
            p = stroke((255, 255, 255), 2.6, hi)
            p.setShader(accent_shader(row3[0], row3[2]))
            c.drawRRect(rr, p)
        # the line where the product says so itself
        u = eo(ramp(b, 2.0, 16))
        if u > 0:
            y = 664 + dy
            x1 = 1690 if not zh else 1702
            p = stroke((255, 255, 255), 2.4, 1.0)
            p.setShader(accent_shader(569, x1))
            p.setStrokeCap(skia.Paint.kRound_Cap)
            c.drawLine(569, y, mix(569, x1, u), y, p)

    plate(c, img, pose, inner=inner, alpha=al, radius=26)
    Headline(L["deadline"], 78 * k, 190, accent=0).draw(c, b)


# ------------------------------------------------------------------ Work
WORK_SRC = (401, 167, 1878, 1173)
WORK_POSE = dict(cx=W / 2, cy=226, scale=1.05, anchor=(1139.5, 167))
LEFT_NUM = (1047, 922)
RIGHT_NUM = (1771, 616)


# The English capture shows message times in a Chinese date format; hide just those stamps.
_STAMPS = [(966, 369, 1102, 396), (596, 536, 732, 563), (1731, 369, 1866, 396),
           (1334, 746, 1470, 773)]


def _scrub(c, L):
    if L["code"] == "en":
        for box in _STAMPS:
            cover(c, box, BG)


def _work_inner(b_reveal, L):
    """Cover the transcript, then let both agents write down the page at once."""
    def inner(c):
        b = b_reveal
        _scrub(c, L)
        if b is None:
            return
        # user bubbles pop first
        a1 = 1 - clamp((b * BEAT * FPS + 1) / 5)
        a2 = 1 - clamp(((b - 0.5) * BEAT * FPS + 1) / 5)
        cover(c, (410, 236, 1132, 404), BG, a1)
        cover(c, (1148, 236, 1870, 404), BG, a2)
        yl = mix(420, 962, eio(clamp((b - 1.0) / 2.7)))
        yr = mix(420, 800, eio(clamp((b - 1.5) / 2.2)))
        if yl < 961:
            cover(c, (410, yl, 1132, 962), BG)
        if yr < 799:
            cover(c, (1148, yr, 1870, 800), BG)
    return inner


def s_work(c, b, L):
    k = L["k"]
    img = image(f"{L['code']}-work")
    f = b * BEAT * FPS
    p = clamp((f + 1) / 12)
    sc = 1 + 0.30 * (1 - eo(p, 4))
    pose = Pose(WORK_SRC, WORK_POSE["cx"], WORK_POSE["cy"], WORK_POSE["scale"] * sc,
                anchor=WORK_POSE["anchor"])
    plate(c, img, pose, inner=_work_inner(b, L), alpha=clamp((f + 2.5) / 3), rsrc=20, border=0)
    Headline(L["work"], 76 * k, 116, accent=0).draw(c, b)


def _steps(b, ys, beats, nframes=8):
    y = ys[0]
    for target, b0 in zip(ys[1:], beats):
        y = mix(y, target, eo(ramp(b, b0, nframes), 3.5))
    return y


def s_pair(c, b, L):
    """Two real transcripts side by side: one agent builds, the other checks it."""
    k = L["k"]
    img = image(f"{L['code']}-work")
    sc_, top = 1.24, 392.0
    # left: Codex builds the table
    lsrc = (410, 586, 1110, 962)
    s1, a1 = land(b)
    lpose = Pose(lsrc, 502, top + 188 * sc_, sc_ * s1)
    y = _steps(b, [733, 787, 841, 895, 962], [0.25, 0.5, 0.75, 1.0], nframes=6)

    def left(c):
        if y < 961:
            cover(c, (410, y, 1110, 962), BG)
        u = eo(ramp(b, 1.5, 11))
        if u > 0:
            p = stroke((255, 255, 255), 2.2, u)
            p.setShader(accent_shader(1000, 1090))
            c.drawRRect(rrect(1004, 903, 1088, 941, 9), p)

    plate(c, img, lpose, inner=left, alpha=a1, radius=26)
    draw_headline(c, L["build"], 80 * k, 502, 300, b, 0.0)
    # right: Claude Code verifies it, two beats later
    if b >= 2.0:
        bb = b - 2.0
        rsrc = (1148, 420, 1848, 796)
        s2, a2 = land(bb)
        rpose = Pose(rsrc, 1418, top + 188 * sc_, sc_ * s2)
        yr = _steps(bb, [505, 548, 593, 638, 684, 796], [0.25, 0.5, 0.75, 1.0, 1.25], nframes=6)

        def right(c):
            _scrub(c, L)
            if yr < 795:
                cover(c, (1148, yr, 1848, 796), BG)
            u = eo(ramp(bb, 1.5, 11))
            if u > 0:
                p = stroke((255, 255, 255), 2.2, u)
                p.setShader(accent_shader(1730, 1815))
                c.drawRRect(rrect(1733, 599, 1812, 634, 9), p)

        plate(c, img, rpose, inner=right, alpha=a2, radius=26)
        draw_headline(c, L["check"], 80 * k, 1418, 300, bb, 0.0)


def draw_headline(c, s, size, cx, cy, b, b_in):
    Headline([(s, b_in)], size, cy, cx=cx).draw(c, b)


# ------------------------------------------------------------------ hand-off
HAND_SRC = (593, 586, 1686, 936)
HAND_BOX = (593, 586, 1686, 853)


def s_handoff(c, b, L):
    """The paper plane opens the composer with the task already attached."""
    k = L["k"]
    zh = L["code"] == "zh"
    img = image(f"{L['code']}-handoff")
    chip = (616, 619, 863, 659) if zh else (616, 619, 1001, 659)
    pill = (1233, 883, 1412, 936) if zh else (1240, 883, 1487, 936)
    f = b * BEAT * FPS
    p = clamp((f + 1) / 12)
    sc = 1.28 * (1 + 0.34 * (1 - eo(p, 4)))
    pose = Pose(HAND_SRC, W / 2, 665, sc)

    def inner(c):
        u = settle(ramp(b, 1.0, 12))
        if u > 0:
            g = 5 * (1 - u)
            q = stroke((255, 255, 255), 2.4, clamp(u * 2))
            q.setShader(accent_shader(chip[0], chip[2]))
            c.drawRRect(rrect(chip[0] - 3 - g, chip[1] - 3 - g, chip[2] + 3 + g, chip[3] + 3 + g,
                              23), q)

    plate(c, img, pose, clip=rrect(*HAND_BOX, 40), inner=inner, border=0,
          alpha=clamp((f + 2.5) / 3))
    press_b = 3.0
    pf = (b - press_b) * BEAT * FPS
    press = clamp(1 - abs(pf - 3) / 4) if 0 <= pf < 8 else 0.0
    if b >= 2.0:
        u = settle(ramp(b, 2.0, 11))
        cx_, cy_ = (pill[0] + pill[2]) / 2, (pill[1] + pill[3]) / 2
        px, py = pose.pt(cx_, cy_)
        ppose = Pose(pill, px, py, pose.scale * mix(0.8, 1.0, u) * (1 - 0.07 * press))
        plate(c, img, ppose, rsrc=26.5, border=0, alpha=clamp(u * 3))
        if pf >= 0:
            q = clamp(pf / 20)
            w2, h2 = (pill[2] - pill[0]) / 2 * pose.scale, (pill[3] - pill[1]) / 2 * pose.scale
            g = 34 * eo(q)
            c.drawRRect(rrect(px - w2 - g, py - h2 - g, px + w2 + g, py + h2 + g, h2 + g),
                        stroke((90, 170, 255), 2.6 * (1 - q) + 0.5, 0.9 * (1 - q)))
        gp = eio(ramp(b, 2.05, 0.85 * BEAT * FPS))
        pointer(c, mix(1500, px + 40, gp), mix(1090, py + 8, gp), press=press)
    Headline(L["handoff"], 88 * k, 290, accent=0).draw(c, b)


def s_match(c, b, L, stop=False):
    """Both totals leave their panes and land on each other."""
    k = L["k"]
    if stop and b >= 3.5:
        return
    img = image(f"{L['code']}-work")
    pose = Pose(WORK_SRC, **WORK_POSE)
    fly = eio(ramp(b, 1.0, 0.94 * BEAT * FPS))
    dimp = eo(ramp(b, 1.0, 14))

    def inner(c):
        _scrub(c, L)
        for (nx, ny), b0, wd in ((LEFT_NUM, 0.0, 44), (RIGHT_NUM, 0.5, 42)):
            u = settle(ramp(b, b0, 12))
            if u > 0 and fly < 0.05:
                p = stroke((255, 255, 255), 2.6, clamp(u * 2))
                p.setShader(accent_shader(nx - wd, nx + wd))
                g = 6 * (1 - u)
                c.drawRRect(rrect(nx - wd - g, ny - 19 - g, nx + wd + g, ny + 19 + g, 10), p)

    plate(c, img, pose, inner=inner, alpha=mix(1.0, 0.16, dimp), rsrc=20, border=0)
    if b >= 1.0:
        target = (W / 2, 590)
        big = 230.0
        for (nx, ny) in (LEFT_NUM, RIGHT_NUM):
            sx, sy = pose.pt(nx, ny)
            x, y = mix(sx, target[0], fly), mix(sy, target[1], fly)
            size = 22.0 * (big / 22.0) ** fly
            landed = b >= 2.0
            sh = None
            if landed:
                t = text("1,248", big)
                l, _, r, _ = t.ink
                sh = accent_shader(l, r)
            draw_text(c, "1,248", big, x, y, weight=600, scale=size / big, shader=sh,
                      alpha=clamp((b - 1.0) * BEAT * FPS / 3))
        s = eo(ramp(b, 2.0, 10), 4)
        if s > 0:
            draw_text(c, L["match_sub"], 44 * k, W / 2, 770, weight=500, color=GREY,
                      alpha=clamp(s * 2), dy=(1 - s) * 16)
    Headline(L["match"], 76 * k, 116, accent=1).draw(c, b)


def s_finished(c, b, L):
    k = L["k"]
    if b >= 3.5:
        return
    Headline(L["finished"], 150 * k, H / 2, accent=0).draw(c, b, nframes=7, lift=14)
