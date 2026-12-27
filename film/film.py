#!/usr/bin/env python
"""《奇点前夜》: timelines and the picture renderer.

  python film.py --cut main --lang zh --out work/main-zh.picture.mp4
  python film.py --cut social --lang en --still 0 120 480 --out work/stills
"""
import argparse
import json
import subprocess as sp
import threading
from pathlib import Path

import cv2
import numpy as np
import skia

from core import BEAT, FPS, H, W, beat_frame, paper, st, to_rgb  # noqa: F401  (beat_frame is re-exported)
from copy_deck import DECKS
from timeline import CUTS, cut, still_from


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
SQUARE = ["-vf", "setsar=1"]     # raw video carries no pixel aspect ratio; say it again for the encoder
# Raw yuv420p in: it must carry the same tags as the output asks for. Untagged, ffmpeg takes
# it for another matrix and quietly converts it on the way to the encoder.
RAW = ["-f", "rawvideo", "-pix_fmt", "yuv420p", "-video_size", f"{W}x{H}", "-framerate", str(FPS)] + TAGS
FF = ["ffmpeg", "-hide_banner", "-v", "error"]


def x264(qp):
    """Constant quantiser, no B-frames, a long GOP and no weighted prediction: nothing in the
    encoder keeps working on a picture that has stopped moving. (Weighted prediction compares
    source frames, sees the decoded keyframe as a hair flatter than the rendered one, and
    would code a correction for it.)"""
    return ["-c:v", "libx264", "-threads", "3", "-preset", "medium", "-qp", str(qp), "-bf", "0", "-g", "600",
            "-forced-idr", "1", "-x264-params", "weightp=0"]


def key_picture(yuv, qp):
    """What a decoder shows for this picture coded as a keyframe."""
    h264 = sp.run(FF + RAW + ["-i", "pipe:0", "-frames:v", "1", "-an"] + SQUARE + TAGS + x264(qp)
                  + ["-f", "h264", "pipe:1"], input=yuv, stdout=sp.PIPE, check=True).stdout
    out = sp.run(FF + ["-f", "h264", "-i", "pipe:0", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "yuv420p",
                       "pipe:1"], input=h264, stdout=sp.PIPE, check=True).stdout
    if len(out) != len(yuv):
        raise RuntimeError("Could not decode the hold's keyframe.")
    return out


def held_frames(path, start, key):
    """Decode the hold from its keyframe `start`. Returns (keyframe decodes to `key`,
    frames after it identical to each other, frames after it, largest difference in levels
    between the keyframe and the frames after it)."""
    size = len(key)
    p = sp.Popen(FF + ["-i", str(path), "-vf", f"select='gte(n,{start})'", "-vsync", "0", "-f", "rawvideo",
                       "-pix_fmt", "yuv420p", "pipe:1"], stdout=sp.PIPE)
    first = p.stdout.read(size)
    ref, same, count = None, 0, 0
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        ref = buf if ref is None else ref
        count += 1
        same += buf == ref
    p.wait()
    step = 0
    if ref is not None:
        step = int(np.abs(np.frombuffer(ref, np.uint8).astype(np.int16)
                          - np.frombuffer(first, np.uint8).astype(np.int16)).max())
    return first == key, same, count, step


def encode(scene, out, seconds, samples, cuts, qp, first=0, last=None, still=None):
    """Same Rec.709 pipeline as Cinetic's stage.render, in two steps so the last hold can be
    made exact: the frames are converted to yuv420p once, then coded.

    still is the frame the film comes to rest on. That frame is coded as a keyframe, and every
    frame after it is given to the encoder as the picture that keyframe decodes to. There is
    then nothing left to code, so the frames after the keyframe decode bit for bit as one
    picture, which a rate-controlled encode of paper grain never does. (The keyframe itself can
    differ from them by one level in a few pixels of the bottom row: 1080 lines are padded to
    1088, and the padding is settled by the first frame that follows.) Returns the number of
    identical frames after the keyframe, read back from the finished file, or None when the
    hold is not in the range."""
    vf = ("scale=in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,"
          "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    cuts = set(cuts)
    total = round(seconds * FPS)
    last = total if last is None else min(last, total)
    hold = still is not None and first <= still < last - 1
    size = W * H * 3 // 2
    conv = sp.Popen(FF + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-video_size", f"{W}x{H}", "-framerate", str(FPS),
                          "-i", "pipe:0", "-an", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "yuv420p", "pipe:1"],
                    stdin=sp.PIPE, stdout=sp.PIPE)
    key = ["-force_key_frames", f"expr:eq(n,{still - first})"] if hold else []
    enc = sp.Popen(FF + ["-y"] + RAW + ["-i", "pipe:0", "-an"] + SQUARE + TAGS + x264(qp) + key
                   + ["-movflags", "+faststart", str(out)], stdin=sp.PIPE)
    state = {}

    def pump():
        try:
            n = first
            while True:
                buf = conv.stdout.read(size)
                if len(buf) < size:
                    break
                enc.stdin.write(buf)
                if hold and n == still:
                    state["held"] = key_picture(buf, qp)
                    for _ in range(still + 1, last):
                        enc.stdin.write(state["held"])
                n += 1
            state["frames"] = n - first
        except BaseException as e:                       # noqa: BLE001  (reported by the caller)
            state["error"] = e
            conv.kill()
        finally:
            try:
                enc.stdin.close()
            except OSError:
                pass

    th = threading.Thread(target=pump)
    th.start()
    try:
        rest = None
        for i in range(first, still + 1 if hold else last):
            rest = frame_image(scene, samples, cuts, i)
            conv.stdin.write(rest.tobytes())
        if hold and not np.array_equal(frame_image(scene, samples, cuts, last - 1), rest):
            raise RuntimeError(f"The picture is still moving after frame {still}.")
    finally:
        try:
            conv.stdin.close()
        except OSError:
            pass
        th.join()
        bad = conv.wait() != 0
        bad = enc.wait() != 0 or bad
    if "error" in state:
        raise RuntimeError("Picture encoder failed.") from state["error"]
    if bad:
        raise RuntimeError("Picture encoder failed.")
    if not hold:
        return None
    exact, same, count, step = held_frames(out, still - first, state["held"])
    if not exact:
        raise RuntimeError("The hold's keyframe did not decode to the picture it was copied from.")
    if count != last - still - 1 or same != count or step > 1:
        raise RuntimeError(f"The hold is not one picture: {same} of {count} frames identical "
                           f"({last - still - 1} expected), keyframe off by {step} levels.")
    return same


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", choices=CUTS, default="main")
    ap.add_argument("--lang", choices=DECKS, default="zh")
    ap.add_argument("--out", required=True)
    ap.add_argument("--still", nargs="*", type=int)
    ap.add_argument("--qp", type=int, default=16)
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
    held = encode(scene, out, seconds, samples, starts[1:], a.qp, first, last, still_from(a.cut))
    print(json.dumps({"picture": str(out), "seconds": seconds, "cuts": starts,
                      "hold_keyframe": still_from(a.cut), "hold_identical_frames": held}))


if __name__ == "__main__":
    main()
