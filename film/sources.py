"""Who a fragment came from: the eight connected apps and the four agents.

The marks are the supplied 256 px brand marks (WeChat, WeCom and the four agents) and six
60 px tiles lifted from the product's connector page (see assets/icons/README.md). Each mark
exists twice: as supplied, for the world outside the product, and as a single-ink aizuri
impression, used once a source has been drawn into the product's own context. The four agent
badges keep their supplied colours throughout. They are shown only to say which app or agent
a thing came from.
"""
from functools import lru_cache

import cv2
import numpy as np
import skia

from core import CUBIC, LINEAR, PAPER, ROOT, T1, T2, T3, T4, clamp, fill, rect, stroke

ORDER = ["wechat", "wecom", "feishu", "zoom", "calendar", "github", "notion", "gmail"]
AGENTS = ["codex", "claude", "gemini", "deepseek"]
AGENT_NAME = dict(codex="Codex", claude="Claude", gemini="Gemini", deepseek="DeepSeek")
_FILE = dict(codex="openai")          # the supplied OpenAI mark stands for Codex
_TILE = {"feishu", "zoom", "calendar", "github", "notion", "gmail"}   # opaque icon tiles
FIELD = (248, 244, 236)
_STOPS = [(0.0, T4), (0.36, T3), (0.66, T2), (0.86, T1), (1.0, FIELD)]


def _lstar(rgb):
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)


def _ramp(t):
    out = np.zeros(t.shape + (3,), np.float64)
    xs = [s for s, _ in _STOPS]
    for ch in range(3):
        out[..., ch] = np.interp(t, xs, [rgb[ch] for _, rgb in _STOPS])
    return out


@lru_cache(maxsize=None)
def _images(name):
    """(as supplied, aizuri impression) as Skia images."""
    path = ROOT / "assets/icons" / f"{_FILE.get(name, name)}.png"
    bgra = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    rgba = cv2.cvtColor(bgra, cv2.COLOR_BGRA2RGBA)
    a = rgba[..., 3].astype(np.float64) / 255.0
    rgb = rgba[..., :3].astype(np.float64) / 255.0
    L = _lstar(rgb * a[..., None] + (1 - a[..., None]))       # as seen on white paper
    solid = a > 0.6
    if name in _TILE:
        lo, hi = np.percentile(L[solid], 3), np.percentile(L[solid], 97)
        t = np.clip((L - lo) / max(1.0, hi - lo), 0, 1)
    else:              # a mark on nothing: its own body takes the full ink
        lo = np.percentile(L[solid], 12)
        t = np.clip((L - lo) / max(1.0, 100.0 - lo), 0, 1) ** 1.25
    mono = np.dstack([np.rint(_ramp(t)).astype(np.uint8), rgba[..., 3]])
    make = lambda arr: skia.Image.fromarray(np.ascontiguousarray(arr), colorType=skia.kRGBA_8888_ColorType,
                                            alphaType=skia.kUnpremul_AlphaType)
    return make(rgba), make(mono)


def icon(c, key, cx, cy, size, alpha=1.0, mono=0.0, edge=(196, 206, 197), ground=FIELD):
    """An app mark as a small tile. mono 0..1 turns it from the supplied colours into the
    single-ink impression."""
    if alpha <= 0 or size < 2:
        return
    native, printed = _images(key)
    dst = rect(cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)
    rad = size * 0.225
    tile = key in _TILE
    if not tile:
        c.drawRRect(skia.RRect.MakeRectXY(dst, rad, rad), fill(ground, alpha))
    g = 0.0 if tile else size * 0.15
    inner = rect(dst.left() + g, dst.top() + g, dst.right() - g, dst.bottom() - g)
    samp = CUBIC if tile else LINEAR
    for img, k in ((native, 1.0 - mono), (printed, mono)):
        if k <= 0.003:
            continue
        p = skia.Paint(AntiAlias=True)
        p.setAlphaf(clamp(alpha * (k if mono not in (0.0, 1.0) else 1.0)))
        if mono not in (0.0, 1.0) and img is printed:
            pass
        c.drawImageRect(img, rect(0, 0, img.width(), img.height()), inner, samp, p)
    if edge is not None:
        w = max(1.0, size * 0.022)
        c.drawRRect(skia.RRect.MakeRectXY(rect(dst.left() + w / 2, dst.top() + w / 2,
                                               dst.right() - w / 2, dst.bottom() - w / 2),
                                          rad - w / 2, rad - w / 2), stroke(edge, w, alpha))


def badge(c, th, key, cx, cy, size, alpha=1.0, lit=1.0):
    """An agent's badge: the supplied mark in its own colours on a small white-paper tile, so
    the four can be told apart at a glance in either theme."""
    if alpha <= 0 or size < 2:
        return
    night = th["name"] == "night"
    native, _ = _images(key)
    dst = rect(cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)
    rad = size * 0.24
    c.drawRRect(skia.RRect.MakeRectXY(dst, rad, rad), fill((252, 251, 247), alpha))
    g = size * 0.15
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(alpha * (0.35 + 0.65 * lit)))
    c.drawImageRect(native, rect(0, 0, native.width(), native.height()),
                    rect(dst.left() + g, dst.top() + g, dst.right() - g, dst.bottom() - g), LINEAR, p)
    w = max(0.8, size * 0.03)
    c.drawRRect(skia.RRect.MakeRectXY(rect(dst.left() + w / 2, dst.top() + w / 2, dst.right() - w / 2,
                                           dst.bottom() - w / 2), rad - w / 2, rad - w / 2),
                stroke(th["outline"], w, alpha))
