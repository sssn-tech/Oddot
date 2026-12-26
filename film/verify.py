#!/usr/bin/env python
"""Measure each delivered file from its decoded streams and print one JSON record per film."""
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
    return {
        "file": path.split("/")[-1],
        "seconds": round(float(j["format"]["duration"]), 3),
        "size": f'{v["width"]}x{v["height"]}',
        "fps": v["avg_frame_rate"],
        "frames_decoded": frames,
        "video": f'{v["codec_name"]} {v["pix_fmt"]} {v.get("color_space")}/{v.get("color_transfer")}/'
                 f'{v.get("color_primaries")} {v.get("color_range")}',
        "audio": f'{a["codec_name"]} {a["sample_rate"]} Hz {a["channels"]}ch',
        "start_offset_ms": round((float(a.get("start_time", 0)) - float(v.get("start_time", 0))) * 1000, 3),
        "integrated_lufs": lufs, "lra_lu": lra, "true_peak_dbtp": peak,
        "still_tail_frames": still, "still_tail_seconds": round(still / 60.0, 3),
        "megabytes": round(int(j["format"]["size"]) / 1e6, 2),
    }


if __name__ == "__main__":
    out = [probe(p) for p in sys.argv[1:]]
    print(json.dumps(out, indent=2, ensure_ascii=False))
