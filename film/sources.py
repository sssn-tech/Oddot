"""The six connected sources: identity (the real connector icon and name), colour, thread grain."""
import math

import skia

import fragments as fr
from core import (CUBIC, CYAN, GREY, ICE, LINEAR, MINT, PERI, PINK, RAISED, ROOT, ROYAL, SKY, SURFACE, VIOLET, clamp,
                  draw_text, fill, image, lerp_rgb, panel, rect, rrect, stroke, text)

ORDER = ["wechat", "wecom", "feishu", "zoom", "calendar", "github", "notion", "gmail"]
COLOR = dict(wechat=MINT, wecom=ROYAL, feishu=CYAN, zoom=SKY, calendar=PERI, github=VIOLET,
             notion=ICE, gmail=PINK)
KIND = dict(wechat="tiles", wecom="film", feishu="chat", zoom="wave", calendar="grid",
            github="branch", notion="text", gmail="dots")
# Icon squares inside the real "Available connectors" capture (same in both languages).
ICON_BOX = dict(feishu=(430, 210, 490, 270), notion=(918, 210, 978, 270),
                gmail=(1405, 210, 1465, 270), calendar=(430, 458, 490, 518),
                github=(918, 458, 978, 518), zoom=(918, 953, 978, 1013))
AGENTS = ["codex", "claude", "gemini", "deepseek"]
AGENT_NAME = dict(codex="Codex", claude="Claude", gemini="Gemini", deepseek="DeepSeek")
_MARK = dict(codex="openai")     # the supplied OpenAI mark stands for Codex
_PNG = {}


def mark_png(name):
    if name not in _PNG:
        _PNG[name] = skia.Image.open(str(ROOT / "assets/icons" / f"{_MARK.get(name, name)}.png"))
    return _PNG[name]


def tile_icon(c, name, cx, cy, size, alpha=1.0, inset=0.17):
    """A supplied 256 px brand mark on a white app tile."""
    if alpha <= 0 or size < 2:
        return
    dst = rect(cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)
    c.drawRRect(skia.RRect.MakeRectXY(dst, size * 0.225, size * 0.225), fill((250, 250, 252), alpha))
    g = size * inset
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(alpha))
    c.drawImageRect(mark_png(name), rect(0, 0, 256, 256),
                    rect(dst.left() + g, dst.top() + g, dst.right() - g, dst.bottom() - g), LINEAR, p)


def icon(c, L, key, cx, cy, size, alpha=1.0):
    """The connector's icon: cropped from the product's connector page where it exists there,
    otherwise the supplied brand mark on a tile (WeChat, WeCom)."""
    if alpha <= 0 or size < 2:
        return
    if key not in ICON_BOX:
        tile_icon(c, key, cx, cy, size, alpha, inset=0.13)
        return
    img = image(f"{L['code']}-connectors")
    l, t, r, b = ICON_BOX[key]
    dst = rect(cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)
    c.save()
    c.clipRRect(skia.RRect.MakeRectXY(dst, size * 0.225, size * 0.225), True)
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(alpha))
    c.drawImageRect(img, rect(l, t, r, b), dst, CUBIC if size >= 56 else LINEAR, p)
    c.restore()


def tag(c, L, key, cx, cy, *, size=66.0, alpha=1.0, caption=True, dy=0.0):
    """One centred line: icon, app name and what kind of fragment this is."""
    if alpha <= 0:
        return
    name, cap, _ = L["src"][key]
    s_i, g1, g2 = size * 1.2, size * 0.36, size * 0.44
    tn = text(name, size, 620)
    wn = tn.ink[2] - tn.ink[0]
    cs = size * 0.62
    wc = 0.0
    if caption:
        tc = text(cap, cs, 480)
        wc = g2 + tc.ink[2] - tc.ink[0]
    x = cx - (s_i + g1 + wn + wc) / 2
    icon(c, L, key, x + s_i / 2, cy + dy, s_i, alpha)
    draw_text(c, name, size, x + s_i + g1, cy, weight=620, alpha=alpha, align=0, dy=dy)
    if caption:
        draw_text(c, cap, cs, x + s_i + g1 + wn + g2, cy + size * 0.06, weight=480, color=GREY,
                  alpha=alpha, align=0, dy=dy)


def pill(c, L, key, cx, cy, *, h=64.0, alpha=1.0, lit=0.0, label=None, align=0.5):
    """Icon and name in a capsule. lit (0..1) tints the edge in the source colour."""
    name = label or L["src"][key][0]
    size = h * 0.47
    tn = text(name, size, 580)
    wn = tn.ink[2] - tn.ink[0]
    w = h * 0.2 + h * 0.72 + h * 0.22 + wn + h * 0.42
    l = cx - w * align
    box = (l, cy - h / 2, l + w, cy + h / 2)
    if alpha <= 0:
        return box
    c.drawRRect(rrect(*box, h / 2), fill(SURFACE, alpha))
    edge = lerp_rgb((255, 255, 255), COLOR[key], lit)
    c.drawRRect(rrect(*box, h / 2), stroke(edge, 1.4 + 1.0 * lit, (0.14 + 0.76 * lit) * alpha))
    icon(c, L, key, l + h * 0.2 + h * 0.36, cy, h * 0.72, alpha)
    draw_text(c, name, size, l + h * 0.2 + h * 0.72 + h * 0.22, cy, weight=580, alpha=alpha,
              align=0)
    return box


# ------------------------------------------------------------------ compact cards
def _body(c, key, L, x0, y0, w, h, a, t):
    """A simplified picture of the medium, in the source colour."""
    rgb = COLOR[key]
    if key == "wechat":      # a photo of a whiteboard sketch
        c.drawRRect(rrect(x0, y0, x0 + w * 0.62, y0 + h, h * 0.1), fill((232, 235, 238), a))
        fr.sketch(c, x0 + w * 0.31, y0 + h * 0.5, h * 0.0062, a)
        c.drawRRect(rrect(x0 + w * 0.68, y0 + h * 0.2, x0 + w, y0 + h * 0.42, h * 0.11), fill((66, 66, 70), a))
        c.drawRRect(rrect(x0 + w * 0.68, y0 + h * 0.56, x0 + w * 0.9, y0 + h * 0.78, h * 0.11), fill((66, 66, 70), a))
    elif key == "wecom":     # a screen recording
        c.drawRRect(rrect(x0, y0, x0 + w, y0 + h * 0.8, h * 0.09), fill((18, 20, 28), a))
        tri = skia.Path()
        tri.moveTo(x0 + w * 0.47, y0 + h * 0.24)
        tri.lineTo(x0 + w * 0.47, y0 + h * 0.56)
        tri.lineTo(x0 + w * 0.56, y0 + h * 0.4)
        tri.close()
        c.drawCircle(x0 + w * 0.5, y0 + h * 0.4, h * 0.27, fill((255, 255, 255), 0.14 * a))
        c.drawPath(tri, fill((245, 245, 247), a))
        u = 0.25 + 0.5 * ((t * 0.25) % 1.0)
        c.drawRRect(rrect(x0, y0 + h * 0.9, x0 + w, y0 + h * 0.96, h * 0.03), fill((70, 70, 76), a))
        c.drawRRect(rrect(x0, y0 + h * 0.9, x0 + w * u, y0 + h * 0.96, h * 0.03), fill(rgb, a))
    elif key == "feishu":
        for i, (u, tint) in enumerate(((0.74, 0.0), (0.52, 0.0), (0.62, 0.0))):
            y = y0 + h * (0.12 + 0.31 * i)
            c.drawCircle(x0 + h * 0.11, y + h * 0.11, h * 0.1, fill(lerp_rgb(rgb, (20, 20, 22), 0.4), a))
            c.drawRRect(rrect(x0 + h * 0.28, y, x0 + h * 0.28 + (w - h * 0.28) * u, y + h * 0.22,
                              h * 0.11), fill((66, 66, 70), a))
    elif key == "zoom":
        n = 30
        for i in range(n):
            j = int(i / (n - 1) * (fr.N_BARS - 1))
            hh = max(2.0, h * 0.46 * fr.ENV[j] * (1 + 0.2 * math.sin(t * 9 + i * 1.7)))
            x = x0 + w * (i + 0.5) / n
            c.drawRRect(rrect(x - w * 0.011, y0 + h / 2 - hh, x + w * 0.011, y0 + h / 2 + hh,
                              w * 0.011), fill(fr.bar_rgb(j), a))
    elif key == "calendar":
        cw = w / 5
        for k in range(5):
            c.drawLine(x0 + k * cw, y0, x0 + k * cw, y0 + h, stroke((255, 255, 255), 1.0, 0.12 * a))
        for k, u0, u1 in ((0, 0.1, 0.42), (1, 0.5, 0.86), (2, 0.2, 0.5), (4, 0.55, 0.9)):
            c.drawRRect(rrect(x0 + k * cw + 5, y0 + h * u0, x0 + (k + 1) * cw - 5, y0 + h * u1, 7),
                        fill((62, 62, 66), a))
        c.drawRRect(rrect(x0 + 3 * cw + 4, y0 + h * 0.28, x0 + 4 * cw - 4, y0 + h * 0.72, 8),
                    fill(lerp_rgb(rgb, (20, 20, 40), 0.18), a))
        draw_text(c, "10:30", h * 0.2, x0 + 3.5 * cw, y0 + h * 0.5, weight=650, alpha=a)
    elif key == "github":
        for i, (band, u) in enumerate((((248, 81, 73), 0.5), ((63, 185, 80), 0.86),
                                       ((63, 185, 80), 0.78))):
            y = y0 + h * (0.08 + 0.31 * i)
            c.drawRRect(rrect(x0, y, x0 + w, y + h * 0.24, 6), fill(band, 0.16 * a))
            c.drawRRect(rrect(x0 + w * 0.05, y + h * 0.09, x0 + w * u, y + h * 0.15, 3),
                        fill(lerp_rgb(band, (255, 255, 255), 0.45), 0.9 * a))
    elif key == "notion":
        for i, u in enumerate((0.82, 0.58, 0.7)):
            y = y0 + h * (0.14 + 0.31 * i)
            c.drawRRect(rrect(x0, y, x0 + h * 0.17, y + h * 0.17, 5), stroke((168, 168, 174), 2.0, a))
            c.drawRRect(rrect(x0 + h * 0.3, y + h * 0.055, x0 + h * 0.3 + (w - h * 0.3) * u,
                              y + h * 0.115, 3), fill((150, 150, 156), a))
    else:
        c.drawRRect(rrect(x0, y0 + h * 0.06, x0 + w * 0.6, y0 + h * 0.16, 4), fill((150, 150, 156), a))
        c.drawRRect(rrect(x0, y0 + h * 0.26, x0 + w * 0.88, y0 + h * 0.33, 3), fill((92, 92, 96), a))
        c.drawRRect(rrect(x0, y0 + h * 0.5, x0 + w * 0.74, y0 + h * 0.96, h * 0.12), fill(RAISED, a))
        c.drawRRect(rrect(x0, y0 + h * 0.5, x0 + w * 0.74, y0 + h * 0.96, h * 0.12),
                    stroke((255, 255, 255), 1.2, 0.14 * a))
        c.drawRRect(rrect(x0 + w * 0.045, y0 + h * 0.6, x0 + w * 0.12, y0 + h * 0.86, 4),
                    fill((52, 168, 83), a))
        draw_text(c, "orders.csv", h * 0.2, x0 + w * 0.17, y0 + h * 0.73, weight=600, alpha=a,
                  align=0)


def mini(c, L, key, cx, cy, *, w=420.0, alpha=1.0, rot=0.0, scale=1.0, t=0.0, lit=0.0,
         shadow=0.5):
    """A small card: who it came from, and what kind of thing it is."""
    if alpha <= 0:
        return
    h = w * 0.6
    c.save()
    c.translate(cx, cy)
    c.rotate(rot)
    c.scale(scale, scale)
    layer = alpha < 0.999
    if layer:
        c.saveLayer(rect(-w / 2 - 60, -h / 2 - 60, w / 2 + 60, h / 2 + 80),
                    skia.Paint(Alphaf=clamp(alpha)))
    panel(c, -w / 2, -h / 2, w / 2, h / 2, w * 0.062, shadow=shadow)
    if lit > 0:
        c.drawRRect(rrect(-w / 2, -h / 2, w / 2, h / 2, w * 0.062),
                    stroke(COLOR[key], 2.2, 0.9 * lit))
    pad = w * 0.07
    isz = w * 0.15
    icon(c, L, key, -w / 2 + pad + isz / 2, -h / 2 + pad + isz / 2, isz)
    draw_text(c, L["src"][key][0], w * 0.088, -w / 2 + pad + isz + w * 0.04,
              -h / 2 + pad + isz / 2, weight=600, align=0)
    _body(c, key, L, -w / 2 + pad, -h / 2 + pad + isz + h * 0.1, w - 2 * pad,
          h - 2 * pad - isz - h * 0.1, 1.0, t)
    if layer:
        c.restore()
    c.restore()


def fragment(c, L, key, cx, cy, scale, p, alpha=1.0, hi=0.0, rot=0.0):
    """The full fragment (1040 x 560 design box) placed on the stage."""
    if alpha <= 0:
        return
    c.save()
    c.translate(cx, cy)
    if rot:
        c.rotate(rot)
    c.scale(scale, scale)
    fr.DRAW[key](c, L, p, alpha, hi)
    c.restore()
