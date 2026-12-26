"""A folded paper plane in real perspective.

Four light-catching faces (two wings, two sides of the keel) share the nose and the fuselage
hinge. The camera sits at the origin and looks down +z; a point (x, y, z) lands on the stage at
(W/2 + F x / z, H/2 + F y / z). Faces are clipped against the near plane, so the plane can fly
straight through the lens.
"""
import math

import numpy as np
import skia

from core import H, W, clamp, col, lerp_rgb, stroke

F = 1400.0          # focal length in pixels: at z = F one unit is one pixel
ZN = 46.0           # near plane
LIGHT = np.array([-0.30, -0.58, -0.76])
LIGHT = LIGHT / np.linalg.norm(LIGHT)

# (deep, light) per face: left wing, left keel side, right keel side, right wing
FACES = [((18, 67, 241), (158, 250, 255)), ((7, 16, 95), (53, 99, 249)),
         ((11, 37, 148), (41, 213, 255)), ((60, 33, 204), (51, 189, 255))]
TIP_L, TIP_R, KEEL, NOSE = 1, 5, 3, 0


def model(fold=1.0, dihedral=0.0):
    """Six vertices: nose, left tip, left crease, keel, right crease, right tip."""
    z = 0.12 * fold
    return np.array([[1.0, 0.0, 0.0],
                     [-0.79, -0.78, z + 0.16 * dihedral],
                     [-0.43, -0.085, z],
                     [-0.66, 0.0, -0.33 * fold],
                     [-0.43, 0.085, z],
                     [-0.79, 0.78, z + 0.16 * dihedral]])


def basis(fwd, up, bank=0.0):
    """Orthonormal (forward, right, up) with a roll about the heading."""
    f = np.asarray(fwd, float)
    f = f / max(1e-9, np.linalg.norm(f))
    u = np.asarray(up, float)
    n = u - np.dot(u, f) * f
    ln = np.linalg.norm(n)
    if ln < 1e-6:
        n = np.array([0.0, -1.0, 0.0]) - f[1] * -1.0 * f
        ln = np.linalg.norm(n)
    n = n / ln
    r = np.cross(n, f)
    cb, sb = math.cos(bank), math.sin(bank)
    return f, r * cb + n * sb, -r * sb + n * cb


def place(verts, pos, f, r, n, size):
    """Model space to camera space."""
    return np.asarray(pos, float) + size * (verts[:, :1] * f + verts[:, 1:2] * r + verts[:, 2:3] * n)


def project(p):
    """Camera space to the stage. Points behind the near plane are pinned to it."""
    p = np.atleast_2d(np.asarray(p, float))
    z = np.maximum(p[:, 2], ZN)
    return np.stack([W / 2 + F * p[:, 0] / z, H / 2 + F * p[:, 1] / z], 1)


def clip(poly, zn=ZN):
    """Sutherland-Hodgman against z >= zn."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ia, ib = a[2] >= zn, b[2] >= zn
        if ia:
            out.append(a)
        if ia != ib:
            t = (zn - a[2]) / (b[2] - a[2])
            out.append(a + (b - a) * t)
    return out


def _path(pts):
    p = skia.Path()
    p.moveTo(float(pts[0][0]), float(pts[0][1]))
    for q in pts[1:]:
        p.lineTo(float(q[0]), float(q[1]))
    p.close()
    return p


def draw(canvas, pos, fwd, up, size, *, bank=0.0, fold=1.0, dihedral=0.0, alpha=1.0,
         pleats=True, flat=0.0):
    """Draw the plane. Returns its camera-space vertices (for tails and trails).

    flat (0..1) blends the shading toward the flat blue of the product's send glyph, so the
    button can become the plane without a jump.
    """
    f, r, n = basis(fwd, up, bank)
    world = place(model(fold, dihedral), pos, f, r, n, size)
    if alpha <= 0.003:
        return world
    tris = [(0, i, i + 1) for i in range(1, 5)]
    order = sorted(range(4), key=lambda i: -float(np.mean(world[list(tris[i]), 2])))
    px = max(1.0, size * F / max(ZN, float(pos[2])))    # rough size on the stage
    glyph = (0, 147, 255)
    for i in order:
        a, b, d = world[list(tris[i])]
        poly = clip([a, b, d])
        if len(poly) < 3:
            continue
        nrm = np.cross(b - a, d - a)
        nrm = nrm / max(1e-9, np.linalg.norm(nrm))
        lam = abs(float(nrm @ LIGHT))
        deep, light = FACES[i]
        wing = i in (0, 3)
        shade = lerp_rgb(deep, light, lam * lam * 0.82)
        gleam = lerp_rgb(shade, (247, 255, 255), lam * 0.81 if wing else 0.18)
        cols = [lerp_rgb(k, glyph, flat) for k in (deep, shade, gleam, light)]
        p2 = project(poly)
        pn, pq, po = project(a)[0], project(b)[0], project(d)[0]
        paint = skia.Paint(AntiAlias=True)
        paint.setShader(skia.GradientShader.MakeLinear(
            [(float(pq[0]), float(pq[1])), (float(pn[0]), float(pn[1]))],
            [col(k, alpha) for k in cols], [0.0, 0.32, 0.8, 1.0]))
        path = _path(p2)
        canvas.drawPath(path, paint)
        if flat < 1:
            # a specular band travels down each fold
            band = project((d * 0.46 + b * 0.54)[None])[0] if (d[2] > ZN and b[2] > ZN) else po
            sp = skia.Paint(AntiAlias=True)
            g = 0.32 * alpha * (1 - flat)
            sp.setShader(skia.GradientShader.MakeLinear(
                [(float(pq[0]), float(pq[1])), (float(pn[0]), float(pn[1]))],
                [col((255, 255, 255), 0.12 * g), col((255, 255, 255), 0.86 * g),
                 col((255, 255, 255), 0.05 * g)]))
            canvas.save()
            canvas.clipPath(path, True)
            canvas.drawPath(_path([pn, pq, band]), sp)
            if pleats and wing and px > 90:
                # fine contours across the wing, the same parallel lines as the ribbon
                pen = stroke((178, 236, 255), max(0.8, min(1.8, px * 0.004)), 0.16 * alpha * (1 - flat))
                for j in range(1, 15):
                    v = j / 15
                    s = project((d * v + b * (1 - v))[None])[0]
                    canvas.drawLine(float(s[0]), float(s[1]), float(pn[0]), float(pn[1]), pen)
            canvas.restore()
            edge = stroke((248, 250, 255), max(0.9, min(3.0, px * 0.005)), 0.74 * alpha * (1 - flat))
            edge.setStrokeJoin(skia.Paint.kRound_Join)
            canvas.drawPath(path, edge)
    return world


# ---------------------------------------------------------------- a flight path in time
class Path3:
    """Catmull-Rom through (t, x, y, z) keys. Evaluates position and heading at any time."""

    def __init__(self, keys):
        k = np.array(keys, float)
        self.t, self.p = k[:, 0], k[:, 1:]
        m = np.zeros_like(self.p)
        m[1:-1] = (self.p[2:] - self.p[:-2]) / (self.t[2:] - self.t[:-2])[:, None]
        m[0] = (self.p[1] - self.p[0]) / (self.t[1] - self.t[0])
        m[-1] = (self.p[-1] - self.p[-2]) / (self.t[-1] - self.t[-2])
        self.m = m

    def pos(self, t):
        t = float(min(max(t, self.t[0]), self.t[-1]))
        i = int(min(len(self.t) - 2, max(0, np.searchsorted(self.t, t) - 1)))
        h = self.t[i + 1] - self.t[i]
        s = (t - self.t[i]) / h
        h00, h10 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s
        h01, h11 = -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
        return (h00 * self.p[i] + h10 * h * self.m[i] + h01 * self.p[i + 1] + h11 * h * self.m[i + 1])

    def vel(self, t, e=0.02):
        return (self.pos(t + e) - self.pos(t - e)) / (2 * e)

    def pose(self, t):
        """(position, forward, up hint, bank) with the plane rolling into its turns."""
        p = self.pos(t)
        v = self.vel(t)
        f = v / max(1e-9, np.linalg.norm(v))
        w = clamp((-f[2] - 0.25) / 0.6)              # heading at the lens: show it head-on
        w = w * w * (3 - 2 * w)
        up = np.array([0.0, -w, -(1 - w)])
        a = (self.vel(t + 0.12) - self.vel(t - 0.12)) / 0.24
        side = np.cross(f, up)
        bank = math.atan(float(a @ side) / 1500.0) * 0.7
        return p, f, up, bank
