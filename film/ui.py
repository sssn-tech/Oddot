"""The redesigned app's print grammar, redrawn in Skia.

Everything here is drawn in points; a scene scales the canvas by K px/pt and picks a crop.
The rules follow the feat/ui-aizuri-redesign front end (SheetDesign.swift, Rail.swift,
BalancePanes.swift, TodoDesk.swift, WorkContent.swift): opaque papers, one 0.8pt inset keyline,
4pt paper gutters, 6/10/13pt corners and the four-step register strip.

These are staged reconstructions in the product's visual language, not captures, and the
line icons are drawn here from scratch.
"""

import skia

from core import (PAPER, SEAL, T1, T2, T3, T4, clamp, draw_text, fill, poly_path, rect, rrect,
                  stroke, text_w)

SMALL, RADIUS, PANE = 6.0, 10.0, 13.0
RULE = 0.8
GUTTER = 4.0
REGISTER = (24.0, 12.0, 6.0, 3.0)


def shape(l, t, r, b, radius):
    """Continuous-looking rounded rectangle."""
    return rrect(l, t, r, b, min(radius, (r - l) / 2, (b - t) / 2))


def surface(c, th, l, t, r, b, *, fill_="surface", radius=RADIUS, edge="rule", lw=RULE, alpha=1.0,
            focused=False):
    """PrintSurface: an opaque paper with one inset keyline."""
    if alpha <= 0 or r <= l or b <= t:
        return
    rgb = th[fill_] if isinstance(fill_, str) else fill_
    if rgb is not None:
        c.drawRRect(shape(l, t, r, b, radius), fill(rgb, alpha))
    if edge is not None:
        w = 1.5 if focused else lw
        line = th["accent"] if focused else (th[edge] if isinstance(edge, str) else edge)
        c.drawRRect(shape(l + w / 2, t + w / 2, r - w / 2, b - w / 2, max(0.0, radius - w / 2)),
                    stroke(line, w, alpha))


def register(c, x, y, *, alpha=1.0, grow=1.0, scale=1.0, align=0.0):
    """AizuriRegister: 24 : 12 : 6 : 3, four inks, 4pt tall, 2pt apart. grow 0..1 prints the
    bars one after another. Returns the strip's width."""
    total = (sum(REGISTER) + 6.0) * scale
    x -= total * align
    for i, (w, ink) in enumerate(zip(REGISTER, (T1, T2, T3, T4))):
        k = clamp(grow * 4 - i)
        if k > 0 and alpha > 0:
            c.drawRect(rect(x, y, x + w * scale * k, y + 4.0 * scale), fill(ink, alpha))
        x += (w + 2.0) * scale
    return total


def label(c, th, s, size, x, y, *, color="ink", weight=500, alpha=1.0, align=0.0, font=None,
          scale=1.0):
    rgb = th[color] if isinstance(color, str) else color
    return draw_text(c, s, size, x, y, weight=weight, color=rgb, alpha=alpha, align=align,
                     font=font, scale=scale)


def pill(c, th, s, x, y, *, h=30.0, pad=11.0, size=12.5, fill_="field", edge="rule",
         color="secondary", weight=500, alpha=1.0, align=0.0, icon=None, radius=SMALL):
    """QuietPill. Returns (l, t, r, b)."""
    w = text_w(s, size, weight) + 2 * pad + (size * 1.35 if icon else 0)
    l = x - w * align
    bx = (l, y - h / 2, l + w, y + h / 2)
    if alpha <= 0:
        return bx
    surface(c, th, *bx, fill_=fill_, radius=radius, edge=edge, alpha=alpha)
    tx = l + pad
    if icon:
        glyph(c, icon, tx + size * 0.5, y, size * 1.05, th[color], alpha)
        tx += size * 1.35
    label(c, th, s, size, tx, y, color=color, weight=weight, alpha=alpha)
    return bx


def primary(c, th, s, x, y, *, h=31.0, pad=15.0, size=13.0, alpha=1.0, align=0.0, icon=None):
    """SheetPrimary: the action ink with its paper-coloured text."""
    return pill(c, th, s, x, y, h=h, pad=pad, size=size, fill_="action", edge=None,
                color="on_action", weight=600, alpha=alpha, align=align, icon=icon)


def tag(c, th, s, x, y, *, size=11.0, fill_="well", color="secondary", alpha=1.0, align=0.0,
        weight=500, h=None, pad=None, radius=4.0, edge=None):
    """A small inset label (shortcut badges, state words)."""
    pad = size * 0.55 if pad is None else pad
    h = size * 1.7 if h is None else h
    w = text_w(s, size, weight) + 2 * pad
    l = x - w * align
    bx = (l, y - h / 2, l + w, y + h / 2)
    if alpha > 0:
        surface(c, th, *bx, fill_=fill_, radius=radius, edge=edge, alpha=alpha)
        label(c, th, s, size, l + pad, y, color=color, weight=weight, alpha=alpha)
    return bx


def check_disc(c, th, cx, cy, r, *, color="jade", alpha=1.0, k=1.0):
    """checkmark.circle.fill in the success ink. k 0..1 lands it."""
    if alpha <= 0 or k <= 0:
        return
    rr = r * (0.6 + 0.4 * k)
    c.drawCircle(cx, cy, rr, fill(th[color] if isinstance(color, str) else color, alpha))
    p = skia.Path()
    p.moveTo(cx - 0.46 * rr, cy + 0.03 * rr)
    p.lineTo(cx - 0.12 * rr, cy + 0.36 * rr)
    p.lineTo(cx + 0.48 * rr, cy - 0.32 * rr)
    c.drawPath(p, stroke(th["field"], 0.24 * rr, alpha, cap="round"))


def pending_ring(c, th, cx, cy, r, *, alpha=1.0, progress=None, color="lake"):
    """An empty or partly drawn ring for a step that is waiting or running."""
    if alpha <= 0:
        return
    c.drawCircle(cx, cy, r - 0.6, stroke(th["outline"], 1.2, alpha))
    if progress is not None and progress > 0:
        p = skia.Path()
        p.addArc(rect(cx - r + 0.6, cy - r + 0.6, cx + r - 0.6, cy + r - 0.6), -90,
                 360 * clamp(progress))
        c.drawPath(p, stroke(th[color], 1.8, alpha, cap="round"))


# ---------------------------------------------------------------- line icons
def _pen(color, w, a):
    return stroke(color, w, a, cap="round")


def glyph(c, name, cx, cy, s, color, alpha=1.0, w=None):
    """A simple line icon in a box of side s, centred on (cx, cy)."""
    if alpha <= 0:
        return
    u = s / 24.0
    w = (1.7 * u) if w is None else w
    pen = _pen(color, w, alpha)
    ink = fill(color, alpha)

    def P(x, y):
        return cx + (x - 12) * u, cy + (y - 12) * u

    def line(*pts):
        p = skia.Path()
        p.moveTo(*P(*pts[0]))
        for q in pts[1:]:
            p.lineTo(*P(*q))
        c.drawPath(p, pen)

    def box_(x0, y0, x1, y1, r=2.0, filled=False):
        a, b = P(x0, y0)
        d, e = P(x1, y1)
        c.drawRRect(rrect(a, b, d, e, r * u), ink if filled else pen)

    if name == "plane":            # a folded dart, filled: the dispatch glyph
        c.drawPath(poly_path([P(21.5, 2.5), P(2.5, 10.2), P(9.6, 13.4), P(12.2, 21.5)]), ink)
        cut = stroke(PAPER if color != PAPER else SEAL, 1.5 * u, alpha, cap="round")
        cut.setBlendMode(skia.BlendMode.kDstOut)
        c.drawLine(*P(9.9, 13.2), *P(20.0, 4.0), cut)
    elif name == "sparkles":
        for (x, y, r) in ((10, 13, 7.5), (18.5, 6, 3.4)):
            p = skia.Path()
            p.moveTo(*P(x, y - r))
            p.quadTo(*P(x + 0.18 * r, y - 0.18 * r), *P(x + r, y))
            p.quadTo(*P(x + 0.18 * r, y + 0.18 * r), *P(x, y + r))
            p.quadTo(*P(x - 0.18 * r, y + 0.18 * r), *P(x - r, y))
            p.quadTo(*P(x - 0.18 * r, y - 0.18 * r), *P(x, y - r))
            c.drawPath(p, ink)
    elif name == "layers":
        for dy in (0, 4.4, 8.8):
            line((12, 3.5 + dy), (21, 8 + dy), (12, 12.5 + dy), (3, 8 + dy), (12, 3.5 + dy))
            if dy:
                break
        line((3, 12.4), (12, 16.9), (21, 12.4))
        line((3, 16.6), (12, 21.1), (21, 16.6))
    elif name == "grid":
        for x, y in ((4, 4), (13.5, 4), (4, 13.5), (13.5, 13.5)):
            box_(x, y, x + 6.5, y + 6.5, 1.6)
    elif name == "terminal":
        box_(2.5, 4.5, 21.5, 19.5, 3.0)
        line((6.5, 9.5), (9.5, 12), (6.5, 14.5))
        line((11.5, 15), (16.5, 15))
    elif name == "search":
        c.drawCircle(*P(10.5, 10.5), 6.2 * u, pen)
        line((15.2, 15.2), (20.5, 20.5))
    elif name == "desktop":
        box_(2.5, 4, 21.5, 16.5, 2.2)
        line((12, 16.5), (12, 20))
        line((8, 20.2), (16, 20.2))
    elif name == "server":
        box_(3, 4, 21, 10.5, 2.0)
        box_(3, 13.5, 21, 20, 2.0)
        for y in (7.25, 16.75):
            c.drawCircle(*P(7, y), 1.15 * u, ink)
            line((11, y), (17.5, y))
    elif name == "folder":
        line((3, 7), (3, 18.5), (21, 18.5), (21, 8.5), (12, 8.5), (10, 5.5), (3, 5.5), (3, 7))
    elif name == "calendar":
        box_(3.5, 5, 20.5, 20.5, 2.4)
        line((3.5, 10), (20.5, 10))
        line((8, 3), (8, 6.6))
        line((16, 3), (16, 6.6))
    elif name == "flag":
        line((6, 21), (6, 3.5))
        c.drawPath(poly_path([P(6, 4), P(19, 4), P(15.5, 8.5), P(19, 13), P(6, 13)]), ink)
    elif name == "clock":
        c.drawCircle(*P(12, 12), 8.6 * u, pen)
        line((12, 7), (12, 12), (15.4, 14))
    elif name == "people":
        c.drawCircle(*P(9, 8.5), 3.3 * u, pen)
        p = skia.Path()
        p.addArc(rect(*P(2.8, 13.5), *P(15.2, 25.5)), 180, 180)
        c.drawPath(p, pen)
        c.drawCircle(*P(17.2, 9.3), 2.5 * u, pen)
        p = skia.Path()
        p.addArc(rect(*P(13.6, 14.5), *P(21.6, 23.5)), 205, 150)
        c.drawPath(p, pen)
    elif name == "board":
        box_(4, 4.5, 20, 20, 2.2)
        line((8, 9.5), (16, 9.5))
        line((8, 13), (16, 13))
        line((8, 16.5), (13, 16.5))
        c.drawCircle(*P(12, 4.5), 1.6 * u, ink)
    elif name == "steps":
        c.drawCircle(*P(5.5, 6), 2.3 * u, pen)
        c.drawCircle(*P(18.5, 6), 2.3 * u, pen)
        c.drawCircle(*P(12, 18), 2.3 * u, pen)
        line((7.8, 6), (16.2, 6))
        line((6.8, 8), (10.9, 16))
        line((17.2, 8), (13.1, 16))
    elif name == "wave":
        for x, h in ((4, 5), (8, 11), (12, 17), (16, 9), (20, 4)):
            line((x, 12 - h / 2), (x, 12 + h / 2))
    elif name == "speaker":
        c.drawPath(poly_path([P(3.5, 9.5), P(7.5, 9.5), P(12.5, 5.5), P(12.5, 18.5), P(7.5, 14.5),
                              P(3.5, 14.5)]), ink)
        for r, sw in ((4.0, 62), (7.2, 62)):
            p = skia.Path()
            p.addArc(rect(*P(13 - r, 12 - r), *P(13 + r, 12 + r)), -sw / 2, sw)
            c.drawPath(p, pen)
    elif name == "mic":
        box_(9, 3, 15, 14, 3.0, filled=True)
        p = skia.Path()
        p.addArc(rect(*P(5.5, 5), *P(18.5, 17.5)), 0, 180)
        c.drawPath(p, pen)
        line((12, 17.5), (12, 21))
    elif name == "hand":
        box_(8, 9.5, 17.5, 20.5, 3.6, filled=True)
        for x, y in ((9, 5.5), (11.6, 3.6), (14.2, 4.2), (16.6, 6.2)):
            c.drawRRect(rrect(*P(x - 1.05, y), *P(x + 1.05, 13), 1.05 * u), ink)
    elif name == "hangup":
        p = skia.Path()
        p.addArc(rect(*P(3.5, 9), *P(20.5, 22)), 200, 140)
        c.drawPath(p, stroke(color, 3.4 * u, alpha, cap="round"))
    elif name == "lock":
        box_(5.5, 10.5, 18.5, 20, 2.4, filled=True)
        p = skia.Path()
        p.addArc(rect(*P(8, 4), *P(16, 14)), 180, 180)
        c.drawPath(p, pen)
    elif name == "arrow_up":
        line((12, 19), (12, 5.5))
        line((6.5, 10.5), (12, 5), (17.5, 10.5))
    elif name == "chevron":
        line((7, 9.5), (12, 14.5), (17, 9.5))
    elif name == "doc":
        line((6, 3.5), (14.5, 3.5), (18.5, 7.5), (18.5, 20.5), (6, 20.5), (6, 3.5))
        line((9, 11), (15.5, 11))
        line((9, 14.5), (15.5, 14.5))
    elif name == "photo":
        box_(3, 5, 21, 19, 2.4)
        line((5.5, 16.5), (10, 11.5), (13.5, 15), (16, 12.5), (19, 16))
        c.drawCircle(*P(16.3, 9), 1.4 * u, ink)
    elif name == "play":
        c.drawPath(poly_path([P(8, 5), P(8, 19), P(19.5, 12)]), ink)
    elif name == "branch":
        c.drawCircle(*P(7, 5.5), 2.2 * u, pen)
        c.drawCircle(*P(7, 18.5), 2.2 * u, pen)
        c.drawCircle(*P(17, 8.5), 2.2 * u, pen)
        line((7, 7.7), (7, 16.3))
        p = skia.Path()
        p.moveTo(*P(17, 10.7))
        p.quadTo(*P(17, 14.5), *P(9.2, 15.2))
        c.drawPath(p, pen)
    elif name == "sun":
        c.drawCircle(*P(12, 12), 5.0 * u, ink)
    elif name == "moon":
        p = skia.Path()
        p.addCircle(*P(12, 12), 8.0 * u)
        q = skia.Path()
        q.addCircle(*P(15.6, 9.2), 7.0 * u)
        c.drawPath(skia.Op(p, q, skia.PathOp.kDifference_PathOp), ink)
    elif name == "more":
        for x in (6, 12, 18):
            c.drawCircle(*P(x, 12), 1.5 * u, ink)
    elif name == "pencil":
        line((5, 19), (6.2, 14.6), (16, 4.8), (19.2, 8), (9.4, 17.8), (5, 19))
    elif name == "shield":
        p = skia.Path()
        p.moveTo(*P(12, 3))
        p.lineTo(*P(19.5, 6))
        p.lineTo(*P(19.5, 12))
        p.quadTo(*P(19, 18), *P(12, 21.5))
        p.quadTo(*P(5, 18), *P(4.5, 12))
        p.lineTo(*P(4.5, 6))
        p.close()
        c.drawPath(p, pen)
    else:
        raise KeyError(name)


def plane_button(c, th, cx, cy, *, size=31.0, press=0.0, alpha=1.0, glyph_alpha=1.0, color=None):
    """The dispatch trigger of a to-do row: a seal tile with a paper plane (TodoDesk.swift)."""
    if alpha <= 0:
        return
    s = size * (1 - 0.10 * press)
    c.drawRRect(shape(cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2, 7.0 * s / 31.0),
                fill(color or SEAL, alpha))
    if glyph_alpha > 0:
        glyph(c, "plane", cx - 0.2 * s / 31, cy + 0.4 * s / 31, 18.0 * s / 31.0, th_paper(th),
              alpha * glyph_alpha)


def th_paper(th):
    return (248, 244, 236)        # Aizuri.daylight: the paper ink used on seal and action fills


def checkbox(c, th, cx, cy, s=17.0, alpha=1.0, checked=0.0):
    c.drawRRect(shape(cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2, 3.6),
                stroke(th["ink"], 1.35, alpha))
    if checked > 0:
        p = skia.Path()
        p.moveTo(cx - 0.26 * s, cy + 0.02 * s)
        p.lineTo(cx - 0.06 * s, cy + 0.22 * s)
        p.lineTo(cx + 0.28 * s, cy - 0.2 * s)
        c.drawPath(p, stroke(th["ink"], 1.6, alpha * checked, cap="round"))


def segmented(c, th, items, active, cx, cy, *, h=34.0, size=13.0, alpha=1.0):
    """The page switch in the title bar: one field-coloured strip, the current page in the
    action ink."""
    ws = [text_w(s, size, 600) + 44 for s, _ in items]
    total = sum(ws) + 6
    x = cx - total / 2
    surface(c, th, x, cy - h / 2, x + total, cy + h / 2, fill_="field", radius=9, alpha=alpha)
    x += 3
    for i, ((s, icon), w) in enumerate(zip(items, ws)):
        on = i == active
        if on:
            c.drawRRect(shape(x, cy - h / 2 + 3, x + w, cy + h / 2 - 3, 7), fill(th["action"], alpha))
        ink = th["on_action"] if on else th["secondary"]
        glyph(c, icon, x + 17, cy, 14.5, ink, alpha)
        draw_text(c, s, size, x + 29, cy, weight=600 if on else 500, color=ink, alpha=alpha, align=0)
        x += w


def host_chip(c, th, name, x, y, *, remote=False, size=11.5, alpha=1.0, color="secondary",
              weight=600):
    """Where a pane is running: this Mac, or a remote server."""
    glyph(c, "server" if remote else "desktop", x + size * 0.6, y, size * 1.2, th[color], alpha)
    label(c, th, name, size, x + size * 1.55, y, color=color, weight=weight, alpha=alpha)
    return x + size * 1.55 + text_w(name, size, weight)


def bubble(c, th, s, right, cy, *, size=14.5, alpha=1.0, from_app=False, pad=(15.0, 11.0),
           scale=1.0, left=None):
    """A message of mine: well paper, or the selected paper when the app dispatched it."""
    w = text_w(s, size, 500) + 2 * pad[0]
    h = size * 1.32 + 2 * pad[1]
    l = (right - w) if left is None else left
    bx = (l, cy - h / 2, l + w, cy + h / 2)
    if alpha > 0:
        c.save()
        if scale != 1.0:
            c.translate(l + w, cy)
            c.scale(scale, scale)
            c.translate(-(l + w), -cy)
        surface(c, th, *bx, fill_="selected" if from_app else "well", radius=8, alpha=alpha)
        label(c, th, s, size, l + pad[0], cy, alpha=alpha)
        c.restore()
    return bx


def progress_bar(c, th, l, cy, w, p, *, h=6.0, alpha=1.0, color="accent", track="well"):
    c.drawRRect(shape(l, cy - h / 2, l + w, cy + h / 2, h / 2), fill(th[track], alpha))
    if p > 0:
        c.drawRRect(shape(l, cy - h / 2, l + max(h, w * clamp(p)), cy + h / 2, h / 2),
                    fill(th[color] if isinstance(color, str) else color, alpha))


def heat(th, level):
    """Four printing inks for a count; level 0..1 (0 is the empty well)."""
    if level <= 0:
        return th["well"]
    ramp = th["ramp"]
    return ramp[0] if level < 0.32 else ramp[1] if level < 0.58 else ramp[2] if level < 0.83 else ramp[3]
