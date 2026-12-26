"""The close: the nightly review that stays on this Mac, then every thread shut into the mark."""
import math

import numpy as np

import mark
from core import (BEAT, W, Headline, Pose, beat_f, clamp, cover, draw_text, eo, fill, image, land,
                  mix, plate, ramp, rrect, seg, settle, smooth)

CELLS_X = [(669, 701), (707, 740), (745, 778), (784, 816), (822, 854), (860, 893), (899, 931),
           (937, 970), (975, 1008), (1013, 1046), (1052, 1084), (1090, 1123), (1128, 1161),
           (1167, 1200), (1204, 1239), (1244, 1276), (1282, 1314), (1319, 1354), (1358, 1391),
           (1397, 1430), (1435, 1468), (1474, 1506), (1511, 1544), (1550, 1583)]
CELLS_Y = [(345, 373), (383, 412), (422, 450), (460, 489), (498, 527), (537, 565)]
CARD_IN = (48, 48, 48)
DIM = (59, 59, 59)


def s_review(c, b, L):
    """The real 24-hour heatmap fills in, hour by hour. It never leaves the machine."""
    k = L["k"]
    img = image(f"{L['code']}-review")
    sc, al = land(b)
    pose = Pose((423, 261, 1684, 616), W / 2, 668, 1.22 * sc * (1 + 0.016 * b))
    sweep = mix(-1.0, 25.0, clamp(b / 3.1))

    def inner(c):
        for ci, (x0, x1) in enumerate(CELLS_X):
            u = clamp(sweep - ci)
            if u >= 1:
                continue
            for (y0, y1) in CELLS_Y:
                c.drawRRect(rrect(x0 - 1, y0 - 1, x1 + 1, y1 + 1, 6), fill(DIM, 1 - u))
        a = 1 - eo(ramp(b, 3.1, 10))
        if a > 0:
            cover(c, (1596, 338, 1676, 572), CARD_IN, a)

    plate(c, img, pose, inner=inner, alpha=al, rsrc=31, border=0)
    Headline(L["review"], 84 * k, 250, accent=1).draw(c, b, accent_at=1.0)


# ------------------------------------------------------------------ the mark
LINES = 68
_K = 0.2652  # cubic handle length for a 45 degree arc
_ANG = -math.pi / 2 + np.arange(8) * math.pi / 4
_RNG = np.random.default_rng(5)
_FAM = [dict(a=3.0 + 2.6 * _RNG.random(), b=1.3 + 1.5 * _RNG.random(),
             tilt=math.radians(_RNG.uniform(-20, 20)), cx=_RNG.uniform(-0.5, 0.5),
             cy=_RNG.uniform(-0.3, 0.3), wob=_RNG.uniform(0, 6.28)) for _ in range(6)]
_SK = np.random.default_rng(3).random(LINES + 1)


def _ellipse(a, b, tilt, cx, cy):
    """24 control points of an ellipse, starting at the top and running clockwise."""
    pts = np.zeros((24, 2))
    for i, th in enumerate(_ANG):
        cs, sn = math.cos(th), math.sin(th)
        p = np.array([a * cs, b * sn])
        tan = np.array([-a * sn, b * cs])
        pts[i * 3] = p
        pts[i * 3 + 1] = p + tan * _K
        pts[(i * 3 + 23) % 24] = p - tan * _K
    ct, st = math.cos(tilt), math.sin(tilt)
    return np.stack([pts[:, 0] * ct - pts[:, 1] * st + cx, pts[:, 0] * st + pts[:, 1] * ct + cy], 1)


def _free(kk, tt):
    """Contour kk as a loose orbit: one of six families, the six threads of the film."""
    fam = min(5, kk * 6 // (LINES + 1))
    F = _FAM[fam]
    j = kk - math.ceil(fam * (LINES + 1) / 6)
    d = 0.05 * (j - 5.5)
    br = 1 + 0.04 * math.sin(tt * 0.9 + F["wob"])
    return _ellipse((F["a"] + d) * br, (F["b"] + d * 0.8) / br,
                    F["tilt"] + 0.5 * d * math.sin(tt * 0.7 + F["wob"] * 2), F["cx"], F["cy"])


def s_end(c, b, L, lock=1.0, step=1.0, rest=2.2):
    """Loose threads close into the Prism on the beat. Name, line, and then nothing moves."""
    k = L["k"]
    f = beat_f(b)
    icon_y, name_y, tag_y, size = 398, 626, 732, 232
    cx, cy, radius = mark.icon_centre(W / 2, icon_y, size)
    after = b - lock
    tile_a = smooth(seg(after, -0.15, 0.45))
    span = lock
    prog = [0.0] * (LINES + 1)
    for kk in range(LINES + 1):
        u = seg(b, 0.30 * span * _SK[kk], lock - 0.08 * span * (1 - _SK[kk]))
        prog[kk] = u * u * (3 - 2 * u)
    tt = b * 1.1

    def shapes(kk, v, pts):
        p = prog[kk]
        if p >= 1:
            return pts, 1.0, 1.0
        return _free(kk, tt) * (1 - p) + pts * p, 1.0, mix(0.22, 1.0, p * p)

    # the ribbon keeps turning the way it does in the app, then comes to rest
    turn = 1.05 - 1.1 * (1 - eo(clamp(max(0.0, after) * BEAT / rest), 3.0))
    done = b >= lock
    mark.tile(c, W / 2, icon_y, size * (0.94 + 0.06 * settle(clamp(beat_f(after) / 14))) if done else size,
              tile_a)
    bump = 1 + 0.05 * math.exp(-max(0.0, beat_f(after)) / 7.0) if done else 1.0
    c.save()
    if tile_a >= 0.999:
        u_ = size / 844.0
        c.clipRRect(rrect(W / 2 - 422 * u_, icon_y - 422 * u_, W / 2 + 422 * u_, icon_y + 422 * u_,
                          196 * u_), True)
    mark.draw(c, cx, cy, radius * bump, turn if done else 1.05, moving=False, icon=tile_a,
              alpha=clamp((f + 2.5) / 4), lines=LINES, shapes=None if done else shapes,
              halo=done, bright=1.0 + 1.2 * (1 - tile_a))
    c.restore()
    q = beat_f(b - lock - step * 0.0)
    if b >= lock:
        u = eo(clamp((q + 1) / 10), 4)
        draw_text(c, "Jarvis", 112, W / 2, name_y, weight=650, alpha=clamp((q + 2.5) / 3),
                  dy=(1 - u) * 18, blur=(1 - u) * 5)
    q = beat_f(b - lock - step)
    if q >= -0.5:
        u = eo(clamp((q + 1) / 10), 4)
        draw_text(c, L["tagline"], 50 * k, W / 2, tag_y, weight=500, color=(168, 168, 174),
                  alpha=clamp((q + 2.5) / 3), dy=(1 - u) * 14, blur=(1 - u) * 4)
