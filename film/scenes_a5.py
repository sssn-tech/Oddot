"""Act five: the lid comes down, and the work carries on in your own cloud.

Mid-test, on a half beat, the cut pulls back in slow motion: the bright paper world was a
laptop screen in a dark room, seen from your own chair. Your right hand comes up from the
bottom of the frame, takes the top of the lid and brings it down. On the click a line of seal
red opens along the seam and the paper plane is out of it at once, the eight sources strung
behind it: up into the night over the mountains, straight into the private-cloud node, down
its hall with the sources streaming after it, and into the same test run at the same count.

Times in this act are in seconds (the music has stopped; nothing is on the grid).
"""
import math

import numpy as np
import skia

import nature as na
import plane
import scenes_work as sw
import sources as so
import ui
from core import (BEAT, FPS, H, MONO, NIGHT, PAPER, SEAL, T1, W, clamp, draw_quad, draw_text, ein,
                  eio, eo, fill, lerp_rgb, mix, poly_path, rect, rrect, seg, smooth, snapshot,
                  stroke)

T_LID = 67.0 / 60.0             # seconds from the cut to the click
T_ESCAPE = 115.0 / 60.0         # seconds from the click to the reconnection
ROOM = (5, 8, 13)               # the dark room: almost black, a breath of indigo
_SCREEN = {}


def screen_image(L):
    """The Work screen exactly as it stood when the music was cut."""
    key = L["code"]
    if key not in _SCREEN:
        _SCREEN[key] = snapshot(lambda cv: sw.s_test(cv, sw.CUT_AT - sw.STAGE_AT[3] - 0.04, L))
    return _SCREEN[key]


# ---------------------------------------------------------------- a small look-at camera
class Cam:
    def __init__(self, eye, at, focal):
        self.eye = np.array(eye, float)
        f = np.array(at, float) - self.eye
        self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, (0.0, 1.0, 0.0))
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.focal = focal

    def pt(self, p):
        d = np.asarray(p, float) - self.eye
        z = max(1e-3, float(d @ self.f))
        return W / 2 + self.focal * float(d @ self.r) / z, H / 2 - self.focal * float(d @ self.u) / z

    def quad(self, pts):
        return [self.pt(p) for p in pts]

    def depth(self, p):
        return float((np.asarray(p, float) - self.eye) @ self.f)


LW, LD, LH = 1.6, 2.15, 2.08     # half width, depth of the base, height of the lid
CM = 1.0 / 10.9                  # a centimetre: the machine is 35 cm wide
# Your eyes: a third of a metre over the desk, half a metre short of the machine, looking down
# at it as you do at a laptop. The hand that closes it is yours, so it has to reach from here.
CAM = Cam((0.0, 3.0, 5.6), (0.0, 0.70, 0.70), 1450.0)
THETA0 = 110.0
T_REACH, T_TOUCH = 0.06, 0.40    # seconds: your hand comes up into the frame; its fingers take the lid
REL_U = 0.82                     # how far into the close the fingers let go; the lid drops shut


def lid_angle(tt, span=T_LID):
    """Open until the fingers have it; then down, slow to start and quicker all the way. The
    hand lets go near the end and the lid drops onto its magnets."""
    u = clamp((tt - T_TOUCH) / (span - T_TOUCH))
    return THETA0 * (1 - u ** 1.8)


def lid_point(x, s, th, out=0.0):
    """out > 0 moves through the lid toward its outer shell."""
    a = math.radians(th)
    return (x, s * math.sin(a) + out * math.cos(a), s * math.cos(a) - out * math.sin(a))


# ---------------------------------------------------------------- your hand
# The right hand, palm to the glass, seen from behind as you see your own: index on the left,
# little finger on the right, the fingers hooked over the top edge, the thumb low on the left
# on the bezel. Lengths in cm, laid out in the frame of the lid's top edge: x along the edge,
# s up the lid (0 is the edge), n out of the screen toward you.
HAND_INK = (13, 20, 31)          # a silhouette against the screen, a shade above the room
SLEEVE_INK = (21, 30, 45)        # the sleeve, a shade lighter, so the wrist reads coming out of it
HAND_X = 0.62                    # where along the top edge the middle finger takes it (units)
SHOULDER = np.array([1.75, 0.95, 5.10])     # your right shoulder, leaning in to reach the lid
UPPER, FORE = 30.0 * CM, 25.5 * CM          # upper arm, forearm (elbow to wrist)
# per finger: x of the knuckle, x at the edge, proximal and middle phalanx, distal, thickness
FINGERS = [(-3.1, -2.75, 4.0, 2.4, 1.9, 1.95), (-1.0, -0.92, 4.4, 2.8, 2.0, 2.0),
           (1.05, 0.92, 4.1, 2.7, 2.0, 1.85), (3.0, 2.65, 3.3, 2.0, 1.8, 1.65)]
BETA = math.radians(30.0)        # the fingers rise to the edge at this angle off the glass
GAMMA = math.radians(58.0)       # the back of the hand, steeper: the knuckles stand off the glass
AWAY = np.array([1.30, 0.50, 3.90])        # where the hand comes up from (below the frame)
NEAR_Z = 0.35                              # nothing nearer the eye than this is drawn


def _edge_frame(th):
    a = math.radians(th)
    o = np.array(lid_point(HAND_X, LH, th))
    return o, np.array([1.0, 0.0, 0.0]), np.array([0.0, math.sin(a), math.cos(a)]), \
        np.array([0.0, -math.cos(a), math.sin(a)])


def _rot(v, axis, ang):
    """Rodrigues: v turned by ang about a unit axis."""
    c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * float(axis @ v) * (1 - c)


def _ik(shoulder, wrist, pole=(1.0, -1.1, 0.25)):
    """The elbow of a two-bone arm that puts the wrist where it is asked to be."""
    d = wrist - shoulder
    dist = min(float(np.linalg.norm(d)), (UPPER + FORE) * 0.999)
    u = d / max(1e-9, float(np.linalg.norm(d)))
    a = (UPPER ** 2 - FORE ** 2 + dist ** 2) / (2 * dist)
    h = math.sqrt(max(0.0, UPPER ** 2 - a * a))
    p = np.asarray(pole, float)
    p = p - (p @ u) * u
    p /= np.linalg.norm(p)
    return shoulder + u * a + p * h


def hand_pose(th, tt, span=T_LID):
    """(origin, x, s, n, hook) of the hand for lid angle th at time tt. It comes up from below
    the frame, its fingers hook over the edge, it rides the edge down, lets go and drops away."""
    o, ex, es, en = _edge_frame(th)
    if tt < T_TOUCH:                                   # the reach
        r = eo(clamp((tt - T_REACH) / (T_TOUCH - T_REACH)), 2.3)
        o0 = AWAY
        pitch = math.radians(32.0) * (1 - r)           # the fingers point at the lid on the way
        es, en = _rot(es, ex, pitch), _rot(en, ex, pitch)
        roll = math.radians(-14.0) * (1 - r)           # and the wrist turns in as it arrives
        ax = es
        ex, en = _rot(ex, ax, roll), _rot(en, ax, roll)
        o = o0 + (o - o0) * r
        hook = smooth(seg(r, 0.62, 1.0))
        return o, ex, es, en, hook
    t_rel = T_TOUCH + REL_U * (span - T_TOUCH)
    if tt < t_rel:
        return o, ex, es, en, 1.0
    g = clamp((tt - t_rel) / 0.12)                     # let go, and away toward you
    o_rel, ex, es, en = _edge_frame(lid_angle(t_rel, span))
    hook = 1 - smooth(seg(g, 0.0, 0.45))
    back = ein(g, 2.0)
    away = o_rel + np.array([0.75, -1.05, 2.9]) * back
    pitch = math.radians(-20.0) * back
    es, en = _rot(es, ex, pitch), _rot(en, ex, pitch)
    return away, ex, es, en, hook


def _hand_parts(th, tt, span=T_LID):
    """The hand and arm as capsules and polygons in world space: (skin, sleeve), each a list of
    ('cap', p0, p1, r0, r1) or ('poly', [points])."""
    o, ex, es, en, hook = hand_pose(th, tt, span)

    def P(x, s, n):
        return o + (x * ex + s * es + n * en) * CM

    skin, sleeve = [], []
    d1 = (math.cos(BETA), -math.sin(BETA))                           # (s, n) up to the edge
    d2c = (-0.15, -0.99)                                             # over the top and back
    mcps = []
    for xm, xe, l1, l2, l3, w in FINGERS:
        pip = (0.85, 0.15)                     # the middle knuckle sits on the edge
        mcp = (pip[0] - l1 * d1[0], pip[1] - l1 * d1[1])
        straight = (pip[0] + (l2 + l3) * d1[0], pip[1] + (l2 + l3) * d1[1])
        curl = (pip[0] + 0.70 * l2 * d2c[0], pip[1] + 0.70 * l2 * d2c[1])
        tip = (mix(straight[0], curl[0], hook), mix(straight[1], curl[1], hook))
        xt = mix(xe + (xe - xm) * 1.2, xe, hook)
        a, b_, c_ = P(xm, *mcp), P(xe, *pip), P(xt, *tip)
        skin.append(("cap", a, b_, w * 0.55 * CM, w * 0.50 * CM))
        skin.append(("cap", b_, c_, w * 0.50 * CM, w * 0.44 * CM))
        mcps.append((xm, mcp))
    # the back of the hand, knuckles to wrist
    (xi, mi), (xmid, mm) = mcps[0], mcps[1]
    wc = (xmid + 1.2, mm[0] - 7.6 * math.cos(GAMMA), mm[1] + 7.6 * math.sin(GAMMA))
    back = [P(xi - 1.0, *mi)] + [P(x, *m) for x, m in mcps] + [P(mcps[-1][0] + 0.9, *mcps[-1][1]),
                                                               P(wc[0] + 2.9, wc[1], wc[2]),
                                                               P(wc[0] - 2.9, wc[1], wc[2])]
    skin.append(("poly", back))
    for (x, m), (x2, m2) in zip(mcps[:-1], mcps[1:]):               # knuckles: a rounded ridge
        skin.append(("cap", P(x, *m), P(x2, *m2), 1.05 * CM, 1.05 * CM))
    wrist = P(*wc)
    skin.append(("cap", P(wc[0] - 2.3, wc[1], wc[2]), P(wc[0] + 2.3, wc[1], wc[2]), 2.0 * CM, 2.0 * CM))
    # the thumb, from the heel of the hand on the index side down onto the bezel
    open_ = 1 - hook
    cmc = (wc[0] - 2.6, wc[1] + 1.6, wc[2] - 1.2)
    t_mcp = (-4.7, -5.9, 4.4 + 1.0 * open_)
    t_ip = (-5.5 - 0.6 * open_, -4.6, 2.2 + 2.2 * open_)
    t_tip = (-5.8 - 0.9 * open_, -3.4, 0.95 + 3.0 * open_)
    skin.append(("cap", P(*cmc), P(*t_mcp), 1.25 * CM, 1.05 * CM))
    skin.append(("cap", P(*t_mcp), P(*t_ip), 1.05 * CM, 0.95 * CM))
    skin.append(("cap", P(*t_ip), P(*t_tip), 0.95 * CM, 0.82 * CM))
    web = [P(*cmc), P(*t_mcp), P(mix(t_mcp[0], xi, 0.5), mix(t_mcp[1], mi[0], 0.5) - 1.0,
                                 mix(t_mcp[2], mi[1], 0.5) + 0.4), P(xi, *mi)]
    skin.append(("poly", web))
    # the arm: the elbow wherever a real arm from your shoulder would have it
    elbow = _ik(SHOULDER, wrist)
    cuff = wrist + (elbow - wrist) * 0.26
    skin.append(("cap", wrist, cuff, 2.9 * CM, 3.3 * CM))
    sleeve.append(("cap", cuff, elbow, 4.4 * CM, 4.9 * CM))
    sleeve.append(("cap", elbow, SHOULDER, 4.9 * CM, 5.6 * CM))
    return skin, sleeve


def _clip_seg(cam, p0, p1, r0, r1):
    z0, z1 = cam.depth(p0), cam.depth(p1)
    if z0 < NEAR_Z and z1 < NEAR_Z:
        return None
    if z0 < NEAR_Z:
        k = (NEAR_Z - z0) / (z1 - z0)
        p0, r0 = p0 + (p1 - p0) * k, mix(r0, r1, k)
    elif z1 < NEAR_Z:
        k = (NEAR_Z - z1) / (z0 - z1)
        p1, r1 = p1 + (p0 - p1) * k, mix(r1, r0, k)
    return p0, p1, r0, r1


def _poly_cw(pts):
    """A closed path through stage points, always wound the same way, so that overlapping
    parts add up instead of cutting holes in each other."""
    pts = [(float(x), float(y)) for x, y in pts]
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts = pts[::-1]
    p = skia.Path()
    p.addPoly([skia.Point(x, y) for x, y in pts], True)
    return p


def _silhouette(cam, parts):
    """One path for a list of parts, projected through the camera."""
    path = skia.Path()
    for part in parts:
        if part[0] == "cap":
            _, p0, p1, r0, r1 = part
            cl = _clip_seg(cam, np.asarray(p0, float), np.asarray(p1, float), r0, r1)
            if cl is None:
                continue
            p0, p1, r0, r1 = cl
            a, b = np.array(cam.pt(p0)), np.array(cam.pt(p1))
            ra, rb = cam.focal * r0 / cam.depth(p0), cam.focal * r1 / cam.depth(p1)
            d = b - a
            ln = float(np.linalg.norm(d))
            path.addCircle(float(a[0]), float(a[1]), float(ra), skia.PathDirection.kCW)
            path.addCircle(float(b[0]), float(b[1]), float(rb), skia.PathDirection.kCW)
            if ln > 1e-3:
                nrm = np.array([-d[1], d[0]]) / ln
                path.addPath(_poly_cw([a + nrm * ra, b + nrm * rb, b - nrm * rb, a - nrm * ra]))
        else:
            pts = [p for p in part[1] if cam.depth(p) > NEAR_Z]
            if len(pts) >= 3:
                path.addPath(_poly_cw([cam.pt(p) for p in pts]))
    return _merged(path)


def _merged(path, other=None):
    """The union of a path's parts (and of `other`). Skia's path ops give up on the odd frame
    where two edges nearly coincide; then the parts are kept as they are: all wound the same
    way, they still fill as one shape."""
    try:
        if other is None:
            return skia.Simplify(path)
        return skia.Op(path, other, skia.PathOp.kUnion_PathOp)
    except RuntimeError:
        if other is None:
            return path
        both = skia.Path(path)
        both.addPath(other)
        return both


def hand(c, cam, th, tt, alpha=1.0, lit=1.0, span=T_LID):
    """Your hand, drawn as the room shows it: a flat silhouette against the screen, its edge
    caught by the light coming off the glass."""
    if alpha <= 0 or tt < T_REACH:
        return
    skin, sleeve = _hand_parts(th, tt, span)
    body = _silhouette(cam, skin)
    arm = _silhouette(cam, sleeve)
    whole = _merged(body, arm)
    if lit > 0:                                        # the rim the screen puts on it
        glow = stroke(lerp_rgb(PAPER, T1, 0.35), 5.0, 0.20 * alpha * lit)
        glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 2.2))
        c.drawPath(whole, glow)
    c.drawPath(body, fill(HAND_INK, alpha))
    c.drawPath(arm, fill(SLEEVE_INK, alpha))


# ---------------------------------------------------------------- the machine
def laptop(c, img, tt, *, pull=1.0, alpha=1.0, span=T_LID, hand_on=True):
    """The Mac in the dark, lit only by its own screen. pull 0..1 is the camera's pull-back:
    at 0 the screen still fills the frame."""
    th = lid_angle(tt, span)
    a = math.radians(th)
    on = 1.0 if tt < span else 0.0
    cam = CAM
    k = alpha * pull
    near = clamp(1.0 - th / THETA0)                 # how far the lid has come down
    # ---- the desk under it, catching a little of the screen
    desk = cam.quad([(-9, -0.1, -4), (9, -0.1, -4), (9, -0.1, 5.0), (-9, -0.1, 5.0)])
    c.drawPath(poly_path(desk), fill(lerp_rgb(ROOM, (12, 18, 28), 0.6 * on), k))
    # the screen's light lying on the desk in front of the machine
    if on and th > 3:
        for j, a_ in enumerate((0.085, 0.045)):
            dz = 0.55 + 0.5 * j
            glow = cam.quad([(-LW * (0.92 + 0.1 * j), -0.1, LD + 0.05), (LW * (0.92 + 0.1 * j), -0.1, LD + 0.05),
                             (LW * (1.0 + 0.2 * j), -0.1, LD + dz + 1.2 * math.sin(a)),
                             (-LW * (1.0 + 0.2 * j), -0.1, LD + dz + 1.2 * math.sin(a))])
            c.drawPath(poly_path(glow), fill(PAPER, a_ * k * math.sin(a) ** 0.6))
    # ---- the base
    deck = [(-LW, 0, 0), (LW, 0, 0), (LW, 0, LD), (-LW, 0, LD)]
    lit = clamp(0.20 + 0.75 * near) * on * clamp(th / 16.0)     # the last few degrees shut the light in
    c.drawPath(poly_path(cam.quad(deck)), fill(lerp_rgb((16, 24, 37), lerp_rgb(PAPER, T1, 0.5), 0.50 * lit), k))
    if on:                                          # keys: a darker field with paper-thin gaps
        kq = cam.quad([(-LW * 0.9, 0.001, 0.22), (LW * 0.9, 0.001, 0.22), (LW * 0.9, 0.001, 1.18),
                       (-LW * 0.9, 0.001, 1.18)])
        c.drawPath(poly_path(kq), fill((9, 14, 22), 0.55 * k))
        tp = cam.quad([(-0.62, 0.001, 1.34), (0.62, 0.001, 1.34), (0.62, 0.001, 2.0), (-0.62, 0.001, 2.0)])
        c.drawPath(poly_path(tp), stroke((9, 14, 22), 2.0, 0.5 * k))
    front = [(-LW, 0, LD), (LW, 0, LD), (LW, -0.1, LD), (-LW, -0.1, LD)]
    c.drawPath(poly_path(cam.quad(front)), fill((22, 32, 48), k))
    e0, e1 = cam.pt((-LW, 0, LD)), cam.pt((LW, 0, LD))
    c.drawLine(*e0, *e1, stroke(lerp_rgb((52, 80, 107), PAPER, 0.5 * lit), 2.0, k))
    # ---- the lid
    thick = 0.06
    inner_n = np.array([0.0, -math.cos(a), math.sin(a)])
    mid = np.array(lid_point(0, LH / 2, th))
    sees_inner = float(inner_n @ (cam.eye - mid)) > 0
    shell = [lid_point(-LW, 0, th, thick), lid_point(LW, 0, th, thick), lid_point(LW, LH, th, thick),
             lid_point(-LW, LH, th, thick)]
    inner = [lid_point(-LW, 0, th), lid_point(LW, 0, th), lid_point(LW, LH, th), lid_point(-LW, LH, th)]
    edge = [inner[3], inner[2], shell[2], shell[3]]            # the free edge of the lid
    scr = [lid_point(-LW + 0.07, LH - 0.07, th), lid_point(LW - 0.07, LH - 0.07, th),
           lid_point(LW - 0.07, 0.1, th), lid_point(-LW + 0.07, 0.1, th)]
    q = cam.quad(scr)
    full = [(0, 0), (W, 0), (W, H), (0, H)]
    q = [(mix(fx, x, pull), mix(fy, y, pull)) for (fx, fy), (x, y) in zip(full, q)]
    if sees_inner:
        c.drawPath(poly_path(cam.quad(edge)), fill((30, 44, 64), k))
        c.drawPath(poly_path(cam.quad(inner)), fill((10, 15, 23), k))
        if on:
            draw_quad(c, img, q, alpha=alpha)
    else:
        c.drawPath(poly_path(cam.quad(shell)), fill((17, 26, 40), k))
        c.drawPath(poly_path(cam.quad(edge)), fill((30, 44, 64), k))
        s0, s1 = cam.pt(shell[3]), cam.pt(shell[2])
        c.drawLine(*s0, *s1, stroke((52, 80, 107), 2.0, k))
    if hand_on:
        hand(c, cam, th, tt, alpha=alpha, lit=on * clamp(th / 40.0), span=span)
    return th


def s_lid(c, b, L, span=T_LID):
    """Slow motion. The room is dark; the only light is the screen, and it is closing."""
    tt = b * BEAT
    c.clear(0xFF000000 | (ROOM[0] << 16) | (ROOM[1] << 8) | ROOM[2])
    pull = eo(clamp(tt * FPS / 16.0), 3.4)
    laptop(c, screen_image(L), tt, pull=pull, span=span)


# ---------------------------------------------------------------- out of the shell
NODE = (1300.0, 196.0, 1780.0, 372.0)
SEAM = CAM.pt((0.0, 0.035, LD))         # where the lid meets the base, on the stage
TILT = 1020.0                           # px the night comes down by as the camera looks up after it
ESIZE = 215.0                           # the plane
LOGO = 78.0                             # a towed source (model units)
DELAY = [0.05 + 0.052 * i for i in range(8)]     # seconds each source runs behind the plane
V_HALL = 2300.0                         # how fast the camera runs down the hall (units/s)
HALL_AT = (1040.0, 596.0)               # where the plane flies in the hall, on the stage


def node_card(c, L, box, alpha=1.0, th=NIGHT, pulse=0.0, content=1.0):
    """The private cloud as the app lists it: a remote server, reached over SSH. content fades
    what is written on it, leaving the pane, as the lens goes through."""
    l, t, r, b = box
    s = (b - t) / 176.0
    ui.surface(c, th, l, t, r, b, radius=ui.PANE * 2.0 * s, lw=ui.RULE * 2.4 * s, alpha=alpha,
               edge="outline")
    alpha *= content
    if alpha <= 0.004:
        return
    ui.register(c, l + 28 * s, t + 24 * s, scale=2.0 * s, alpha=alpha)
    c.drawRRect(rrect(l + 28 * s, t + 56 * s, l + 112 * s, t + 140 * s, ui.SMALL * 2.4 * s), fill(th["selected"], alpha))
    ui.glyph(c, "server", l + 70 * s, t + 98 * s, 54 * s, th["lake"], alpha)
    draw_text(c, L["cloud"], 40 * s * L["k"], l + 134 * s, t + 82 * s, weight=640, color=th["ink"], alpha=alpha, align=0)
    draw_text(c, L["cloud_sub"], 25 * s, l + 136 * s, t + 126 * s, weight=500, color=th["secondary"], alpha=alpha,
              align=0, font=MONO)
    if pulse > 0:
        hs = 12 * s * (1 + 0.6 * pulse)
        c.drawRect(rect(r - 44 * s - hs, t + 44 * s - hs, r - 44 * s + hs, t + 44 * s + hs), fill(SEAL, alpha))


def night_land(c, alpha=1.0, shift=(0.0, 0.0), zoom=1.0, drift=0.0):
    """The night over the mountains, full frame, as the review header draws it at 22:00."""
    c.save()
    c.translate(W / 2 + shift[0], H / 2 + shift[1])
    c.scale(zoom, zoom)
    c.translate(-W / 2, -H / 2)
    c.drawRect(rect(-900, -900, W + 900, 200), fill((22, 40, 70), alpha))
    na.sky(c, -320, -60, W + 940, 940, 22.0, NIGHT, alpha=alpha, edge=0.0, night=1.0, drift=drift, moon=0.0)
    a_, b_ = skia.Path(), skia.Path()
    a_.addCircle(400.0, 150.0, 58.0)
    b_.addCircle(427.0, 133.0, 50.0)
    c.drawPath(skia.Op(a_, b_, skia.PathOp.kDifference_PathOp), fill(PAPER, alpha))
    c.drawRect(rect(-900, 858, W + 900, H + 600), fill(NIGHT["field"], alpha))
    c.drawRect(rect(-900, 856, W + 900, 860), fill(NIGHT["rule"], alpha))
    c.restore()


def hall(c, L, travel, th=NIGHT, alpha=1.0):
    """Inside: a hall of racks. Paper-white graduations, a pulse of seal running ahead. travel
    is how far down it the camera has come (frames of the hall)."""
    vx, vy = W / 2, 620.0
    c.drawRect(rect(0, 0, W, H), fill(th["paper"], alpha))
    depths = [((i - travel) % 12) + 0.35 for i in range(12)]
    for z in sorted(depths, reverse=True):
        s = 1.0 / z
        hw, hh = 1500 * s, 760 * s
        a = alpha * clamp((12.0 - z) / 4.0) * clamp(z / 0.6)
        l, t, r, b = vx - hw, vy - hh, vx + hw, vy + hh
        c.drawRRect(rrect(l, t, r, b, 60 * s), stroke(th["rule"], max(1.2, 9 * s), a))
        for side in (-1, 1):                       # a rack on either wall
            x0 = vx + side * hw * 0.98
            x1 = vx + side * hw * 0.70
            c.drawRect(rect(min(x0, x1), vy - hh * 0.72, max(x0, x1), vy + hh * 0.72), fill(th["surface"], a))
            for j in range(7):
                yy = vy - hh * 0.6 + j * hh * 0.2
                c.drawRect(rect(min(x0, x1) + 14 * s, yy - 4 * s, max(x0, x1) - 14 * s, yy + 4 * s),
                           fill(PAPER, 0.75 * a if j % 3 else a))
            c.drawRect(rect(x1 - 6 * s, vy - hh * 0.72, x1 + 6 * s, vy + hh * 0.72), fill(th["gutter"], a))
        hs = 30 * s
        c.drawRect(rect(vx - hw * 0.84 - hs, vy + hh * 0.86 - hs, vx - hw * 0.84 + hs, vy + hh * 0.86 + hs), fill(SEAL, a))


# ---- the escape camera: it looks up after the plane, follows it to the node and runs in after it
IN = (1700.0, 304.0)                    # where the lens goes into the node: right of its title


def esc_cam(tt):
    """(tilt px, shift (x, y), zoom, push 0..1) of the camera at escape time tt."""
    tilt = TILT * eio(seg(tt, 0.05, 0.56))
    follow = smooth(seg(tt, 0.30, 0.95))
    return tilt, (-300.0 * follow, 210.0 * follow), 1.0 + 0.12 * follow, ein(seg(tt, 0.76, 1.08), 2.2)


def _in_xy(tt):
    """Where the lens goes in, on the stage at escape time tt: a point of the node that comes to
    the middle of the frame as the lens goes into it."""
    tilt, (sx, sy), zoom, push = esc_cam(tt)
    x = W / 2 + sx + (IN[0] - W / 2) * zoom
    y = H / 2 + sy + (IN[1] - H / 2) * zoom - TILT + tilt
    return np.array([mix(x, W / 2, push), mix(y, H / 2, push)])


def _hermite(p0, v0, p1, v1, d, s):
    """Cubic Hermite from (p0, v0) to (p1, v1) over a span d, at s in 0..1: (value, rate)."""
    h = (2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2)
    g = (6 * s ** 2 - 6 * s, 3 * s ** 2 - 4 * s + 1, 6 * s - 6 * s ** 2, 3 * s ** 2 - 2 * s)
    return (h[0] * p0 + h[1] * d * v0 + h[2] * p1 + h[3] * d * v1,
            (g[0] * p0 + g[1] * d * v0 + g[2] * p1 + g[3] * d * v1) / d)


class _Keys:
    """A C1 curve through (t, value) keys; the rate at a key is Catmull-Rom unless given."""

    def __init__(self, keys, rates=None):
        self.t = np.array([k[0] for k in keys], float)
        self.p = np.array([k[1] for k in keys], float)
        n = len(self.t)
        m = np.zeros_like(self.p)
        for i in range(n):
            a, b = max(0, i - 1), min(n - 1, i + 1)
            m[i] = (self.p[b] - self.p[a]) / (self.t[b] - self.t[a])
        for i, r in (rates or {}).items():
            m[i] = r
        self.m = m

    def at(self, t):
        t = float(min(max(t, self.t[0]), self.t[-1]))
        i = int(min(len(self.t) - 2, max(0, np.searchsorted(self.t, t) - 1)))
        d = self.t[i + 1] - self.t[i]
        return _hermite(self.p[i], self.m[i], self.p[i + 1], self.m[i + 1], d, (t - self.t[i]) / d)


# The plane's flight, set where it is in the world rather than on the screen: its place is kept
# against the point the lens goes in at (q, on the stage), so the camera can turn after it
# without dragging it, and its depth (z) from the lens. Out of the seam toward you and up past
# the lid while the camera looks up after it; over toward the node, easing off sideways as it
# turns in, while the camera runs in behind it; then straight down the hall ahead of you.
T_K = 1.00                              # it has turned in: from here it flies straight down the hall
Z_HALL = 1450.0                         # how far ahead of you it flies down the hall
_STAGE = [(0.00, (SEAM[0], SEAM[1] - 8)), (0.10, (958.0, SEAM[1] - 180)), (0.24, (985.0, 600.0)),
          (0.40, (1070.0, 455.0)), (0.58, (1187.0, 480.0)), (0.78, (1395.0, 470.0))]
_Q = _Keys([(t, np.array(xy) - _in_xy(t)) for t, xy in _STAGE]
           + [(T_K, np.array([HALL_AT[0] - W / 2, HALL_AT[1] - H / 2]))], {len(_STAGE): np.zeros(2)})
_Z = _Keys([(0.00, 1560.0), (0.10, 1450.0), (0.24, 1400.0), (0.40, 1460.0), (0.58, 1540.0),
            (0.78, 1560.0), (T_K, Z_HALL)], {6: 0.0})
RUN_T = (0.60, 0.98)                    # the camera gets up to speed behind it


def _weave(t):
    """Down the hall it weaves a little, from nothing (stage px off its line)."""
    w = smooth(seg(t, T_K, T_K + 0.22))
    return w * np.array([80 * (math.sin(6.0 * t + 0.3) - math.sin(6.0 * T_K + 0.3)),
                         36 * (math.sin(8.5 * t + 1.9) - math.sin(8.5 * T_K + 1.9))])


def _run_rate(t):
    return V_HALL * smooth(seg(t, *RUN_T))


_TS = np.arange(0.0, T_ESCAPE + 0.2, 1.0 / 1200.0)
_RUN = np.concatenate([[0.0], np.cumsum([_run_rate(t + 0.5 / 1200.0) / 1200.0 for t in _TS[:-1]])])


def cam_travel(tt):
    """How far the camera has run forward (units) by escape time tt."""
    if tt >= _TS[-1]:
        return float(_RUN[-1] + V_HALL * (tt - _TS[-1]))
    return float(np.interp(tt, _TS, _RUN))


def _plane_stage(tt):
    """(x, y, depth) of the plane on the stage at escape time tt."""
    q = _Q.at(tt)[0] + _weave(tt)
    x, y = _in_xy(tt) + q
    z = _Z.at(tt)[0]
    g = smooth(seg(tt, 1.50, 1.70))                    # into the run at the end of the hall
    if g > 0:
        x, y, z = mix(x, W / 2, g), mix(y, 560.0, g), z + 2400.0 * ein(seg(tt, 1.50, 1.72), 2.0)
    return np.array([x, y, z])


def _anchor(tt):
    """Screen offset and forward travel of the world at escape time tt: what the plane left
    behind moves with these, not with the plane."""
    return _in_xy(tt) - np.array(IN), cam_travel(tt)


def _cam_point(tt, then, rel=None):
    """Where the plane was at time `then` (plus rel, an offset in the camera space of that
    moment) is, seen by the camera at time tt. The camera has turned since (the offset on the
    stage) and run forward (the travel): turning slides the point across the stage; running
    forward brings it nearer and spreads it out from the centre of the frame."""
    q = plane.unproject(*_plane_stage(then))
    if rel is not None:
        q = q + rel
    (x, y), z = plane.project(q[None])[0], float(q[2])
    off0, run0 = _anchor(then)
    off1, run1 = _anchor(tt)
    x, y = x + off1[0] - off0[0], y + off1[1] - off0[1]
    z1 = max(1.0, z - (run1 - run0))
    k = z / z1
    return plane.unproject(W / 2 + (x - W / 2) * k, H / 2 + (y - H / 2) * k, z1)


def _vel(tt, e=1.0 / 240.0):
    return (_cam_point(tt, tt + e) - _cam_point(tt, tt - e)) / (2 * e)


_UP_LEVEL = np.array([0.0, -1.0, -0.22])       # flying across or away: its back to the sky
_UP_CLIMB = np.array([0.0, -0.2, -0.98])        # going straight up: its back to you
_BT = np.arange(-0.2, T_ESCAPE + 0.3, 1.0 / 240.0)


def _heading(tt):
    v = _vel(tt)
    return v / max(1e-9, float(np.linalg.norm(v)))


def _gauss(a, sd):
    g = np.exp(-0.5 * (np.arange(-3 * sd, 3 * sd + 1) / sd) ** 2)
    return np.convolve(np.pad(a, 3 * sd, mode="edge"), g / g.sum(), mode="valid")


# how much it is climbing, eased over a fifth of a second either way, so it rolls its back from
# you to the sky through the level-out instead of at a point of it
_CLIMB = _gauss(np.array([float(_heading(max(0.0, t))[1]) ** 2 for t in _BT]), 17)


def _up_hint(tt, f):
    """Which way is up for the plane at tt, heading f. It goes up the frame on its way out, so a
    fixed 'up' would lie along its nose there and spin it; instead its back stays to you while
    it climbs and turns to the sky as it levels out."""
    c = clamp(float(np.interp(tt, _BT, _CLIMB)))
    u = (1 - c) * _UP_LEVEL + c * _UP_CLIMB
    return u / float(np.linalg.norm(u))


def _bank_raw(tt, k=1.0 / 30.0):
    """Roll into the turn: lift leans with the sideways pull, as in act four."""
    p = plane.unproject(*_plane_stage(tt))
    f = _heading(tt)
    acc = (_cam_point(tt, tt + k) - 2 * p + _cam_point(tt, tt - k)) / (k * k)
    side = np.cross(f, _up_hint(tt, f))
    side /= max(1e-9, float(np.linalg.norm(side)))
    return 0.55 * math.atan(float(acc @ side) / 9000.0)


_BANK = np.clip(_gauss(np.array([_bank_raw(max(0.0, t)) for t in _BT]), 12), -0.7, 0.7)


def esc_pose(tt):
    """(position, forward, up, bank) of the plane in camera space. The nose follows its motion
    through the world, not across the screen: while the camera runs down the hall after it, it
    points down the hall."""
    p = plane.unproject(*_plane_stage(tt))
    v = _vel(tt)
    f = v / max(1e-9, float(np.linalg.norm(v)))
    return p, f, _up_hint(tt, f), float(np.interp(tt, _BT, _BANK))


def tail_point(p, f, up, bank, size=ESIZE):
    ff, r, n = plane.basis(f, up, bank)
    return p + size * (-0.62 * ff - 0.04 * n)


def seam_light(c, light, dy=0.0, alpha=1.0):
    """The seam lit from inside: a line of seal red along the front edge, a breath of it round it."""
    if light <= 0 or alpha <= 0:
        return
    a, b = CAM.pt((-LW + 0.06, 0.035, LD)), CAM.pt((LW - 0.06, 0.035, LD))
    c.save()
    c.translate(0, dy)
    glow = stroke(SEAL, 26.0, 0.36 * light * alpha, cap="round")
    glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 16.0))
    c.drawLine(*a, *b, glow)
    c.drawLine(*a, *b, stroke(SEAL, 5.0, light * alpha, cap="round"))
    c.drawLine(*a, *b, stroke(lerp_rgb(SEAL, PAPER, 0.55), 1.4, 0.8 * light * alpha, cap="round"))
    c.restore()


RUN_AT = (W / 2, 560.0)                 # where the run sits at the end of the hall
GONE = [1.54 + 0.026 * i for i in range(8)]      # when each source is delivered into the run


def _rope(tt, u):
    """In the hall: the point at u (0 at the tail, 1 at the last source) of the line the plane
    tows, camera space. It streams back and down to your left, bowed by the air and swaying as
    the plane weaves, so all eight ride clear of each other and of the plane."""
    p, f, up, bank = esc_pose(tt)
    tail = tail_point(p, f, up, bank)
    tx, ty = plane.project(tail[None])[0]
    sway = 46 * math.sin(4.2 * tt - 2.4 * u)
    bow = math.sin(math.pi * min(u, 1.0))
    x = mix(tx, 250.0, u ** 0.85) + sway * bow
    y = mix(ty, 930.0, u ** 1.15) - 70 * bow + 0.35 * sway * bow
    z = mix(float(tail[2]), 640.0, min(u, 1.06) ** 0.8)
    return plane.unproject(x, y, z)


def towed(c, tt, alpha=1.0):
    """The red thread out of the plane's tail and the eight sources strung on it, in their own
    colours on paper tiles. Over the night each rides where the tail was a moment ago; as the
    lens goes into the node the line straightens out behind the plane and streams back past
    you down the hall; at its end they follow the plane into the run, one after another."""
    rope = smooth(seg(tt, 0.82, 1.08))
    hist, line = [], []
    for j, d in enumerate(np.linspace(0.0, DELAY[-1] + 0.03, 48)):
        then = tt - d
        if then < 0:
            break
        if rope < 1:
            pp, ff, uu, bb = esc_pose(then)
            hist.append(_cam_point(tt, then, tail_point(pp, ff, uu, bb) - pp))
        else:
            hist.append(None)
        line.append(_rope(tt, d / DELAY[-1]) if rope > 0 else None)
    pts = [h if r is None else (r if h is None else mix(h, r, rope)) for h, r in zip(hist, line)]
    pts = [q for q in pts if q[2] > plane.ZN * 2]
    thread_a = alpha * (1 - smooth(seg(tt, 1.62, 1.82)))
    if len(pts) >= 2 and thread_a > 0:
        xy = plane.project(np.array(pts))
        n = len(xy)
        for i in range(n - 1):
            u = i / (n - 1)
            k = plane.F / pts[i][2]
            c.drawLine(float(xy[i][0]), float(xy[i][1]), float(xy[i + 1][0]), float(xy[i + 1][1]),
                       stroke(SEAL, max(1.2, 3.6 * k * (1 - 0.6 * u)), thread_a * (1 - u) ** 0.9, cap="round"))
    items = []
    for i, key in enumerate(so.ORDER):
        then = tt - DELAY[i]
        if then < 0:
            continue
        q = None
        if rope < 1:
            pp, ff, uu, bb = esc_pose(then)
            q = _cam_point(tt, then, tail_point(pp, ff, uu, bb) - pp)
        if rope > 0:
            r = _rope(tt, DELAY[i] / DELAY[-1])
            q = r if q is None else mix(q, r, rope)
        if q[2] < plane.ZN * 3:
            continue
        pop = eo(clamp(then / 0.09), 2.6) * (1 + 0.18 * math.sin(math.pi * clamp(then / 0.14)))
        g = smooth(seg(tt, GONE[i] - 0.10, GONE[i] + 0.03))
        a = alpha * (1 - smooth(seg(tt, GONE[i], GONE[i] + 0.05)))
        items.append((float(q[2]), key, q, pop, a, g))
    for z, key, q, pop, a, g in sorted(items, key=lambda it: -it[0]):
        if a <= 0.01:
            continue
        x, y = plane.project(q[None])[0]
        x, y = mix(x, RUN_AT[0], g), mix(y, RUN_AT[1], g)
        size = LOGO * plane.F / z * pop * (1 - 0.75 * g)
        so.icon(c, key, float(x), float(y), size, alpha=a, mono=0.0, edge=(196, 206, 197))


def s_escape(c, b, L, rate=1.0):
    """One take from the click: the seam lights, the plane is out of it with the eight behind it,
    the camera looks up after it into the night, follows it into the node and runs down the hall
    behind it, sources and all, to the test run waiting at the end."""
    tt = b * BEAT * rate
    c.clear(0xFF000000 | (ROOM[0] << 16) | (ROOM[1] << 8) | ROOM[2])
    tilt, (sx, sy), zoom, push = esc_cam(tt)
    up_a = smooth(seg(tt, 0.04, 0.40))                  # the night comes up as the room goes
    room_a = 1 - smooth(seg(tt, 0.22, 0.52))
    in_hall = smooth(seg(tt, 0.96, 1.08))
    # ---- the night, with the node in it; the lens goes into the node after the plane
    if in_hall < 1:
        c.save()
        if push > 0:                                    # in at the clear right of the node
            kz = 1.0 + 9.0 * push
            px = W / 2 + sx + (IN[0] - W / 2) * zoom
            py = H / 2 + sy + (IN[1] - H / 2) * zoom - TILT + tilt
            c.translate(mix(px, W / 2, push), mix(py, H / 2, push))
            c.scale(kz, kz)
            c.translate(-px, -py)
        night_land(c, alpha=up_a, shift=(sx, sy - TILT + tilt), zoom=zoom, drift=tt)
        c.save()
        c.translate(W / 2 + sx, H / 2 + sy - TILT + tilt)
        c.scale(zoom, zoom)
        c.translate(-W / 2, -H / 2)
        node_card(c, L, NODE, alpha=up_a * (1 - smooth(seg(push, 0.55, 0.95))),
                  pulse=0.4 * (0.5 + 0.5 * math.sin(tt * 9.0)), content=1 - smooth(seg(tt, 0.80, 0.92)))
        c.restore()
        c.restore()
    # ---- the room it left, going down out of the frame
    if room_a > 0 and tilt < H + 200:
        c.save()
        c.translate(0, tilt)
        laptop(c, None, T_LID + 1.0, alpha=room_a, hand_on=False)
        c.restore()
        light = (1 - 0.6 * smooth(seg(tt, 0.10, 0.45))) * (1 + 0.5 * math.exp(-tt / 0.05))  # on with the click
        seam_light(c, light, dy=tilt, alpha=room_a)
    # ---- the hall, and the run waiting at the end of it
    if in_hall > 0:
        hall(c, L, (tt - 0.96) * 9.0, alpha=in_hall)
        g = seg(tt, 1.40, T_ESCAPE)
        if g > 0:
            k = 0.10 + 0.90 * eo(g, 2.6)
            c.save()
            c.translate(W / 2, H / 2 + 60)
            c.scale(k, k)
            c.translate(-W / 2, -(H / 2 + 60))
            if g >= 1:
                c.drawRect(rect(0, 0, W, H), fill(NIGHT["paper"]))
            sw.run_card(c, NIGHT, L, sw.TESTS // 2, alpha=clamp(g * 3), remote=True, clock=L["eve"])
            c.restore()
    # ---- the plane and what it carries, on top all the way
    towed(c, tt)
    p, f, up_, bank = esc_pose(tt)
    emerge = smooth(seg(tt, 0.0, 0.16))
    into = smooth(seg(tt, 1.56, 1.70))
    plane.draw(c, p, f, up_, ESIZE * (0.45 + 0.55 * emerge), bank=bank, fold=0.25 + 0.75 * emerge,
               night=True, alpha=1 - into, edge=0.6)
