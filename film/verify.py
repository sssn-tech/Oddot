#!/usr/bin/env python
"""Measure each delivered file from its decoded streams and print one JSON record per film.
Exits 1 if a file misses the delivery spec (see check())."""
import json
import re
import subprocess as sp
import sys

import numpy as np


def still_tail(path, w, h, frames, look=240):
    """How many of the last frames are identical to the very last one (decoded, 8-bit)."""
    start = max(0, frames - look)
    raw = sp.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=gte(n\\,{start}),scale=480:270",
                  "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"],
                 capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 270, 480).astype(np.int16)
    same = np.abs(a - a[-1]).max(axis=(1, 2)) <= 2
    n = 0
    for ok in same[::-1]:
        if not ok:
            break
        n += 1
    return n


def exact_tail(path, frames, look=150):
    """How many of the last frames decode bit for bit like the very last one, at full size."""
    start = max(0, frames - look)
    raw = sp.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=gte(n\\,{start})", "-vsync", "0",
                  "-f", "rawvideo", "-pix_fmt", "yuv420p", "pipe:1"], capture_output=True, check=True).stdout
    size = len(raw) // (frames - start)
    last = raw[-size:]
    n = 0
    for i in range(frames - start - 1, -1, -1):
        if raw[i * size:(i + 1) * size] != last:
            break
        n += 1
    return n


def probe(path):
    j = json.loads(sp.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                           "-show_format", "-of", "json", path], capture_output=True,
                          text=True, check=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    a = next(s for s in j["streams"] if s["codec_type"] == "audio")
    r = sp.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0", "-af",
                "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    lufs = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1))
    lra = float(re.search(r"LRA:\s+(-?[\d.]+) LU", tail).group(1))
    peak = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))
    frames = int(v["nb_read_frames"])
    still = still_tail(path, v["width"], v["height"], frames)
    exact = exact_tail(path, frames)
    return {
        "file": path.split("/")[-1],
        "seconds": round(float(j["format"]["duration"]), 3),
        "size": f'{v["width"]}x{v["height"]}',
        "pixel_aspect": v.get("sample_aspect_ratio"),
        "fps": v["avg_frame_rate"],
        "frames_decoded": frames,
        "video": f'{v["codec_name"]} {v["pix_fmt"]} {v.get("color_space")}/{v.get("color_transfer")}/'
                 f'{v.get("color_primaries")} {v.get("color_range")}',
        "audio": f'{a["codec_name"]} {a["sample_rate"]} Hz {a["channels"]}ch',
        "start_offset_ms": round((float(a.get("start_time", 0)) - float(v.get("start_time", 0))) * 1000, 3),
        "integrated_lufs": lufs, "lra_lu": lra, "true_peak_dbtp": peak,
        "still_tail_frames": still, "still_tail_seconds": round(still / 60.0, 3),
        "still_exact_frames": exact, "still_exact_seconds": round(exact / 60.0, 3),
        "megabytes": round(int(j["format"]["size"]) / 1e6, 2),
    }


def check(r):
    """What a record misses of the delivery spec: 1920x1080 square pixels, 60 fps, H.264
    yuv420p Rec.709 tv, AAC 48 kHz stereo starting with the picture, -15 to -14 LUFS, true
    peak under -1 dBTP, a last picture that stands exactly still for 1.2 to 1.5 s, and
    exactly 900 frames for the 15 s film."""
    bad = []
    want = {"size": "1920x1080", "pixel_aspect": "1:1", "fps": "60/1",
            "video": "h264 yuv420p bt709/bt709/bt709 tv", "audio": "aac 48000 Hz 2ch"}
    bad += [f"{k} is {r[k]}, not {v}" for k, v in want.items() if r[k] != v]
    if r["start_offset_ms"] != 0:
        bad.append(f'audio starts {r["start_offset_ms"]} ms off the picture')
    if not -15.0 <= r["integrated_lufs"] <= -14.0:
        bad.append(f'{r["integrated_lufs"]} LUFS')
    if not r["true_peak_dbtp"] < -1.0:
        bad.append(f'true peak {r["true_peak_dbtp"]} dBTP')
    if not 1.2 <= r["still_exact_seconds"] <= 1.5:
        bad.append(f'the last picture stands still for {r["still_exact_seconds"]} s')
    if "15s" in r["file"] and r["frames_decoded"] != 900:
        bad.append(f'{r["frames_decoded"]} frames, not 900')
    return bad


if __name__ == "__main__":
    out = [probe(p) for p in sys.argv[1:]]
    for r in out:
        r["misses"] = check(r)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit(1 if any(r["misses"] for r in out) else 0)
