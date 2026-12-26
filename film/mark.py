"""The Jarvis Prism, transcribed from the product's Orb.swift and MakeIcon.swift.

A closed ribbon of parallel, gently twisted contours. Geometry, blend, twist, conic stops,
sheen and glints follow the SwiftUI source. The film adds one thing: each contour may start
as a free thread and travel into its place (`shapes`).
"""
import math

import numpy as np
import skia

from core import clamp, col, rrect, stroke

_OUTER = np.array([
    117, 64, 131, 70, 137, 78, 151, 80, 189, 85, 211, 102, 210, 133, 209, 159, 192, 179,
    167, 190, 143, 201, 109, 209, 84, 191, 69, 180, 61, 165, 63, 143, 65, 126, 70, 128,
    62, 116, 48, 95, 63, 68, 83, 61, 95, 56, 107, 59], float).reshape(-1, 2)
_HOOK = np.array([
    137, 85, 148, 85, 155, 92, 155, 103, 155, 115, 155, 126, 155, 136, 155, 163, 137, 179,
    113, 179, 95, 179, 80, 168, 77, 154, 74, 143, 79, 134, 89, 132, 102, 129, 105, 144,
    113, 144, 119, 144, 119, 137, 119, 103, 119, 92, 126, 85], float).reshape(-1, 2)
_THETA = np.arange(24) / 24 * 2 * math.pi

BASE = [(0.13, 0.52, 1), (0.08, 0.88, 0.99), (0.32, 0.57, 1), (0.26, 0.21, 0.94),
        (0.62, 0.30, 1), (0.96, 0.58, 0.95), (0.38, 0.39, 1), (0.13, 0.52, 1)]
ICON = [(0.98, 0.93, 1), (0.67, 0.76, 1), (0.28, 0.87, 1), (0.81, 1, 1), (0.60, 0.74, 1),
        (0.78, 0.90, 1), (1, 1, 1), (0.81, 0.69, 1), (0.98, 0.93, 1)]
_GLINT_A = [0, 1, 0, 0.07, 1, 0, 0]


def _c(rgb, a=1.0):
    return col((rgb[0] * 255, rgb[1] * 255, rgb[2] * 255), a)


def _mixf(a, b, p):
    return a + (b - a) * p


def stops(icon=0.0):
    """Conic stops, blending the in-app palette toward the app-icon palette."""
    if icon <= 0:
        return BASE
    if icon >= 1:
        return ICON
    pos = np.linspace(0, 1, 9)
    src = np.array(BASE)
    base9 = [tuple(np.interp(p, np.linspace(0, 1, 8), src[:, i]) for i in range(3)) for p in pos]
    return [tuple(_mixf(base9[i][k], ICON[i][k], icon) for k in range(3)) for i in range(9)]


def knots(v, t, moving=True):
    """The 24 control points of contour v (0 inner hook .. 1 outer) in unit space."""
    phase = 2 * math.pi * v
    band = v * v * (3 - 2 * v)
    s = math.sin(v * math.pi)
    drift = np.sin(_THETA * 3 + t) * (0.026 if moving else 0.0)
    blend = band + s * 0.13 * np.sin(_THETA * 2 + phase + t)
    twist = s * 0.157 * np.sin(phase + _THETA + t)
    px = (_HOOK[:, 0] + blend * (_OUTER[:, 0] - _HOOK[:, 0]) - 122) / 85
    py = (_HOOK[:, 1] + blend * (_OUTER[:, 1] - _HOOK[:, 1]) - 132) / 85
    alpha = -0.115 * band
    k = twist + math.sin(alpha)
    return np.stack([px * math.cos(alpha) - k * py + drift,
                     py * math.cos(alpha) + k * px + drift * 0.5], 1)


def loop_path(pts):
    """Closed path through 24 control points: eight cubic segments."""
    p = skia.Path()
    p.moveTo(float(pts[0, 0]), float(pts[0, 1]))
    for i in range(1, 24, 3):
        a, b, c = pts[i], pts[i + 1], pts[(i + 2) % 24]
        p.cubicTo(float(a[0]), float(a[1]), float(b[0]), float(b[1]), float(c[0]), float(c[1]))
    p.close()
    return p


def _sweep(colors, turn, alphas=None):
    cs = [_c(c, 1.0 if alphas is None else alphas[i]) for i, c in enumerate(colors)]
    m = skia.Matrix()
    m.setRotate(math.degrees(turn))
    return skia.GradientShader.MakeSweep(0, 0, cs, localMatrix=m)


def draw(canvas, cx, cy, radius, t=1.05, *, moving=True, icon=0.0, alpha=1.0, lines=68,
         shapes=None, weight=1.0, halo=True, bright=1.0, reveal=1.0):
    """Draw the Prism centred at (cx, cy). radius is the SwiftUI unit radius in pixels.

    shapes(k, v, pts) -> (pts, line_alpha, width_factor) lets a caller move each contour between
    a free thread and its place in the ribbon. reveal grows the mark from the inner hook outward.
    """
    if alpha <= 0.002 or radius <= 0.5:
        return
    canvas.save()
    canvas.translate(cx, cy)
    canvas.scale(radius, radius)
    cols = stops(icon)
    if halo:
        inner_a = _mixf(0.23, 0.03, icon)
        sh = skia.GradientShader.MakeRadial(
            (0, 0), 1.0,
            [_c((0.35, 0.34, 0.84), inner_a * alpha), _c(BASE[1], 0.08 * alpha),
             _c(BASE[3], 0.16 * alpha), _c(BASE[3], 0)], [0.23, 0.49, 0.74, 1.0])
        canvas.drawCircle(0, 0, 1.0, skia.Paint(AntiAlias=True, Shader=sh))
    base_op = _mixf(0.19, 0.36, icon)
    glint_op = _mixf(0.51, 0.71, icon)
    white_op = _mixf(0.33, 0.53, icon)
    width = (1.58 / lines + 0.009) * weight
    pen = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style)
    shown = reveal * lines
    for k in range(lines + 1):
        vis = clamp(shown - k + 1)
        if vis <= 0:
            break
        v = k / lines
        phase = 2 * math.pi * v
        pts = knots(v, t, moving)
        la, wm = 1.0, 1.0
        if shapes is not None:
            pts, la, wm = shapes(k, v, pts)
            if la <= 0.002:
                continue
        la *= vis
        path = loop_path(pts)
        sheen = 0.5 + 0.5 * math.cos(phase * 2.25 - t * 0.65)
        turn = 0.20 * math.sin(t) + 0.35 * math.sin(phase - 1.2) + v * 0.36
        pen.setShader(_sweep(cols, turn))
        pen.setAlphaf(min(1.0, (base_op + 0.12 * sheen) * alpha * la * bright
                          * (1 + (1 - wm) * 2.4)))
        pen.setStrokeWidth(width * wm)
        canvas.drawPath(path, pen)
        if k % 4 == 0 or k == lines:
            pen.setShader(_sweep([(1, 1, 1)] * 7, t * 0.56 + v * 2.15, _GLINT_A))
            pen.setAlphaf(min(1.0, glint_op * (0.57 + 0.43 * sheen) * alpha * la))
            pen.setStrokeWidth((0.013 + 0.009 * sheen) * weight * max(0.45, wm))
            canvas.drawPath(path, pen)
        if k in (0, lines, lines // 3, lines * 4 // 5):
            canvas.drawPath(path, stroke((255, 255, 255), 0.008 * weight, white_op * alpha * la))
    canvas.restore()


def tile(canvas, cx, cy, size, alpha=1.0):
    """The rounded icon plate from MakeIcon.swift. size is the visible square's edge."""
    if alpha <= 0.002:
        return
    u = size / 844.0
    half = 422 * u
    rr = rrect(cx - half, cy - half, cx + half, cy + half, 196 * u)
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear(
        [(cx - half, cy - half), (cx + half, cy + half)],
        [_c((0.23, 0.36, 0.98)), _c((0.30, 0.20, 0.91)), _c((0.05, 0.09, 0.32))]))
    p.setAlphaf(clamp(alpha))
    canvas.drawRRect(rr, p)
    inset = 3 * u
    canvas.drawRRect(rrect(cx - half + inset, cy - half + inset, cx + half - inset,
                           cy + half - inset, 193 * u), stroke((255, 255, 255), 6 * u, 0.33 * alpha))


def icon_centre(cx, cy, size):
    """Where the Prism sits on the tile, and its unit radius (MakeIcon.swift)."""
    u = size / 844.0
    return cx - 25 * u, cy + 18 * u, 0.48 * 710 * u


def orb(canvas, cx, cy, radius, t, alpha=1.0, bright=1.0):
    """The living in-app orb: the same ribbon in the in-app palette, with a soft bloom."""
    if alpha <= 0.002:
        return
    from core import glow
    glow(canvas, cx, cy, radius * 1.9, (66, 96, 255), 0.20 * alpha)
    glow(canvas, cx, cy, radius * 1.2, (40, 200, 250), 0.10 * alpha)
    draw(canvas, cx, cy, radius, t, moving=True, icon=0.0, alpha=alpha, lines=42, weight=1.25,
         bright=1.9 * bright)
