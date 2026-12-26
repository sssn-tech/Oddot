"""Act three: four agents run a whole team's process on their own.

Debate, review, build, test, accept, in three bars. This board is a staged picture of the
orchestration (it is not product UI); the real Work split stays dimmed behind it. No code, no
logs: only who is talking, what was decided, what got built, that it passed, that it was signed.
"""
import math

import skia

import sources as so
import threads as th
from core import (GREY, W, WHITE, Headline, accent_shader, beat_f, chip, clamp, draw_text, eio,
                  eo, fill, glow, lerp_rgb, mix, pop, rect, rrect, seg, settle, smooth, stroke,
                  text)
from scenes_work import flank, work_plate

NODE = dict(codex=(404, 478), claude=(1516, 478), gemini=(404, 868), deepseek=(1516, 868))
TINT = dict(codex=(226, 232, 245), claude=(232, 132, 98), gemini=(96, 156, 255),
            deepseek=(98, 124, 255))
C0 = (W / 2, 676.0)
STAGE = [0.0, 3.0, 5.0, 8.0, 10.0, 12.0]          # debate, review, build, test, accept
ACTIVE = [set(so.AGENTS), set(so.AGENTS), {"codex", "deepseek"}, {"gemini"}, {"claude"}]
LINKS = [("codex", "claude"), ("claude", "deepseek"), ("deepseek", "gemini"), ("gemini", "codex"),
         ("codex", "deepseek"), ("claude", "gemini")]
TEAL = (46, 220, 196)
TW, THT, GAP = 104.0, 68.0, 14.0


def _tile(n):
    col, row = n % 4, n // 4
    return (C0[0] + (col - 1.5) * (TW + GAP), C0[1] + (row - 1) * (THT + GAP))


def _capsules(c, L, t, alpha):
    k = L["k"]
    cur = max(i for i in range(5) if t >= STAGE[i])
    size = 34 * k
    ws = [text(s, size, 560).ink[2] - text(s, size, 560).ink[0] + size * 1.5 for s in L["stages"]]
    x = W / 2 - (sum(ws) + 18 * 4) / 2
    for i, (s, w) in enumerate(zip(L["stages"], ws)):
        cx = x + w / 2
        hgt = size * 0.92
        if i == cur:
            sc = 1 + 0.16 * (1 - settle(clamp(beat_f(t - STAGE[i]) / 11)))
            p = fill(WHITE, alpha)
            p.setShader(accent_shader(cx - w / 2, cx + w / 2))
            p.setAlphaf(clamp(alpha))
            c.drawRRect(rrect(cx - w / 2 * sc, 238 - hgt * sc, cx + w / 2 * sc, 238 + hgt * sc, hgt * sc), p)
            draw_text(c, s, size, cx, 238, weight=620, alpha=alpha, scale=sc)
        else:
            done = i < cur
            c.drawRRect(rrect(cx - w / 2, 238 - hgt, cx + w / 2, 238 + hgt, hgt),
                        stroke(TEAL if done else (255, 255, 255), 1.5, (0.7 if done else 0.2) * alpha))
            draw_text(c, s, size, cx, 238, weight=560, color=(96, 236, 214) if done else GREY, alpha=alpha)
        x += w + 18


def _node(c, key, lit, pulse, alpha):
    x, y = NODE[key]
    a = alpha * (0.38 + 0.62 * lit)
    r = 74 * (1 + 0.07 * pulse)
    glow(c, x, y, 150, TINT[key], 0.22 * lit * (0.5 + 0.5 * pulse) * alpha)
    c.drawCircle(x, y, r + 9, stroke(TINT[key], 2.4, (0.25 + 0.7 * pulse) * lit * alpha))
    so.tile_icon(c, key, x, y, 2 * r * 0.86, a)
    ly = y - 118 if y < 600 else y + 122
    draw_text(c, so.AGENT_NAME[key], 38, x, ly, weight=580, alpha=alpha)


def s_agents(c, b, L, rate=1.0, title=None):
    """b in beats; the board runs for 12 / rate beats."""
    k = L["k"]
    t = b * rate
    f = beat_f(t)
    cur = max(i for i in range(5) if t >= STAGE[i])
    out = smooth(seg(t, 11.35, 12.0))
    board = (1 - out) * clamp((beat_f(b) + 2.5) / 3)
    flank(c, b, alpha=0.7 * (1 - out), head=eo(clamp((beat_f(b) + 2) / 16), 2))
    work_plate(c, L, written=(eio(clamp(t / 6.0)), eio(clamp(t / 5.5))),
               alpha=mix(1.0, 0.13, eo(clamp(beat_f(b) / 10), 2.4)) * (1 - out))
    # ---- who is connected to whom
    if cur == 0:
        for j, (a_, b_) in enumerate(LINKS):
            path = th.arc_to(NODE[a_], NODE[b_], bend=0.07 * (1 if j % 2 else -1), n=80)
            th.ribbon(c, path, width=5, lines=3, twist=1.5, t=-f * 0.2 + j, alpha=0.5 * board,
                      colors=[TINT[a_], TINT[b_]], stroke=1.5, taper=0.05)
            u = (t * 1.7 + j * 0.37) % 1.0
            q = th.point(path, u if j % 2 else 1 - u)
            th.spark(c, q[0], q[1], 6, TINT[b_ if j % 2 else a_], board * math.sin(u * math.pi))
    else:
        flash = math.exp(-max(0.0, beat_f(t - STAGE[cur])) / 8.0)
        for key in so.AGENTS:
            if key not in ACTIVE[cur]:
                continue
            path = th.arc_to(NODE[key], C0, bend=0.0, n=60)
            th.ribbon(c, path, width=6 + 5 * flash, lines=4, twist=2.0, t=-f * 0.25, tail=0.14, head=0.84,
                      alpha=(0.55 + 0.4 * flash) * board, colors=[TINT[key], (200, 215, 255)],
                      stroke=1.6, taper=0.08)
            u = (t * 2.2 + so.AGENTS.index(key) * 0.3) % 1.0
            q = th.point(path, 0.14 + 0.7 * u)
            th.spark(c, q[0], q[1], 5, TINT[key], 0.8 * board * math.sin(u * math.pi))
    for i, key in enumerate(so.AGENTS):
        if cur == 0:
            pulse = math.exp(-((t - 0.5 * i) % 2.0) * 3.2)
        else:
            pulse = math.exp(-max(0.0, beat_f(t - STAGE[cur])) / 10.0) if key in ACTIVE[cur] else 0.0
        _node(c, key, 1.0 if key in ACTIVE[cur] else 0.0, pulse, board)
    # ---- debate and review: two plans, then one
    if t < 5.6:
        tug = 26 * math.sin(t * math.pi * 2.0) * (t < 3.0)
        fa = 1 - smooth(seg(t, 3.0, 3.35))
        chip(c, L["plan_a"], 38 * k, C0[0] - 110 + tug - 120 * (1 - fa), C0[1] - 54, color=GREY,
             bg=(28, 28, 32), edge=(150, 150, 160), alpha=fa * board, align=1.0 if t < 3 else 1.0)
        won = smooth(seg(t, 3.0, 3.4))
        up = smooth(seg(t, 5.0, 5.5))
        by = mix(mix(C0[1] + 54, C0[1], won), 498, up)
        bx = mix(C0[0] + 110 + tug, C0[0], won)
        if won < 0.5:
            chip(c, L["plan_b"], 38 * k, bx, by, color=GREY, bg=(28, 28, 32), edge=(150, 150, 160),
                 alpha=board, align=mix(0.0, 0.5, won * 2))
        else:
            pr = settle(clamp(beat_f(t - 3.2) / 12))
            glow(c, bx, by, 240 * (1 - up), (120, 130, 255), 0.3 * (1 - smooth(seg(t, 3.2, 4.2))) * board)
            chip(c, L["decided"], mix(46, 34, up) * k, bx, by, color=WHITE, bg=(24, 30, 60),
                 edge=(127, 123, 255), alpha=board, scale=0.9 + 0.1 * pr)
    elif t < 11.2:
        chip(c, L["decided"], 34 * k, C0[0], 498, color=WHITE, bg=(24, 30, 60), edge=(127, 123, 255),
             alpha=board * (1 - smooth(seg(t, 10.9, 11.2))))
    # ---- build, test, accept: twelve pieces of work
    fold = smooth(seg(t, 11.0, 11.8))
    if t >= 5.0:
        for n in range(12):
            g = eo(clamp(beat_f(t - 5.0 - 0.25 * n) / 9), 3.4) if t >= 5.0 + 0.25 * n else 0.0
            if g <= 0:
                continue
            x, y = _tile(n)
            x, y = mix(x, W / 2, fold), mix(y, 590, fold)
            order = (n % 4) + (n // 4)
            ok = eo(clamp(beat_f(t - 8.0 - 0.3 * order) / 7), 3.0) if t >= 8.0 + 0.3 * order else 0.0
            s = (0.6 + 0.4 * g) * (1 - fold)
            a = clamp(g * 2) * board * (1 - fold)
            box = rrect(x - TW / 2 * s, y - THT / 2 * s, x + TW / 2 * s, y + THT / 2 * s, 12 * s)
            c.drawRRect(box, fill(lerp_rgb((44, 48, 62), (14, 44, 46), ok), a))
            c.drawRRect(box, stroke(lerp_rgb((255, 255, 255), TEAL, ok), 1.5, mix(0.14, 0.85, ok) * a))
            if ok < 0.5:
                for j, wd in enumerate((0.52, 0.34)):
                    c.drawRRect(rrect(x - TW * 0.32 * s, y + (-9 + 14 * j) * s, x + TW * (wd - 0.32) * s,
                                      y + (-3 + 14 * j) * s, 3), fill((110, 116, 138), a * (1 - ok * 2)))
            else:
                tick = skia.Path()
                tick.moveTo(x - 13 * s, y + 1 * s)
                tick.lineTo(x - 4 * s, y + 10 * s)
                tick.lineTo(x + 14 * s, y - 10 * s)
                pen = stroke((96, 236, 214), 4.0 * s, a * (ok * 2 - 1))
                pen.setStrokeCap(skia.Paint.kRound_Cap)
                pen.setStrokeJoin(skia.Paint.kRound_Join)
                c.drawPath(tick, pen)
        if 8.0 <= t < 10.7:
            passed = int(clamp((t - 8.0) / 1.7) * 12 + 0.001)
            chip(c, L["tests"].format(passed), 36 * k, C0[0], 856, color=(96, 236, 214), bg=(14, 44, 46),
                 edge=TEAL, alpha=board * clamp((t - 8.0) * 6) * (1 - smooth(seg(t, 10.45, 10.7))))
        if t >= 10.0 and fold < 0.999:
            u = eo(clamp(beat_f(t - 10.0) / 16), 2.2)
            hw, hh = (2 * (TW + GAP) + 26) * (1 - fold), (1.5 * (THT + GAP) + 22) * (1 - fold)
            cx, cy = W / 2, mix(C0[1], 590, fold)
            ring = skia.Path()
            ring.addRRect(rrect(cx - hw, cy - hh, cx + hw, cy + hh, 26 * (1 - fold)))
            length = skia.PathMeasure(ring, False).getLength()
            if u > 1e-4 and length > 1e-2:
                pen = stroke(WHITE, 3.2, board * (1 - fold))
                pen.setShader(accent_shader(cx - hw, cx + hw))
                pen.setAlphaf(clamp(board * (1 - fold)))
                ef = skia.DashPathEffect.Make([max(1e-3, length * u), max(1e-3, length)], 0)
                if ef is not None:
                    pen.setPathEffect(ef)
                c.drawPath(ring, pen)
            pr, pa = pop(t, 10.75, 10)
            if pa > 0:
                chip(c, L["accepted"], 42 * k, C0[0], 856 + (1 - pr) * 12, color=WHITE, bg=(24, 30, 60),
                     edge=(127, 123, 255), alpha=pa * board * (1 - fold))
    if fold > 0:      # everything that was built comes down to the number that was signed
        tt = text("1,248", 230.0)
        il, _, ir, _ = tt.ink
        glow(c, W / 2, 590, 420 * (1 - fold) + 20, (120, 130, 255), 0.3 * fold * (1 - fold) * 4)
        draw_text(c, "1,248", 230.0, W / 2, 590, weight=600, scale=0.3 + 0.7 * eo(fold, 2.6),
                  shader=accent_shader(il, ir), alpha=clamp(fold * 2.5))
    _capsules(c, L, t, board)
    if title is not None:
        Headline(L[title], 78 * k, 116, accent=1).draw(c, b, alpha=1 - out)
    elif t < 7.98:
        Headline(L["agents"], 78 * k, 116, accent=1).draw(c, b, accent_at=1.0)
    else:
        Headline(L["agents_b"], 78 * k, 116, accent=1).draw(c, max(0.0, b - 8.0), alpha=1 - out)
