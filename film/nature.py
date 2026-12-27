"""The living pictures of the redesigned app, redrawn in Skia.

Ported from the front end's own drawing code so the film moves the way the product does:

* aurora  : the mineral-blue current on the home canvas (Aurora.swift, fragment `aurora`)
* headland: a small seal sun over three carved ridgelines (Aurora.swift, `headland`)
* horizon : the dreaming lens, an indigo disc, a ring of bare paper, a seal core and
            elliptic orbits (Aurora.swift, `horizon`)
* waves   : four impressions of one waveform (VoiceBarView.swift, `VoiceWaves`)
* sky     : the time-of-day landscape of the review header, rebuilt by eye from the previews

All lengths are in points; the caller scales the canvas.
"""
import math

import numpy as np
import skia

from core import (NIGHT, PAPER, SEAL, T1, T2, T3, T4, clamp, col, fill, lerp_rgb, mix, poly_path,
                  rect, stroke)

NIGHT_PAPER = NIGHT["paper"]


def _ss(a, b, x):
    x = np.clip((x - a) / (b - a), 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _bell(x):
    return np.exp2(-1.45 * x * x)


def _closed(pts):
    p = skia.Path()
    p.moveTo(float(pts[0][0]), float(pts[0][1]))
    for q in pts[1:]:
        p.lineTo(float(q[0]), float(q[1]))
    p.close()
    return p


def _sweep(cx, cy, ax, ay, a, rgb, alpha):
    """A colour whose opacity follows the angle a (radians, -pi..pi) around an ellipse."""
    order = np.argsort(np.mod(a, 2 * math.pi))
    pos = np.mod(a, 2 * math.pi)[order] / (2 * math.pi)
    al = np.clip(alpha[order], 0.0, 1.0)
    step = max(1, len(pos) // 180)
    pos, al = pos[::step], al[::step]
    pos = np.concatenate([[0.0], pos, [1.0]])
    al = np.concatenate([[al[-1]], al, [al[0]]])
    m = skia.Matrix()
    m.setScale(ax, ay)
    m.postTranslate(cx, cy)
    return skia.GradientShader.MakeSweep(0.0, 0.0, [col(rgb, float(x)) for x in al],
                                         [float(x) for x in pos], localMatrix=m)


# ---------------------------------------------------------------- the current
def contour(t, k=0.0, n=720):
    """Angles and radius (in units of the ellipse axes) of the current's crest."""
    a = np.linspace(-math.pi, math.pi, n, endpoint=False)
    v = 2 * a - 0.39 * t
    w = 3 * a + 0.17 * t
    breath = math.cos(0.79 * t) * 0.028
    rho = np.ones_like(a)
    limit = 1.108 - 0.098 * _ss(0.65, 1.0, -np.sin(a))
    for _ in range(3):
        u = a + 0.29 * t + 0.35 * math.sin(0.42 * t) + 0.32 * (rho - 1.0)
        r = (0.967 + breath + 0.106 * np.sin(u) + 0.102 * np.sin(v) + 0.074 * np.cos(w)
             + 0.043 * np.sin(4 * a + 0.63 * t + np.sin(u)) + 0.024 * np.cos(5 * a - 0.17 * t))
        soft = limit - 0.09 * np.log1p(np.exp((limit - r) / 0.09))
        rho = r + (soft - r) * (1 - k)
    return a, rho


def aurora(c, cx, cy, ax, ay, t, th, *, k=0.0, alpha=1.0, strike=0.0, detail=True, wash=True):
    """The current: four ink bands, a paper seam and short engraved lines along a slow closed
    contour. ax, ay are the half axes in points; k folds it into the small emblem."""
    if alpha <= 0:
        return None
    dark = th["name"] == "night"
    a, radius = contour(t, k)
    v = 2 * a - 0.39 * t
    w = 3 * a + 0.17 * t
    m = min(ax, ay)
    swell = 0.5 + 0.5 * np.sin(3 * a - 0.25 * t + 0.38 * np.sin(v))
    flood = 0.5 + 0.5 * np.cos(2 * a + 0.22 * t + np.sin(w) * 0.56)
    mass = 0.25 + 0.48 * swell + 0.27 * flood
    breadth = (18 + 45 * mass) * (1 - k) + (6 + 5 * mass) * k
    tide = _ss(-0.52, 0.77, np.sin(2 * a - 0.28 * t + 0.48 * np.sin(w) + 0.7))
    opacity = np.clip(0.29 + 0.41 * mass + 0.23 * k + strike, 0, 1) * alpha
    offset = 0.13 * np.sin(5 * a - 0.32 * t) + 0.21 * np.sin(v + 0.46 * np.sin(w))
    banks = (0.44 + 0.12 * np.cos(w + 0.7) + offset) * (1 - 0.6 * tide * (1 - k))
    reach = np.maximum(0.0, banks * breadth)
    inset = (0.16 + 0.08 * np.cos(v)) * breadth
    broken = _ss(-0.32, 0.25, np.cos(3 * a + 0.19 * t + np.sin(w)))
    sweep = 8 * a - 0.31 * t + 0.72 * np.sin(w)
    ca, sa = np.cos(a), np.sin(a)
    paper = th["paper"]
    deep = T1 if dark else T4
    mid = T2 if dark else T3
    shallow = T3 if dark else T2
    washc = T4 if dark else T1

    def at(d):
        r = radius + d / m
        return np.stack([cx + r * ca * ax, cy + r * sa * ay], 1)

    def band(d0, d1, rgb, al):
        o, i = at(d1), at(d0)          # both edges wrap round to their first sample
        p = _closed(np.vstack([o, o[:1], i[:1], i[::-1]]))
        paint = skia.Paint(AntiAlias=True, Shader=_sweep(cx, cy, ax, ay, a, rgb, al))
        c.drawPath(p, paint)

    def line(d, width, rgb, al):
        paint = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=width,
                           StrokeJoin=skia.Paint.kRound_Join,
                           Shader=_sweep(cx, cy, ax, ay, a, rgb, al))
        c.drawPath(_closed(at(d)), paint)

    if wash:           # a soft impression of the lightest ink around the whole current
        mb = float(np.mean(breadth))
        p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=mb * 1.25,
                       Color=col(washc, 0.40 * alpha * float(np.mean(opacity / max(alpha, 1e-6)))))
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, mb * 0.42))
        c.drawPath(_closed(at(0.26 * mb)), p)
    band(np.zeros_like(a), reach, shallow, opacity * 0.84)
    band(-inset, np.zeros_like(a), mid, opacity * (0.16 + 0.58 * flood))
    if detail and k < 0.97:
        relief = _ss(7.0, 18.0, reach) * (1 - k)
        for j in range(3):
            span = 0.5 + 0.5 * np.sin(sweep + 0.86 * j + np.sin(3 * a - 0.25 * t))
            spine = reach * (0.24 + 0.22 * j + 0.045 * np.sin(9 * a + 0.72 * j + 0.31 * t))
            line(spine, 1.5, paper, _ss(0.15, 0.81, span) * relief * 0.76 * alpha)
        line(reach * 0.68, 1.0, mid, relief * _ss(0.15, 0.85, np.cos(sweep - 0.26)) * 0.62 * alpha)
    line(0.0, 2 * (2.5 - 1.15 * k), paper, np.full_like(a, alpha))
    line(0.0, 1.8, deep, (0.25 * alpha + 0.72 * opacity) * (1 - 0.65 * tide * (1 - k)))
    line(reach, 1.16, mid, opacity * (0.3 + 0.55 * broken))
    if detail and k < 0.97:
        for j in range(4):
            path = (reach + 4.7 + j * (3.35 + 0.8 * swell) + j * 1.15 * np.sin(w + 0.28 * j)
                    + 0.95 * np.sin(sweep + 0.38 * j))
            mask = _ss(0.06, 0.46, np.sin(5 * a - 0.18 * t + 0.48 * j + np.sin(v)))
            line(path, 0.96, mid, mask * (1 - 0.14 * j) * (1 - k) * opacity * 0.72)
        line(-inset - 3.8, 0.98, mid, opacity * 0.62 * broken * (1 - k))
    return a, radius


def current_point(cx, cy, ax, ay, t, ang, d=0.0, k=0.0):
    """A point on the current at angle ang, d points outside the crest."""
    a, radius = contour(t, k)
    r = float(np.interp(math.atan2(math.sin(ang), math.cos(ang)), a, radius, period=2 * math.pi))
    r += d / min(ax, ay)
    return cx + r * math.cos(ang) * ax, cy + r * math.sin(ang) * ay


# ---------------------------------------------------------------- the headland
def headland(c, cx, cy, t, th, *, alpha=1.0, sun=1.0, scale=1.0):
    """A small seal sun over three low, carved ridgelines. One unit is one point at scale 1;
    the picture is about 288 x 84 around (cx, cy)."""
    if alpha <= 0:
        return
    dark = th["name"] == "night"
    paper = th["paper"]
    c.save()
    c.translate(cx, cy)
    c.scale(scale, scale)
    if sun > 0:
        r = (10.0 + 0.52 * math.sin(0.83 * t)) * sun
        c.drawCircle(22.0, -5.0, r, fill(SEAL, alpha))
    qx = np.linspace(-144.0, 144.0, 289)
    inks = (T4, T3, T2) if dark else (T1, T2, T3)
    for j in range(3):
        x = qx + 32.0 * math.cos(j * 2.7) + 1.9 * math.sin(0.27 * t + j)
        hill = np.exp2(-0.026 * np.abs(x)) * (19.0 - j * 3.0)
        ridge = (8.0 + 4.0 * j - hill + 1.7 * np.sin(x * 0.084 + j) + 0.65 * np.cos(x * 0.19 - j)
                 + 0.35 * np.sin(0.52 * x + j) * np.sin(0.079 * x))
        water = 18.0 + j * 2.4
        extent = 116.0 + 11.0 * math.cos(1.6 * j) + 14.0 * math.sin(3.0 * j) * np.sign(qx)
        coast = 1.0 - _ss(0.53 * extent, extent, np.abs(qx))
        top = water + (ridge - water) * coast
        keep = coast > 0.004
        xs, ys = qx[keep], np.minimum(top[keep], water)
        if len(xs) < 3:
            continue
        pts = np.vstack([np.stack([xs, ys], 1), [[xs[-1], water], [xs[0], water]]])
        c.drawPath(_closed(pts), fill(inks[j], alpha))
        c.drawPath(poly_path(np.stack([xs, ys], 1), close=False), stroke(paper, 1.9, alpha, cap="round"))
    pen = stroke(T2 if dark else T3, 0.9, 0.56 * alpha, cap="round")
    for y, x0, x1 in ((25.8, -71.0, -1.0), (25.8, 29.0, 81.0), (29.4, -27.0, 51.0)):
        c.drawLine(x0, y, x1, y, pen)
    c.drawLine(9.5, 34.0, 25.0, 34.0, stroke(T2 if dark else T3, 0.84, 0.39 * alpha, cap="round"))
    c.restore()


# ---------------------------------------------------------------- the horizon
def horizon(c, cx, cy, unit, t, th, *, alpha=1.0, core=1.0, orbits=1.0, halo=True, disc=1.0,
            stars=True):
    """The dreaming lens. The disc has radius 2.598 units; the seal core 0.58, wrapped in a
    ring of bare paper out to 0.72."""
    if alpha <= 0:
        return
    dark = th["name"] == "night"
    paper = th["paper"]
    key = T1 if dark else T4
    ink = T2 if dark else T3
    sky = T4 if dark else T1
    R = 2.59808 * unit * disc
    if halo:
        p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.5 * unit,
                       Color=col(sky, 0.42 * alpha))
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 0.8 * unit))
        c.drawCircle(cx, cy, 2.9 * unit * disc, p)
    if dark and stars:
        rng = np.random.default_rng(9)
        for _ in range(46):
            ang, rad = rng.uniform(0, 6.283), rng.uniform(3.3, 8.6) * unit
            ph = rng.uniform(0, 60)
            a_ = (0.68 + 0.32 * math.cos(-0.32 * t + ph)) * alpha * clamp((9.5 * unit - rad) / (2.5 * unit))
            c.drawRect(rect(cx + rad * math.cos(ang) - 0.75, cy + rad * math.sin(ang) - 0.75,
                            cx + rad * math.cos(ang) + 0.75, cy + rad * math.sin(ang) + 0.75),
                       fill(T1, a_))
    if orbits > 0:
        ang = 0.18 + 0.08 * math.sin(t * 0.18)
        c.save()
        c.translate(cx, cy)
        c.rotate(-math.degrees(ang))
        th_ = np.linspace(0, 2 * math.pi, 240, endpoint=False)
        for j in range(4):
            path = (2.62 + j * 0.39) * orbits + 0.09 * np.sin(2 * th_ + 0.3 * t + j * 0.6)
            pts = np.stack([path * np.cos(th_) / 0.55 * unit, path * np.sin(th_) / 1.38 * unit], 1)
            arc = 0.5 + 0.5 * np.cos((th_ - 0.32 * t) * 2 + j * 0.92)
            cut = np.stack([(path + 0.13) * np.cos(th_) / 0.55 * unit,
                            (path + 0.13) * np.sin(th_) / 1.38 * unit], 1)
            c.drawPath(_closed(cut), stroke(paper, 1.3, 0.85 * alpha))
            pen = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                             StrokeWidth=1.1 + 0.4 * j,
                             Shader=_sweep(0, 0, 1 / 0.55, 1 / 1.38, th_ - math.pi, ink,
                                           np.roll(0.18 + 0.48 * arc, len(th_) // 2) * alpha))
            c.drawPath(_closed(pts), pen)
        c.restore()
    c.drawCircle(cx, cy, R, fill(NIGHT_PAPER if dark else T4, alpha))
    c.drawCircle(cx, cy, R, stroke(T2 if dark else PAPER, 2.76, alpha))
    c.drawCircle(cx, cy, R + 3.7, stroke(key, 1.16, (0.6 + 0.4 * math.cos(0.9 - 0.32 * t)) * alpha))
    if core > 0:
        rs = (0.72 + 0.045 * math.sin(t * 1.4)) * unit * core
        c.drawCircle(cx, cy, rs, fill(PAPER, alpha))
        c.drawCircle(cx, cy, max(0.0, rs - 0.14 * unit * core), fill(SEAL, alpha))


# ---------------------------------------------------------------- the voice
def waves(c, l, t, w, h, phase, energy, th, *, alpha=1.0, field=None, fade=0.09):
    """Four offset traces with a paper cut between the last two ridges."""
    if alpha <= 0 or w <= 2:
        return
    inks = th["ramp"]
    field = field or th["field"]
    amp = h * (0.031 + 0.356 * clamp(energy))
    steps = max(36, int(w / 2))
    u = np.linspace(0.0, 1.0, steps + 1)
    c.saveLayer(rect(l, t - 2, l + w, t + h + 2), None)
    for i in range(4):
        off = i * 0.87
        a = 3.6 * math.pi * u - phase + off
        b = 5.4 * math.pi * u + 0.64 * phase + off * 0.8
        height = 0.72 * np.sin(a + 0.42 * np.cos(b)) + 0.28 * np.sin(b)
        y = t + h / 2 + amp * np.sin(math.pi * u) * height
        path = poly_path(np.stack([l + u * w, y], 1), close=False)
        if i == 3:
            c.drawPath(path, stroke(field, 3.8, 1.0, cap="round"))
        c.drawPath(path, stroke(inks[i], (3.0 if i == 0 else 1.2) + 0.6 * clamp(energy), alpha,
                                cap="round"))
    mask = skia.Paint(BlendMode=skia.BlendMode.kDstIn)
    mask.setShader(skia.GradientShader.MakeLinear(
        [(l, 0), (l + w, 0)], [0x00000000, 0xFF000000, 0xFF000000, 0x00000000],
        [0.0, fade, 1 - fade, 1.0]))
    c.drawRect(rect(l, t - 2, l + w, t + h + 2), mask)
    c.restore()


def emblem(c, cx, cy, r, t, th, *, energy=0.0, live=True, alpha=1.0, bars=True):
    """The small folded current with the voice glyph inside: seal while it is live."""
    aurora(c, cx, cy, r, r, t, th, k=1.0, alpha=alpha, detail=False, wash=False)
    if not bars:
        return
    ink = SEAL if live else th["secondary"]
    hs = (0.34, 0.62, 1.0, 0.74, 0.46, 0.26)
    wv = r * 0.075
    for i, hh in enumerate(hs):
        x = cx + (i - (len(hs) - 1) / 2) * r * 0.17
        e = hh * (0.55 + 0.45 * math.sin(t * 7.0 + i * 1.9) * energy + 0.25 * energy)
        e = clamp(e, 0.12, 1.2) * r * 0.42
        c.drawRoundRect(rect(x - wv, cy - e, x + wv, cy + e), wv, wv, fill(ink, alpha))


# ---------------------------------------------------------------- the sky of the day
_FAR = [(0.150, 0.560), (0.215, 0.470), (0.272, 0.335), (0.305, 0.340), (0.375, 0.470),
        (0.470, 0.540), (0.570, 0.600), (0.700, 0.590), (0.790, 0.515), (0.845, 0.465),
        (0.880, 0.480), (0.935, 0.455), (1.000, 0.470)]
_MID_L = [(0.000, 0.470), (0.105, 0.470), (0.180, 0.560), (0.250, 0.650), (0.345, 0.690),
          (0.440, 0.715)]
_MID_R = [(0.520, 0.715), (0.650, 0.670), (0.740, 0.580), (0.795, 0.520), (0.845, 0.550),
          (0.930, 0.500), (1.000, 0.470)]
_NEAR_L = [(0.000, 0.620), (0.095, 0.700), (0.190, 0.735), (0.275, 0.840), (0.375, 0.885),
           (0.455, 1.000)]
_NEAR_R = [(0.600, 1.000), (0.690, 0.905), (0.760, 0.835), (0.830, 0.800), (0.905, 0.690),
           (0.955, 0.625), (1.000, 0.610)]
_REFLECT = [(0.235, 0.480, 0.728), (0.400, 0.555, 0.775), (0.290, 0.535, 0.822),
            (0.450, 0.600, 0.868), (0.385, 0.585, 0.914), (0.500, 0.615, 0.958)]
_STARS = [(0.03, 0.10), (0.10, 0.07), (0.185, 0.04), (0.195, 0.21), (0.265, 0.20), (0.35, 0.21),
          (0.43, 0.15), (0.44, 0.15), (0.52, 0.21), (0.68, 0.04), (0.84, 0.04), (0.85, 0.13),
          (0.105, 0.40), (0.76, 0.40), (0.93, 0.29), (0.60, 0.10), (0.30, 0.09), (0.975, 0.20)]


def sun_path(hour):
    """Where the sun stands (u, v) from 05:00 to 19:00: up behind the far peak, down behind
    the right ridge."""
    p = clamp((hour - 5.0) / 14.0)
    u = mix(0.325, 0.715, p)
    v = 0.640 - 0.345 * math.sin(math.pi * p) ** 0.9
    return u, v


def moon_path(hour):
    """Where the moon stands (u, v) from 19:00 to 06:00: up on the left, over the top, and down
    behind the right ridge before the sun is up."""
    hh = hour if hour >= 12.0 else hour + 24.0
    p = clamp((hh - 19.0) / 11.0)
    return mix(0.20, 0.86, p), 0.62 - 0.44 * math.sin(math.pi * p) ** 0.9


def sky(c, l, t, w, h, hour, th, *, alpha=1.0, edge=0.09, night=None, sun_r=0.048, sun=None,
        sun_alpha=1.0, stars=1.0, moon=1.0, reflect=1.0, sun_xy=None, drift=0.0, turn=0.0):
    """The landscape of the review header: far peak, mid ridges, water, near slopes, and the
    sun (or the moon) for this hour.

    night (0..1) overrides the hour's own darkness. sun_xy places the sun exactly in stage
    coordinates. turn slides the stars across (a fraction of the width) as the night goes by;
    drift makes them glint and the water move. Returns the sun's centre and radius, or None
    when it is not up.
    """
    if alpha <= 0:
        return None
    dark = th["name"] == "night"
    paper = th["paper"]
    if night is None:
        night = 1.0 - _ss(4.6, 6.2, hour) * (1.0 - _ss(18.4, 20.2, hour))
        night = float(night)
    c.saveLayer(rect(l, t, l + w, t + h), skia.Paint(Alphaf=clamp(alpha)))

    def P(pts, shift=0.0):
        return [(l + (u + shift) * w, t + v * h) for u, v in pts]

    # the sky wash: one ink wiped from the top
    if dark:
        top = lerp_rgb((40, 62, 80), (22, 40, 70), night)
        low = lerp_rgb((20, 34, 50), (12, 22, 40), night)
        c.drawRect(rect(l, t, l + w, t + h), skia.Paint(Shader=skia.GradientShader.MakeLinear(
            [(l, t), (l, t + 0.62 * h)], [col(top), col(low)])))
    else:
        top = lerp_rgb((207, 219, 219), (36, 58, 96), night)
        low = lerp_rgb(paper, (176, 186, 200), night)
        c.drawRect(rect(l, t, l + w, t + h), skia.Paint(Shader=skia.GradientShader.MakeLinear(
            [(l, t), (l, t + 0.60 * h)], [col(top), col(low)])))
    mu, mv = moon_path(hour)
    mx, my, mr = l + mu * w, t + mv * h, 0.036 * w
    moon_up = night > 0.2 and moon > 0
    if night > 0.02 and stars > 0:
        s = max(1.2, w * 0.0042)
        for i, (u, v) in enumerate(_STARS):
            u = (u + turn) % 1.0
            x, y = l + u * w, t + v * h
            if moon_up and math.hypot(x - mx, y - my) < 1.3 * mr:
                continue                          # no star in front of the moon
            tw = 0.7 + 0.3 * math.sin(drift * 2.3 + i * 1.7)
            c.drawRect(rect(x - s / 2, y - s / 2, x + s / 2, y + s / 2), fill(PAPER, night * stars * tw))
    out = None
    r = sun_r * w
    if sun is None:
        sun = 1.0 - night
    if sun > 0.01:
        if sun_xy is None:
            su, sv = sun_path(hour)
            sx, sy = l + su * w, t + sv * h
        else:
            sx, sy = sun_xy
        c.drawCircle(sx, sy, r, fill(SEAL, sun * sun_alpha))
        out = (sx, sy, r)
    if moon_up:
        a_, b_ = skia.Path(), skia.Path()
        a_.addCircle(mx, my, mr)
        b_.addCircle(mx + 0.46 * mr, my - 0.30 * mr, 0.86 * mr)
        c.drawPath(skia.Op(a_, b_, skia.PathOp.kDifference_PathOp),
                   fill(PAPER, clamp((night - 0.2) / 0.6) * moon))
    far = T4 if dark else T1
    midc = T3
    near = T1 if dark else T4
    water = T4 if dark else lerp_rgb(T2, T1, 0.35)
    key = stroke(NIGHT_PAPER if dark else paper, max(1.0, 0.0105 * h), 1.0, cap="round")
    base = t + 0.722 * h
    # far peak
    pts = P(_FAR)
    c.drawPath(poly_path(pts + [(l + w, base), (pts[0][0], base)]), fill(far))
    c.drawPath(poly_path(pts, close=False), key)
    # mid ridges
    for ridge in (_MID_L, _MID_R):
        pts = P(ridge)
        c.drawPath(poly_path(pts + [(pts[-1][0], base), (pts[0][0], base)]), fill(midc))
        c.drawPath(poly_path(pts, close=False), key)
    # water
    c.drawRect(rect(l, base - 0.012 * h, l + w, t + h), fill(water))
    if reflect > 0:
        pen = stroke(T1 if dark else lerp_rgb(paper, T1, 0.25), max(1.0, 0.016 * h),
                     0.95 * reflect, cap="round")
        for i, (u0, u1, v) in enumerate(_REFLECT):
            sl = 0.010 * math.sin(drift * 1.7 + i * 2.1)       # the water is never quite still
            br = 0.006 * math.sin(drift * 1.1 + i * 1.3)
            c.drawLine(l + (u0 + sl - br) * w, t + v * h, l + (u1 + sl + br) * w, t + v * h, pen)
    # near slopes
    for ridge, corner in ((_NEAR_L, 0.0), (_NEAR_R, 1.0)):
        pts = P(ridge)
        c.drawPath(poly_path(pts + [(l + corner * w, t + h)]), fill(near))
        c.drawPath(poly_path(pts, close=False), key)
    if edge > 0:       # both ends are wiped away into the paper
        m = skia.Paint(BlendMode=skia.BlendMode.kDstIn)
        m.setShader(skia.GradientShader.MakeLinear(
            [(l, 0), (l + w, 0)], [0x00000000, 0xFF000000, 0xFF000000, 0x00000000],
            [0.0, edge, 1 - edge, 1.0]))
        c.drawRect(rect(l, t, l + w, t + h), m)
    c.restore()
    return out
