#!/usr/bin/env python
"""《奇点前夜》: the picture renderer. It writes the delivery encode directly.

  python film.py --out work/out/qiyidian-promo-zh.picture.mp4
  python film.py --still 0 120 480 --out work/stills
"""
import argparse
import json
import subprocess as sp
from pathlib import Path

import cv2
import numpy as np
import skia

from core import BEAT, FPS, H, W, beat_frame, paper, st, to_rgb  # noqa: F401  (beat_frame is re-exported)
from copy_deck import DECKS
from timeline import CUTS, cut, protect, still_from


def make_scene(name, lang):
    timeline, seconds = cut(name, lang)
    L = DECKS[lang]
    surface = skia.Surface(W, H)
    starts = [beat_frame(s) for s, _, _ in timeline]

    def index(frame):
        i = 0
        for j, f0 in enumerate(starts):
            if frame >= f0:
                i = j
        return i

    def scene(t, frame):
        c = surface.getCanvas()
        c.clear(skia.ColorBLACK)
        c.save()
        i = index(frame)
        s, fn, _ = timeline[i]
        # scene time is measured from the latched cut frame, so a cut never shows a negative beat
        b = max(0.0, (t - starts[i] / FPS) / BEAT)
        fn(c, b, L)
        c.restoreToCount(1)
        return to_rgb(surface)

    def samples(t):
        frame = int(round(t * FPS))
        i = index(frame)
        s, _, fast = timeline[i]
        b = (t - starts[i] / FPS) / BEAT
        for a, z, *n in fast:
            if a <= b < z:
                return n[0] if n else 6
        return 1

    return scene, samples, seconds, starts


def frame_image(scene, samples, cuts, i):
    """One finished frame: exposed over its shutter, then laid on washi."""
    return paper(st.expose(scene, i, FPS, samples, 0.42, i in cuts))


TAGS = ["-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
FF = ["ffmpeg", "-hide_banner", "-v", "error"]
CRF = 19
HOLD_Q, SKIP_Q = 13, 50


def x264(crf, zones):
    """The delivery encode, made straight from the rendered frames: one quality target, with
    the detail kept where a compressor likes to smear it (flat papers with grain, thin lines
    in fast motion). No weighted prediction: it compares source frames, sees a decoded
    keyframe as a hair flatter than the rendered one, and would code a correction for a
    picture that has stopped moving.

    zones are (first frame, last frame, setting): b=<factor> spends more bits there, q=<qp>
    fixes the quantiser."""
    z = "/".join(f"{a},{b},{how}" for a, b, how in zones)
    return ["-c:v", "libx264", "-threads", "4", "-preset", "slow", "-level:v", "4.2", "-refs:v", "4",
            "-crf", str(crf), "-g", "300", "-forced-idr", "1", "-x264-params",
            "aq-mode=1:aq-strength=0.65:psy-rd=1.0,0.12:deblock=-1,-1:weightp=0:rc-lookahead=40"
            + (f":zones={z}" if z else "")]


def held_frames(path, start):
    """Decode the file from frame `start` to its end. Returns (frames identical to the last
    one counting back from the end, frames decoded, largest difference in levels between
    frame `start` and the last frame)."""
    p = sp.Popen(FF + ["-i", str(path), "-vf", f"select='gte(n,{start})'", "-vsync", "0", "-f", "rawvideo",
                       "-pix_fmt", "yuv420p", "pipe:1"], stdout=sp.PIPE)
    size = W * H * 3 // 2
    frames = []
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        frames.append(buf)
    p.wait()
    if not frames:
        return 0, 0, 255
    same = 0
    for buf in reversed(frames):
        if buf != frames[-1]:
            break
        same += 1
    step = int(np.abs(np.frombuffer(frames[0], np.uint8).astype(np.int16)
                      - np.frombuffer(frames[-1], np.uint8).astype(np.int16)).max())
    return same, len(frames), step


def encode(scene, out, seconds, samples, cuts, crf=CRF, first=0, last=None, still=None, zones=(), keys=(),
           ref=None):
    """Render and code the delivery picture in one pass (the Rec.709 pipeline of Cinetic's
    stage.render, with the delivery encoder on the end of it).

    still is the frame the film comes to rest on. It is coded as a keyframe at a fine
    quantiser; every frame after it is the same rendered picture, coded at a quantiser so
    coarse that nothing of the difference between that picture and its keyframe survives, so
    each one is skipped and decodes bit for bit as the keyframe did. The hold is read back
    from the finished file and the encode fails if it is not one picture. keys are further
    frames forced to keyframes; zones as in x264(). ref also writes the same frames without
    loss, for measuring the delivery against them. Returns the number of frames at the end
    that decode identically, or None when the hold is not in the range."""
    vf = ("scale=in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,"
          "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    cuts = set(cuts)
    total = round(seconds * FPS)
    last = total if last is None else min(last, total)
    hold = still is not None and first <= still < last - 1
    zones = [(a - first, b - first, how) for a, b, how in zones if first <= a and b < last]
    forced = [k - first for k in keys if first < k < last]
    if hold:
        zones += [(still - first, still - first, f"q={HOLD_Q}"), (still - first + 1, last - first - 1, f"q={SKIP_Q}")]
        forced.append(still - first)
    key = ["-force_key_frames", "expr:" + "+".join(f"eq(n,{k})" for k in forced)] if forced else []
    cmd = (FF + ["-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-video_size", f"{W}x{H}", "-framerate", str(FPS),
                 "-i", "pipe:0", "-an", "-vf", vf] + TAGS + x264(crf, zones) + key
           + ["-movflags", "+faststart", str(out)])
    if ref:
        cmd += ["-an", "-vf", vf] + TAGS + ["-c:v", "libx264", "-threads", "2", "-preset", "ultrafast", "-qp", "0",
                                             str(ref)]
    enc = sp.Popen(cmd, stdin=sp.PIPE)
    try:
        rest = None
        for i in range(first, still + 1 if hold else last):
            rest = frame_image(scene, samples, cuts, i)
            enc.stdin.write(rest.tobytes())
        if hold:
            if not np.array_equal(frame_image(scene, samples, cuts, last - 1), rest):
                raise RuntimeError(f"The picture is still moving after frame {still}.")
            held = rest.tobytes()
            for _ in range(still + 1, last):
                enc.stdin.write(held)
    finally:
        try:
            enc.stdin.close()
        except OSError:
            pass
        bad = enc.wait() != 0
    if bad:
        raise RuntimeError("Picture encoder failed.")
    if not hold:
        return None
    same, count, step = held_frames(out, still - first)
    if count != last - still or same < count - 1 or step > 1:
        raise RuntimeError(f"The hold is not one picture: {same} of {count} frames identical, "
                           f"keyframe off by {step} levels.")
    return same


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", choices=CUTS, default="main")
    ap.add_argument("--lang", choices=DECKS, default="zh")
    ap.add_argument("--out", required=True)
    ap.add_argument("--still", nargs="*", type=int)
    ap.add_argument("--crf", type=int, default=CRF)
    ap.add_argument("--ref", help="also write the frames without loss here (to measure the delivery against)")
    ap.add_argument("--range", nargs=2, type=int, metavar=("FIRST", "LAST"),
                    help="render only frames FIRST..LAST-1 (a proof; the file starts at FIRST)")
    a = ap.parse_args()
    scene, samples, seconds, starts = make_scene(a.cut, a.lang)
    cuts = set(starts[1:])
    if a.still is not None:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        for f in a.still:
            img = frame_image(scene, samples, cuts, f)
            cv2.imwrite(str(out / f"{a.cut}-{a.lang}-{f:05d}.png"), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
        return
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    first, last = a.range if a.range else (0, None)
    zones, keys = protect()
    held = encode(scene, out, seconds, samples, starts[1:], a.crf, first, last, still_from(a.cut), zones, keys,
                  a.ref)
    print(json.dumps({"picture": str(out), "seconds": seconds, "cuts": starts,
                      "hold_keyframe": still_from(a.cut), "hold_identical_frames": held}))


if __name__ == "__main__":
    main()
