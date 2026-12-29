"""Shared drawing helpers for 《奇点前夜》, the 奇异点 teaser (Skia + Cinetic stage/lettering).

One visual world: washi paper, four steps of one mineral blue, a single vermilion seal.
Colours are the measured values of the V2-2 「青摺 Aizuri」 mark.
"""
import math
import os
import sys
from functools import lru_cache
from pathlib import Path

import cv2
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
HAND = str(ROOT / "fonts/LongCang-Regular.ttf")   # marker handwriting on the whiteboard only

# ---------------------------------------------------------------- palette
def _hex(v):
    return ((v >> 16) & 255, (v >> 8) & 255, v & 255)


# The six fixed printing inks of the mark (Orb.swift, Aizuri.Ink).
PAPER = _hex(0xF4EEDF)      # 和纸  washi: ground, gutters, horizon
T1 = _hex(0xC6D3CC)         # 青白  pale      1/2
T2 = _hex(0x8FADAE)         # 青瓷  celadon   1/4
T3 = _hex(0x426A7D)         # 石青  azurite   1/8
T4 = _hex(0x1D3657)         # 藏青  indigo    1/16, ink
SEAL = _hex(0xDC4A2C)       # 朱印  the one warm colour
TILES = [T1, T2, T3, T4]
INK = T4
BLACK = (0, 0, 0)


def _theme(name, **kw):
    t = {k: _hex(v) for k, v in kw.items()}
    t.update(name=name, pale=T1, celadon=T2, azurite=T3, indigo=T4, washi=PAPER, seal=SEAL)
    return t


# Semantic papers and inks of the redesigned app (SheetDesign.swift, extension Aizuri):
# 日昼「青摺纸本」 and 夜色「藏青夜摺」.
DAY = _theme("day", paper=0xF4EEDF, field=0xF8F4EC, surface=0xFCF9F1, rail=0xE5E9DE,
             well=0xE8EDE5, selected=0xC6D3CC, gutter=0xF4EEDF, rule=0xC4CEC5, outline=0x9FB2B0,
             ink=0x1D3657, secondary=0x385968, caption=0x405C69, accent=0x315C70, lake=0x295B79,
             slate=0x435772, jade=0x2F5E5B, moss=0x455B43, warning=0x744E29, danger=0x9C3020,
             action=0x1D3657, on_action=0xF8F4EC)
NIGHT = _theme("night", paper=0x0C1420, field=0x121F31, surface=0x1A2D46, rail=0x121F31,
               well=0x203750, selected=0x2C4D65, gutter=0x263E5C, rule=0x34506B, outline=0x527187,
               ink=0xF4EEDF, secondary=0xB7CAD0, caption=0xAEBFC4, accent=0xA1C8D0, lake=0x95C3DA,
               slate=0xB1C5DD, jade=0x92C9BE, moss=0xB7CEAC, warning=0xE1B87F, danger=0xFFA58B,
               action=0xBAD1CE, on_action=0x10233C)
# Four impressions from the quiet edge to the signal (VoiceInk.ramp, Aizuri.heat).
DAY["ramp"] = [T1, T2, T3, T4]
NIGHT["ramp"] = [T3, T2, T1, PAPER]
N0, N1, N2, N3 = NIGHT["paper"], NIGHT["field"], NIGHT["surface"], NIGHT["gutter"]
MIST = NIGHT["caption"]

CUBIC = skia.SamplingOptions(skia.CubicResampler.Mitchell())
LINEAR = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


# ---------------------------------------------------------------- timing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def beat_f(b):
    """Beats to frames (float)."""
    return b * BEAT * FPS


_GRID = [float("inf"), 0.0]


def set_grid(from_beat, shift):
    """From this beat on the grid of the score sits `shift` seconds later. The film uses it
    once: when the music comes back after the lid it restarts on a frame boundary, so the
    first drum and the first frame of the private cloud begin at the same instant."""
    _GRID[0], _GRID[1] = from_beat, shift


def beat_s(b):
    """The time a beat falls on, in seconds."""
    return b * BEAT + (_GRID[1] if b >= _GRID[0] - 1e-9 else 0.0)


def beat_frame(b):
    """The whole frame a beat falls on. Cuts and sound cues are both placed with this."""
    return round(beat_s(b) * FPS)


def warp(b, at, knots):
    """Scene time, bent so that the local beats in `knots` fall on exactly the frames their
    sound cues use.

    A scene starts on a whole frame and a cue sits on a whole frame, but 28.125 frames to the
    beat means the two roundings can disagree by one frame. `at` is the beat the scene was cut
    in on; between knots time runs evenly, outside them at the normal rate. Each knot falls a
    quarter of a frame early, so a shutter centred on the frame sees the whole event on it."""
    f = b * BEAT * FPS + 0.25
    f0 = beat_frame(at)
    xs = [beat_frame(at + k) - f0 for k in knots]
    if f <= xs[0]:
        return knots[0] + (f - xs[0]) / (BEAT * FPS)
    for i in range(len(xs) - 1):
        if f < xs[i + 1] and xs[i + 1] > xs[i]:
            return knots[i] + (knots[i + 1] - knots[i]) * (f - xs[i]) / (xs[i + 1] - xs[i])
    return knots[-1] + (f - xs[-1]) / (BEAT * FPS)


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


def smooth(p):
    p = clamp(p)
    return p * p * p * (p * (6 * p - 15) + 10)


def settle(p):
    """Ease out with one small overshoot."""
    p = clamp(p)
    return 1 - (1 - p) ** 3 * math.cos(4.4 * p)


def seg(x, a, b):
    """Linear 0..1 as x goes from a to b."""
    return clamp((x - a) / (b - a)) if b != a else float(x >= b)


def mix(a, b, p):
    return a + (b - a) * p


def lerp_rgb(a, b, p):
    return tuple(a[i] + (b[i] - a[i]) * p for i in range(3))


def pop(b, b0, nframes=10, k=4):
    """(progress, alpha) for an element that lands at beat b0."""
    f = (b - b0) * BEAT * FPS
    return eo(clamp((f + 1) / nframes), k), clamp((f + 2.5) / 3.0)


def land(b, nframes=9, amount=0.045):
    """Scale multiplier and alpha for something that lands on a cut."""
    f = b * BEAT * FPS
    p = clamp((f + 1) / nframes)
    return 1 + amount * (1 - eo(p, 4)), clamp((f + 2.5) / 3.0)


# ---------------------------------------------------------------- paint
def col(rgb, a=1.0):
    return skia.Color(int(round(rgb[0])), int(round(rgb[1])), int(round(rgb[2])),
                      int(round(255 * clamp(a))))


def fill(rgb, a=1.0):
    return skia.Paint(AntiAlias=True, Color=col(rgb, a))


def stroke(rgb, width, a=1.0, cap=None, join=None):
    p = skia.Paint(AntiAlias=True, Color=col(rgb, a))
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeWidth(width)
    if cap == "round":
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    elif cap == "square":
        p.setStrokeCap(skia.Paint.kSquare_Cap)
    if join == "round":
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def rect(l, t, r, b):
    return skia.Rect.MakeLTRB(l, t, r, b)


def rrect(l, t, r, b, rad):
    return skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(l, t, r, b), rad, rad)


def box(c, l, t, r, b, rgb, a=1.0, rad=0.0):
    """A flat tile."""
    if a <= 0 or r <= l or b <= t:
        return
    if rad > 0:
        c.drawRRect(rrect(l, t, r, b, rad), fill(rgb, a))
    else:
        c.drawRect(rect(l, t, r, b), fill(rgb, a))


def poly_path(pts, close=True):
    p = skia.Path()
    p.moveTo(float(pts[0][0]), float(pts[0][1]))
    for q in pts[1:]:
        p.lineTo(float(q[0]), float(q[1]))
    if close:
        p.close()
    return p


def bokashi(c, l, t, r, b, rgb, a0=1.0, a1=0.0, vertical=True):
    """A woodblock gradation: one ink wiped from full to nothing across the band."""
    ends = [(l, t), (l, b)] if vertical else [(l, t), (r, t)]
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear(ends, [col(rgb, a0), col(rgb, a1)]))
    c.drawRect(rect(l, t, r, b), p)


# ---------------------------------------------------------------- type
_AMBIGUOUS = set("“”‘’·—…《》「」")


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
    out, cur, font, start = [], "", "__init__", 0
    for i, ch in enumerate(text):
        f = None if ch.isspace() else (NOTO if _is_cjk(text, i) else latin)
        if font == "__init__":
            font, start = f, i
        elif f != font:
            out.append((font, cur, start))
            cur, font, start = "", f, i
        cur += ch
    if cur:
        out.append((font, cur, start))
    return out


class Text:
    """One shaped line. Mixed Latin (Inter) and CJK (Noto Sans SC) runs share a baseline."""

    def __init__(self, text, size, weight=600, tracking=None, font=None):
        self.text, self.size = text, size
        latin_face = font or INTER
        space_em = 0.56 if latin_face == MONO else 0.25
        x = 0.0
        self.clusters = []
        for run_font, sub, start in _runs(text, font):
            if run_font is None:
                x += (space_em + (tracking or 0.0)) * size * len(sub)
                continue
            if run_font == INTER:
                axes = {"wght": weight, "opsz": 32 if size >= 28 else 14}
                tr = (-0.022 if size >= 40 else -0.005) if tracking is None else tracking
            elif run_font == MONO:
                axes = None
                tr = 0.0 if tracking is None else tracking
            else:
                axes = {"wght": weight}
                tr = 0.02 if tracking is None else tracking
            line = lt.shape(run_font, sub, tracking=tr, axes=axes)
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


@lru_cache(maxsize=4096)
def text(s, size, weight=600, tracking=None, font=None):
    return Text(s, size, weight, tracking, font)


def text_w(s, size, weight=600, tracking=None, font=None):
    """Width of the visible ink."""
    if not s.strip():
        return 0.0
    t = text(s, size, weight, tracking, font)
    return t.ink[2] - t.ink[0]


def baseline_for(cy, size):
    """Baseline that puts the cap height / ideograph body around cy."""
    return cy + 0.36 * size


def draw_text(c, s, size, cx, cy, *, weight=600, color=INK, alpha=1.0, align=0.5,
              tracking=None, blur=0.0, dy=0.0, scale=1.0, font=None):
    """align 0.5 centres the visible ink on cx; 0 puts the ink's left edge on cx; 1 the right."""
    if alpha <= 0 or not s.strip():
        return None
    t = text(s, size, weight, tracking, font)
    l, _, r, _ = t.ink
    ox = cx - (l + (r - l) * align) * scale
    oy = baseline_for(cy, size * scale) + dy
    p = fill(color, alpha)
    if blur > 0.05:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    c.save()
    c.translate(ox, oy)
    c.scale(scale, scale)
    c.drawPath(t.path(), p)
    c.restore()
    return t, ox, oy


def fit_size(s, size, max_w, weight=600):
    """The size at which s is no wider than max_w."""
    w = text_w(s, size, weight)
    return size if w <= max_w else size * max_w / w


class Headline:
    """A line whose word groups arrive at their own beats in reserved positions.

    groups: [(text, beat_in)] or [(text, beat_in, colour)]. The line is set once; each group
    lands in its final slot with a few frames of lift and local softness.
    """

    def __init__(self, groups, size, cy, *, cx=W / 2, weight=600, color=INK, max_w=1680.0,
                 align=0.5):
        self.groups = [(g[0], g[1], g[2] if len(g) > 2 else None) for g in groups]
        self.full = "".join(g for g, _, _ in self.groups)
        size = fit_size(self.full, size, max_w, weight)
        self.size, self.cy, self.cx, self.weight, self.color = size, cy, cx, weight, color
        self.t = text(self.full, size, weight)
        l, _, r, _ = self.t.ink
        self.ox = cx - (l + (r - l) * align)
        self.oy = baseline_for(cy, size)
        self.ranges, a = [], 0
        for g, _, _ in self.groups:
            self.ranges.append((a, a + len(g)))
            a += len(g)

    def bounds(self):
        l, t, r, b = self.t.ink
        return l + self.ox, t + self.oy, r + self.ox, b + self.oy

    def draw(self, c, b, *, alpha=1.0, nframes=8, lift=16.0, color=None):
        for (g, b_in, tint), (a, z) in zip(self.groups, self.ranges):
            f = (b - b_in) * BEAT * FPS
            if f < -0.5 or not g.strip():
                continue
            p = clamp((f + 1) / nframes)
            al = clamp((f + 2.5) / 3.0) * alpha
            if al <= 0:
                continue
            dy = (1 - eo(p, 4)) * lift
            paint = fill(tint or color or self.color, al)
            sig = (1 - p) * 4.0
            if sig > 0.1:
                paint.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sig))
            c.save()
            c.translate(self.ox, self.oy + dy)
            c.drawPath(self.t.path(a, z), paint)
            c.restore()


def chip(c, s, size, cx, cy, *, color=PAPER, bg=T4, edge=None, alpha=1.0, weight=560, pad=0.62,
         align=0.5, font=None, scale=1.0, rad=None, h=None):
    """A small rectangular label (a tile, not a pill). Returns (left, top, right, bottom)."""
    w = text_w(s, size, weight, None, font) * scale
    hh = (h if h is not None else size * 1.78) * scale
    px = size * pad * scale
    left = cx - (w + 2 * px) * align
    bx = (left, cy - hh / 2, left + w + 2 * px, cy + hh / 2)
    if alpha <= 0:
        return bx
    r = hh * 0.16 if rad is None else rad
    if bg is not None:
        c.drawRRect(rrect(*bx, r), fill(bg, alpha))
    if edge is not None:
        c.drawRRect(rrect(bx[0] + 1, bx[1] + 1, bx[2] - 1, bx[3] - 1, r),
                    stroke(edge, 2.0 * scale, alpha))
    draw_text(c, s, size, left + px, cy, weight=weight, color=color, alpha=alpha, align=0.0,
              font=font, scale=scale)
    return bx


def tick(c, cx, cy, s, rgb, a=1.0, width=None):
    """A check mark about 2 s wide."""
    if a <= 0:
        return
    p = skia.Path()
    p.moveTo(cx - 0.95 * s, cy + 0.05 * s)
    p.lineTo(cx - 0.28 * s, cy + 0.68 * s)
    p.lineTo(cx + 1.0 * s, cy - 0.66 * s)
    c.drawPath(p, stroke(rgb, width or 0.36 * s, a, cap="square"))


def cross(c, cx, cy, s, rgb, a=1.0, width=None):
    if a <= 0:
        return
    pen = stroke(rgb, width or 0.34 * s, a, cap="square")
    c.drawLine(cx - 0.7 * s, cy - 0.7 * s, cx + 0.7 * s, cy + 0.7 * s, pen)
    c.drawLine(cx - 0.7 * s, cy + 0.7 * s, cx + 0.7 * s, cy - 0.7 * s, pen)


# ---------------------------------------------------------------- pointer
def pointer(c, x, y, scale=2.3, press=0.0, night=False):
    pts = [(0, 0), (0, 17.6), (4.3, 13.7), (7.3, 20.7), (10.1, 19.5), (7.1, 12.7), (12.7, 12.7)]
    path = poly_path(pts)
    c.save()
    c.translate(x, y)
    s = scale * (1 - 0.1 * press)
    c.scale(s, s)
    c.drawPath(path, fill(PAPER if night else T4))
    w = stroke(T4 if night else PAPER, 1.5)
    w.setStrokeJoin(skia.Paint.kRound_Join)
    c.drawPath(path, w)
    c.restore()


# ---------------------------------------------------------------- frames
def to_rgb(surface):
    return np.ascontiguousarray(surface.toarray(colorType=skia.kRGBA_8888_ColorType)[:, :, :3])


def snapshot(draw, w=W, h=H):
    """Run draw(canvas) on its own surface and return the picture as an image."""
    s = skia.Surface(w, h)
    draw(s.getCanvas())
    return s.makeImageSnapshot()


def quad_matrix(src, dst):
    """Perspective matrix that carries the rectangle src (l, t, r, b) onto four stage points
    (top left, top right, bottom right, bottom left)."""
    l, t, r, b = src
    m = skia.Matrix()
    ok = m.setPolyToPoly([skia.Point(l, t), skia.Point(r, t), skia.Point(r, b), skia.Point(l, b)],
                         [skia.Point(float(x), float(y)) for x, y in dst])
    return m if ok else None


def draw_quad(c, img, dst, *, src=None, alpha=1.0, paint=None):
    """Draw an image onto a projected quadrilateral."""
    if alpha <= 0:
        return
    src = src or (0, 0, img.width(), img.height())
    m = quad_matrix(src, dst)
    if m is None:
        return
    p = paint or skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(alpha))
    c.save()
    c.concat(m)
    c.drawImageRect(img, rect(*src), rect(*src), LINEAR, p)
    c.restore()


# ---------------------------------------------------------------- paper
@lru_cache(maxsize=1)
def grain():
    """Washi: fine tooth, slow mottling and a few long fibres, as a multiplier around 128.

    The frame is multiplied by grain / 128 after exposure, so black stays black and every
    flat colour keeps its mean.
    """
    rng = np.random.default_rng(22)
    fine = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 0.9)
    fine /= fine.std()
    cloud = cv2.GaussianBlur(rng.standard_normal((H // 6, W // 6)).astype(np.float32), (0, 0), 4.0)
    cloud = cv2.resize(cloud, (W, H), interpolation=cv2.INTER_CUBIC)
    cloud /= cloud.std()
    fib = np.zeros((H, W), np.float32)
    for _ in range(520):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        ang = rng.normal(0.0, 0.5)
        n = int(rng.uniform(30, 120))
        bend = rng.normal(0.0, 0.004)
        pts = []
        for i in range(n):
            pts.append((x, y))
            x += 2.2 * math.cos(ang)
            y += 2.2 * math.sin(ang)
            ang += bend
        cv2.polylines(fib, [np.array(pts, np.int32)], False, float(rng.choice((-1.0, 1.0))),
                      1, cv2.LINE_AA)
    fib = cv2.GaussianBlur(fib, (0, 0), 0.7)
    g = 1.0 + 0.0100 * fine + 0.0042 * cloud + 0.014 * fib
    g8 = np.clip(np.rint(g * 128.0), 118, 138).astype(np.uint8)
    return np.ascontiguousarray(np.repeat(g8[:, :, None], 3, axis=2))


def paper(frame):
    """Lay the finished frame on washi."""
    return cv2.multiply(frame, grain(), scale=1.0 / 128.0)
