"""Act five: the lid comes down, and the work carries on in your own cloud.

Mid-test, on a half beat, the cut pulls back in slow motion: the bright paper world was a
laptop screen in a dark room, and the lid is closing on it. The light narrows to a slit and
goes out. Black. Then a line of seal red opens along the seam: the paper plane leaves the
closed Mac, crosses the night over the mountains and goes straight into the private-cloud
node, down a hall of racks, and the same test run is there at the same count.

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

T_LID = 2.30                    # seconds from the cut to the click
T_BLACK = 0.75                  # seconds of nothing
T_ESCAPE = 2.3333               # seconds from the first light to the reconnection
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


LW, LD, LH = 1.6, 2.15, 2.08     # half width, depth of the base, height of the lid
CAM = Cam((0.0, 0.92, 7.4), (0.0, 0.74, 0.55), 2050.0)
THETA0 = 102.0


def lid_angle(tt, span=T_LID):
    u = clamp(tt / span)
    if u < 0.88:
        return THETA0 * (1 - 0.86 * eio(u / 0.88) ** 1.15)
    return THETA0 * 0.14 * (1 - ((u - 0.88) / 0.12) ** 2)


def lid_point(x, s, th, out=0.0):
    """out > 0 moves through the lid toward its outer shell."""
    a = math.radians(th)
    return (x, s * math.sin(a) + out * math.cos(a), s * math.cos(a) - out * math.sin(a))


def laptop(c, img, tt, *, pull=1.0, alpha=1.0, span=T_LID):
    """The Mac in the dark, lit only by its own screen. pull 0..1 is the camera's pull-back:
    at 0 the screen still fills the frame."""
    th = lid_angle(tt, span)
    a = math.radians(th)
    on = 1.0 if tt < span else 0.0
    cam = CAM
    k = alpha * pull
    near = clamp(1.0 - th / THETA0)                 # how far the lid has come down
    # ---- the desk under it, catching a little of the screen
    desk = cam.quad([(-9, -0.1, -4), (9, -0.1, -4), (9, -0.1, 9), (-9, -0.1, 9)])
    c.drawPath(poly_path(desk), fill(lerp_rgb(ROOM, (12, 18, 28), 0.6 * on), k))
    # the screen's light lying on the desk in front of the machine
    if on and th > 3:
        s1 = LH - 0.07
        for j, a_ in enumerate((0.085, 0.045)):
            dz = 0.55 + 0.5 * j
            glow = cam.quad([(-LW * (0.92 + 0.1 * j), -0.1, LD + 0.05), (LW * (0.92 + 0.1 * j), -0.1, LD + 0.05),
                             (LW * (1.0 + 0.2 * j), -0.1, LD + dz + 1.2 * math.sin(a)),
                             (-LW * (1.0 + 0.2 * j), -0.1, LD + dz + 1.2 * math.sin(a))])
            c.drawPath(poly_path(glow), fill(PAPER, a_ * k * math.sin(a) ** 0.6))
    # ---- the base
    deck = [(-LW, 0, 0), (LW, 0, 0), (LW, 0, LD), (-LW, 0, LD)]
    lit = clamp(0.20 + 0.75 * near) * on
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
        c.drawPath(poly_path(cam.quad(edge)), fill((30, 44, 64), k))
        c.drawPath(poly_path(cam.quad(shell)), fill((17, 26, 40), k))
        s0, s1 = cam.pt(shell[3]), cam.pt(shell[2])
        c.drawLine(*s0, *s1, stroke((52, 80, 107), 2.0, k))
    return th


def s_lid(c, b, L, span=T_LID):
    """Slow motion. The room is dark; the only light is the screen, and it is closing."""
    tt = b * BEAT
    c.clear(0xFF000000 | (ROOM[0] << 16) | (ROOM[1] << 8) | ROOM[2])
    pull = eo(clamp(tt * FPS / 16.0), 3.4)
    if tt >= span:
        c.clear(0xFF000000)
        return
    laptop(c, screen_image(L), tt, pull=pull, span=span)
    dim = smooth(seg(tt, span - 0.05, span))        # the room goes with the last of the light
    if dim > 0:
        c.drawRect(rect(0, 0, W, H), fill((0, 0, 0), dim))


def s_black(c, b, L):
    c.clear(0xFF000000)


# ---------------------------------------------------------------- out of the shell
SEAM = (W / 2, 842.0)
NODE = (1300.0, 196.0, 1780.0, 372.0)


def node_card(c, L, box, alpha=1.0, th=NIGHT, pulse=0.0):
    """The private cloud as the app lists it: a remote server, reached over SSH."""
    l, t, r, b = box
    s = (b - t) / 176.0
    ui.surface(c, th, l, t, r, b, radius=ui.PANE * 2.0 * s, lw=ui.RULE * 2.4 * s, alpha=alpha,
               edge="outline")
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


def closed_mac(c, alpha=1.0, light=0.0, shift=(0.0, 0.0), zoom=1.0):
    """The Mac, shut, on the desk: a slab with a seam."""
    c.save()
    c.translate(W / 2 + shift[0], H / 2 + shift[1])
    c.scale(zoom, zoom)
    c.translate(-W / 2, -H / 2)
    x, y = SEAM
    w = 560.0
    c.drawRRect(rrect(x - w, y - 30, x + w, y, 9), fill(NIGHT["surface"], alpha))
    c.drawRRect(rrect(x - w + 1, y - 29, x + w - 1, y - 1, 8), stroke(NIGHT["rule"], 2.0, alpha))
    c.drawRRect(rrect(x - w, y + 3, x + w, y + 40, 9), fill(lerp_rgb(NIGHT["surface"], NIGHT["field"], 0.4), alpha))
    c.drawRRect(rrect(x - w + 1, y + 4, x + w - 1, y + 39, 8), stroke(NIGHT["rule"], 2.0, alpha))
    c.drawRect(rect(x - 86, y + 3, x + 86, y + 9), fill(NIGHT["paper"], alpha))
    if light > 0:
        hw = (w - 30) * light
        c.drawRect(rect(x - hw, y - 1.5, x + hw, y + 4.5), fill(SEAL, 1.0))
    c.restore()


ESC = plane.Path3([(0.00, 0, 300, 1500), (0.30, 30, 262, 1400), (0.70, 150, 110, 1500), (1.05, 330, -110, 1900),
                   (1.38, 500, -265, 2600), (1.60, 560, -300, 3100)])
ESIZE = 250.0


def esc_pose(tt):
    p = ESC.pos(tt)
    v = ESC.vel(tt)
    f = v / max(1e-9, np.linalg.norm(v))
    return p, f, np.array([0.0, -1.0, -0.25]), 0.18 * math.sin(tt * 3.0)


def hall(c, L, tt, th=NIGHT, alpha=1.0, speed=1.0):
    """Inside: a hall of racks. Paper-white graduations, a pulse of seal running ahead."""
    vx, vy = W / 2, 620.0
    c.drawRect(rect(0, 0, W, H), fill(th["paper"], alpha))
    travel = tt * 9.0 * speed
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


def s_escape(c, b, L, rate=1.0):
    """One take: the seam lights, the plane leaves, the night, the node, the hall, the run.
    rate > 1 plays the same take faster (the 15 s film)."""
    tt = b * BEAT * rate
    c.clear(0xFF000000)
    light = eo(clamp(tt / 0.13), 2.2)
    up = smooth(seg(tt, 0.10, 0.62))                    # the night comes up out of the black
    t_in = 1.40                                         # the plane reaches the node
    push = ein(seg(tt, 1.22, 1.62), 2.4)                # the lens goes in after it
    if tt < 1.60:
        follow = smooth(seg(tt, 0.35, 1.4))
        shift = (-330.0 * follow, 230.0 * follow)
        zoom = 1.0 + 0.10 * follow
        nx, ny = (NODE[0] + NODE[2]) / 2, (NODE[1] + NODE[3]) / 2
        c.save()
        if push > 0:
            kz = 1.0 + 9.0 * push
            px, py = W / 2 + shift[0] + (nx - W / 2) * zoom, H / 2 + shift[1] + (ny - H / 2) * zoom
            c.translate(mix(px, W / 2, push), mix(py, H / 2, push))
            c.scale(kz, kz)
            c.translate(-px, -py)
        night_land(c, alpha=up, shift=shift, zoom=zoom, drift=tt)
        c.save()
        c.translate(W / 2 + shift[0], H / 2 + shift[1])
        c.scale(zoom, zoom)
        c.translate(-W / 2, -H / 2)
        node_card(c, L, NODE, alpha=up * (1 - smooth(seg(push, 0.55, 0.95))),
                  pulse=math.exp(-abs(tt - t_in) * 8.0) + 0.4 * (0.5 + 0.5 * math.sin(tt * 9.0)))
        c.restore()
        closed_mac(c, alpha=up, light=light * (1 - smooth(seg(tt, 0.7, 1.3))), shift=shift, zoom=zoom)
        # ---- the plane and what it carries
        tp = tt - 0.12
        if tp > 0:
            c.save()
            c.translate(W / 2 + shift[0], H / 2 + shift[1])
            c.scale(zoom, zoom)
            c.translate(-W / 2, -H / 2)
            taus = np.linspace(0.0, 0.85, 60)
            pts = np.array([ESC.pos(max(0.0, tp - x)) + ESIZE * -0.62 * esc_pose(max(0.0, tp - x))[1] for x in taus])
            xy = plane.project(pts)
            kk = plane.F / pts[:, 2]
            n = len(xy)
            for i in range(n - 1):
                if tp - taus[i] < 0:
                    break
                u = i / (n - 1)
                c.drawLine(float(xy[i][0]), float(xy[i][1]), float(xy[i + 1][0]), float(xy[i + 1][1]),
                           stroke(SEAL, max(1.0, 7.0 * float(kk[i]) * (1 - u)), (1 - u) ** 1.2, cap="round"))
            for i, key in enumerate(so.ORDER):       # the eight, strung along the trail
                d = 0.10 + 0.075 * i
                if tp - d <= 0:
                    continue
                p, f, _, _ = esc_pose(tp - d)
                q = p - ESIZE * 0.62 * f
                xy_ = plane.project(q[None])[0]
                s = 40.0 * plane.F / q[2]
                fade = 1 - smooth(seg(tt, 1.25, 1.5))
                so.icon(c, key, float(xy_[0]), float(xy_[1]), s, alpha=fade, mono=1.0, edge=(82, 113, 135))
            p, f, up_, bank = esc_pose(tp)
            emerge = smooth(seg(tp, 0.0, 0.22))
            plane.draw(c, p, f, up_, ESIZE, bank=bank, fold=0.25 + 0.75 * emerge, night=True,
                       alpha=(1 - smooth(seg(tt, t_in - 0.05, t_in + 0.12))), edge=0.6)
            c.restore()
        c.restore()
    if tt >= 1.50:                                      # through the node, into the hall
        a_ = smooth(seg(tt, 1.50, 1.60))
        if tt > 2.05:
            c.drawRect(rect(0, 0, W, H), fill(NIGHT["paper"]))
        hall(c, L, tt - 1.5, alpha=a_ * (1 - smooth(seg(tt, 2.05, 2.30))))
        g = seg(tt, 1.86, T_ESCAPE)                     # the run is waiting at the end of it
        if g > 0:
            k = 0.10 + 0.90 * eo(g, 2.6)
            c.save()
            c.translate(W / 2, H / 2 + 60)
            c.scale(k, k)
            c.translate(-W / 2, -(H / 2 + 60))
            sw.run_card(c, NIGHT, L, sw.TESTS // 2, alpha=clamp(g * 3), remote=True, clock=L["eve"])
            c.restore()
