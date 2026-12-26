"""Shared drawing helpers for the Jarvis promo films (Skia + Cinetic stage/lettering)."""
import math
import os
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia

ROOT = Path(__file__).resolve().parent
SK = Path(os.environ.get("CINETIC_SCRIPTS", Path.home() / ".claude/skills/cinetic-studio/scripts"))
sys.path.insert(0, str(SK))
import lettering as lt  # noqa: E402
import stage as st  # noqa: E402,F401

W, H, FPS = 1920, 1080, 60
BPM = 128.0
BEAT = 60.0 / BPM
INTER = str(ROOT / "fonts/inter/InterVariable.ttf")
NOTO = str(ROOT / "fonts/NotoSansSC-VF.ttf")

WHITE = (245, 245, 247)
GREY = (134, 134, 139)
BLUE = (10, 132, 255)
ACCENT = [(63, 160, 255), (127, 123, 255), (180, 107, 255), (245, 148, 242)]
CUBIC = skia.SamplingOptions(skia.CubicResampler.Mitchell())
LINEAR = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


# ---------------------------------------------------------------- timing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def frames(b):
    """Beats to frames (float)."""
    return b * BEAT * FPS


def ramp(b, b0, nframes):
    """0..1 progress that starts at beat b0 and lasts nframes."""
    return clamp((b - b0) * BEAT * FPS / nframes)


def eo(p, k=3.0):
    return 1 - (1 - clamp(p)) ** k


def eio(p):
    p = clamp(p)
    return p * p * (3 - 2 * p)


def ein(p, k=2.6):
    return clamp(p) ** k


def settle(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3 * math.cos(4.4 * p)


def mix(a, b, p):
    return a + (b - a) * p


# ---------------------------------------------------------------- paint
def col(rgb, a=1.0):
    return skia.Color(int(rgb[0]), int(rgb[1]), int(rgb[2]), int(round(255 * clamp(a))))


def fill(rgb, a=1.0):
    return skia.Paint(AntiAlias=True, Color=col(rgb, a))


def stroke(rgb, width, a=1.0):
    p = skia.Paint(AntiAlias=True, Color=col(rgb, a))
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeWidth(width)
    return p


def accent_shader(x0, x1, y=0.0):
    return skia.GradientShader.MakeLinear([(x0, y), (x1, y)], [col(c) for c in ACCENT])


def rect(l, t, r, b):
    return skia.Rect.MakeLTRB(l, t, r, b)


def rrect(l, t, r, b, rad):
    return skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(l, t, r, b), rad, rad)


# ---------------------------------------------------------------- type
_AMBIGUOUS = set("“”‘’·—…")


def _is_cjk(text, i):
    ch = text[i]
    if ord(ch) >= 0x2E80:
        return True
    if ch in _AMBIGUOUS:  # typographic marks follow the script around them
        near = (text[:i].rstrip()[-1:] + text[i + 1:].lstrip()[:1])
        return any(ord(n) >= 0x2E80 for n in near)
    return False


def _runs(text):
    out, cur, font, start = [], "", None, 0
    for i, ch in enumerate(text):
        if ch == " ":
            f = font or INTER
        else:
            f = NOTO if _is_cjk(text, i) else INTER
        if font is None:
            font, start = f, i
        if f != font:
            out.append((font, cur, start))
            cur, font, start = "", f, i
        cur += ch
    if cur:
        out.append((font, cur, start))
    # a run that is only spaces cannot be shaped: merge it into a neighbour
    merged = []
    for font, sub, start in out:
        if not sub.strip() and merged:
            f0, s0, st0 = merged[-1]
            merged[-1] = (f0, s0 + sub, st0)
        else:
            merged.append((font, sub, start))
    return merged


class Text:
    """One shaped line. Mixed Latin (Inter) and CJK (Noto Sans SC) runs share a baseline."""

    def __init__(self, text, size, weight=600, tracking=None):
        self.text, self.size = text, size
        x = 0.0
        self.clusters = []
        for font, sub, start in _runs(text):
            if font == INTER:
                axes = {"wght": weight, "opsz": 32 if size >= 28 else 14}
                tr = (-0.022 if size >= 40 else -0.005) if tracking is None else tracking
            else:
                axes = {"wght": weight}
                tr = 0.02 if tracking is None else tracking
            line = lt.shape(font, sub, tracking=tr, axes=axes)
            placed = line.place(size, x, 0.0)
            for cl in placed.clusters:
                self.clusters.append((start + cl.start, cl.path))
            x += line.width(size)
        self.width = x
        whole = self.path()
        b = whole.computeTightBounds()
        self.ink = (b.left(), b.top(), b.right(), b.bottom())

    def path(self, a=0, b=None):
        b = len(self.text) if b is None else b
        out = skia.Path()
        for i, p in self.clusters:
            if a <= i < b:
                out.addPath(p)
        return out

    def span(self, a, b):
        bb = self.path(a, b).computeTightBounds()
        return bb.left(), bb.top(), bb.right(), bb.bottom()


@lru_cache(maxsize=512)
def text(s, size, weight=600, tracking=None):
    return Text(s, size, weight, tracking)


def baseline_for(cy, size):
    """Baseline that puts the cap height / ideograph body around cy."""
    return cy + 0.36 * size


def draw_text(c, s, size, cx, cy, *, weight=600, color=WHITE, alpha=1.0, align=0.5,
              tracking=None, shader=None, blur=0.0, dy=0.0, scale=1.0):
    """align 0.5 centres the visible ink on cx; 0 puts the ink's left edge on cx; 1 the right."""
    if alpha <= 0:
        return None
    t = text(s, size, weight, tracking)
    l, _, r, _ = t.ink
    ox = cx - (l + (r - l) * align) * scale
    oy = baseline_for(cy, size * scale) + dy
    p = fill(color, alpha)
    if shader is not None:
        p.setShader(shader)
        p.setAlphaf(clamp(alpha))
    if blur > 0.05:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    c.save()
    c.translate(ox, oy)
    c.scale(scale, scale)
    c.drawPath(t.path(), p)
    c.restore()
    return t, ox, oy


class Headline:
    """A line whose word groups arrive at their own beats in reserved positions."""

    def __init__(self, groups, size, cy, *, cx=W / 2, weight=600, accent=None, color=WHITE,
                 left=None):
        self.groups = groups  # [(text, beat_in)]
        self.size, self.cy, self.cx, self.weight = size, cy, cx, weight
        self.color = color
        self.full = "".join(g for g, _ in groups)
        self.t = text(self.full, size, weight)
        l, _, r, _ = self.t.ink
        self.ox = (cx - (l + r) / 2) if left is None else left - l
        self.oy = baseline_for(cy, size)
        self.accent = accent  # index of the accented group
        self.ranges, a = [], 0
        for g, _ in groups:
            self.ranges.append((a, a + len(g)))
            a += len(g)

    def bounds(self):
        l, t, r, b = self.t.ink
        return l + self.ox, t + self.oy, r + self.ox, b + self.oy

    def end_x(self, b):
        """Right edge of the ink that has arrived by beat b."""
        z = max((r[1] for (g, b_in), r in zip(self.groups, self.ranges) if b >= b_in), default=0)
        if not z:
            return None
        return self.t.span(0, z)[2] + self.ox

    def draw(self, c, b, *, alpha=1.0, accent_at=None, nframes=9, lift=20.0, sweep=14):
        for i, ((g, b_in), (a, z)) in enumerate(zip(self.groups, self.ranges)):
            f = (b - b_in) * BEAT * FPS
            if f < -0.5 or not g.strip():
                continue
            p = clamp((f + 1) / nframes)
            al = clamp((f + 2.5) / 3.0) * alpha
            dy = (1 - eo(p, 4)) * lift
            path = self.t.path(a, z)
            paint = fill(self.color, al)
            use_accent = i == self.accent and (accent_at is None or b >= accent_at)
            wipe = 1.0
            if use_accent and accent_at is not None:
                wipe = eo(ramp(b, accent_at, sweep), 2.2)  # colour travels across the word
            sig = (1 - p) * 5.0
            if sig > 0.1:
                paint.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sig))
            c.save()
            c.translate(self.ox, self.oy + dy)
            if not use_accent or wipe < 1:
                c.drawPath(path, paint)
            if use_accent:
                l, t_, r, b_ = self.t.span(a, z)
                grad = fill(self.color, al)
                grad.setShader(accent_shader(l, r))
                grad.setAlphaf(clamp(al))
                if sig > 0.1:
                    grad.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sig))
                if wipe < 1:
                    c.clipRect(rect(l - 4, t_ - 40, l - 4 + (r - l + 8) * wipe, b_ + 40), True)
                c.drawPath(path, grad)
            c.restore()


# ---------------------------------------------------------------- plates
_IMAGES = {}


def image(name):
    if name not in _IMAGES:
        _IMAGES[name] = skia.Image.open(str(ROOT / "assets/screens" / f"{name}.png"))
    return _IMAGES[name]


class Pose:
    """Maps a source rectangle of a screenshot onto the stage."""

    def __init__(self, src, cx, cy, scale, anchor=None):
        self.src, self.scale = src, scale
        ax, ay = anchor if anchor else ((src[0] + src[2]) / 2, (src[1] + src[3]) / 2)
        self.tx = cx - ax * scale
        self.ty = cy - ay * scale

    def pt(self, x, y):
        return self.tx + x * self.scale, self.ty + y * self.scale

    def box(self):
        l, t = self.pt(self.src[0], self.src[1])
        r, b = self.pt(self.src[2], self.src[3])
        return l, t, r, b


def plate(c, img, pose, *, radius=30.0, rsrc=None, alpha=1.0, inner=None, border=0.10,
          clip=None, base=True):
    """Draw a rounded viewport onto a real screenshot. inner(c) draws in screenshot pixels.
    radius is in stage pixels, rsrc in screenshot pixels (to follow a real corner)."""
    if alpha <= 0:
        return
    s = pose.scale
    l, t, r, b = pose.src
    layer = alpha < 0.999
    if layer:
        c.saveLayer(None, skia.Paint(Alphaf=clamp(alpha)))
    c.save()
    c.translate(pose.tx, pose.ty)
    c.scale(s, s)
    rad = rsrc if rsrc is not None else radius / s
    shape = clip if clip is not None else rrect(l, t, r, b, rad)
    c.clipRRect(shape, True)
    if base:
        c.drawImageRect(img, rect(l, t, r, b), rect(l, t, r, b), CUBIC if s > 0.95 else LINEAR,
                        skia.Paint(AntiAlias=True))
    if inner:
        inner(c)
    c.restore()
    if border:
        c.save()
        c.translate(pose.tx, pose.ty)
        c.scale(s, s)
        c.drawRRect(shape, stroke((255, 255, 255), 1.2 / s, border))
        c.restore()
    if layer:
        c.restore()


def crop(c, img, box, *, scale=1.0, alpha=1.0, dx=0.0, dy=0.0, round_=0.0, circle=False):
    """Re-draw one element of the screenshot (in screenshot pixels) about its own centre."""
    if alpha <= 0:
        return
    l, t, r, b = box
    cx, cy = (l + r) / 2, (t + b) / 2
    c.save()
    c.translate(cx + dx, cy + dy)
    c.scale(scale, scale)
    c.translate(-cx, -cy)
    if circle:
        p = skia.Path()
        p.addCircle(cx, cy, (r - l) / 2)
        c.clipPath(p, True)
    elif round_:
        c.clipRRect(rrect(l, t, r, b, round_), True)
    paint = skia.Paint(AntiAlias=True)
    paint.setAlphaf(clamp(alpha))
    c.drawImageRect(img, rect(l, t, r, b), rect(l, t, r, b), CUBIC, paint)
    c.restore()


def cover(c, box, rgb, a=1.0):
    c.drawRect(rect(*box), fill(rgb, a))


def land(b, nframes=9, amount=0.045):
    """Scale multiplier and alpha for a plate that lands on a cut."""
    f = b * BEAT * FPS
    p = clamp((f + 1) / nframes)
    return 1 + amount * (1 - eo(p, 4)), clamp((f + 2.5) / 3.0)


# ---------------------------------------------------------------- pointer
def pointer(c, x, y, scale=2.3, press=0.0):
    pts = [(0, 0), (0, 17.6), (4.3, 13.7), (7.3, 20.7), (10.1, 19.5), (7.1, 12.7), (12.7, 12.7)]
    path = skia.Path()
    path.moveTo(*pts[0])
    for p in pts[1:]:
        path.lineTo(*p)
    path.close()
    c.save()
    c.translate(x, y)
    s = scale * (1 - 0.1 * press)
    c.scale(s, s)
    sh = fill((0, 0, 0), 0.45)
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 1.6))
    c.save()
    c.translate(0.6, 1.4)
    c.drawPath(path, sh)
    c.restore()
    c.drawPath(path, fill((16, 16, 18)))
    w = stroke((255, 255, 255), 1.35)
    w.setStrokeJoin(skia.Paint.kRound_Join)
    c.drawPath(path, w)
    c.restore()


# ---------------------------------------------------------------- Prism mark
# Geometry transcribed from the product's Orb.swift (Prism) and MakeIcon.swift.
_OUTER = [117, 64, 131, 70, 137, 78, 151, 80, 189, 85, 211, 102, 210, 133, 209, 159, 192, 179,
          167, 190, 143, 201, 109, 209, 84, 191, 69, 180, 61, 165, 63, 143, 65, 126, 70, 128,
          62, 116, 48, 95, 63, 68, 83, 61, 95, 56, 107, 59]
_HOOK = [137, 85, 148, 85, 155, 92, 155, 103, 155, 115, 155, 126, 155, 136, 155, 163, 137, 179,
         113, 179, 95, 179, 80, 168, 77, 154, 74, 143, 79, 134, 89, 132, 102, 129, 105, 144,
         113, 144, 119, 144, 119, 137, 119, 103, 119, 92, 126, 85]
_ICON_STOPS = [(0.98, 0.93, 1), (0.67, 0.76, 1), (0.28, 0.87, 1), (0.81, 1, 1), (0.60, 0.74, 1),
               (0.78, 0.90, 1), (1, 1, 1), (0.81, 0.69, 1), (0.98, 0.93, 1)]
_BASE = [(0.13, 0.52, 1), (0.08, 0.88, 0.99), (0.32, 0.57, 1), (0.26, 0.21, 0.94)]


def _c01(rgb, a=1.0):
    return skia.Color(int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255), int(a * 255))


@lru_cache(maxsize=4)
def _prism_paths(t, n):
    outer = [(_OUTER[i], _OUTER[i + 1]) for i in range(0, 48, 2)]
    hook = [(_HOOK[i], _HOOK[i + 1]) for i in range(0, 48, 2)]
    paths = []
    for k in range(n + 1):
        v = k / n
        phase = 2 * math.pi * v
        band = v * v * (3 - 2 * v)
        knots = []
        for i in range(24):
            a, b = hook[i], outer[i]
            theta = i / 24 * 2 * math.pi
            blend = band + math.sin(v * math.pi) * 0.13 * math.sin(theta * 2 + phase + t)
            twist = math.sin(v * math.pi) * 0.157 * math.sin(phase + theta + t)
            px = (a[0] + blend * (b[0] - a[0]) - 122) / 85
            py = (a[1] + blend * (b[1] - a[1]) - 132) / 85
            al = -0.115 * band
            knots.append((px * math.cos(al) - (twist + math.sin(al)) * py,
                          py * math.cos(al) + (twist + math.sin(al)) * px))
        p = skia.Path()
        p.moveTo(*knots[0])
        for i in range(1, 24, 3):
            p.cubicTo(*knots[i], *knots[i + 1], *knots[(i + 2) % 24])
        p.close()
        paths.append(p)
    return paths


def prism(c, cx, cy, radius, *, reveal=1.0, alpha=1.0, t=1.05, n=68):
    """The app-icon variant of the Prism ribbon. reveal grows it from the inner hook outward."""
    paths = _prism_paths(t, n)
    c.save()
    c.translate(cx, cy)
    c.scale(radius, radius)
    glow = skia.Paint(AntiAlias=True)
    glow.setShader(skia.GradientShader.MakeRadial(
        (0, 0), 1.0,
        [_c01((1, 1, 1), 0.03), _c01(_BASE[1], 0.08), _c01(_BASE[3], 0.16), _c01((0, 0, 0), 0)],
        [0.23, 0.49, 0.74, 1.0]))
    glow.setAlphaf(clamp(alpha * reveal))
    c.drawCircle(0, 0, 1, glow)
    stops = [_c01(s) for s in _ICON_STOPS]
    glint = [_c01((1, 1, 1), 0), _c01((1, 1, 1)), _c01((1, 1, 1), 0), _c01((1, 1, 1), 0.07),
             _c01((1, 1, 1)), _c01((1, 1, 1), 0), _c01((1, 1, 1), 0)]
    shown = reveal * n
    for k, path in enumerate(paths):
        vis = clamp(shown - k + 1)
        if vis <= 0:
            break
        v = k / n
        phase = 2 * math.pi * v
        sheen = 0.5 + 0.5 * math.cos(phase * 2.25 - t * 0.65)
        turn = 0.20 * math.sin(t) + 0.35 * math.sin(phase - 1.2) + v * 0.36
        p = skia.Paint(AntiAlias=True)
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(1.58 / n + 0.009)
        p.setShader(skia.GradientShader.MakeSweep(0, 0, stops).makeWithLocalMatrix(
            skia.Matrix.RotateRad(turn)))
        p.setAlphaf(clamp((0.36 + 0.12 * sheen) * alpha * vis))
        c.drawPath(path, p)
        if k % 4 == 0 or k == n:
            g = skia.Paint(AntiAlias=True)
            g.setStyle(skia.Paint.kStroke_Style)
            g.setStrokeWidth(0.013 + 0.009 * sheen)
            g.setShader(skia.GradientShader.MakeSweep(0, 0, glint).makeWithLocalMatrix(
                skia.Matrix.RotateRad(t * 0.56 + v * 2.15)))
            g.setAlphaf(clamp(0.71 * (0.57 + 0.43 * sheen) * alpha * vis))
            c.drawPath(path, g)
        if k in (0, n, n // 3, n * 4 // 5):
            wpaint = stroke((255, 255, 255), 0.008, 0.53 * alpha * vis)
            c.drawPath(path, wpaint)
    c.restore()


def app_icon(c, cx, cy, size, *, reveal=1.0, alpha=1.0, scale=1.0, t=1.05):
    """App icon as built by MakeIcon.swift. size is the visible rounded square's edge."""
    u = size * scale / 844.0  # one unit of the 1024 canvas
    half = 422 * u
    rr = rrect(cx - half, cy - half, cx + half, cy + half, 196 * u)
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear(
        [(cx - half, cy - half), (cx + half, cy + half)],
        [_c01((0.23, 0.36, 0.98)), _c01((0.30, 0.20, 0.91)), _c01((0.05, 0.09, 0.32))]))
    p.setAlphaf(clamp(alpha))
    c.drawRRect(rr, p)
    inset = 3 * u
    c.drawRRect(rrect(cx - half + inset, cy - half + inset, cx + half - inset, cy + half - inset,
                      193 * u), stroke((255, 255, 255), 6 * u, 0.33 * alpha))
    c.save()
    c.clipRRect(rr, True)
    prism(c, cx - 25 * u, cy + 18 * u, 0.48 * 710 * u, reveal=reveal, alpha=alpha,
          t=round(t, 4))
    c.restore()


def to_rgb(surface):
    return np.ascontiguousarray(surface.toarray(colorType=skia.kRGBA_8888_ColorType)[:, :, :3])
