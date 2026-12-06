#!/usr/bin/env python3
"""
Generates a 6-frame Instagram/TikTok Safe-Area contact sheet from any 1080x1920 video.
Red box marks the area left uncovered by IG Reels / TikTok UI (x: 100..980, y: 220..1500).
Usage: python kit/sheet.py <video.mp4> <out.jpg> [frames=6]
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

W, H = 1080, 1920
SAFE_TOP, SAFE_BOTTOM, SAFE_SIDE = 220, 1500, 100


def get_duration(video: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip())


def make_sheet(video: Path, out: Path, n: int = 6) -> None:
    tw, th = 270, 480
    k = tw / W
    draw = (
        f"drawbox=x={SAFE_SIDE * k:.0f}:y={SAFE_TOP * k:.0f}:"
        f"w={(W - 2 * SAFE_SIDE) * k:.0f}:h={(SAFE_BOTTOM - SAFE_TOP) * k:.0f}:"
        f"color=red@0.8:t=2"
    )
    rate = n / max(0.5, get_duration(video))
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(video),
            "-vf",
            f"fps={rate:.5f},scale={tw}:{th},{draw},tile={n}x1",
            "-frames:v",
            "1",
            str(out),
        ],
        check=True,
    )
    print(f"Wrote safe-area sheet: {out}")


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit("Usage: python kit/sheet.py <video.mp4> <out.jpg> [n=6]")
    video = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve()
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    make_sheet(video, out, n)


if __name__ == "__main__":
    main()
