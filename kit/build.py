#!/usr/bin/env python3
"""
Standalone PuppetComic builder:
  1. Stages <episode>/.work/ with index.html (__SPEC__ & __DURATION__), backgrounds, bundled fonts, and gsap.min.js.
  2. Renders stills (--stills 2.2,6.2,10.0) OR full 1080x1920 @ 30fps MP4 via kit/render.mjs.
  3. Optionally muxes audio (--audio path/to/master-audio.wav) with smooth end fade.
  4. Generates a 6-frame Instagram/TikTok Safe-Area contact sheet via kit/sheet.py.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent
REPO_DIR = KIT_DIR.parent
FONTS_DIR = REPO_DIR / "fonts"
VENDOR_GSAP = KIT_DIR / "vendor" / "gsap.min.js"


def stage_work(episode_dir: Path) -> tuple[Path, float]:
    spec_path = episode_dir / "spec.json"
    tpl_path = episode_dir / "template.html"
    if not spec_path.exists() or not tpl_path.exists():
        raise FileNotFoundError(f"Both spec.json and template.html must exist inside {episode_dir}")

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    duration = float(spec.get("duration", 4.0))

    work_dir = episode_dir / ".work"
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True)

    html = tpl_path.read_text(encoding="utf-8")
    spec_json = json.dumps(spec, ensure_ascii=False).replace("</", "<\\/")
    rendered_html = html.replace("__SPEC__", spec_json).replace("__DURATION__", f"{duration:.3f}")
    (work_dir / "index.html").write_text(rendered_html, encoding="utf-8")

    # Copy bundled GSAP
    vendor_dst = work_dir / "vendor"
    vendor_dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(VENDOR_GSAP, vendor_dst / "gsap.min.js")

    # Copy bundled WOFF2 fonts
    fonts_dst = work_dir / "fonts"
    fonts_dst.mkdir(parents=True, exist_ok=True)
    if FONTS_DIR.exists():
        for f in FONTS_DIR.glob("*.woff2"):
            shutil.copy2(f, fonts_dst / f.name)

    # Copy episode background images & local assets
    for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.svg"):
        for img in episode_dir.glob(ext):
            shutil.copy2(img, work_dir / img.name)

    return work_dir, duration


def build_node_env() -> dict[str, str]:
    env = os.environ.copy()
    local_nm = REPO_DIR / "node_modules"
    if local_nm.exists() and not env.get("NODE_PATH"):
        env["NODE_PATH"] = str(local_nm)
    return env


def main() -> None:
    parser = argparse.ArgumentParser(description="Build PuppetComic video or preview stills.")
    parser.add_argument("episode_dir", help="Path to episode directory containing spec.json & template.html")
    parser.add_argument("--stills", help="Comma-separated timestamps in seconds (e.g. 2.2,6.2,10.0)")
    parser.add_argument("--audio", help="Optional audio file (.wav/.mp3) to mux into the final MP4")
    parser.add_argument("--out", help="Output MP4 path (or directory when --stills is set)")
    parser.add_argument("--no-sheet", action="store_true", help="Skip generating the 6-frame Safe-Area contact sheet")
    args = parser.parse_args()

    ep_dir = Path(args.episode_dir).resolve()
    work_dir, duration = stage_work(ep_dir)
    node_env = build_node_env()

    if args.stills:
        stills_dir = Path(args.out).resolve() if args.out else (ep_dir / "stills")
        subprocess.run(
            ["node", str(KIT_DIR / "render.mjs"), str(work_dir), str(stills_dir), f"--stills={args.stills}"],
            env=node_env,
            check=True,
        )
        return

    out_mp4 = Path(args.out).resolve() if args.out else (REPO_DIR / "output" / f"{ep_dir.name}.mp4")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    silent_mp4 = work_dir / "silent.mp4"

    subprocess.run(
        ["node", str(KIT_DIR / "render.mjs"), str(work_dir), str(silent_mp4)],
        env=node_env,
        check=True,
    )

    if args.audio:
        audio_path = Path(args.audio).resolve()
        fade_st = max(0.0, duration - 0.9)
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(silent_mp4),
                "-t",
                f"{duration:.3f}",
                "-i",
                str(audio_path),
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-c:v",
                "copy",
                "-af",
                f"afade=t=out:st={fade_st:.2f}:d=0.9",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                str(out_mp4),
            ],
            check=True,
        )
    else:
        shutil.copy2(silent_mp4, out_mp4)

    print(f"Built video: {out_mp4}")

    if not args.no_sheet:
        sheet_jpg = out_mp4.with_name(f"{out_mp4.stem}-sheet.jpg")
        subprocess.run(
            [sys.executable, str(KIT_DIR / "sheet.py"), str(out_mp4), str(sheet_jpg), "6"],
            check=True,
        )


if __name__ == "__main__":
    main()
