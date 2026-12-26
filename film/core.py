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
MONO = str(ROOT / "fonts/DejaVuSansMono.ttf")

WHITE = (245, 245, 247)
GREY = (134, 134, 139)
BLUE = (10, 132, 255)
ACCENT = [(63, 160, 255), (127, 123, 255), (180, 107, 255), (245, 148, 242)]
# The six thread colours, all taken from the Prism ribbon.
CYAN, SKY, PERI = (40, 220, 250), (63, 160, 255), (127, 123, 255)
VIOLET, PINK, ICE = (180, 107, 255), (245, 148, 242), (232, 236, 255)
MINT, ROYAL = (64, 226, 190), (92, 124, 255)
PRISM = [CYAN, SKY, PERI, VIOLET, PINK, ICE]
SURFACE, RAISED = (39, 39, 39), (48, 48, 48)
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


def _runs(text, latin=None):
    latin = latin or INTER
    out, cur, font, start = [], "", None, 0
    for i, ch in enumerate(text):
        if ch == " ":
            f = font or latin
        else:
            f = NOTO if _is_cjk(text, i) else latin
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

    def __init__(self, text, size, weight=600, tracking=None, font=None):
        self.text, self.size = text, size
        x = 0.0
        self.clusters = []
        for font, sub, start in _runs(text, font):
            if font == INTER:
                axes = {"wght": weight, "opsz": 32 if size >= 28 else 14}
                tr = (-0.022 if size >= 40 else -0.005) if tracking is None else tracking
            elif font == MONO:
                axes = None
                tr = 0.0 if tracking is None else tracking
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


@lru_cache(maxsize=2048)
def text(s, size, weight=600, tracking=None, font=None):
    return Text(s, size, weight, tracking, font)


def baseline_for(cy, size):
    """Baseline that puts the cap height / ideograph body around cy."""
    return cy + 0.36 * size


def draw_text(c, s, size, cx, cy, *, weight=600, color=WHITE, alpha=1.0, align=0.5,
              tracking=None, shader=None, blur=0.0, dy=0.0, scale=1.0, font=None):
    """align 0.5 centres the visible ink on cx; 0 puts the ink's left edge on cx; 1 the right."""
    if alpha <= 0 or not s.strip():
        return None
    t = text(s, size, weight, tracking, font)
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


def to_rgb(surface):
    return np.ascontiguousarray(surface.toarray(colorType=skia.kRGBA_8888_ColorType)[:, :, :3])


# ---------------------------------------------------------------- v2 helpers
def smooth(p):
    p = clamp(p)
    return p * p * p * (p * (6 * p - 15) + 10)


def seg(x, a, b):
    """Linear 0..1 as x goes from a to b."""
    return clamp((x - a) / (b - a)) if b != a else float(x >= b)


def beat_f(b):
    """Local beats to local frames."""
    return b * BEAT * FPS


def pop(b, b0, nframes=10, k=4):
    """(progress, alpha) for an element that lands at beat b0."""
    f = (b - b0) * BEAT * FPS
    return eo(clamp((f + 1) / nframes), k), clamp((f + 2.5) / 3.0)


def glow(c, x, y, r, rgb, a=1.0):
    """Soft additive disc of light."""
    if a <= 0.003 or r <= 0.5:
        return
    p = skia.Paint(AntiAlias=True)
    p.setBlendMode(skia.BlendMode.kPlus)
    p.setShader(skia.GradientShader.MakeRadial(
        (x, y), r, [col(rgb, a), col(rgb, 0.42 * a), col(rgb, 0)], [0.0, 0.38, 1.0]))
    c.drawCircle(x, y, r, p)


def panel(c, l, t, r, b, rad, *, color=SURFACE, alpha=1.0, border=0.10, shadow=0.0):
    """A dark product-style surface with a hairline edge."""
    if alpha <= 0:
        return
    rr = rrect(l, t, r, b, rad)
    if shadow > 0:
        sh = fill((0, 0, 0), shadow * alpha)
        sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 22))
        c.drawRRect(rrect(l, t + 14, r, b + 14, rad), sh)
    c.drawRRect(rr, fill(color, alpha))
    if border:
        c.drawRRect(rr, stroke((255, 255, 255), 1.2, border * alpha))


def chip(c, s, size, cx, cy, *, color=WHITE, bg=None, edge=None, alpha=1.0, weight=560,
         pad=0.62, align=0.5, font=None, scale=1.0):
    """A pill label. Returns its (left, top, right, bottom)."""
    t = text(s, size, weight, None, font)
    l, _, r, _ = t.ink
    w = (r - l) * scale
    h = size * 1.72 * scale
    px = size * pad * scale
    left = cx - (w + 2 * px) * align
    box = (left, cy - h / 2, left + w + 2 * px, cy + h / 2)
    if alpha <= 0:
        return box
    if bg is not None:
        c.drawRRect(rrect(*box, h / 2), fill(bg, alpha))
    if edge is not None:
        c.drawRRect(rrect(*box, h / 2), stroke(edge, 1.4 * scale, 0.75 * alpha))
    draw_text(c, s, size, left + px, cy, weight=weight, color=color, alpha=alpha, align=0.0,
              font=font, scale=scale)
    return box


def lerp_rgb(a, b, p):
    return tuple(a[i] + (b[i] - a[i]) * p for i in range(3))
