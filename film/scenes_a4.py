"""Act four, first half: one press, and the paper plane takes everything with it.

The seal button is pressed on the downbeat. Its glyph lifts off, folds into a real plane with
a seal nose, and the eight sources hook on behind it. It rides the current, comes at the lens
until its two wings fill the frame, and the wings part like paper doors: the fold between
them is the gutter of the Work split.
"""
import math

import numpy as np
import skia

import nature as na
import plane
import scenes_a3 as a3
import scenes_work as sw
import sources as so
from core import (BEAT, DAY, FPS, H, PAPER, SEAL, T3, W, Headline, beat_f, clamp, ein, eio, eo, fill,
                  mix, pointer, rect, rrect, seg, smooth, stroke)

SIZE = 190.0
T_LENS = 6.5                       # the wings fill the frame (path time)
T_OPEN = 7.0                       # the doors are fully open: Work
Z0 = 1250.0


def _at(sx, sy, z):
    """A camera-space point given as a place on the stage and a depth."""
    return np.array([(sx - W / 2) * z / plane.F, (sy - H / 2) * z / plane.F, z])


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _bezier(p0, d0, p3, d3, k0, k3, n):
    """n points of a cubic that leaves p0 along d0 and arrives at p3 along d3."""
    span = float(np.linalg.norm(p3 - p0))
    p1, p2 = p0 + d0 * span * k0, p3 - d3 * span * k3
    return [(1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s * s * p2 + s ** 3 * p3
            for s in np.linspace(0.0, 1.0, n)]


# The route, in camera space. The camera looks down on the scene a little (UP is the world's up
# as it sees it), so a plane in level flight shows the top of its wings. One long stroke: out to
# the right and far away, round on a wide wing over at the far end (slow at the top of the climb,
# as a paper plane is), a dive along the bottom that comes back big, up the left side, and over
# the top while closing in all the way, so the turn to the lens is spread out. The last run comes
# down at the lens from the top centre and passes just under it: the nose leads all the way, the
# top of the wings fills the frame, and nothing ever pitches up.
UP = np.array([0.0, -0.80, -0.60])
_C = np.array([90.0, 70.0, 1950.0])                              # the loop: a tilted ellipse
_E1, _E2 = _unit((1.0, 0.0, 0.45)), _unit((0.0, 1.0, -0.30))     # right side far, bottom near
_A, _B = 880.0, 515.0
LAUNCH = _at(W / 2, H / 2 + plane.F * 20 / Z0, Z0)                 # where the press leaves it
# The last run steepens to 28 degrees on the stage (all but level, as the camera sees the world)
# and passes 50 units under the lens. The pose where the nose is 90 units past it is the one
# whose wings fill the frame: that is where the doors are cut from.
LENS_DIR = _unit((0.0, math.sin(math.radians(28.0)), -math.cos(math.radians(28.0))))
_LUP = _unit(UP - (UP @ LENS_DIR) * LENS_DIR)
LENS = -_LUP * 50.0 - LENS_DIR * 100.0


def _loop(th):
    return _C + _A * math.cos(th) * _E1 + _B * math.sin(th) * _E2


def _loop_dir(th):
    return _unit(-_A * math.sin(th) * _E1 + _B * math.cos(th) * _E2)


def _route():
    t0, t1 = math.radians(-42.0), math.radians(138.0)
    lead = _bezier(LAUNCH, _unit((1.0, -0.30, 0.75)), _loop(t0), _loop_dir(t0), 0.38, 0.38, 8)
    loop = [_loop(th) for th in np.linspace(t0, t1, 22)]
    over = [_at(*q) for q in [(300, 628, 1500), (318, 462, 1440), (400, 325, 1360), (548, 226, 1250),
                              (730, 168, 1110), (875, 145, 940)]]
    dive = [np.array(q) for q in [(0.0, -196.0, 715.0), (0.0, -102.0, 430.0)]]
    return lead[:-1] + loop + over + dive + [LENS, LENS + LENS_DIR * 130.0, LENS + LENS_DIR * 560.0]


ROUTE = _route()
FLIGHT = plane.Flight(ROUTE, len(ROUTE) - 3,
                      speed=[(0.0, 2.3), (0.35, 1.2), (0.9, 0.95), (1.4, 0.72), (1.9, 0.78), (2.6, 1.1),
                             (3.6, 1.05), (4.3, 0.92), (5.0, 1.0), (5.8, 1.35), (6.5, 1.7), (7.0, 1.7)],
                      t_lens=T_LENS, t_end=T_OPEN, up=UP, bank_max=math.radians(62.0), sigma=0.27,
                      level=(5.8, 6.3))
FACE_UP = np.array([0.0, 0.0, -1.0])                        # the dart on the button shows its top
END_PX = SIZE * plane.F / Z0
Z = 1.0                                                     # the press plays in the close framing
BTN = a3.lay(a3.BTN[0], a3.BTN[1], Z)
BTN_SIZE = a3.BTN_SIZE * a3.zoom(Z)
GLYPH_PX = (18.0 / 31.0 * BTN_SIZE) / 1.79 * 0.92          # stage px per model unit on the button
# where each source waits around the plane before the launch (stage x, y, depth)
HOME = [(612, 742, 1330), (736, 846, 1380), (884, 900, 1300), (1042, 896, 1360), (1192, 842, 1300),
        (1316, 740, 1380), (520, 620, 1420), (1404, 616, 1420)]
PULL = [0.20, 0.34, 0.48, 0.62, 0.76, 0.90, 1.04, 1.18]
SLOT = [0.50 + 0.30 * i for i in range(8)]
SPAN = 3.0                         # beats of wake behind the plane


def _ground(c):
    c.clear(0xFF000000 | (PAPER[0] << 16) | (PAPER[1] << 8) | PAPER[2])


def pose_at(t):
    """(position, forward, up, roll) of the plane at path time t. The nose is on the direction
    of travel and the wings lean as the turn asks; just after the launch the dart, which left the
    button showing its top to the lens, rolls into that attitude over a few frames."""
    p, f, up = FLIGHT.pose(min(max(t, 0.0), T_OPEN))
    w = smooth(seg(t, 0.0, 0.55))
    if w < 1:
        face = FACE_UP - (FACE_UP @ f) * f
        face = face / np.linalg.norm(face)
        up = face * (1 - w) + up * w
        up = up - (up @ f) * f
        up = up / np.linalg.norm(up)
    return p, f, up, 0.0


def tail_of(pos, fwd, up, bank=0.0):
    """Camera-space point where the trail leaves a plane in this pose."""
    ff, r, n = plane.basis(fwd, up, bank)
    return np.asarray(pos, float) + SIZE * (-0.62 * ff - 0.04 * n)


def _tail(t):
    return tail_of(*pose_at(max(0.0, t)))


def _history(t, span, n=90):
    """Where the tail has been, newest first, cut where it passes behind the lens."""
    taus = np.linspace(0.0, span, n)
    pts = np.array([_tail(t - tau) for tau in taus])
    keep = pts[:, 2] > plane.ZN * 1.6
    if not keep[0]:
        first = int(np.argmax(keep)) if keep.any() else n
        pts, taus = pts[first:], taus[first:]
        keep = keep[first:]
    last = len(keep) if keep.all() else int(np.argmin(keep))
    return pts[:last], taus[:last]


def trail(c, pts, alpha=1.0, color=SEAL, width=6.5):
    """A seal line down the wake, thinning as it ages."""
    if len(pts) < 3:
        return
    xy = plane.project(pts)
    k = plane.F / pts[:, 2]
    n = len(xy)
    for i in range(n - 1):
        u = i / (n - 1)
        w = max(1.6, width * float(k[i]) ** 0.7 * (1 - u) ** 0.8)
        a = alpha * (1 - u) ** 1.3
        if a <= 0.01:
            continue
        c.drawLine(float(xy[i][0]), float(xy[i][1]), float(xy[i + 1][0]), float(xy[i + 1][1]),
                   stroke(color, w, a, cap="round"))


def cargo(c, t, span=SPAN, intro=None, tail=None, night=False, scale=1.0, alpha=1.0):
    """The eight sources. Before launch (intro, beats) they leave the evidence row one by one
    and hook on; after it they are pulled into the wake."""
    tw = _tail(t)
    if tail is None and tw[2] > plane.ZN:
        tail = plane.project(tw[None])[0]
    items = []
    for i, key in enumerate(so.ORDER):
        home = plane.unproject(*HOME[i])
        pull = smooth(seg(t, PULL[i], PULL[i] + 0.9))
        slot = _tail(t - SLOT[i] * span / SPAN)
        ang = math.radians((90 if i % 2 else -90) + (-28, 22, 30, -24, 16, -20, 26, -14)[i])
        wide = 70.0 * (1 + 2.2 * smooth(seg(t, 5.3, 6.45)))
        slot = slot + np.array([math.cos(ang), math.sin(ang), 0.0]) * wide
        p = home + (slot - home) * pull
        items.append((float(p[2]), key, p, pull, i))
    for zc, key, p, pull, i in sorted(items, reverse=True):
        if zc < plane.ZN * 2:
            continue
        xy = plane.project(p[None])[0]
        k = plane.F / zc
        a = alpha
        sx = sy = 1.0
        rot = 0.0
        if intro is not None:           # still on its way from the row: one hop each
            x0, y0 = a3.lay(a3.evidence_x(i), a3.EV_Y, Z)
            (x, y), k, sx, sy, rot, hook, sag = hop(i, beat_f(intro - HOP_B[i]), (x0, y0), tuple(xy),
                                                    52.0 * a3.zoom(Z) / 54.0, k)
            xy = np.array([x, y])
        else:
            hook, sag = 1.0, 0.0
        if tail is not None and hook > 0 and pull < 0.999:
            thread(c, xy, tail, hook, sag, 0.75 * a * (1 - pull) ** 0.5)
        c.save()
        c.translate(float(xy[0]), float(xy[1]))
        c.rotate(rot)
        c.scale(sx, sy)
        so.icon(c, key, 0.0, 0.0, 54.0 * k * scale, alpha=a, mono=1.0,
                edge=(196, 206, 197) if not night else (82, 113, 135))
        c.restore()


HOP_B = [0.25 * i for i in range(8)]       # beats after the hook-up starts that each source leaves the row
HOP_WIND, HOP_AIR = 4.0, 15.0              # frames of wind-up, frames in the air
HOP_LAND = [b + (HOP_WIND + HOP_AIR) / (BEAT * FPS) for b in HOP_B]   # beats each one lands (its sound)
SPIN = [-16, 20, -22, 14, 18, -20, -360, 24]   # how far each one turns in the air (degrees); one goes all the way


def hop(i, f, start, home, k0, k1):
    """One source leaving the evidence row for its place by the plane, f frames after it
    starts. It crouches, leaves on a high arc that also travels sideways, turns as it flies,
    is stretched by its speed, lands with a squash and settles. Returns ((x, y), size factor,
    scale x, scale y, rotation, hook 0..1, sag of the hook in px)."""
    (x0, y0), (x1, y1) = start, home
    if f < 0:
        return (x0, y0), k0, 1.0, 1.0, 0.0, 0.0, 0.0
    if f < HOP_WIND:                                   # wind-up: down and wide
        w = math.sin(math.pi * 0.5 * f / HOP_WIND)
        return (x0, y0 + 6 * w), k0, 1 + 0.12 * w, 1 - 0.18 * w, 0.0, 0.0, 0.0
    g = f - HOP_WIND
    if g < HOP_AIR:
        lin = g / HOP_AIR
        u = mix(lin, eio(lin), 0.35)
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        side = (1 if i % 2 else -1) * (40 + 0.18 * dist) if abs(dx) < 0.45 * dist else 0.0
        cx = (x0 + x1) / 2 + side
        cy = min(y0, y1) - (90 + 0.22 * dist)
        x = (1 - u) ** 2 * x0 + 2 * u * (1 - u) * cx + u * u * x1
        y = (1 - u) ** 2 * y0 + 2 * u * (1 - u) * cy + u * u * y1
        vx = 2 * (1 - u) * (cx - x0) + 2 * u * (x1 - cx)
        vy = 2 * (1 - u) * (cy - y0) + 2 * u * (y1 - cy)
        speed = math.hypot(vx, vy) / max(1.0, dist)
        st_ = 0.10 * clamp(speed / 2.0) * math.sin(math.pi * lin)
        r = max(0.0, 1 - g / 2.5)                      # the crouch lets go over the first frames
        rot = SPIN[i] * eio(lin) if abs(SPIN[i]) >= 360 else SPIN[i] * math.sin(math.pi * lin)
        return (x, y + 6 * r), mix(k0, k1, u), 1 + 0.12 * r - st_ * 0.5, 1 - 0.18 * r + st_, rot, 0.0, 0.0
    h = g - HOP_AIR                                    # landed: squash, then a damped settle
    w = math.exp(-h / 4.5) * math.cos(h * 0.72)
    hook = clamp((h - 1) / 6)
    sag = 70.0 * (1 - eo(clamp((h - 1) / 16), 2.4))
    return (x1, y1 + 4 * max(0.0, w)), k1, 1 + 0.14 * w, 1 - 0.16 * w, 0.0, hook, sag


def thread(c, a, b, hook, sag, alpha):
    """The seal line from a source to the plane's tail: cast from the tail, landing slack and
    pulled taut."""
    if alpha <= 0 or hook <= 0:
        return
    ax, ay, bx, by = float(a[0]), float(a[1]), float(b[0]), float(b[1])
    mx, my = (ax + bx) / 2, (ay + by) / 2 + sag
    path = skia.Path()
    n = 24
    pts = []
    for j in range(n + 1):
        u = j / n
        pts.append(((1 - u) ** 2 * bx + 2 * u * (1 - u) * mx + u * u * ax,
                    (1 - u) ** 2 * by + 2 * u * (1 - u) * my + u * u * ay))
    m = max(2, int(round(hook * n)) + 1)
    path.moveTo(*pts[0])
    for q in pts[1:m]:
        path.lineTo(*q)
    c.drawPath(path, stroke(SEAL, 2.0, alpha, cap="round"))


def _plane(c, t, **kw):
    p, f, up, bank = pose_at(t)
    lift = smooth(seg(t, 0.0, 0.6))
    return plane.draw(c, p, f, up, SIZE, bank=bank, fold=0.45 + 0.55 * lift,
                      dihedral=0.15 * math.sin(t * 2.1) * (1 - smooth(seg(t, 5.2, 6.0))), **kw)


# ---------------------------------------------------------------- the press
def _heading(u):
    a = np.array([math.cos(math.radians(-45)), math.sin(math.radians(-45)), 0.0])
    z = pose_at(0.0)[1]
    v = a + (z - a) * u
    return v / np.linalg.norm(v)


def s_press(c, b, L, zoom_b=0.5, end_b=4.0, hook_b=1.0, rate=1.0, lines=True):
    """The press lands on the downbeat. The glyph folds up and rises while the eight sources
    hook on. The last frame is the first frame of the flight."""
    _ground(c)
    b = b * rate
    f = beat_f(b / rate)
    press = clamp(1 - abs(f - 3) / 4) if 0 <= f < 8 else 0.0
    z = ein(clamp((b - zoom_b) / (end_b - zoom_b)), 2.7)
    off = 0.2
    lift = smooth(seg(b, off, end_b))
    ui_a = 1 - smooth(seg(b, 0.35, 1.25))
    # ---- what was on the page folds away
    if ui_a > 0:
        if lines:
            a3.ask_lines(c, L, 9.0, ui_a, z=Z)
        l, t = a3.lay(a3.TASK[0], a3.TASK[1], Z)
        r, bt = a3.lay(a3.TASK[2], a3.TASK[3], Z)
        fold = smooth(seg(b, 0.25, 1.05))
        c.save()
        c.clipRect(rect(mix(l - 4, BTN[0] - BTN_SIZE / 2, fold), t - 10, r + 10, bt + 10), True)
        a3.task_row(c, L, alpha=ui_a, press=press, glyph=0.0 if b >= off else 1.0,
                    button=1.0 if b < off else 0.0, z=Z)
        c.restore()
    sx = mix(BTN[0], W / 2, eio(z))
    sy = mix(BTN[1], H / 2 + plane.F * 20 / 1250.0, eio(z)) - 120 * math.sin(math.pi * clamp(lift)) * (1 - z)
    if f >= 0 and b < 1.6:              # the seal's imprint spreads from the press
        p = clamp(f / 24)
        hs = BTN_SIZE / 2 + 130 * eo(p)
        c.drawRRect(rrect(BTN[0] - hs, BTN[1] - hs, BTN[0] + hs, BTN[1] + hs, 20 + 34 * eo(p)),
                    stroke(SEAL, 5.0 * (1 - p) + 0.6, 0.9 * (1 - p)))
    if b >= off:
        tile = 1 - smooth(seg(b, off, off + 0.7))
        if tile > 0:                     # the seal tile goes with the nose
            hs = BTN_SIZE / 2 * tile
            c.drawRRect(rrect(sx - hs, sy - hs, sx + hs, sy + hs, 20 * tile), fill(SEAL, 1.0))
    px_ = GLYPH_PX * (1 + 1.35 * lift) * (END_PX / (GLYPH_PX * 2.35)) ** z
    zc = SIZE * plane.F / px_
    pos = plane.unproject(sx, sy, zc)
    head = _heading(smooth(seg(b, off + 0.2 * (end_b - off), end_b)))
    hover = (1 - z) * lift * 0.10 * math.sin(b * math.pi * 2)
    tail = plane.project(tail_of(pos, head, (0.0, 0.0, -1.0), hover)[None])[0]
    if ui_a > 0:
        a3.evidence(c, L, alpha=ui_a, upto=0, z=Z)
    cargo(c, 0.0, intro=(b - hook_b), tail=tail)
    if b >= off:
        plane.draw(c, pos, head, (0.0, 0.0, -1.0), SIZE, bank=hover,
                   fold=0.06 + 0.39 * smooth(seg(b, off, off + 0.9)),
                   flat=1 - smooth(seg(b, off + 0.15, off + 1.0)), seal=smooth(seg(b, off + 0.2, off + 1.1)),
                   flat_rgb=plane.FIELD if b > off + 0.25 else (248, 244, 236))
    if b < 0.9:
        x, y, _ = a3.pointer_at(99.0, 0.0, 1.0, Z)
        away = smooth(seg(b, 0.35, 0.9))
        pointer(c, x + 90 * away, y + 130 * away, scale=3.0, press=press)


# ---------------------------------------------------------------- the flight
def view_a(c, L, t):
    """Launch, the long turn, and the run at the lens, inside the current."""
    na.aurora(c, W / 2, 548.0, W * 0.47, H * 0.44, 4.2 + t * 0.6, DAY, alpha=0.85 * (1 - smooth(seg(t, 5.4, 6.3))),
              strike=0.12 * math.exp(-max(0.0, t) / 0.6))
    span = SPAN * (1 - 0.5 * smooth(seg(t, 4.9, 6.3)))
    pts, _ = _history(t, span)
    trail(c, pts)
    cargo(c, t, span)
    door = smooth(seg(t, T_LENS - 0.22, T_LENS))       # the wings take their ruling as they arrive
    world = _plane(c, t, lattice=door, edge=1 - door)
    for tip in (plane.TIP_L, plane.TIP_R):          # two hairlines off the wingtips
        seg_ = [world[tip]]
        for tau in np.linspace(0.04, 0.42, 10):
            p, f, up, bank = pose_at(max(0.0, t - tau))
            w = plane.place(plane.model(), p, *plane.basis(f, up, bank), SIZE)
            seg_.append(w[tip])
        seg_ = np.array(seg_)
        if (seg_[:, 2] < plane.ZN * 1.5).any():
            continue
        xy = plane.project(seg_)
        for i in range(len(xy) - 1):
            c.drawLine(float(xy[i][0]), float(xy[i][1]), float(xy[i + 1][0]), float(xy[i + 1][1]),
                       stroke(T3, 2.0, 0.6 * (1 - i / len(xy))))


def doors(c, L, t, behind):
    """The plane has filled the lens. Its wings slide apart; the fold between them is the gutter."""
    u = seg(t, T_LENS, T_OPEN)
    gap = (W / 2 + 90) * ein(u, 2.0)
    if gap > 0.5:
        c.save()
        c.clipRect(rect(W / 2 - gap, 0, W / 2 + gap, H), True)
        behind(c)
        c.restore()
    if u < 1:
        for sgn in (-1, 1):
            c.save()
            if sgn < 0:
                c.clipRect(rect(-10, 0, W / 2 - gap, H), True)
            else:
                c.clipRect(rect(W / 2 + gap, 0, W + 10, H), True)
            c.translate(sgn * gap, 0)
            c.drawRect(rect(-200, 0, W + 200, H), fill(PAPER))    # the ground they flew over
            _plane(c, T_LENS, lattice=1.0, edge=0.0)      # the wings as they filled the lens
            c.restore()
            x = W / 2 + sgn * gap
            c.drawRect(rect(x - 6, 0, x + 6, H), fill(PAPER))
            c.drawRect(rect(x - 7.5, 0, x - 6, H), fill(T3, 0.8))
            c.drawRect(rect(x + 6, 0, x + 7.5, H), fill(T3, 0.8))


def s_flight(c, b, L, rate=2.0, head=True):
    """b in beats; the path runs seven path-beats, rate of them per beat."""
    _ground(c)
    t = b * rate
    if t < T_LENS:
        view_a(c, L, t)
        if head and 0.5 <= b:
            hl = Headline(L["carry"], 84 * L["k"], 246)
            hl.draw(c, b - 0.5, alpha=1 - smooth(seg(t, 4.6, 5.4)))
    else:
        doors(c, L, t, lambda cv: sw.wide(cv, L, -1.0, stage=0, run=0.0, clock=L["eve"], focus="codex"))
