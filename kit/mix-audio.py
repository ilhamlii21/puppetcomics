#!/usr/bin/env python3
"""
Universal FFmpeg audio mixer for PuppetComic episodes.
Supports either:
  1) Dry voiceover (ElevenLabs / Gemini TTS / Edge-TTS) + separate BGM (sidechain ducked) + SFX cues
  2) Voiceover with baked-in BGM (e.g. Suno mix, set "bgm": "" in audio config) + SFX cues

Usage:
  python kit/mix-audio.py --episode <episode-dir> --assets <assets-dir> [--out <master-audio.wav>]
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def resolve_vo(ep_dir: Path, cfg_vo: str | None) -> Path:
    if cfg_vo:
        p = Path(cfg_vo)
        if p.is_absolute() and p.exists():
            return p
        if (ep_dir / cfg_vo).exists():
            return ep_dir / cfg_vo
    for candidate in ("audio/voiceover.wav", "audio/voiceover.mp3", "voiceover.wav", "voiceover.mp3"):
        p = ep_dir / candidate
        if p.exists():
            return p
    raise FileNotFoundError(f"Could not find voiceover audio inside {ep_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Mix PuppetComic VO + optional BGM + SFX.")
    parser.add_argument("--episode", required=True, help="Episode folder containing spec.json or episode.json")
    parser.add_argument("--assets", default="assets", help="Shared audio assets folder containing bgm/ and sfx/")
    parser.add_argument("--out", help="Output master WAV path (defaults to <episode>/audio/master-audio.wav)")
    args = parser.parse_args()

    ep_dir = Path(args.episode).resolve()
    assets_dir = Path(args.assets).resolve()

    cfg_path = ep_dir / "episode.json" if (ep_dir / "episode.json").exists() else (ep_dir / "spec.json")
    data = json.loads(cfg_path.read_text(encoding="utf-8"))

    duration = float(data.get("durationInSeconds") or data.get("duration") or 15.0)
    vo_path = resolve_vo(ep_dir, data.get("voiceover"))
    bgm_rel = (data.get("bgm") or "").strip()
    out_path = Path(args.out).resolve() if args.out else (ep_dir / "audio" / "master-audio.wav")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    sfx_list = data.get("sfx", [])
    has_bgm = bool(bgm_rel)

    inputs = ["-i", str(vo_path)]
    if has_bgm:
        bgm_path = Path(bgm_rel) if Path(bgm_rel).is_absolute() else (assets_dir / bgm_rel)
        inputs.extend(["-i", str(bgm_path)])
        sfx_offset = 2
    else:
        sfx_offset = 1

    for cue in sfx_list:
        sfx_p = Path(cue["file"])
        if not sfx_p.is_absolute():
            sfx_p = assets_dir / cue["file"]
        inputs.extend(["-i", str(sfx_p)])

    filter_parts: list[str] = []
    mix_labels: list[str] = []

    if has_bgm:
        fade_out_start = max(0.0, duration - 1.7)
        filter_parts.extend(
            [
                f"[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=80,"
                f"acompressor=threshold=-18dB:ratio=3:attack=10:release=120,volume=1.15,apad=whole_dur={duration}[vo_raw]",
                "[vo_raw]asplit=2[vo_main][vo_sc]",
                f"[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{duration},"
                f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_start:.2f}:d=1.7,volume=0.22[bgm_raw]",
                "[bgm_raw][vo_sc]sidechaincompress=threshold=0.03:ratio=4:attack=40:release=350[bgm_ducked]",
            ]
        )
        mix_labels.extend(["[vo_main]", "[bgm_ducked]"])
    else:
        fade_out_start = max(0.0, duration - 2.0)
        filter_parts.append(
            f"[0:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{duration},"
            f"afade=t=out:st={fade_out_start:.2f}:d=2.0[vo_main]"
        )
        mix_labels.append("[vo_main]")

    for idx, cue in enumerate(sfx_list):
        in_idx = idx + sfx_offset
        delay_ms = int(round(float(cue["time"]) * 1000))
        vol = float(cue.get("volume", 0.5))
        lbl = f"[sfx_{idx}]"
        filter_parts.append(
            f"[{in_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"volume={vol:.2f},adelay={delay_ms}|{delay_ms}{lbl}"
        )
        mix_labels.append(lbl)

    n_inputs = len(mix_labels)
    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={n_inputs}:duration=longest:normalize=0,"
        f"atrim=0:{duration},alimiter=limit=0.96[out]"
    )

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "warning",
            *inputs,
            "-vn",
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[out]",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_path),
        ],
        check=True,
    )
    print(f"Created mixed audio: {out_path}")


if __name__ == "__main__":
    main()
