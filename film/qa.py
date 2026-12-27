#!/usr/bin/env python
"""Evidence from the exported files: what was cut where, measured on the decoded streams.

For each delivered film this writes, under deliverables/qa/:

  <name>-lid-strip.jpg      every frame around the cut, the click, the first light and the return,
                            and every sixth frame across the whole lid sequence
  <name>-lid-wave.jpg       the audio envelope of the same seconds, with the picture's cuts marked
  <name>-fold-strip.jpg     the four folds, the dot and the mark coming to rest
  <name>-fold-wave.jpg      the audio envelope under them
  report.json               the measured timecodes (see keys below)

  python qa.py                 all four films
  python qa.py main zh         one of them
"""
import json
import subprocess as sp
import sys

import cv2
import numpy as np
from scipy import signal

import audio
import timeline as tl
import verify
from core import BEAT, FPS, ROOT, beat_frame

RATE = 48000
OUT = ROOT.parent / "deliverables" / "qa"
NAMES = {("main", "zh"): "qiyidian-promo-zh", ("main", "en"): "qiyidian-promo-en",
         ("social", "zh"): "qiyidian-social-15s", ("social", "en"): "qiyidian-social-15s-en"}
INK, SEAL, PAPER = (87, 54, 29), (44, 74, 220), (223, 238, 244)          # BGR


def decode_audio(path):
    raw = sp.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0", "-f", "f32le",
                           "-ar", str(RATE), "-ac", "2", "pipe:1"])
    return np.frombuffer(raw, "<f4").reshape(-1, 2).astype(np.float64)


def decode_frames(path, first, last, width=384):
    """Frames first..last-1 of the file, scaled, as BGR."""
    h = round(width * 9 / 16)
    raw = sp.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vf",
                           f"select=between(n\\,{first}\\,{last - 1}),scale={width}:{h}:flags=area", "-vsync", "0",
                           "-f", "rawvideo", "-pix_fmt", "bgr24", "pipe:1"])
    return np.frombuffer(raw, np.uint8).reshape(-1, h, width, 3)


def black_run(path, around, reach=90):
    """The run of black frames that contains frame `around`, measured on the decoded file at
    full size: (first frame, last frame, brightest 8-bit luma in the run). A frame counts as
    black when no pixel is above 2."""
    first = max(0, around - reach)
    raw = sp.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vf",
                           f"select=between(n\\,{first}\\,{around + reach})", "-vsync", "0", "-f", "rawvideo",
                           "-pix_fmt", "gray", "pipe:1"])
    peak = np.frombuffer(raw, np.uint8).reshape(-1, 1080 * 1920).max(axis=1)
    i = around - first
    if peak[i] > 2:
        return None
    a = b = i
    while a > 0 and peak[a - 1] <= 2:
        a -= 1
    while b < len(peak) - 1 and peak[b + 1] <= 2:
        b += 1
    return first + a, first + b, int(peak[a:b + 1].max())


def xcorr_ms(master, when, source_s, span=0.16, search=0.045):
    """Where a stretch of the score really sits in the master: milliseconds late (+) or early
    (-) of `when`. Normalised cross-correlation against the source recording."""
    ref = audio.track()[int(source_s * RATE):int((source_s + span) * RATE)].mean(1)
    a = int((when - search) * RATE)
    seg = master[a:a + len(ref) + int(2 * search * RATE)].mean(1)
    hp = signal.butter(2, 60, "high", fs=RATE, output="sos")
    ref, seg = signal.sosfilt(hp, ref), signal.sosfilt(hp, seg)
    best, at = -2.0, 0
    for k in range(0, len(seg) - len(ref)):
        w = seg[k:k + len(ref)]
        c = float(w @ ref / (np.sqrt((w @ w) * (ref @ ref)) + 1e-12))
        if c > best:
            best, at = c, k
    return round((at / RATE - search) * 1000, 3), round(best, 4)


def quiet_run(m, a_s, b_s, floor_db=-60.0, win=0.004):
    """Longest stretch between a_s and b_s whose level stays under floor_db."""
    w = int(win * RATE)
    a, b = int(a_s * RATE), int(b_s * RATE)
    e = np.array([np.sqrt(np.mean(m[i:i + w] ** 2)) for i in range(a, b - w, w)])
    quiet = np.concatenate([e < 10 ** (floor_db / 20), [False]])
    best, s = (0, 0), None
    for i, q in enumerate(quiet):
        if q and s is None:
            s = i
        if not q and s is not None:
            if i - s > best[1] - best[0]:
                best = (s, i)
            s = None
    return round(a_s + best[0] * win, 4), round(a_s + best[1] * win, 4)


def onset(m, when, lo=1500, hi=9000, before=0.02, after=0.06):
    """First moment a band of the mix rises to a third of its local peak, in seconds."""
    a, b = int((when - before) * RATE), int((when + after) * RATE)
    x = signal.sosfiltfilt(signal.butter(2, [lo, hi], "bandpass", fs=RATE, output="sos"), m[a - 2400:b + 2400])[2400:-2400]
    env = np.convolve(np.abs(x), np.ones(16) / 16, "same")
    return (a + int(np.argmax(env >= env.max() / 3))) / RATE


def label(im, s, x=6, y=15, color=(60, 70, 235), scale=0.42):
    cv2.putText(im, s, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), 3, cv2.LINE_AA)
    cv2.putText(im, s, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, 1, cv2.LINE_AA)


def strip(path, groups, out, cols=8, width=384):
    """groups: [(title, [frame numbers])]. One block of tiles per group."""
    rows = []
    h = round(width * 9 / 16)
    for title, frames in groups:
        lo, hi = min(frames), max(frames) + 1
        got = decode_frames(path, lo, hi, width)
        tiles = []
        for f in frames:
            im = got[f - lo].copy()
            label(im, f"f{f}  {f / FPS:.3f}s")
            tiles.append(im)
        while len(tiles) % cols:
            tiles.append(np.full((h, width, 3), PAPER, np.uint8))
        head = np.full((30, cols * width, 3), PAPER, np.uint8)
        cv2.putText(head, title, (8, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.6, INK, 1, cv2.LINE_AA)
        rows.append(head)
        rows += [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    cv2.imwrite(str(out), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 82])


def wave(master, t0, t1, marks, out, title, width=2400, height=620):
    """Peak envelope of both channels between t0 and t1, with named instants marked."""
    im = np.full((height, width, 3), PAPER, np.uint8)
    x0, x1, mid, amp = 70, width - 30, height // 2 + 10, height // 2 - 90
    seg = master[int(t0 * RATE):int(t1 * RATE)].mean(1)
    n = x1 - x0
    edges = np.linspace(0, len(seg), n + 1).astype(int)
    for i in range(n):
        w = seg[edges[i]:max(edges[i] + 1, edges[i + 1])]
        cv2.line(im, (x0 + i, int(mid - w.max() * amp)), (x0 + i, int(mid - w.min() * amp)), (125, 106, 66), 1)
    cv2.line(im, (x0, mid), (x1, mid), INK, 1)
    for k in range(int(np.ceil(t0 * 4)), int(t1 * 4) + 1):      # a tick every quarter second
        t = k / 4
        x = int(x0 + (t - t0) / (t1 - t0) * n)
        cv2.line(im, (x, height - 46), (x, height - (34 if k % 4 else 26)), INK, 1)
        if k % 4 == 0:
            cv2.putText(im, f"{t:.0f}s", (x - 12, height - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, INK, 1, cv2.LINE_AA)
    for j, (t, name, col) in enumerate(marks):
        if not t0 <= t <= t1:
            continue
        x = int(x0 + (t - t0) / (t1 - t0) * n)
        cv2.line(im, (x, 58), (x, height - 50), col, 1)
        y = 76 + 20 * (j % 5)
        cv2.putText(im, f"{name} {t:.3f}s", (x + 5, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, 1, cv2.LINE_AA)
    cv2.putText(im, title, (x0, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.62, INK, 1, cv2.LINE_AA)
    cv2.imwrite(str(out), im, [cv2.IMWRITE_JPEG_QUALITY, 86])


def check(name_, lang):
    name = NAMES[(name_, lang)]
    path = ROOT.parent / "deliverables" / f"{name}.mp4"
    OUT.mkdir(parents=True, exist_ok=True)
    main = name_ == "main"
    cut_b, res_b = (tl.CUT_B, tl.RESUME_B) if main else (tl.S_CUT_B, tl.S_RESUME_B)
    black_b, esc_b = (tl.BLACK_B, tl.ESC_B) if main else (tl.S_BLACK_B, tl.S_ESC_B)
    fold_b, dot_b = (tl.FOLD_B, tl.DOT_B) if main else (tl.S_FOLD_B, tl.S_DOT_B)
    cut_f, black_f, esc_f, res_f = (beat_frame(b) for b in (cut_b, black_b, esc_b, res_b))
    seconds = tl.cut(name_, lang)[1]
    total = round(seconds * FPS)
    m2 = decode_audio(path)
    m = m2.mean(1)
    # ---- the cut, the stop, the click, the dark, the return
    src = audio.src_t(45, 1 + cut_b - 60) if main else audio.src_t(33, 1 + cut_b - 11)
    pre_ms, pre_c = xcorr_ms(m2, cut_b * BEAT - 0.20, src - 0.20)
    back = audio.src_t(45, 3) if main else audio.src_t(34, 2)
    res_ms, res_c = xcorr_ms(m2, res_b * BEAT, back)
    click = onset(m, black_f / FPS, before=0.03, after=0.08)
    q0, q1 = quiet_run(m, black_f / FPS, esc_f / FPS)
    first_light = onset(m, esc_f / FPS, lo=1800, hi=9000, before=0.03, after=0.12)
    b0, b1, bmax = black_run(path, black_f + 2)
    tape = 0.62 if main else 0.5
    rec = dict(
        file=path.name, frames=total, seconds=seconds,
        cut_frame=cut_f, cut_s=round(cut_f / FPS, 4), cut_beat=cut_b,
        music_cut_s=round(cut_b * BEAT, 5),
        music_before_cut_offset_ms=pre_ms, music_before_cut_corr=pre_c,
        tape_stop_s=[round(cut_b * BEAT, 4), round(cut_b * BEAT + tape, 4)],
        black_frames=[b0, b1], black_s=[round(b0 / FPS, 4), round((b1 + 1) / FPS, 4)],
        black_seconds=round((b1 + 1 - b0) / FPS, 4), black_luma_max=bmax,
        lid_click_s=round(click, 4), lid_click_vs_black_ms=round((click - b0 / FPS) * 1000, 2),
        silence_s=[q0, q1], silence_seconds=round(q1 - q0, 4),
        first_light_frame=b1 + 1, first_light_s=round((b1 + 1) / FPS, 4),
        first_light_sound_s=round(first_light, 4),
        resume_frame=res_f, resume_frame_s=round(res_f / FPS, 5), resume_beat=res_b,
        resume_beat_s=round(res_b * BEAT, 5),
        music_resume_offset_ms=res_ms, music_resume_corr=res_c,
        music_resume_s=round(res_b * BEAT + res_ms / 1000, 5),
        music_resume_vs_frame_ms=round((res_b * BEAT + res_ms / 1000 - res_f / FPS) * 1000, 3),
        gap_seconds=round((res_b - cut_b) * BEAT, 4),
    )
    # ---- strips
    a, b = cut_f - 48, res_f + 54
    every = list(range(a, b, 6))
    strip(path, [
        (f"{name}: lid sequence, every 6th frame (cut f{cut_f}, black f{b0}-{b1}, return f{res_f})", every),
        (f"every frame across the cut (f{cut_f})", list(range(cut_f - 6, cut_f + 10))),
        (f"every frame into black (f{b0})", list(range(b0 - 8, b0 + 8))),
        (f"every frame at the first light (f{b1 + 1})", list(range(esc_f - 4, esc_f + 12))),
        (f"every frame across the return (f{res_f})", list(range(res_f - 8, res_f + 8))),
    ], OUT / f"{name}-lid-strip.jpg")
    marks = [(cut_f / FPS, "cut", SEAL), (cut_b * BEAT + tape, "tape stopped", INK),
             (b0 / FPS, "black", INK), ((b1 + 1) / FPS, "first light", SEAL),
             (res_f / FPS, "return (picture)", SEAL), (rec["music_resume_s"], "return (music)", INK)]
    wave(m2, cut_f / FPS - 1.3, res_f / FPS + 1.3, marks, OUT / f"{name}-lid-wave.jpg",
         f"{name}: audio envelope across the lid sequence (decoded master)")
    fold_f, dot_f = beat_frame(fold_b), beat_frame(dot_b)
    step = 1.0 if main else 0.5
    lands = [beat_frame(dot_b - 4 * step + i * step) for i in range(4)]
    groups = [(f"{name}: the folds to the still frame, every 4th frame (folds land f{lands}, dot f{dot_f})",
               list(range(fold_f - 8, total, 4)))]
    for i, f in enumerate(lands):
        groups.append((f"every frame across fold {i + 1} (f{f})", list(range(f - 10, f + 6))))
    groups.append((f"every frame across the dot (f{dot_f})", list(range(dot_f - 4, dot_f + 12))))
    groups.append(("the last sixteen frames", list(range(total - 16, total))))
    strip(path, groups, OUT / f"{name}-fold-strip.jpg")
    marks = [(f / FPS, f"fold {i + 1}", INK) for i, f in enumerate(lands)] + [(dot_f / FPS, "dot", SEAL)]
    wave(m2, fold_f / FPS - 0.6, seconds, marks, OUT / f"{name}-fold-wave.jpg",
         f"{name}: audio envelope under the folds and the mark (decoded master)")
    # ---- how long the last picture stands still
    tail = decode_frames(path, max(0, total - 150), total, 480).astype(np.int16)
    same = np.abs(tail - tail[-1]).max(axis=(1, 2, 3)) <= 2
    still = 0
    for ok in same[::-1]:
        if not ok:
            break
        still += 1
    exact = verify.exact_tail(str(path), total)
    rec.update(folds_land_frames=lands, dot_frame=dot_f, dot_s=round(dot_f / FPS, 4),
               hold_keyframe=tl.still_from(name_), hold_keyframe_s=round(tl.still_from(name_) / FPS, 4),
               still_tail_frames=still, still_tail_seconds=round(still / FPS, 3),
               still_exact_frames=exact, still_exact_seconds=round(exact / FPS, 3))
    return rec


def main():
    todo = [tuple(sys.argv[1:3])] if len(sys.argv) >= 3 else list(NAMES)
    path = OUT / "report.json"
    report = json.loads(path.read_text(encoding="utf8")) if path.exists() else {}
    for name_, lang in todo:
        rec = check(name_, lang)
        report[rec["file"]] = rec
        print(json.dumps(rec, ensure_ascii=False, indent=1))
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
