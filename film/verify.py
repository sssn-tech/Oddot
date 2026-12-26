#!/usr/bin/env python
"""Measure each delivered file from its decoded streams and print one JSON record per film."""
import json
import re
import subprocess as sp
import sys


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
    return {
        "file": path.split("/")[-1],
        "seconds": round(float(j["format"]["duration"]), 3),
        "size": f'{v["width"]}x{v["height"]}',
        "fps": v["avg_frame_rate"],
        "frames_decoded": int(v["nb_read_frames"]),
        "video": f'{v["codec_name"]} {v["pix_fmt"]} {v.get("color_space")}/{v.get("color_transfer")}/'
                 f'{v.get("color_primaries")} {v.get("color_range")}',
        "audio": f'{a["codec_name"]} {a["sample_rate"]} Hz {a["channels"]}ch',
        "integrated_lufs": lufs, "lra_lu": lra, "true_peak_dbtp": peak,
        "megabytes": round(int(j["format"]["size"]) / 1e6, 2),
    }


if __name__ == "__main__":
    out = [probe(p) for p in sys.argv[1:]]
    print(json.dumps(out, indent=2, ensure_ascii=False))
