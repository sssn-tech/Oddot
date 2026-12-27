"""A folded paper plane in real perspective, printed in the film's inks.

Four faces (two wings, two sides of the keel) share the nose and the fuselage hinge. The paper
is washi and celadon; the nose and the first third of the keel ridge carry the seal. The
camera sits at the origin and looks down +z; a point (x, y, z) lands on the stage at
(W/2 + F x / z, H/2 + F y / z). Faces are clipped against the near plane, so the plane can fly
straight through the lens.
"""
import math

import numpy as np
import skia

from core import H, PAPER, SEAL, T1, T2, T3, T4, W, clamp, fill, lerp_rgb, stroke

F = 1400.0          # focal length in pixels: at z = F one unit is one pixel
ZN = 46.0           # near plane
LIGHT = np.array([-0.30, -0.58, -0.76])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
SURF = (252, 249, 241)
FIELD = (248, 244, 236)

# (shade, lit) per face: left wing, left keel side, right keel side, right wing
FACES = [(T2, SURF), (T3, T2), (lerp_rgb(T3, T4, 0.55), T3), (lerp_rgb(T2, T1, 0.4), SURF)]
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


def unproject(x, y, z):
    return np.array([(x - W / 2) * z / F, (y - H / 2) * z / F, z])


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


def draw(canvas, pos, fwd, up, size, *, bank=0.0, fold=1.0, dihedral=0.0, alpha=1.0, flat=0.0,
         night=False, seal=1.0, edge=1.0, lattice=0.0, flat_rgb=FIELD):
    """Draw the plane. Returns its camera-space vertices (for tails and trails).

    flat (0..1) blends every face toward one paper colour, so the flat glyph on the dispatch
    button can become the plane without a jump. seal (0..1) is how much of the nose is inked.
    lattice (0..1) rules the wings like a paper door, for the moment they fill the frame.
    """
    f, r, n = basis(fwd, up, bank)
    world = place(model(fold, dihedral), pos, f, r, n, size)
    if alpha <= 0.003:
        return world
    tris = [(0, i, i + 1) for i in range(1, 5)]
    order = sorted(range(4), key=lambda i: -float(np.mean(world[list(tris[i]), 2])))
    px = max(1.0, size * F / max(ZN, float(pos[2])))    # rough size on the stage
    line = PAPER if night else T4
    for i in order:
        a, b, d = world[list(tris[i])]
        poly = clip([a, b, d])
        if len(poly) < 3:
            continue
        nrm = np.cross(b - a, d - a)
        nrm = nrm / max(1e-9, np.linalg.norm(nrm))
        lam = abs(float(nrm @ LIGHT)) ** 1.15
        shade, lit = FACES[i]
        rgb = lerp_rgb(lerp_rgb(shade, lit, clamp(lam * 1.25)), flat_rgb, flat)
        path = _path(project(poly))
        canvas.drawPath(path, fill(rgb, alpha))
        wing = i in (0, 3)
        if seal > 0 and a[2] > ZN:
            k = 0.30 * seal
            tip = clip([a, a + (b - a) * k, a + (d - a) * k])
            if len(tip) >= 3:
                canvas.drawPath(_path(project(tip)), fill(lerp_rgb(SEAL, (190, 58, 34), 0.0 if wing else 0.35),
                                                          alpha * (1 - 0.0 * flat)))
        if lattice > 0 and wing and b[2] > ZN and d[2] > ZN and a[2] > ZN:
            canvas.save()
            canvas.clipPath(path, True)
            pen = stroke(T3, max(1.0, px * 0.0022), 0.55 * lattice * alpha)
            pa = project(a[None])[0]
            for j in range(1, 9):
                v = j / 9.0
                s = project((d * v + b * (1 - v))[None])[0]
                canvas.drawLine(float(s[0]), float(s[1]), float(pa[0]), float(pa[1]), pen)
            for v in (0.34, 0.6, 0.84):
                p0 = project((a + (b - a) * v)[None])[0]
                p1 = project((a + (d - a) * v)[None])[0]
                canvas.drawLine(float(p0[0]), float(p0[1]), float(p1[0]), float(p1[1]), pen)
            canvas.restore()
        if edge > 0 and flat < 1:
            pen = stroke(line, max(1.0, min(3.2, px * 0.0052)), (0.34 if night else 0.9) * edge * alpha * (1 - flat))
            pen.setStrokeJoin(skia.Paint.kRound_Join)
            canvas.drawPath(path, pen)
    if seal > 0 and flat < 1:        # the seal ridge down the keel
        a, kq = world[NOSE], world[KEEL]
        seg_ = clip([a, a + (kq - a) * 0.42 * seal, a + (kq - a) * 0.42 * seal])
        if len(seg_) >= 2 and a[2] > ZN:
            p0, p1 = project(np.array([seg_[0]]))[0], project(np.array([seg_[1]]))[0]
            canvas.drawLine(float(p0[0]), float(p0[1]), float(p1[0]), float(p1[1]),
                            stroke(SEAL, max(1.4, min(5.0, px * 0.008)), alpha * (1 - flat), cap="round"))
    return world


def glyph_poly(fwd, pos, size):
    """Stage outline of the flat dart for a pose (used to match the button's glyph)."""
    f, r, n = basis(fwd, (0.0, 0.0, -1.0), 0.0)
    return project(place(model(0.0, 0.0), pos, f, r, n, size))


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
