"""Work: four agents run a whole team's process on their own.

One staged window in the redesigned app's print grammar, shot as a wide view and a series of
hard-cut close views: the split panes (paper gutters between them, a badge and a host chip on
each), the bulletin board, the two build lanes, the test run. The day theme is the local Mac;
the night theme is the same work carried on by the private cloud.

Staged reconstruction, not a capture: the shipping app splits up to three panes, the film
shows four agents in a two-by-two grid.
"""
import math

import skia

import fragments as fr
import mark
import nature as na
import sources as so
import ui
from core import (DAY, H, MONO, NIGHT, PAPER, SEAL, T1, T2, T3, T4, W, Headline, beat_f, clamp,
                  draw_text, eo, fill, fit_size, land, mix, pop, rect, rrect, settle, stroke,
                  text_w, warp)

K = 2.0                                   # px per point in the wide view
EVE_HOUR = 23.0 + 47.0 / 60.0             # 23:47, the evening the lid comes down
NIGHT_FROM, NIGHT_TO = 24.2, 29.6         # 00:12 to 05:36: the night the private cloud works through
G = ui.GUTTER * K
RAIL_W = 288.0
MAIN_L = RAIL_W + G
STEPS = (MAIN_L + 22.0, 104.0, MAIN_L + 22.0 + 286.0, 1056.0)
DECK = (STEPS[2] + 14.0, 104.0, 1898.0, 1056.0)
STAGE_AT = [0.0, 3.0, 4.5, 8.0]           # debate, review, build, test (local beats)
CUT_AT = 9.5                              # where the lid comes down
TESTS = 12


def ground(c, th):
    p = th["paper"]
    c.clear(0xFF000000 | (p[0] << 16) | (p[1] << 8) | p[2])


def panes():
    """The four pane rectangles: Codex, Claude, Gemini, DeepSeek."""
    l, t, r, b = DECK
    w, h = (r - l - G) / 2, (b - t - G) / 2
    return {a: (l + (i % 2) * (w + G), t + (i // 2) * (h + G), l + (i % 2) * (w + G) + w,
                t + (i // 2) * (h + G) + h) for i, a in enumerate(so.AGENTS)}


# ---------------------------------------------------------------- chrome
def rail(c, th, L, alpha=1.0):
    c.drawRect(rect(0, 0, RAIL_W, H), fill(th["rail"], alpha))
    c.drawRect(rect(RAIL_W, 0, MAIN_L, H), fill(th["gutter"], alpha))
    mark.draw_mark(c, 28, 44, 58, alpha)
    draw_text(c, L["brand"], 38, 100, 74, weight=640, color=th["ink"], alpha=alpha, align=0, tracking=-0.01)
    ui.surface(c, th, 24, 136, RAIL_W - 24, 196, fill_="field", radius=7 * K, lw=ui.RULE * K, alpha=alpha)
    ui.glyph(c, "search", 54, 166, 26, th["secondary"], alpha)
    draw_text(c, L["search"], 24, 78, 166, weight=500, color=th["secondary"], alpha=alpha, align=0)
    ui.tag(c, th, "⌘ K", RAIL_W - 36, 166, size=18, alpha=alpha, align=1.0, radius=6)
    icons = ("sparkles", "layers", "grid", "terminal")
    for i, (name, icon) in enumerate(zip(L["nav"], icons)):
        y = 250 + i * 66
        on = i == 3
        if on:
            c.drawRRect(rrect(24, y - 30, RAIL_W - 24, y + 30, 7 * K), fill(th["action"], alpha))
        ink = th["on_action"] if on else th["ink"]
        ui.glyph(c, icon, 56, y, 28, th["on_action"] if on else th["secondary"], alpha)
        draw_text(c, name, 26, 88, y, weight=620 if on else 500, color=ink, alpha=alpha, align=0)
    c.drawRect(rect(36, 500, RAIL_W - 36, 502), fill(th["outline"], 0.65 * alpha))
    draw_text(c, L["recent"], 20, 38, 540, weight=500, color=th["secondary"], alpha=alpha, align=0)
    for j, s in enumerate((L["chat_a"], L["chat_b"])):
        y = 590 + j * 50
        ui.glyph(c, "terminal" if j == 0 else "wave", 50, y, 22, th["secondary"], alpha)
        size = fit_size(s, 21, 170, 500)
        draw_text(c, s, size, 72, y, weight=500, color=th["ink"], alpha=alpha, align=0)
        if j == 0:
            c.drawRect(rect(RAIL_W - 46, y - 6, RAIL_W - 34, y + 6), fill(th["lake"], alpha))
    ini, name, sub = L["account"]
    ui.surface(c, th, 24, 960, RAIL_W - 24, 1056, fill_="field", radius=8 * K, lw=ui.RULE * K, alpha=alpha)
    c.drawRRect(rrect(40, 978, 100, 1038, 12), fill(T4, alpha))
    draw_text(c, ini, 28, 70, 1008, weight=620, color=PAPER, alpha=alpha)
    draw_text(c, name, 24, 116, 994, weight=620, color=th["ink"], alpha=alpha, align=0)
    draw_text(c, sub, 19, 116, 1026, weight=450, color=th["secondary"], alpha=alpha, align=0)


def titlebar(c, th, L, alpha=1.0, remote=False, clock=None):
    draw_text(c, "Work", 40, MAIN_L + 30, 54, weight=640, color=th["ink"], alpha=alpha, align=0)
    x = MAIN_L + 150
    ui.glyph(c, "people", x + 16, 54, 30, th["secondary"], alpha)
    draw_text(c, L["group"], 26, x + 40, 54, weight=560, color=th["ink"], alpha=alpha, align=0)
    x += 40 + text_w(L["group"], 26, 560) + 26
    ui.tag(c, th, "4", x, 54, size=20, alpha=alpha, radius=6, fill_="selected", color="ink", weight=600)
    bx = ui.pill(c, th, L["record"], 1898, 54, h=30 * K, pad=11 * K, size=12.5 * K, alpha=alpha, align=1.0,
                 icon="steps", radius=ui.SMALL * K)
    bx = ui.pill(c, th, L["board"], bx[0] - 14, 54, h=30 * K, pad=11 * K, size=12.5 * K, alpha=alpha, align=1.0,
                 icon="board", radius=ui.SMALL * K)
    name = L["host_remote"] if remote else L["host_local"]
    w = text_w(name, 23, 600) + 40
    ui.host_chip(c, th, name, bx[0] - 30 - w, 54, remote=remote, size=23, alpha=alpha,
                 color="lake" if remote else "secondary")
    if clock:
        draw_text(c, clock, 22, bx[0] - 60 - w, 55, weight=400, color=th["caption"], alpha=alpha, align=1,
                  font=MONO)


def steps(c, th, L, stage, run=0.0, alpha=1.0, done_all=False, hour=EVE_HOUR, clock=None):
    """The run log: five steps, each done, running or waiting."""
    l, t, r, b = STEPS
    ui.surface(c, th, l, t, r, b, fill_="field", radius=ui.RADIUS * K, lw=ui.RULE * K, alpha=alpha)
    ui.register(c, l + 22, t + 22, scale=K, alpha=alpha)
    ui.glyph(c, "steps", l + 38, t + 76, 30, th["accent"], alpha)
    draw_text(c, L["record"], 27, l + 64, t + 76, weight=620, color=th["ink"], alpha=alpha, align=0)
    for i, name in enumerate(L["steps"]):
        y0 = t + 118 + i * 124
        state = 2 if (done_all or i < stage) else 1 if i == stage else 0
        ui.surface(c, th, l + 14, y0, r - 14, y0 + 112, fill_="selected" if state == 1 else "surface",
                   radius=8 * K, lw=ui.RULE * K, alpha=alpha)
        cy = y0 + 56
        if state == 2:
            ui.check_disc(c, th, l + 50, cy, 17, alpha=alpha)
        elif state == 1:
            ui.pending_ring(c, th, l + 50, cy, 17, alpha=alpha, progress=0.12 + 0.88 * clamp(run))
        else:
            ui.pending_ring(c, th, l + 50, cy, 17, alpha=alpha * 0.8)
        size = fit_size(name, 28, 178, 620)
        draw_text(c, name, size, l + 82, cy - 16, weight=620, color=th["ink"], alpha=alpha * (1.0 if state else 0.62),
                  align=0)
        word = (L["st_done"], L["st_run"], L["st_wait"])[2 - state]
        draw_text(c, word, 20, l + 82, cy + 22, weight=500,
                  color=th["jade"] if state == 2 else th["lake"] if state == 1 else th["caption"], alpha=alpha,
                  align=0)
    # the hour, as the review header draws it
    y0 = t + 118 + 5 * 124 + 4
    na.sky(c, l + 14, y0, r - l - 28, b - y0 - 52, hour, th, alpha=alpha, edge=0.06)
    if clock:
        draw_text(c, clock, 21, (l + r) / 2, b - 26, weight=500, color=th["secondary"], alpha=alpha, font=MONO)


def pane_frame(c, th, L, agent, box, *, focused=False, remote=False, alpha=1.0, title=None):
    l, t, r, b = box
    c.drawRRect(rrect(l, t, r, b, 8 * K), fill(th["field"], alpha))
    c.save()
    c.clipRRect(rrect(l, t, r, b, 8 * K), True)
    c.drawRect(rect(l, t, r, t + 54), fill(th["selected"] if focused else th["well"], alpha))
    c.restore()
    w = 1.5 * K if focused else ui.RULE * K
    c.drawRRect(rrect(l + w / 2, t + w / 2, r - w / 2, b - w / 2, 8 * K - w / 2),
                stroke(th["accent"] if focused else th["rule"], w, alpha))
    so.badge(c, th, agent, l + 37, t + 27, 42, alpha)
    draw_text(c, so.AGENT_NAME[agent], 25, l + 68, t + 27, weight=640, color=th["ink"], alpha=alpha, align=0)
    name = L["host_remote"] if remote else L["host_local"]
    size = 19
    wn = text_w(name, size, 600) + size * 1.55
    ui.host_chip(c, th, name, r - 22 - wn, t + 27, remote=remote, size=size, alpha=alpha,
                 color="lake" if remote else "secondary")


def dispatched(c, th, L, box, p, alpha=1.0):
    """The first thing in every pane: the brief the product sent, with its context."""
    l, t, r, b = box
    pr, pa = pop(p, 0.0, 9)
    if pa <= 0:
        return
    s = L["sent"]
    x1 = r - 26
    w = text_w(s, 19, 520)
    ui.glyph(c, "sparkles", x1 - w - 18, t + 82, 20, th["accent"], pa * alpha)
    draw_text(c, s, 19, x1, t + 82, weight=520, color=th["accent"], alpha=pa * alpha, align=1)
    ui.bubble(c, th, L["brief"], x1, t + 128, size=25, alpha=pa * alpha, from_app=True, pad=(22.0, 16.0),
              scale=0.9 + 0.1 * pr)


def reply(c, th, L, agent, box, title, body, p, alpha=1.0, big=1.0):
    l, t, r, b = box
    pr, pa = pop(p, 0.0, 9)
    if pa <= 0:
        return
    a = pa * alpha
    y = t + 216
    so.badge(c, th, agent, l + 50, y, 56, a)
    draw_text(c, so.AGENT_NAME[agent], 23, l + 92, y - 12, weight=640, color=th["ink"], alpha=a, align=0)
    size = fit_size(title, 44 * big, r - l - 120, 640)
    draw_text(c, title, size, l + 92, y + 44 + (1 - pr) * 10, weight=640, color=th["ink"], alpha=a, align=0)
    size = fit_size(body, 27 * big, r - l - 120, 480)
    draw_text(c, body, size, l + 92, y + 100 + (1 - pr) * 10, weight=480, color=th["secondary"], alpha=a, align=0)


# ---------------------------------------------------------------- the wide view
def wide(c, L, b, *, th=DAY, stage=0, run=0.0, remote=False, clock=None, focus=None, hour=EVE_HOUR,
         content=None, done_all=False, chrome=1.0, lines=None):
    """Rail, title bar, run log and the four panes. content(agent, box) draws what a pane
    shows below its dispatch bubble; lines overrides what each agent says."""
    ground(c, th)
    rail(c, th, L, chrome)
    titlebar(c, th, L, chrome, remote=remote, clock=None)
    steps(c, th, L, stage, run=run, alpha=chrome, done_all=done_all, hour=hour, clock=clock)
    l, t, r, bt = DECK
    c.drawRRect(rrect(l - G / 2, t - G / 2, r + G / 2, bt + G / 2, 8 * K + G / 2), fill(th["gutter"]))
    for i, (agent, box) in enumerate(panes().items()):
        pane_frame(c, th, L, agent, box, focused=agent == focus, remote=remote)
        dispatched(c, th, L, box, b - 0.06 * i)
        if content:
            content(agent, box)
        else:
            say = (lines or L["say"])[agent]
            reply(c, th, L, agent, box, say[0], say[1], b - 0.25 - 0.2 * i)


def crop(c, box, margin=0.06, top=0.0):
    """Punch in on a rectangle of the window, keeping its aspect inside the frame."""
    l, t, r, b = box
    k = min(W * (1 - 2 * margin) / (r - l), (H - top) * (1 - 2 * margin) / (b - t))
    c.translate(W / 2, top + (H - top) / 2)
    c.scale(k, k)
    c.translate(-(l + r) / 2, -(t + b) / 2)
    return k


def s_work(c, b, L, th=DAY, remote=False):
    """Everyone has the brief. The debate starts."""
    wide(c, L, b, th=th, stage=0, run=b / 3.0, remote=remote, clock=L["eve"], focus="codex")


def s_voice(c, b, L, agent="codex", off=0.0, th=DAY, remote=False):
    """Half a beat on one agent's position."""
    f = beat_f(b)
    kk = 1 + 0.035 * (1 - eo(clamp((f + 1) / 7), 3))
    ground(c, th)
    box = panes()[agent]
    c.save()
    c.translate(W / 2, H / 2)
    c.scale(kk, kk)
    c.translate(-W / 2, -H / 2)
    bl, bt_, br, bb = box
    crop(c, (bl, bt_, br, bt_ + (br - bl) * 0.52), margin=0.045)
    for a_, bx in panes().items():
        al = 1.0 if a_ == agent else 0.28
        pane_frame(c, th, L, a_, bx, focused=a_ == agent, remote=remote, alpha=al)
        dispatched(c, th, L, bx, 4.0, alpha=al)
        say = L["say"][a_]
        reply(c, th, L, a_, bx, say[0], say[1], (b + 0.12) if a_ == agent else 4.0, alpha=al)
    c.restore()


# ---------------------------------------------------------------- the bulletin board
BOARD = (330.0, 150.0, 1590.0, 930.0)


def s_board(c, b, L, th=DAY, remote=False):
    """Cross-review on the shared board: each plan checked by someone who did not write it."""
    ground(c, th)
    k = L["k"]
    sc, al = land(b, nframes=8, amount=0.03)
    l, t, r, bt = BOARD
    c.save()
    c.translate(W / 2, H / 2)
    c.scale(sc * 1.0, sc * 1.0)
    c.translate(-W / 2, -H / 2)
    ui.surface(c, th, l, t, r, bt, radius=ui.PANE * 2.4, lw=ui.RULE * 2.4, alpha=al)
    ui.register(c, l + 48, t + 42, scale=2.4, alpha=al)
    c.drawRRect(rrect(l + 48, t + 78, l + 124, t + 154, ui.SMALL * 2.4), fill(th["selected"], al))
    ui.glyph(c, "board", l + 86, t + 116, 48, th["accent"], al)
    draw_text(c, f"{L['board']} · {L['review_title']}", 46 * k, l + 148, t + 116, weight=640, color=th["ink"],
              alpha=al, align=0)
    n = int(clamp((b - 0.25) * 4 + 1e-6, 0, 4)) if b >= 0.25 else 0
    s = L["review_n"].format(n)
    draw_text(c, s, 40, r - 52, t + 116, weight=620, color=th["jade"] if n == 4 else th["secondary"], alpha=al,
              align=1, font=None)
    c.drawRect(rect(l + 48, t + 184, r - 48, t + 184 + 2), fill(th["rule"], al))
    order = ["codex", "claude", "gemini", "deepseek"]
    checks = ["claude", "codex", "deepseek", "gemini"]
    for i, (agent, by) in enumerate(zip(order, checks)):
        y = t + 262 + i * 126
        ui.surface(c, th, l + 40, y - 52, r - 40, y + 52, fill_="field", radius=8 * 2.4, lw=ui.RULE * 2.4, alpha=al)
        so.badge(c, th, agent, l + 98, y, 62, al)
        say = L["say"][agent]
        draw_text(c, so.AGENT_NAME[agent], 30, l + 146, y - 17, weight=640, color=th["ink"], alpha=al, align=0)
        size = fit_size(say[0] + " · " + say[1], 26, 560, 480)
        draw_text(c, say[0] + " · " + say[1], size, l + 146, y + 22, weight=480, color=th["secondary"], alpha=al, align=0)
        pr, pa = pop(b, 0.25 + 0.25 * i, 9)
        if pa > 0:      # the reviewer's badge crosses over and signs it
            x = mix(r + 40, r - 196, eo(pr, 3))
            so.badge(c, th, by, x, y, 58, pa * al)
            ui.check_disc(c, th, r - 112, y, 26, alpha=pa * al, k=settle(pr))
    pr, pa = pop(b, 1.25, 9)
    if pa > 0:
        draw_text(c, L["review_note"], 28, W / 2, bt - 44 + (1 - pr) * 8, weight=520, color=th["secondary"],
                  alpha=pa * al)
    c.restore()


# ---------------------------------------------------------------- the two build lanes
LANE_A = (64.0, 120.0, 954.0, 1010.0)
LANE_B = (954.0 + ui.GUTTER * 2.4, 120.0, 1856.0, 1010.0)


def lane(c, th, L, which, box, p, alpha=1.0, remote=False, focused=False, done=False):
    """One demo being built: who builds it, the screen assembling, how far along it is."""
    l, t, r, b = box
    KK = 2.4
    ui.surface(c, th, l, t, r, b, fill_="field", radius=ui.PANE * KK, lw=ui.RULE * KK, alpha=alpha, focused=focused)
    ui.register(c, l + 44, t + 38, scale=KK, alpha=alpha)
    pair = ("codex", "deepseek") if which == "a" else ("claude", "gemini")
    for j, ag in enumerate(pair):
        so.badge(c, th, ag, l + 72 + j * 62, t + 116, 56, alpha)
    title = L["lane_a"] if which == "a" else L["lane_b"]
    size = fit_size(title, 40 * L["k"], r - l - 240, 640)
    draw_text(c, title, size, l + 180, t + 116, weight=640, color=th["ink"], alpha=alpha, align=0)
    night = th["name"] == "night"
    pw, ph = 300.0, 560.0
    px, py = l + 64, t + 196
    kw = dict(a=alpha, build=p, paper=th["surface"], edge=th["rule"], ink=th["ink"] if not night else T1,
              soft=th["selected"], mid=T2 if not night else T3, accent=T3 if not night else T2)
    if which == "a":
        fr.phone_old(c, px, py, pw, ph, rows=4, summary=True, **kw)
    else:
        fr.phone_new(c, px, py, pw, ph, **kw)
    x = px + pw + 70
    pct = int(round(clamp(p) * 100))
    draw_text(c, f"{pct}%", 132, x, t + 330, weight=560, color=th["ink"], alpha=alpha, align=0, font=MONO,
              tracking=-0.03)
    ui.progress_bar(c, th, x, t + 440, r - x - 64, clamp(p), h=14, alpha=alpha)
    word = L["st_done"] if done or p >= 1 else L["building"]
    if done or p >= 1:
        ui.check_disc(c, th, x + 20, t + 514, 20, alpha=alpha)
    else:
        ui.pending_ring(c, th, x + 20, t + 514, 20, alpha=alpha, progress=clamp(p))
    draw_text(c, word, 34, x + 56, t + 514, weight=560, color=th["jade"] if (done or p >= 1) else th["lake"],
              alpha=alpha, align=0)
    name = L["host_remote"] if remote else L["host_local"]
    ui.host_chip(c, th, name, x, t + 600, remote=remote, size=24, alpha=alpha,
                 color="lake" if remote else "secondary")


def build_p(b, which):
    """How far each lane is b beats into the build."""
    return clamp((b + (0.0 if which == "a" else -0.18)) / 3.3) ** 0.85


def s_build(c, b, L, off=0.0, view="both", th=DAY, remote=False):
    """Two demos at once. off: beats of build already done when this cut begins."""
    ground(c, th)
    t = b + off
    f = beat_f(b)
    kk = 1 + 0.03 * (1 - eo(clamp((f + 1) / 7), 3))
    c.save()
    c.translate(W / 2, H / 2)
    c.scale(kk, kk)
    c.translate(-W / 2, -H / 2)
    if view != "both":
        bx = LANE_A if view == "a" else LANE_B
        crop(c, (bx[0], bx[1], bx[2], bx[1] + (bx[2] - bx[0]) * 0.60), margin=0.06)
    else:
        c.drawRect(rect(LANE_A[2], LANE_A[1] + 20, LANE_B[0], LANE_A[3] - 20), fill(th["gutter"]))
    lane(c, th, L, "a", LANE_A, build_p(t, "a"), remote=remote, focused=view == "a",
         alpha=1.0 if view != "b" else 0.25)
    lane(c, th, L, "b", LANE_B, build_p(t, "b"), remote=remote, focused=view == "b",
         alpha=1.0 if view != "a" else 0.25)
    c.restore()


# ---------------------------------------------------------------- the test run
RUN = (190.0, 236.0, 1730.0, 1000.0)


def tests_done(t):
    """How many tests have passed t beats into the run (one every quarter beat)."""
    return int(clamp(math.floor(t * 4 + 1e-6) + 1, 0, TESTS)) if t >= 0 else 0


def run_card(c, th, L, n, *, alpha=1.0, remote=False, clock=None, kick=0.0, all_ok=0.0, box=RUN):
    """The test run: twelve checks in two rows, a count, and a scale with the seal on it."""
    l, t, r, b = box
    KK = 2.4
    ui.surface(c, th, l, t, r, b, radius=ui.PANE * KK, lw=ui.RULE * KK, alpha=alpha)
    ui.register(c, l + 48, t + 42, scale=KK, alpha=alpha)
    c.drawRRect(rrect(l + 48, t + 76, l + 124, t + 152, ui.SMALL * KK), fill(th["selected"], alpha))
    ui.glyph(c, "terminal", l + 86, t + 114, 48, th["accent"], alpha)
    draw_text(c, L["tests"], 46 * L["k"], l + 148, t + 114, weight=640, color=th["ink"], alpha=alpha, align=0)
    name = L["host_remote"] if remote else L["host_local"]
    wn = text_w(name, 27, 600) + 27 * 1.55
    ui.host_chip(c, th, name, r - 52 - wn, t + 114, remote=remote, size=27, alpha=alpha,
                 color="lake" if remote else "secondary")
    if clock:
        draw_text(c, clock, 24, r - 52 - wn - 28, t + 115, weight=400, color=th["caption"], alpha=alpha, align=1,
                  font=MONO)
    c.drawRect(rect(l + 48, t + 182, r - 48, t + 184), fill(th["rule"], alpha))
    # the count
    s = L["tests_n"].format(n)
    draw_text(c, s, 168, l + 52, t + 320, weight=560, color=th["ink"], alpha=alpha, align=0, font=MONO,
              tracking=-0.03, scale=1 + 0.05 * kick)
    if all_ok > 0:
        x = l + 60 + text_w(s, 168, 560, -0.03, MONO)
        ui.check_disc(c, th, x + 70, t + 318, 34, alpha=alpha * all_ok, k=settle(all_ok))
        draw_text(c, L["passed"], 40 * L["k"], x + 124, t + 318, weight=600, color=th["jade"], alpha=alpha * all_ok,
                  align=0)
    # twelve checks: Demo A above, Demo B below
    gx, gy = l + 52, t + 424
    cw, ch, gap = (r - l - 104 - 190 - 5 * 14) / 6, 78.0, 14.0
    for row, lab in enumerate(("Demo A", "Demo B")):
        y = gy + row * (ch + gap)
        draw_text(c, lab, 28, gx, y + ch / 2, weight=600, color=th["secondary"], alpha=alpha, align=0)
        for q in range(6):
            i = q * 2 + row                 # they alternate between the two demos
            x = gx + 190 + q * (cw + gap)
            ok = i < n
            new = i == n - 1
            rgb = th["ramp"][2] if ok else th["well"]
            c.drawRRect(rrect(x, y, x + cw, y + ch, ui.SMALL * KK), fill(rgb, alpha))
            if ok:
                s_ = 18 * (1 + 0.35 * kick * new)
                p = skia.Path()
                p.moveTo(x + cw / 2 - s_ * 0.95, y + ch / 2 + s_ * 0.05)
                p.lineTo(x + cw / 2 - s_ * 0.28, y + ch / 2 + s_ * 0.68)
                p.lineTo(x + cw / 2 + s_, y + ch / 2 - s_ * 0.66)
                c.drawPath(p, stroke(th["surface"] if th["name"] == "day" else th["paper"], 6.0, alpha, cap="round"))
            else:
                c.drawRRect(rrect(x + 1.2, y + 1.2, x + cw - 1.2, y + ch - 1.2, ui.SMALL * KK - 1.2),
                            stroke(th["rule"], 2.4, alpha))
    # the scale: how far the whole run is, with the seal marking the place
    y = b - 62
    x0, x1 = l + 52, r - 52
    c.drawRect(rect(x0, y, x1, y + 3), fill(th["outline"], alpha))
    for i in range(TESTS + 1):
        x = x0 + (x1 - x0) * i / TESTS
        hh = 22 if i % 6 == 0 else 13
        c.drawRect(rect(x - 1.5, y - hh, x + 1.5, y + 3), fill(th["ink"] if i <= n else th["outline"], alpha))
    xm = x0 + (x1 - x0) * n / TESTS
    c.drawRect(rect(x0, y, xm, y + 3), fill(th["ink"], alpha))
    s_ = 15 * (1 + 0.4 * kick)
    c.drawRect(rect(xm - s_, y - 44 - s_, xm + s_, y - 44 + s_), fill(SEAL, alpha))
    c.drawRect(rect(xm - 2, y - 32, xm + 2, y + 3), fill(SEAL, alpha))


def s_test(c, b, L, off=0.0, th=DAY, remote=False, clock=None, first=0, caption=None, cap_b=0.0,
           land_amt=0.025, at=None):
    """Twelve tests, one every quarter beat. first: how many had passed before this cut.
    at: the beat this shot is cut in on, so every pass lands on the frame of its tick."""
    ground(c, th)
    t = (b if at is None else warp(b, at, [0.25 * i for i in range(TESTS + 2)])) + off
    n = min(TESTS, first + tests_done(t))
    since = beat_f(t - math.floor(t * 4 + 1e-6) / 4.0) if n < TESTS or t * 4 < TESTS - first + 1 else 99.0
    kick = (1 - eo(clamp((since + 1) / 7), 3)) if tests_done(t) > 0 else 0.0
    sc, al = land(b, nframes=8, amount=land_amt)
    if land_amt == 0:
        al = 1.0
    c.save()
    c.translate(W / 2, H / 2 + 60)
    c.scale(sc, sc)
    c.translate(-W / 2, -(H / 2 + 60))
    done_at = (TESTS - first - 1) / 4.0
    run_card(c, th, L, n, alpha=al, remote=remote, clock=clock or L["eve"], kick=kick,
             all_ok=eo(clamp(beat_f(t - done_at - 0.25) / 9), 3) if n >= TESTS and t >= done_at + 0.25 else 0.0)
    c.restore()
    if caption:
        Headline(L[caption], 92 * L["k"], 142, color=th["ink"]).draw(c, b - cap_b)
    else:                          # no line over it: the window's own header stays
        x = RUN[0] + 8
        ui.glyph(c, "terminal", x + 22, 150, 44, th["accent"], al)
        draw_text(c, "Work", 44, x + 58, 150, weight=640, color=th["ink"], alpha=al, align=0)
        x += 58 + text_w("Work", 44, 640) + 28
        draw_text(c, L["group"], 30, x, 152, weight=520, color=th["secondary"], alpha=al, align=0)
        s_ = L["steps"][3] + " · " + L["st_run"]
        ui.tag(c, th, s_, RUN[2] - 8, 150, size=26, alpha=al, align=1.0, radius=ui.SMALL * 2.4, pad=16, h=50,
               fill_="selected", color="ink", weight=560)


# ---------------------------------------------------------------- acceptance and hand-over
ACC = (270.0, 250.0, 1650.0, 930.0)


def s_accept(c, b, L, th=NIGHT, remote=True, caption=None, cap_b=0.0, clock=None, step=1.0):
    """Independent acceptance: each demo signed off by agents that did not build it."""
    ground(c, th)
    k = L["k"]
    sc, al = land(b, nframes=8, amount=0.025)
    l, t, r, bt = ACC
    KK = 2.4
    ui.surface(c, th, l, t, r, bt, radius=ui.PANE * KK, lw=ui.RULE * KK, alpha=al)
    ui.register(c, l + 48, t + 42, scale=KK, alpha=al)
    c.drawRRect(rrect(l + 48, t + 76, l + 124, t + 152, ui.SMALL * KK), fill(th["selected"], al))
    ui.glyph(c, "shield", l + 86, t + 114, 48, th["accent"], al)
    draw_text(c, L["accept"], 46 * k, l + 148, t + 114, weight=640, color=th["ink"], alpha=al, align=0)
    name = L["host_remote"] if remote else L["host_local"]
    wn = text_w(name, 27, 600) + 27 * 1.55
    ui.host_chip(c, th, name, r - 52 - wn, t + 114, remote=remote, size=27, alpha=al,
                 color="lake" if remote else "secondary")
    if clock:
        draw_text(c, clock, 24, r - 52 - wn - 28, t + 115, weight=400, color=th["caption"], alpha=al, align=1,
                  font=MONO)
    c.drawRect(rect(l + 48, t + 182, r - 48, t + 184), fill(th["rule"], al))
    rows = (("a", L["accept_a"], ("claude", "gemini")), ("b", L["accept_b"], ("codex", "deepseek")))
    for i, (which, s, by) in enumerate(rows):
        y = t + 300 + i * 190
        pr, pa = pop(b, i * step, 10)
        ui.surface(c, th, l + 40, y - 78, r - 40, y + 78, fill_="field", radius=8 * KK, lw=ui.RULE * KK, alpha=al)
        night = th["name"] == "night"
        kw = dict(a=al, paper=th["surface"], edge=th["rule"], ink=th["ink"] if not night else T1,
                  soft=th["selected"], mid=T2 if not night else T3, accent=T3 if not night else T2)
        if which == "a":
            fr.phone_old(c, l + 76, y - 62, 66, 124, rows=4, summary=True, **kw)
        else:
            fr.phone_new(c, l + 76, y - 62, 66, 124, **kw)
        size = fit_size(s, 46 * k, 640, 640)
        draw_text(c, s, size, l + 176, y - 16, weight=640, color=th["ink"], alpha=al * (0.45 + 0.55 * pa), align=0)
        for j, ag in enumerate(by):
            so.badge(c, th, ag, l + 200 + j * 58, y + 40, 48, al * (0.4 + 0.6 * pa))
        if pa > 0:
            ui.check_disc(c, th, r - 116, y, 38, alpha=pa * al, k=settle(pr))
    pr, pa = pop(b, 2 * step + 0.25, 10)
    if pa > 0:
        draw_text(c, L["accept_by"], 28, W / 2, bt - 50 + (1 - pr) * 8, weight=520, color=th["secondary"], alpha=pa * al)
    if caption:
        Headline(L[caption], 92 * k, 142, color=th["ink"]).draw(c, b - cap_b)


def s_ready(c, b, L, th=NIGHT, remote=True, caption=None, cap_b=0.0):
    """All five steps done, just past midnight."""
    hour = NIGHT_FROM % 24                             # the hour its clock shows
    mins = int(NIGHT_FROM * 60) % (24 * 60)
    clock = f"{L['night_day']} {mins // 60:02d}:{mins % 60:02d}"

    def content(agent, box):
        l, t, r, bt = box
        lane_ = L["demo_a"] if agent in ("codex", "deepseek") else L["demo_b"]
        pr, pa = pop(b, 0.12 * so.AGENTS.index(agent), 9)
        y = t + 232
        so.badge(c, th, agent, l + 50, y, 56, pa)
        draw_text(c, so.AGENT_NAME[agent], 23, l + 92, y - 12, weight=640, color=th["ink"], alpha=pa, align=0)
        ui.check_disc(c, th, l + 108, y + 62, 20, alpha=pa, k=settle(pr))
        draw_text(c, f"{lane_} · {L['st_done']}", 36, l + 142, y + 62, weight=640, color=th["ink"], alpha=pa, align=0)

    wide(c, L, 4.0, th=th, stage=5, remote=remote, clock=clock, hour=hour, content=content, done_all=True)
    if caption:
        l, t, r, bt = DECK
        hl = Headline(L[caption], 86 * L["k"], 0.0)
        bl, btop, br, bb = hl.bounds()
        w = br - bl
        cy = (t + bt) / 2
        ui.surface(c, th, (l + r) / 2 - w / 2 - 60, cy - 92, (l + r) / 2 + w / 2 + 60, cy + 92, fill_="surface",
                   radius=ui.PANE * K, lw=ui.RULE * K, alpha=clamp(beat_f(b - cap_b) / 4))
        Headline(L[caption], 86 * L["k"], cy, cx=(l + r) / 2, color=th["ink"]).draw(c, b - cap_b)


HAND = (270.0, 250.0, 1650.0, 990.0)


def s_handover(c, b, L, th=NIGHT, caption=None, cap_b=0.0, span=4.0):
    """Both demos are ready on the private cloud while the night runs out."""
    ground(c, th)
    k = L["k"]
    sc, al = land(b, nframes=8, amount=0.025)
    u = clamp(b / span)
    hour = mix(NIGHT_FROM, NIGHT_TO, eo(u, 1.25))      # the whole night in four beats
    turn = 0.06 * (hour - NIGHT_FROM)                  # the stars go over with the moon
    mins = int(hour * 60) % (24 * 60)
    clock = f"{L['night_day']} {mins // 60:02d}:{mins % 60:02d}"
    hour = hour % 24
    l, t, r, bt = HAND
    KK = 2.4
    ui.surface(c, th, l, t, r, bt, radius=ui.PANE * KK, lw=ui.RULE * KK, alpha=al)
    ui.register(c, l + 48, t + 42, scale=KK, alpha=al)
    ui.check_disc(c, th, l + 86, t + 114, 34, alpha=al, k=settle(clamp(beat_f(b) / 10)))
    draw_text(c, L["ready"], 46 * k, l + 148, t + 114, weight=640, color=th["ink"], alpha=al, align=0)
    draw_text(c, clock, 26, r - 52, t + 115, weight=400, color=th["caption"], alpha=al, align=1, font=MONO)
    c.drawRect(rect(l + 48, t + 182, r - 48, t + 184), fill(th["rule"], al))
    na.sky(c, l + 48, t + 214, r - l - 96, 300, hour, th, alpha=al, edge=0.05, drift=b, turn=turn)
    y = bt - 118
    ui.host_chip(c, th, L["host_remote"], l + 52, y, remote=True, size=30, alpha=al, color="lake")
    x = l + 52 + 30 * 1.55 + text_w(L["host_remote"], 30, 600) + 44
    ui.glyph(c, "lock", x + 16, y, 30, th["secondary"], al)
    draw_text(c, L["cloud_keep"], 28, x + 42, y, weight=500, color=th["secondary"], alpha=al, align=0)
    for j, ag in enumerate(so.AGENTS):
        so.badge(c, th, ag, r - 78 - j * 62, y, 52, al)
    if caption:
        Headline(L[caption], 92 * k, 142, color=th["ink"]).draw(c, b - cap_b)
