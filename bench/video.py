#!/usr/bin/env python3
"""video.py MOVIE.mp4: check a full-size GlassBench recording with ffmpeg and ffprobe."""
import json
from pathlib import Path
import subprocess
import sys

from frames import SCREEN, WRAP, MAX_FORWARD, at, counter


def motion(stamps, ids):
    if len(stamps) < 2 or len(stamps) != len(ids) or min(ids) < 0:
        raise ValueError("Missing frames or unreadable GlassBench strip. Keep it visible for the entire clip.")
    gaps = [(b - a) * 1000 for a, b in zip(stamps, stamps[1:])]
    steps = [(b - a) % WRAP for a, b in zip(ids, ids[1:])]
    if min(gaps) <= 0 or max(steps) > MAX_FORWARD:
        raise ValueError("Out-of-order presentation timestamps or counter values.")
    repeats = steps.count(0)
    return dict(frames=len(ids), repeated=repeats, skipped=sum(max(0, s - 1) for s in steps),
                fresh_fps=round((len(steps) - repeats) / (stamps[-1] - stamps[0]), 3),
                p95_gap_ms=round(at(gaps, .95), 2), worst_gap_ms=round(max(gaps), 2))


def analyze(path):
    src = str(path.resolve())
    meta = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height,codec_name,duration:packet=pts_time", "-of", "json", src]))
    stream = meta["streams"][0]
    if (stream["width"], stream["height"]) != SCREEN:
        raise ValueError(f"Expected the native {SCREEN} screen.")
    # Presentation order, including any B frames. Passthrough keeps repeats and stalls observable.
    times = sorted(float(p["pts_time"]) for p in meta["packets"])
    strip = subprocess.check_output([
        "ffmpeg", "-v", "error", "-xerror", "-threads", "4", "-i", src, "-map", "0:v:0",
        "-vf", "crop=1080:60:62:360,scale=18:1:flags=neighbor,format=gray",
        "-fps_mode", "passthrough", "-enc_time_base", "1:1000000", "-f", "rawvideo", "-"])
    ids = [counter(strip[i:i+18]) for i in range(0, len(strip), 18)]
    return {**stream, **motion(times, ids)}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(json.dumps(analyze(Path(sys.argv[1])), indent=2))
