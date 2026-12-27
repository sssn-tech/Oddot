"""V2-2 「青摺 Aizuri」 (归一 / Converge): the mark of 奇异点, drawn from its published geometry.

On a 1024 canvas the tile halves clockwise: 1/2 (left), 1/4 (top right), 1/8 (right),
1/16 (bottom). What is left of the series is one round dot. Module u = 32; dot r = 160 at
(656, 656); the horizon ring around it is as wide as every gutter (r = 192); the body is a
continuous-curvature tile (corner ratio 0.2237, smoothing 0.6). The wordmark is Noto Sans SC
Bold in 藏青 with the last stroke of 「点」 in 朱印.

The same construction is generalised to any rectangle so that the whole 16:9 frame can fold
into the mark at the end of the film.
"""
import math
from functools import lru_cache

import skia

from core import NOTO, PAPER, SEAL, T1, T2, T3, T4, clamp, fill, lt, rect

S = 1024.0
U = 32.0
DOT_R = 160.0
RING = 32.0
CORNER_RATIO = 0.2237
CORNER_SMOOTH = 0.6
TONES = (T1, T2, T3, T4)


def squircle(x, y, w, h, r, smooth=CORNER_SMOOTH):
    """Smooth-corner rounded rectangle (line, cubic, arc, cubic, line per corner), as a path."""
    p = skia.Path()
    if r <= 0.01:
        p.addRect(rect(x, y, x + w, y + h))
        return p
    budget = min(w, h) / 2
    r = min(r, budget)
    pp = min((1 + smooth) * r, budget)
    sm = min(smooth, budget / r - 1)
    arc = 90 * (1 - sm)
    al = math.sin(math.radians(arc / 2)) * r * math.sqrt(2)
    alpha = (90 - arc) / 2
    p34 = r * math.tan(math.radians(alpha / 2))
    beta = 45 * sm
    cc = p34 * math.cos(math.radians(beta))
    d = cc * math.tan(math.radians(beta))
    b = (pp - al - cc - d) / 3
    a = 2 * b
    small, cw = skia.Path.ArcSize.kSmall_ArcSize, skia.PathDirection.kCW
    p.moveTo(x + w - pp, y)
    p.rCubicTo(a, 0, a + b, 0, a + b + cc, d)
    p.rArcTo(r, r, 0, small, cw, al, al)
    p.rCubicTo(d, cc, d, b + cc, d, a + b + cc)
    p.lineTo(x + w, y + h - pp)
    p.rCubicTo(0, a, 0, a + b, -d, a + b + cc)
    p.rArcTo(r, r, 0, small, cw, -al, al)
    p.rCubicTo(-cc, d, -(b + cc), d, -(a + b + cc), d)
    p.lineTo(x + pp, y + h)
    p.rCubicTo(-a, 0, -(a + b), 0, -(a + b + cc), -d)
    p.rArcTo(r, r, 0, small, cw, -al, -al)
    p.rCubicTo(-d, -cc, -d, -(b + cc), -d, -(a + b + cc))
    p.lineTo(x, y + pp)
    p.rCubicTo(0, -a, 0, -(a + b), d, -(a + b + cc))
    p.rArcTo(r, r, 0, small, cw, al, -al)
    p.rCubicTo(cc, -d, b + cc, -d, a + b + cc, -d)
    p.close()
    return p


def converge(l, t, w, h, u):
    """The halving spiral inside any rectangle.

    Returns the four tiles (1/2, 1/4, 1/8, 1/16), the last cell and its centre. On a square
    of 1024 with u = 32 these are exactly the tiles of the mark.
    """
    hw, hh = w / 2, h / 2
    x0, y0 = l + hw + u, t + hh + u
    cw, ch = (hw - 2 * u) / 2, (hh - 2 * u) / 2
    return dict(
        tiles=[(l, t, l + hw, t + h), (x0, t, l + w, t + hh), (x0 + cw + u, y0, l + w, t + h),
               (x0, y0 + ch + u, x0 + cw, t + h)],
        cell=(x0, y0, x0 + cw, y0 + ch), centre=(x0 + cw / 2, y0 + ch / 2), u=u)


def dot_radius(h, u):
    """Radius of the dot for a mosaic of height h: 160 / 1024 of the side on the square."""
    return DOT_R / S * h


def draw_mosaic(c, l, t, w, h, *, u=None, corner=1.0, tiles=(1.0, 1.0, 1.0, 1.0), ring=1.0,
                dot=1.0, tones=TONES, paper=PAPER, seal=SEAL, alpha=1.0, body=True, dot_r=None,
                centre=None):
    """The mark's construction on any rectangle.

    corner 0..1 goes from square corners to the mark's continuous corner. tiles are the
    coverages of the four tiles (0 = not printed yet), ring and dot scale the horizon and the
    dot (0 = absent, 1 = full size). With w = h, u = h / 32 and everything at 1 this is the
    V2-2 icon.
    """
    if alpha <= 0:
        return None
    u = h * U / S if u is None else u
    g = converge(l, t, w, h, u)
    r = CORNER_RATIO * min(w, h) * clamp(corner)
    layer = alpha < 0.999
    if layer:
        c.saveLayer(rect(l - 2, t - 2, l + w + 2, t + h + 2), skia.Paint(Alphaf=clamp(alpha)))
    c.save()
    c.clipPath(squircle(l, t, w, h, r), True)
    if body:
        c.drawRect(rect(l, t, l + w, t + h), fill(paper))
    for (a, b, cc, d), tone, k in zip(g["tiles"], tones, tiles):
        if k > 0:
            c.drawRect(rect(a, b, cc, d), fill(tone, k))
    cx, cy = centre or g["centre"]
    rr = dot_radius(h, u) if dot_r is None else dot_r
    if ring > 0:
        c.drawCircle(cx, cy, (rr + u) * ring, fill(paper))
    if dot > 0:
        c.drawCircle(cx, cy, rr * dot, fill(seal))
    c.restore()
    if layer:
        c.restore()
    return g


def draw_mark(c, x, y, size, alpha=1.0):
    """The V2-2 icon with its top left corner at (x, y)."""
    return draw_mosaic(c, x, y, size, size, alpha=alpha)


def draw_live(c, x, y, size, phase, energy=0.52, alpha=1.0):
    """The mark while the product is at work: its gutters breathe and the dot pulses
    (AizuriPlate.draw: gap = u (1 + 0.20 e sin p), r = 160 + 11 e sin(p - pi/3))."""
    k = size / S
    gap = U * (1 + 0.20 * energy * math.sin(phase)) * k
    r = (DOT_R + 11 * energy * math.sin(phase - math.pi / 3)) * k
    g = converge(x, y, size, size, U * k)
    return draw_mosaic(c, x, y, size, size, u=gap, dot_r=r, centre=g["centre"], alpha=alpha)


# ---------------------------------------------------------------- wordmark
def _contours(path):
    out, cur = [], None
    it = skia.Path.Iter(path, False)
    while True:
        v, pts = it.next()
        if v == skia.Path.kDone_Verb:
            break
        if v == skia.Path.kMove_Verb:
            cur = skia.Path()
            cur.moveTo(pts[0])
            out.append(cur)
        elif v == skia.Path.kLine_Verb:
            cur.lineTo(pts[1])
        elif v == skia.Path.kQuad_Verb:
            cur.quadTo(pts[1], pts[2])
        elif v == skia.Path.kConic_Verb:
            cur.conicTo(pts[1], pts[2], it.conicWeight())
        elif v == skia.Path.kCubic_Verb:
            cur.cubicTo(pts[1], pts[2], pts[3])
        elif v == skia.Path.kClose_Verb:
            cur.close()
    return out


@lru_cache(maxsize=1)
def _wordmark_unit():
    """「奇异点」 at 1 em with the pen at the origin: (ink path, accent path, right edge).

    Tracking 0.05 em, weight 700. The last stroke of 点 is the right-most of its four feet.
    """
    line = lt.shape(NOTO, "奇异点", tracking=0.05, axes={"wght": 700})
    placed = line.place(1000.0, 0.0, 0.0)
    ink, accent = skia.Path(), skia.Path()
    for cl in placed.clusters:
        if cl.text != "点":
            ink.addPath(cl.path)
            continue
        parts = _contours(cl.path)
        bb = cl.path.computeTightBounds()
        feet = [q for q in parts if q.computeTightBounds().top() > bb.top() + 0.6 * bb.height()]
        last = max(feet, key=lambda q: q.computeTightBounds().centerX())
        for q in parts:
            (accent if q is last else ink).addPath(q)
    right = max(ink.computeTightBounds().right(), accent.computeTightBounds().right())
    return ink, accent, right / 1000.0


def wordmark_paths(x, centre_y, em):
    """Outlines of 「奇异点」 for a pen at x with the ideograph body centred on centre_y."""
    ink, accent, right = _wordmark_unit()
    m = skia.Matrix.MakeAll(em / 1000.0, 0, x, 0, em / 1000.0, centre_y + 0.382 * em, 0, 0, 1)
    a, b = skia.Path(), skia.Path()
    ink.transform(m, a)
    accent.transform(m, b)
    return a, b, x + right * em


def lockup_size(icon):
    """(width, height) of the horizontal lockup for an icon of this side."""
    _, _, right = _wordmark_unit()
    return icon * 1.25 + right * icon * 0.5, icon


def draw_lockup(c, cx, cy, icon, *, alpha=1.0, word=1.0, ink=T4, seal=SEAL, icon_alpha=1.0,
                dx=0.0):
    """Icon and wordmark, centred on (cx, cy) by their complete visible extent.

    word (0..1) is the wordmark's opacity; dx slides the wordmark while it arrives.
    Returns (icon left, icon top, wordmark left, right edge).
    """
    w, _ = lockup_size(icon)
    x, y = cx - w / 2, cy - icon / 2
    if icon_alpha > 0:
        draw_mark(c, x, y, icon, alpha * icon_alpha)
    a, b, right = wordmark_paths(x + icon * 1.25 + dx, cy, icon * 0.5)
    if word > 0 and alpha > 0:
        c.drawPath(a, fill(ink, alpha * word))
        c.drawPath(b, fill(seal, alpha * word))
    return x, y, x + icon * 1.25, right
