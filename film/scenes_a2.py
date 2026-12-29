"""Act two: the transcript says yes. The recording says something else.

The music is pulled out. Read as text, the sentence is an agreement. Read as sound, with its
1.8 second pause and its reluctant voice, and set against the whiteboard photo, it is an open
disagreement. The waveform is the envelope of the voice stem that is actually playing and
the playhead runs on that recording's clock.

The screens follow the redesigned app's print grammar (paper surfaces, hairline rules, the
register strip, the four-trace voice bar); they are staged, not captured.
"""
import math

import skia

import fragments as fr
import nature as na
import sources as so
import ui
import voice
from core import (BEAT, DAY, FPS, H, MONO, PAPER, SEAL, T4, W, Headline, beat_f, clamp, draw_text, eo,
                  fill, land, lerp_rgb, mix, pop, rect, rrect, seg, settle, smooth, stroke, text,
                  text_w)

K = 2.4                                    # px per point in these shots
CARD = (210.0, 236.0, 1710.0, 1004.0)
HEAD_Y = 150.0
TH = DAY


def _ground(c):
    c.clear(0xFF000000 | (PAPER[0] << 16) | (PAPER[1] << 8) | PAPER[2])


def _card(c, box, alpha=1.0, fill_="surface", focused=False):
    ui.surface(c, TH, *box, fill_=fill_, radius=ui.PANE * K, lw=ui.RULE * K, alpha=alpha,
               focused=focused)


def _avatar(c, x, y, s, ini, a, on=False):
    c.drawRRect(rrect(x - s / 2, y - s / 2, x + s / 2, y + s / 2, s * 0.24),
                fill(T4 if on else TH["selected"], a))
    draw_text(c, ini, s * 0.46, x, y, weight=600, color=PAPER if on else T4, alpha=a)


# ---------------------------------------------------------------- the app's voice bar
def voicebar(c, box, L, energy, phase, alpha=1.0, label=None, live=True):
    """The app's voice bar: a status tile, the word, four traces of the same wave."""
    l, t, r, bt = box
    ui.surface(c, TH, l, t, r, bt, fill_="field", radius=ui.RADIUS * K, edge="outline", lw=ui.RULE * K,
               alpha=alpha)
    cy = (t + bt) / 2
    s = (bt - t) * 0.50
    c.drawRRect(rrect(l + 32, cy - s / 2, l + 32 + s, cy + s / 2, ui.SMALL * K),
                fill(TH["selected"], alpha * (0.56 + 0.40 * clamp(energy))))
    ui.glyph(c, "wave", l + 32 + s / 2, cy, s * 0.62, SEAL if live else TH["accent"], alpha)
    label = label or L["listening"]
    draw_text(c, label, 30, l + 32 + s + 22, cy, weight=520, alpha=alpha, align=0)
    x0 = l + 32 + s + 22 + text_w(label, 30, 520) + 30
    na.waves(c, x0, cy - 52, r - 40 - x0, 104, phase, energy, TH, alpha=alpha)



# ---------------------------------------------------------------- one page: text, then sound
WAVE_L = 300.0
WAVE_Y = 704.0
HMAX = 92.0
R_WIDE, R_SPLIT = CARD[2], 1330.0          # the card's right edge before / after the whiteboard
OPEN_B = 3.5                               # the highlighted row opens into the recording
TONE_B = 6.6
BOARD_B = 7.3
LINE = 52.0                                # the sentence, once it sits on the recording's clock


def _clauses(c, b, L):
    """One line, two clauses. The first holds the centre alone; when the second arrives it
    moves aside into its place in the line and steps back."""
    k = L["k"]
    size = 84 * k
    ga, gb = L["t_head"], L["listen"]
    sa, sb = "".join(g[0] for g in ga), "".join(g[0] for g in gb)
    full = Headline([(sa, 0.0), (sb, 0.0)], size, HEAD_Y)
    la, _, ra, _ = full.t.span(0, len(sa))
    b_in = gb[0][1]
    u = eo(clamp(beat_f(b - b_in + 0.3) / 12), 3.0)
    dx = (W / 2 - (la + ra) / 2 - full.ox) * (1 - u)        # centred alone -> its slot
    dim = clamp(beat_f(b - b_in) / 6)
    a0 = 0
    for g, at in [(g[0], g[1]) for g in ga]:
        f = (b - at) * BEAT * FPS
        if f >= -0.5:
            p = clamp((f + 1) / 8)
            paint = fill(lerp_rgb(TH["ink"], TH["outline"], dim), clamp((f + 2.5) / 3.0))
            if p < 1:
                paint.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, (1 - p) * 4.0 + 0.01))
            c.save()
            c.translate(full.ox + dx, full.oy + (1 - eo(p, 4)) * 16)
            c.drawPath(full.t.path(a0, a0 + len(g)), paint)
            c.restore()
        a0 += len(g)
    for g, at in [(g[0], g[1]) for g in gb]:
        f = (b - at) * BEAT * FPS
        if f >= -0.5:
            p = clamp((f + 1) / 8)
            paint = fill(TH["ink"], clamp((f + 2.5) / 3.0))
            if p < 1:
                paint.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, (1 - p) * 4.0 + 0.01))
            c.save()
            c.translate(full.ox, full.oy + (1 - eo(p, 4)) * 16)
            c.drawPath(full.t.path(a0, a0 + len(g)), paint)
            c.restore()
        a0 += len(g)


def s_read(c, b, L, vb=0.0):
    """One page, no cut. Read as text the sentence is an agreement; then its row opens into
    the recording it was typed from, the sentence takes its places on the recording's clock,
    and the pause the transcript had no room for is measured while it lasts.
    vb: beats of the recording already played when the shot begins (negative: not yet)."""
    _ground(c)
    k = L["k"]
    lang = L["code"]
    v = voice.info(lang)
    now = (vb + b) * BEAT                               # seconds into the recording
    lvl = voice.level(lang, now)
    sc, al = land(b, nframes=9, amount=0.035)
    u = smooth(seg(b, OPEN_B, OPEN_B + 0.75))           # the row opens
    bp, ba = pop(b, BOARD_B, 9)                         # the whiteboard arrives beside it
    split = smooth(bp) if ba > 0 else 0.0
    l, t, r, bt = CARD
    r1 = mix(R_WIDE, R_SPLIT, split)
    w_r = r1 - 68.0                                     # right end of the recording's time axis
    span = v["span"]

    def tx(sec):
        return WAVE_L + sec / span * (w_r - WAVE_L)

    c.save()
    c.translate(W / 2, (t + bt) / 2)
    c.scale(sc, sc)
    c.translate(-W / 2, -(t + bt) / 2)
    _card(c, (l, t, r1, bt), al)
    ui.register(c, l + 44, t + 40, scale=K, alpha=al, grow=clamp(beat_f(b) / 10 + 0.2))
    so.icon(c, "zoom", l + 76, t + 106, 60, al)
    draw_text(c, L["t_title"], 40, l + 124, t + 104, weight=620, alpha=al, align=0)
    x = l + 124 + text_w(L["t_title"], 40, 620) + 22
    # the label of what is being read turns over: transcript -> raw audio
    flip = seg(b, OPEN_B + 0.1, OPEN_B + 0.55)
    kind, sy = (L["t_kind"], 1 - flip * 2) if flip < 0.5 else (L["reading"], flip * 2 - 1)
    if sy > 0.02:
        c.save()
        c.translate(0, t + 106)
        c.scale(1, sy)
        c.translate(0, -(t + 106))
        if flip < 0.5:
            ui.tag(c, TH, kind, x, t + 106, size=25, alpha=al, radius=4 * K, pad=14, h=44)
        else:
            ui.tag(c, TH, kind, x, t + 106, size=25, alpha=al, radius=4 * K, pad=14, h=44, fill_="action",
                   color="on_action", weight=600)
        c.restore()
    c.drawRect(rect(l + 44, t + 156, r1 - 44, t + 156 + ui.RULE * K), fill(TH["rule"], al))
    # ---- what the text concluded: it stays on the page, and is struck once the pause is known
    pr, pa = pop(b, 2.0, 10)
    if pa > 0:
        s = L["t_verdict"]
        w = text_w(s, 30, 600) + 96
        x1, y = r1 - 52, t + 106 + (1 - pr) * 10
        known = clamp((now - v["pause"][1]) / 0.20)
        a_ = pa * al * (1 - 0.45 * known)
        ui.surface(c, TH, x1 - w, y - 30, x1, y + 30, fill_="field", radius=ui.SMALL * K, lw=ui.RULE * K, alpha=a_)
        ui.check_disc(c, TH, x1 - w + 34, y, 17, alpha=a_, k=settle(pr),
                      color=lerp_rgb(TH["jade"], TH["outline"], known))
        draw_text(c, s, 30, x1 - w + 64, y, weight=600, color=lerp_rgb(TH["jade"], TH["caption"], known), alpha=a_,
                  align=0)
        if known > 0:
            c.drawRect(rect(x1 - w + 58, y - 2, x1 - w + 58 + (w - 80) * eo(known, 2.4), y + 2), fill(SEAL, pa * al))
    # ---- the other two lines of the transcript step back as the row opens
    rows = L["t_rows"]
    ys = (t + 250, t + 404, t + 566)
    for i in (0, 2):
        name, ini, tc, line = rows[i]
        a = al * 0.62 * (1 - smooth(seg(u, 0.0, 0.45)))
        if a <= 0:
            continue
        y = ys[i] + (-26 if i == 0 else 30) * u
        _avatar(c, l + 92, y, 56, ini, a)
        draw_text(c, name, 27, l + 150, y - 26, weight=560, color=TH["secondary"], alpha=a, align=0)
        draw_text(c, tc, 22, l + 150 + text_w(name, 27, 560) + 18, y - 25, weight=400, color=TH["caption"],
                  alpha=a, align=0, font=MONO)
        tw = text_w(line, 36 * k, 480)
        draw_text(c, line, 36 * k * min(1.0, (r - l - 230) / tw), l + 150, y + 16, weight=480, color=TH["caption"],
                  alpha=a, align=0)
    # ---- the highlighted row, opening into the recording
    name, ini, tc, line = rows[1]
    y0 = ys[1]
    wl, wr = l + 32, r1 - 32
    wt, wb = mix(y0 - 84, t + 178, u), mix(y0 + 84, bt - 32, u)
    ui.surface(c, TH, wl, wt, wr, wb, fill_="well", radius=ui.RADIUS * K, lw=ui.RULE * K, alpha=al)
    ay = mix(y0, t + 226, u)
    asz = mix(72, 52, u)
    _avatar(c, l + 92, ay, asz, ini, al, on=True)
    nx = mix(l + 150, l + 134, u)
    ny = mix(y0 - 36, t + 226, u)
    draw_text(c, name, 27, nx, ny, weight=560, color=TH["secondary"], alpha=al, align=0)
    draw_text(c, tc, 22, nx + text_w(name, 27, 560) + 18, ny + 1, weight=400, color=TH["caption"], alpha=al,
              align=0, font=MONO)
    if u > 0:                                           # who is listening now
        s = L["listening"]
        ex = wr - 58
        ea = al * seg(u, 0.7, 1.0)
        na.emblem(c, ex, t + 226, 28, 2.0 + b * BEAT * 1.2, TH, energy=clamp(lvl * 1.6), alpha=ea)
        draw_text(c, f"{L['brand']} · {s}", 26, ex - 44, t + 226, weight=560, color=TH["secondary"], alpha=ea,
                  align=1)
    # the sentence: one run of text, then two parts on the recording's clock
    cut_at = L["t_cut"]
    pa_, pb_ = line[:cut_at], line[cut_at:]
    size0 = 62 * k
    fit = min(1.0, (r - l - 230) / text_w(line, size0, 620))
    size0 *= fit
    size = mix(size0, LINE, u)
    xa0 = l + 150
    xb0 = xa0 + text(pa_, size0, 620).width
    xa = mix(xa0, WAVE_L, u)
    xb = mix(xb0, tx(v["pause"][1]), u)
    ty = mix(y0 + 20, t + 308, u)
    draw_text(c, pa_, size, xa, ty, weight=620, color=TH["ink"], alpha=al, align=0)
    draw_text(c, pb_, size, xb, ty, weight=620, color=TH["ink"], alpha=al, align=0)
    # ---- the recording itself: its envelope, bar by bar
    if u > 0:
        n = voice.N
        edge = clamp(now / span) * n
        bw = (w_r - WAVE_L) / n * 0.56
        for i in range(n):
            g = eo(seg(b, OPEN_B + 0.10 + 0.005 * i, OPEN_B + 0.50 + 0.005 * i), 3.0)
            if g <= 0:
                continue
            e = float(v["env"][i])
            live = 1 + 0.18 * math.sin(b * 9.0 + i * 1.7) * (e > 0.1) * (abs(i - edge) < 3)
            hh = max(bw / 2, HMAX * e * live * g)
            on = clamp(edge - i + 0.5)
            ink = ui.heat(TH, e if e > 0.1 else 0.2)
            rgb = lerp_rgb(TH["selected"] if e > 0.1 else TH["rule"], ink if e > 0.1 else TH["celadon"], on)
            bx = WAVE_L + (i + 0.5) * (w_r - WAVE_L) / n
            c.drawRRect(rrect(bx - bw / 2, WAVE_Y - hh, bx + bw / 2, WAVE_Y + hh, bw / 2), fill(rgb, al))
        if 0 <= now < span:
            x = tx(now)
            c.drawRect(rect(x - 2, WAVE_Y - (HMAX + 6) * u, x + 2, WAVE_Y + (HMAX + 20) * u), fill(SEAL, al * u))
            c.drawRect(rect(x - 8, WAVE_Y - (HMAX + 6) * u - 14, x + 8, WAVE_Y - (HMAX + 6) * u + 2),
                       fill(SEAL, al * u))
        # ---- the pause, measured while it lasts
        yb = WAVE_Y + HMAX + 34
        if now > v["pause"][0]:
            heard = min(now, v["pause"][1]) - v["pause"][0]
            done = now >= v["pause"][1]
            x0 = tx(v["pause"][0]) + 4
            x1 = tx(min(now, v["pause"][1])) - 4
            if x1 > x0 + 6:
                pen = stroke(SEAL, 4.0, al * u, cap="square")
                path = skia.Path()
                path.moveTo(x0, yb - 16)
                path.lineTo(x0, yb)
                path.lineTo(x1, yb)
                path.lineTo(x1, yb - 16)
                c.drawPath(path, pen)
                s = L["pause"].format(f"{heard:.1f}")
                lock = settle(clamp((now - v["pause"][1]) / 0.16)) if done else 0.0
                size_ = 38 * (1 + 0.10 * (1 - lock) * done)
                cx = (tx(v["pause"][0]) + tx(v["pause"][1])) / 2
                ui.tag(c, TH, s, cx, yb + 58, size=size_, fill_="surface", color=SEAL, weight=640, align=0.5,
                       radius=ui.SMALL * K, pad=22, h=64, edge=SEAL, alpha=al * u)
        # ---- the tone of what follows
        tr, ta = pop(b, TONE_B, 10)
        if ta > 0 and len(v["runs"]) > 1:
            x0, x1 = tx(v["runs"][1][0]), tx(v["runs"][-1][1])
            c.drawRect(rect(x0, yb - 2, x0 + (x1 - x0) * eo(tr, 3), yb + 2), fill(TH["ink"], ta * al))
            ui.tag(c, TH, L["tone"], (x0 + x1) / 2, yb + 58 + (1 - tr) * 10, size=32, fill_="action",
                   color="on_action", weight=600, align=0.5, radius=ui.SMALL * K, pad=20, h=64, alpha=ta * al)
    # ---- the second medium: the whiteboard photo, read at the same time
    if ba > 0:
        x0 = mix(W + 40, R_SPLIT + ui.GUTTER * K, split)
        box = (x0, t, x0 + (r - R_SPLIT - ui.GUTTER * K), bt)
        _card(c, box, ba)
        ui.register(c, box[0] + 34, t + 40, scale=K, alpha=ba)
        so.icon(c, "wechat", box[0] + 62, t + 106, 54, ba)
        draw_text(c, L["src"]["wechat"][0], 34, box[0] + 102, t + 104, weight=620, alpha=ba, align=0)
        c.drawRect(rect(box[0] + 34, t + 156, box[2] - 34, t + 156 + ui.RULE * K), fill(TH["rule"], ba))
        ui.surface(c, TH, box[0] + 34, t + 186, box[2] - 34, bt - 132, fill_="field", radius=ui.RADIUS * K,
                   lw=ui.RULE * K, alpha=ba)
        fr.sketch(c, (box[0] + box[2]) / 2 - 104, t + 220, 208, 372, a=ba, draw=clamp(beat_f(b - BOARD_B) / 14))
        s = L["whiteboard"]
        size_ = min(26.0, 26.0 * (box[2] - box[0] - 100) / text_w(s, 26, 600))
        ui.tag(c, TH, s, (box[0] + box[2]) / 2, bt - 76, size=size_, fill_="selected", color="ink",
               weight=600, align=0.5, radius=ui.SMALL * K, pad=14, h=52, alpha=ba)
    c.restore()
    _clauses(c, b, L)


# ---------------------------------------------------------------- what it meant
def s_truth(c, b, L, vb=0.0, chip_b=1.0):
    """The punch-in: a yes that is not sure, and two designs still on the table."""
    _ground(c)
    k = L["k"]
    lang = L["code"]
    now = (vb + b) * BEAT
    lvl = voice.level(lang, now)
    sc, al = land(b, nframes=8, amount=0.03)
    voicebar(c, (470, 236, 1450, 332), L, clamp(lvl * 1.8), 1.0 + (vb + b) * BEAT * 5.0, al,
             label=f"{L['raw']} · 00:12:42", live=False)
    hl = Headline(L["truth"], 156 * k, 548, weight=640)
    hl.draw(c, b, nframes=7, lift=14)
    pr, pa = pop(b, chip_b, 10)
    if pa > 0:
        s = L["unresolved"]
        w = text_w(s, 44, 620) + 110
        y = 760 + (1 - pr) * 14
        ui.surface(c, TH, W / 2 - w / 2, y - 46, W / 2 + w / 2, y + 46, fill_="surface",
                   radius=ui.SMALL * K, edge=SEAL, lw=3.0, alpha=pa)
        c.drawRect(rect(W / 2 - w / 2 + 34, y - 11, W / 2 - w / 2 + 56, y + 11), fill(SEAL, pa))
        draw_text(c, s, 44, W / 2 - w / 2 + 78, y, weight=620, color=SEAL, alpha=pa, align=0)


# ---------------------------------------------------------------- the thesis
ORB = (W / 2, 356.0)
UNIT = 27.0


def orbit_point(i, t, spread=1.0):
    """Where source i rides the lens's orbits at time t (beats)."""
    ang = 0.18
    lane = 2.62 + (i % 4) * 0.39
    th_ = t * 0.55 + i * (2 * math.pi / 8) + 0.4 * (i % 2)
    x = lane * math.cos(th_) / 0.55 * UNIT * 1.9 * spread
    y = lane * math.sin(th_) / 1.38 * UNIT * 1.9 * spread
    ca, sa = math.cos(-ang), math.sin(-ang)
    return ORB[0] + x * ca - y * sa, ORB[1] + x * sa + y * ca, math.sin(th_)


def s_thesis(c, b, L, swap_b=1.0, gather_b=2.0):
    """Not just transcription. The lens that will draw everything in is already turning."""
    _ground(c)
    k = L["k"]
    t = 3.0 + b * BEAT * 1.3
    f = beat_f(b)
    grow = settle(clamp((f + 1) / 16))
    back, front = [], []
    if b >= gather_b:
        for i, key in enumerate(so.ORDER):
            g = eo(clamp(beat_f(b - gather_b - 0.12 * i) / 14), 2.4)
            if g <= 0:
                continue
            x, y, z = orbit_point(i, b, spread=mix(2.6, 1.0, g))
            (front if z > 0 else back).append((key, x, y, g))
    na.aurora(c, W / 2, 548.0, W * 0.47, H * 0.44, t, DAY, alpha=clamp((f + 2.5) / 5))
    for key, x, y, g in back:
        so.icon(c, key, x, y, 46, alpha=g)
    na.horizon(c, ORB[0], ORB[1], UNIT * (0.7 + 0.3 * grow), t, DAY, alpha=clamp((f + 2.5) / 4))
    for key, x, y, g in front:
        so.icon(c, key, x, y, 52, alpha=g)
    if b < swap_b - 0.02:
        Headline(L["thesis_a"], 124 * k, 690, max_w=1120).draw(c, b, nframes=7)
    else:
        Headline(L["thesis_b"], 104 * k, 690, max_w=1120).draw(c, b - swap_b, nframes=7)
