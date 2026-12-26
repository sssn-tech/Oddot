"""Threads: the one visual rule of the film.

Every source is a strand with its own grain (tiles for pictures, a film strip for video, dashes
for chat, a waveform for raw audio, ticks for time, a branch for code, broken lines for notes,
dots for mail). Jarvis twists them into one
ribbon of parallel contours, the stuff the Prism mark is made of.
"""
import math

import numpy as np
import skia

from core import PRISM, clamp, col

PLUS = skia.BlendMode.kPlus


# ---------------------------------------------------------------- curves
def bezier(p0, p1, p2, p3, n=72):
    s = np.linspace(0, 1, n)[:, None]
    g = 1 - s
    return (g ** 3 * np.array(p0, float) + 3 * g * g * s * np.array(p1, float)
            + 3 * g * s * s * np.array(p2, float) + s ** 3 * np.array(p3, float))


def spline(points, n=96):
    """Catmull-Rom through points, then evenly spaced by arc length."""
    p = np.array(points, float)
    if len(p) == 2:
        return np.linspace(p[0], p[1], n)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out, segs = [], len(p) - 1
    per = max(8, 2 * n // segs)
    for i in range(segs):
        a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
        s = np.linspace(0, 1, per, endpoint=(i == segs - 1))[:, None]
        out.append(0.5 * ((2 * b) + (-a + c) * s + (2 * a - 5 * b + 4 * c - d) * s * s
                          + (-a + 3 * b - 3 * c + d) * s ** 3))
    return resample(np.vstack(out), n)


def arc_to(a, b, bend=0.25, n=72):
    """A bowed path from a to b. bend is the sag as a fraction of the distance."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    nrm = np.array([-d[1], d[0]])
    return bezier(a, a + d * 0.33 + nrm * bend, a + d * 0.67 + nrm * bend, b, n)


def lengths(c):
    d = np.hypot(*np.diff(c, axis=0).T)
    return np.concatenate([[0.0], np.cumsum(d)])


def resample(c, n):
    L = lengths(c)
    if L[-1] < 1e-6:
        return np.repeat(c[:1], n, axis=0)
    u = np.linspace(0, L[-1], n)
    return np.stack([np.interp(u, L, c[:, 0]), np.interp(u, L, c[:, 1])], 1)


def by_spacing(c, px=4.0, lo=24, hi=700):
    return resample(c, int(min(hi, max(lo, lengths(c)[-1] / px))))


def normals(c):
    d = np.gradient(c, axis=0)
    ln = np.maximum(1e-6, np.hypot(d[:, 0], d[:, 1]))
    return np.stack([-d[:, 1] / ln, d[:, 0] / ln], 1)


def point(c, s):
    """Position at fraction s along a sampled centreline."""
    s = clamp(s) * (len(c) - 1)
    i = min(len(c) - 2, int(s))
    f = s - i
    return c[i] * (1 - f) + c[i + 1] * f


def poly(pts, smooth=True):
    path = skia.Path()
    n = len(pts)
    if n < 2:
        return path
    path.moveTo(float(pts[0][0]), float(pts[0][1]))
    if not smooth or n < 4:
        for q in pts[1:]:
            path.lineTo(float(q[0]), float(q[1]))
        return path
    for i in range(1, n - 1):
        mx = (pts[i][0] + pts[i + 1][0]) * 0.5
        my = (pts[i][1] + pts[i + 1][1]) * 0.5
        path.quadTo(float(pts[i][0]), float(pts[i][1]), float(mx), float(my))
    path.lineTo(float(pts[-1][0]), float(pts[-1][1]))
    return path


def _window(c, head, tail):
    n = len(c)
    i0 = max(0, int(math.floor(tail * (n - 1))))
    i1 = min(n, int(math.ceil(head * (n - 1))) + 1)
    return i0, i1


def _along(c, rgb, a0, a1):
    """One colour whose opacity runs from a0 at the start of c to a1 at its end."""
    a, b = c[0], c[-1]
    if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 1:
        b = a + np.array([1.0, 0.0])
    return skia.GradientShader.MakeLinear(
        [(float(a[0]), float(a[1])), (float(b[0]), float(b[1]))], [col(rgb, a0), col(rgb, a1)])


def _pen(width, cap=skia.Paint.kRound_Cap):
    return skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=width,
                      StrokeCap=cap, StrokeJoin=skia.Paint.kRound_Join, BlendMode=PLUS)


# ---------------------------------------------------------------- the woven ribbon
def ribbon(canvas, c, *, width=22.0, lines=14, twist=1.5, t=0.0, spin=0.9, head=1.0, tail=0.0,
           alpha=0.7, colors=None, line_colors=None, stroke=1.25, taper=0.18, spread=math.pi,
           glow=0.0, phase=0.0, back=0.38):
    """A twisted bundle of parallel threads along centreline c (N x 2), drawn additively.

    colors runs a gradient along the length; line_colors gives every thread its own colour.
    Threads on the far side of the twist are dimmed by `back`, so the band reads as a surface.
    """
    if alpha <= 0.003 or head <= tail + 1e-4:
        return
    n = len(c)
    s = np.linspace(0, 1, n)
    i0, i1 = _window(c, head, tail)
    if i1 - i0 < 2:
        return
    nrm = normals(c)
    w = np.broadcast_to(np.asarray(width, float), (n,)).copy()
    if taper > 0:
        e = np.minimum((s - tail) / taper, (head - s) / taper)
        w *= np.clip(e, 0, 1) ** 0.7
    colors = colors or PRISM[:5]
    a, b = c[0], c[-1]
    if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 1:
        b = a + np.array([1.0, 0.0])
    ends = [(float(a[0]), float(a[1])), (float(b[0]), float(b[1]))]
    grad = skia.GradientShader.MakeLinear(ends, [col(k) for k in colors])
    sl = slice(i0, i1)
    cs, ns, ss, ws = c[sl], nrm[sl], s[sl], w[sl]
    if glow > 0:
        gp = _pen(float(np.max(ws)) * 1.6 + 6)
        gp.setShader(grad)
        gp.setAlphaf(min(1.0, glow * alpha * 0.16))
        gp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,
                                                  float(np.max(ws)) * 0.9 + 6))
        canvas.drawPath(poly(cs), gp)
    pen = _pen(stroke)
    if line_colors is None:
        pen.setShader(grad)
    for j in range(lines):
        f = j / max(1, lines - 1)
        ph = phase + (f - 0.5) * spread + twist * 2 * math.pi * ss + t * spin
        pts = cs + ns * (ws * np.sin(ph))[:, None]
        front = np.cos(ph) >= 0
        if line_colors is not None:
            rgb = line_colors[j % len(line_colors)]
        for mask, gain in ((~front, back), (front, 1.0)):
            for run in _runs(mask):
                if run[1] - run[0] < 2:
                    continue
                seg_ = pts[run[0]:run[1] + 1]
                if line_colors is not None:
                    pen.setColor(col(rgb, min(1.0, alpha * gain)))
                else:
                    pen.setAlphaf(min(1.0, alpha * gain))
                canvas.drawPath(poly(seg_), pen)


def _runs(mask):
    """Index ranges [a, b) where mask is true."""
    idx = np.flatnonzero(np.diff(np.concatenate([[False], mask, [False]]).astype(np.int8)))
    return [(int(a), int(b)) for a, b in idx.reshape(-1, 2)]


# ---------------------------------------------------------------- raw strands
def _speech(u):
    """A loose, voice-like envelope: bursts, a held breath, then a firmer phrase."""
    return (0.20 + 0.80 * np.abs(np.sin(u * 1.7) * np.sin(u * 0.61 + 1.3))) * (
        0.35 + 0.65 * (np.sin(u * 0.23 + 0.4) > -0.55))


def strand(canvas, c, kind, rgb, *, width=14.0, alpha=1.0, fade=(1.0, 1.0), t=0.0, head=1.0,
           tail=0.0, stroke=1.8, grain=1.0):
    """One source's own thread along centreline c. t advances the grain (pixels of travel)."""
    if alpha <= 0.003 or head <= tail + 1e-4:
        return
    c = by_spacing(c, 4.0)
    i0, i1 = _window(c, head, tail)
    if i1 - i0 < 2:
        return
    L = lengths(c)
    nrm = normals(c)
    sh = _along(c, rgb, alpha * fade[0], alpha * fade[1])
    cs, ns, Ls = c[i0:i1], nrm[i0:i1], L[i0:i1]

    def off(k):
        return cs + ns * (width * k)

    def dashed(pattern, phase, w, cap=skia.Paint.kRound_Cap):
        pen = _pen(w, cap)
        pen.setShader(sh)
        pen.setPathEffect(skia.DashPathEffect.Make([p * grain for p in pattern], phase))
        return pen

    if kind == "chat":       # short utterances, one after another
        for j, k in enumerate((-0.42, 0.42)):
            canvas.drawPath(poly(off(k)), dashed([30, 15], -t + j * 21, stroke * 1.5))
    elif kind == "wave":     # the raw waveform itself
        pen = _pen(stroke)
        pen.setShader(sh)
        env = _speech((Ls - t) / 46.0)
        for j, (ph, g) in enumerate(((0.0, 1.0), (2.1, 0.62), (4.0, 0.36))):
            o = width * g * env * np.sin(Ls / (2.6 * grain) + ph + j)
            pen.setStrokeWidth(stroke * (1.0 if j == 0 else 0.75))
            canvas.drawPath(poly(cs + ns * o[:, None], smooth=False), pen)
    elif kind == "grid":     # a ruler of hours
        pen = _pen(stroke * 0.8)
        pen.setShader(sh)
        canvas.drawPath(poly(off(0.0)), pen)
        ticks = skia.Path()
        step = 26.0 * grain
        first = math.ceil((Ls[0] - t % step) / step)
        m = first
        while True:
            d = m * step + t % step
            if d > Ls[-1]:
                break
            i = int(np.searchsorted(Ls, d))
            i = min(max(i, 0), len(cs) - 1)
            h = width * (1.0 if m % 4 == 0 else 0.48)
            p, q = cs[i] - ns[i] * h, cs[i] + ns[i] * h
            ticks.moveTo(float(p[0]), float(p[1]))
            ticks.lineTo(float(q[0]), float(q[1]))
            m += 1
        canvas.drawPath(ticks, pen)
    elif kind == "branch":   # a branch that leaves the trunk and merges back
        pen = _pen(stroke)
        pen.setShader(sh)
        u = (Ls - Ls[0]) / max(1.0, Ls[-1] - Ls[0])
        lift = np.clip((u - 0.20) / 0.12, 0, 1) - np.clip((u - 0.62) / 0.12, 0, 1)
        lift = lift * lift * (3 - 2 * lift)
        trunk = cs + ns * (-0.42 * width)
        twig = cs + ns * (width * (-0.42 + 1.0 * lift))[:, None]
        canvas.drawPath(poly(trunk), pen)
        canvas.drawPath(poly(twig), pen)
        dots = skia.Paint(AntiAlias=True, BlendMode=PLUS)
        dots.setShader(sh)
        step = 64.0 * grain
        for line, shift in ((trunk, 0.0), (twig, step / 2)):
            d = (t + shift) % step
            while d < Ls[-1] - Ls[0]:
                i = min(len(cs) - 1, int(np.searchsorted(Ls - Ls[0], d)))
                canvas.drawCircle(float(line[i][0]), float(line[i][1]), stroke * 2.1, dots)
                d += step
    elif kind == "text":     # lines of writing, ragged on the right
        pats = ([58, 12, 30, 12, 86, 20], [40, 10, 70, 16, 24, 12], [76, 14, 34, 22],
                [28, 10, 52, 12, 44, 26])
        for j, k in enumerate((-0.78, -0.26, 0.26, 0.78)):
            canvas.drawPath(poly(off(k)), dashed(pats[j], -t * 0.5 + j * 37, stroke * 1.15,
                                                 skia.Paint.kButt_Cap))
    elif kind == "tiles":    # a row of small pictures
        canvas.drawPath(poly(off(0.0)), dashed([stroke * 5.2, stroke * 3.4], -t, stroke * 5.2,
                                               skia.Paint.kButt_Cap))
    elif kind == "film":     # two rails and their rungs: frames of a recording
        pen = _pen(stroke * 0.9)
        pen.setShader(sh)
        for k in (-0.62, 0.62):
            canvas.drawPath(poly(off(k)), pen)
        rungs = skia.Path()
        step = 17.0 * grain
        d = t % step
        while d < Ls[-1] - Ls[0]:
            i = min(len(cs) - 1, int(np.searchsorted(Ls - Ls[0], d)))
            a, b = cs[i] - ns[i] * width * 0.62, cs[i] + ns[i] * width * 0.62
            rungs.moveTo(float(a[0]), float(a[1]))
            rungs.lineTo(float(b[0]), float(b[1]))
            d += step
        canvas.drawPath(rungs, pen)
    else:                    # "dots": a route, like mail in transit
        for j, k in enumerate((-0.36, 0.36)):
            canvas.drawPath(poly(off(k)), dashed([0.1, 13], -t * 1.4 + j * 6.5, stroke * 1.9))


def parallel(canvas, c, rgb, *, width=14.0, lines=3, alpha=1.0, fade=(1.0, 1.0), stroke=1.4,
             head=1.0, tail=0.0):
    """The same strand once it has been combed straight: plain parallel threads."""
    if alpha <= 0.003 or head <= tail + 1e-4:
        return
    i0, i1 = _window(c, head, tail)
    if i1 - i0 < 2:
        return
    nrm = normals(c)
    pen = _pen(stroke)
    pen.setShader(_along(c, rgb, alpha * fade[0], alpha * fade[1]))
    for j in range(lines):
        k = (j / max(1, lines - 1) - 0.5) * 2 if lines > 1 else 0.0
        canvas.drawPath(poly(c[i0:i1] + nrm[i0:i1] * (width * k)), pen)


def spark(canvas, x, y, r, rgb=(255, 255, 255), alpha=1.0):
    """The bright head of a travelling thread."""
    from core import glow
    glow(canvas, x, y, r * 3.4, rgb, 0.42 * alpha)
    glow(canvas, x, y, r, (255, 255, 255), 0.95 * alpha)
