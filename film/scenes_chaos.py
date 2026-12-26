"""Act one: one project, scattered over six apps. Hard cuts, then the pile-up."""
import math

import numpy as np
import skia

import sources as so
import threads as th
from core import H, W, Headline, beat_f, clamp, eo, fill, land, mix, rect, seg, smooth, text

FRAG = dict(cx=W / 2, cy=652.0)
SCALE = dict(wechat=1.34, wecom=1.36, feishu=1.42, zoom=1.46, calendar=1.30, github=1.32, notion=1.32, gmail=1.40)
TAG_Y = 152.0


def anchor(L, key):
    """Where a fragment's loose thread leaves it, in the fragment's design space."""
    if key == "feishu":
        m = L["f_chat"][0][3]
        ws = [text(r[3], L["f_size"], 500).ink[2] - text(r[3], L["f_size"], 500).ink[0]
              + L["f_size"] * 1.5 for r in L["f_chat"]]
        t = text(m, L["f_size"], 500)
        return (-(max(ws) + 96) / 2 + 96 + t.ink[2] - t.ink[0] + L["f_size"] * 1.5, -168.0)
    return dict(wechat=(196.0, -40.0), wecom=(470.0, -30.0), zoom=(486.0, 34.0), calendar=(302.0, 56.0), github=(500.0, 20.0),
                notion=(500.0, -40.0), gmail=(-30.0, 96.0))[key]


# Each loose thread wanders off the stage a different way (offsets from its anchor, in px).
_LEAVE = dict(
    wechat=[(150, -60), (380, -250), (800, -380), (1500, -560)],
    wecom=[(140, 50), (360, 210), (800, 130), (1500, 360)],
    feishu=[(170, -40), (420, -230), (900, -330), (1500, -560)],
    zoom=[(180, 0), (520, 26), (900, -22), (1500, 10)],
    calendar=[(120, 110), (260, 330), (520, 420), (1500, 620)],
    github=[(160, 60), (380, 250), (760, 180), (1500, 420)],
    notion=[(150, -90), (330, -330), (620, -520), (1500, -900)],
    gmail=[(200, 30), (520, 210), (980, 120), (1700, 330)],
)


_GRAIN = dict(wechat=18.0, wecom=22.0, feishu=22.0, zoom=40.0, calendar=22.0, github=24.0, notion=26.0, gmail=20.0)


def loose(c, L, key, b, *, cx, cy, scale, alpha=1.0):
    """The fragment's own thread, growing out of it and leaving the frame."""
    ax, ay = anchor(L, key)
    x0, y0 = cx + ax * scale, cy + ay * scale
    pts = [(x0, y0)] + [(x0 + dx, y0 + dy) for dx, dy in _LEAVE[key]]
    path = th.spline(pts, 150)
    head = eo(clamp((beat_f(b) + 1) / 13), 2.4)
    th.strand(c, path, so.KIND[key], so.COLOR[key], width=_GRAIN[key], alpha=0.95 * alpha,
              fade=(1.0, 0.6), t=beat_f(b) * 3.2, head=head, stroke=2.5, grain=1.25)
    return path


def s_source(c, b, L, key="feishu", quick=False):
    """One hard cut: who it came from, and the one scrap that lives there."""
    sc, al = land(b, nframes=8, amount=0.07)
    drift = 1 + 0.010 * b
    scale = SCALE[key] * sc * drift
    loose(c, L, key, b, cx=FRAG["cx"], cy=FRAG["cy"], scale=scale, alpha=al)
    so.fragment(c, L, key, FRAG["cx"], FRAG["cy"], scale, b * (2.0 if quick else 1.0) + 0.02, al)
    so.tag(c, L, key, W / 2, TAG_Y, alpha=al, dy=(1 - eo(clamp((beat_f(b) + 1) / 8), 4)) * 14)


# Macro crops: (key, focus point in design space, scale, drift direction).
_MACRO = [("wechat", (20.0, 40.0), 3.1, (-1, 0)), ("wecom", (-110.0, -30.0), 2.5, (1, 0)),
          ("zoom", (330.0, 34.0), 3.3, (1, 0)), ("github", (-150.0, 86.0), 2.7, (-1, 0))]


def s_macro(c, b, L, i=0):
    """Half a beat each: the same scraps, far too close."""
    key, focus, scale, (dx, dy) = _MACRO[i]
    if focus is None:
        ax, _ = anchor(L, key)
        focus = (ax - 330.0, -168.0)
    f = beat_f(b)
    k = scale * (1 + 0.05 * (1 - eo(clamp((f + 1) / 7), 3)))
    px, py = dx * 5.0 * f, dy * 5.0 * f
    cx = W / 2 - focus[0] * k + px
    cy = H / 2 + 110 - focus[1] * k + py
    so.fragment(c, L, key, cx, cy, k, 3.0)
    c.drawRect(rect(0, 0, W, 300), skia.Paint(Shader=skia.GradientShader.MakeLinear(
        [(0, 206), (0, 300)], [skia.ColorBLACK, skia.ColorSetARGB(0, 0, 0, 0)])))
    so.tag(c, L, key, W / 2, TAG_Y, caption=False)


# ------------------------------------------------------------------ the pile-up
# (key, x, y, width, rotation, beat in, entry offset)
PILE = [
    ("wecom", 118, 566, 310, -8, 0.5, (-200, 0)), ("wechat", 1806, 552, 310, 7, 1.0, (200, 0)),
    ("gmail", 520, 60, 280, 6, 1.5, (0, -160)), ("calendar", 1420, 1030, 300, -6, 2.0, (0, 170)),
    ("notion", 1440, 52, 270, -5, 2.5, (0, -150)), ("zoom", 500, 1040, 290, 5, 3.0, (0, 160)),
    ("wechat", 292, 252, 404, -6, 0.0, (-300, -160)), ("zoom", 752, 196, 372, 3, 0.0, (0, -280)),
    ("wecom", 1196, 250, 392, -3, 0.0, (0, -280)), ("calendar", 1640, 236, 400, 5, 0.0, (300, -170)),
    ("github", 280, 846, 400, 4, 0.0, (-300, 170)), ("feishu", 742, 898, 380, -4, 0.0, (0, 280)),
    ("notion", 1196, 852, 384, 3, 0.0, (0, 280)), ("gmail", 1650, 872, 410, -5, 0.0, (300, 170)),
]
_RNG = np.random.default_rng(11)
# (card index, three knots in the middle of the stage, the card it runs to, extra delay)
_THREADS = []
for _n in list(range(len(PILE))) + list(range(6, 14)):
    _knots = [(float(_RNG.uniform(460, 1460)), float(_RNG.uniform(360, 720))) for _ in range(3)]
    _end = int(_RNG.integers(0, len(PILE)))
    _THREADS.append((_n, _knots, _end if _end != _n else (_n + 5) % len(PILE),
                     0.0 if len(_THREADS) < len(PILE) else 1.0 + 0.25 * (len(_THREADS) % 6)))


def tangle(c, L, b, alpha=1.0, tight=0.0, freeze=None):
    """Every card trails its thread through the middle of the stage. Nothing lines up."""
    tt = b if freeze is None else freeze
    for m_, (n, knots, j, late) in enumerate(_THREADS):
        key, x, y, w, rot, b_in, _ = PILE[n]
        b0 = b_in + late
        if b < b0:
            continue
        ex, ey = PILE[j][1], PILE[j][2]
        mid = []
        for m, (kx, ky) in enumerate(knots):
            wob = 26 * math.sin(tt * 1.7 + m_ * 1.3 + m * 2.1)
            kx = mix(kx, W / 2, 0.55 * tight) + wob
            ky = mix(ky, H / 2, 0.55 * tight) + 26 * math.cos(tt * 1.3 + m_ + m)
            mid.append((kx, ky))
        path = th.spline([(x, y)] + mid + [(ex, ey)], 130)
        head = eo(clamp((beat_f(b - b0) + 1) / 16), 2.2)
        th.strand(c, path, so.KIND[key], so.COLOR[key], width=13.0,
                  alpha=(0.50 if n < 6 else 0.85) * alpha, t=beat_f(tt) * 2.6, head=head,
                  stroke=1.9)


def pile_cards(c, L, b, alpha=1.0, pull=0.0, only=None):
    for n, (key, x, y, w, rot, b_in, (ox, oy)) in enumerate(PILE):
        if only is not None and n not in only:
            continue
        f = beat_f(b - b_in)
        if f < -0.5:
            continue
        p = eo(clamp((f + 1) / 9), 3.4)
        x2 = mix(x, W / 2, 0.035 * pull) + ox * (1 - p)
        y2 = mix(y, H / 2, 0.035 * pull) + oy * (1 - p)
        so.mini(c, L, key, x2, y2, w=w, rot=rot * (1 + 0.35 * pull) + (1 - p) * 9,
                alpha=clamp((f + 2.5) / 3) * alpha * (0.62 if n < 6 else 1.0), t=b,
                shadow=0.0 if n < 6 else 0.6)


def s_pile(c, b, L, short=False):
    """All of it at once."""
    k = L["k"]
    size = 124 * k
    veil = fill((0, 0, 0), 0.86)
    veil.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 44))
    if short:       # the 15 s cut: two beats, everything twice as fast
        tangle(c, L, b * 2, tight=smooth(seg(b, 1.0, 2.0)))
        pile_cards(c, L, b * 2, pull=smooth(seg(b, 1.0, 2.0)))
        hl = Headline(L["s_pile"], size, H / 2, accent=1)
    else:
        tight = smooth(seg(b, 2.0, 4.0))
        tangle(c, L, b, tight=tight)
        pile_cards(c, L, b, pull=tight)
        hl = (Headline(L["pile_a"], size, H / 2, accent=1) if b < 1.98
              else Headline(L["pile_b"], size, H / 2))
    l, t, r, bt = hl.bounds()
    fit = min(1.0, 1560.0 / (r - l))
    if fit < 1:
        hl = Headline(hl.groups, size * fit, H / 2, accent=hl.accent)
        l, t, r, bt = hl.bounds()
    c.drawRect(rect(l - 60, t - 30, r + 60, bt + 30), veil)
    hl.draw(c, b if (short or b < 1.98) else max(0.0, b - 2), nframes=7, lift=12)
