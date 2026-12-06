#!/usr/bin/env python3
"""
Offline procedural cinematic BGM & 10-SFX bank generator (pure Python stdlib + FFmpeg).
Usage: python kit/generate-sfx.py --out-dir assets
"""
from __future__ import annotations

import argparse
import math
import random
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

SAMPLE_RATE = 48000


def clamp(x: float, lo: float = -0.98, hi: float = 0.98) -> float:
    return max(lo, min(hi, x))


def write_stereo_wav(path: Path, left: list[float], right: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = min(len(left), len(right))
    peak = max((max(abs(left[i]), abs(right[i])) for i in range(n)), default=1.0)
    scale = 0.92 / peak if peak > 0.92 else 1.0
    buf = bytearray(n * 4)
    for i in range(n):
        struct.pack_into("<hh", buf, i * 4, int(clamp(left[i] * scale) * 32767), int(clamp(right[i] * scale) * 32767))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(buf)


def apply_ffmpeg_fx(raw_path: Path, out_path: Path, af_filter: str) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(raw_path),
            "-af",
            af_filter,
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_path),
        ],
        check=True,
    )


def env_ad(i: int, n: int, attack_s: float, release_s: float) -> float:
    t = i / SAMPLE_RATE
    dur = n / SAMPLE_RATE
    return min(1.0, t / max(attack_s, 1e-4)) * min(1.0, max(0.0, (dur - t) / max(release_s, 1e-4)))


def generate_mystic_bgm(tmp_dir: Path, bgm_dir: Path) -> None:
    dur = 52.0
    n = int(dur * SAMPLE_RATE)
    left = [0.0] * n
    right = [0.0] * n
    chords = [
        [73.42, 146.83, 220.00, 261.63, 329.63],
        [58.27, 116.54, 174.61, 220.00, 293.66],
        [49.00, 98.00, 146.83, 174.61, 220.00],
        [55.00, 110.00, 164.81, 220.00, 293.66],
    ]
    rng = random.Random(42)
    lp_l = lp_r = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        c_idx = int(t // 8.0) % len(chords)
        chord_env = math.sin(math.pi * min(1.0, (t % 8.0) / 8.0)) ** 0.35
        pad_l = pad_r = 0.0
        for k, f in enumerate(chords[c_idx]):
            detune = 1.0 + (0.0022 if k % 2 == 0 else -0.0022)
            vib = 1.0 + 0.0012 * math.sin(2 * math.pi * (0.25 + 0.05 * k) * t)
            s1 = math.sin(2 * math.pi * f * vib * t)
            s2 = math.sin(2 * math.pi * f * detune * t + 0.7 * k)
            h2 = 0.25 * math.sin(2 * math.pi * (f * 2.0) * t)
            pan = 0.35 + 0.3 * ((k % 3) / 2.0)
            pad_l += (s1 + h2) * (1.0 - pan) + s2 * 0.35
            pad_r += (s2 + h2) * pan + s1 * 0.35
        sub = 0.35 * math.sin(2 * math.pi * 36.71 * t) + 0.25 * math.sin(2 * math.pi * 73.42 * t)
        pulse = math.exp(-(t % 1.0) * 6.5) * math.sin(2 * math.pi * 55.0 * (t % 1.0)) * 0.28
        lp_l = 0.96 * lp_l + 0.04 * rng.uniform(-1.0, 1.0)
        lp_r = 0.96 * lp_r + 0.04 * rng.uniform(-1.0, 1.0)
        shimmer = 0.12 * (0.5 + 0.5 * math.sin(2 * math.pi * 0.12 * t))
        fade = env_ad(i, n, 1.0, 2.0)
        left[i] = (0.11 * pad_l * chord_env + sub + pulse + lp_l * shimmer) * fade
        right[i] = (0.11 * pad_r * chord_env + sub + pulse + lp_r * shimmer) * fade
    raw = tmp_dir / "bgm_raw.wav"
    write_stereo_wav(raw, left, right)
    apply_ffmpeg_fx(raw, bgm_dir / "mystic_dark_bgm.wav", "lowpass=f=2800,highpass=f=35,aecho=0.8:0.88:60|90:0.35|0.25,loudnorm=I=-20:TP=-2")


def generate_sfx_bank(tmp_dir: Path, sfx_dir: Path) -> None:
    # 1. shimmer
    n = int(1.6 * SAMPLE_RATE)
    l, r = [0.0] * n, [0.0] * n
    freqs = [587.33, 880.0, 1174.66, 1318.51, 1760.0, 2349.32]
    for i in range(n):
        t = i / SAMPLE_RATE
        env = env_ad(i, n, 0.12, 1.1) * math.exp(-t * 1.4)
        for idx, f in enumerate(freqs):
            v = math.sin(2 * math.pi * f * (1.0 + 0.015 * math.sin(2 * math.pi * 2.5 * t + idx)) * t + idx) * (0.8 ** idx)
            l[i] += v * (1.0 if idx % 2 == 0 else 0.55) * env * 0.25
            r[i] += v * (0.55 if idx % 2 == 0 else 1.0) * env * 0.25
    write_stereo_wav(tmp_dir / "shimmer.wav", l, r)
    apply_ffmpeg_fx(tmp_dir / "shimmer.wav", sfx_dir / "shimmer.wav", "aecho=0.8:0.85:45|75:0.4|0.25,afade=t=out:st=1.0:d=0.6")

    # 2. whoosh
    n = int(0.65 * SAMPLE_RATE)
    l, r = [0.0] * n, [0.0] * n
    rng = random.Random(7)
    lp1 = lp2 = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        norm = t / 0.65
        bell = math.sin(math.pi * norm) ** 1.6
        alpha = 0.05 + 0.28 * math.sin(math.pi * norm)
        lp1 = (1.0 - alpha) * lp1 + alpha * rng.uniform(-1.0, 1.0)
        lp2 = (1.0 - alpha * 0.7) * lp2 + (alpha * 0.7) * lp1
        air = lp1 - lp2 * 0.6
        sub = 0.35 * math.sin(2 * math.pi * (65.0 + 90.0 * math.sin(math.pi * norm)) * t)
        l[i] = (air * 0.9 + sub) * bell * (1.0 - 0.35 * norm)
        r[i] = (air * 0.9 + sub) * bell * (0.65 + 0.35 * norm)
    write_stereo_wav(tmp_dir / "whoosh.wav", l, r)
    apply_ffmpeg_fx(tmp_dir / "whoosh.wav", sfx_dir / "whoosh.wav", "highpass=f=90,lowpass=f=4500,aecho=0.8:0.7:25:0.25")

    # 3. pop_stamp
    n = int(0.28 * SAMPLE_RATE)
    l, r = [0.0] * n, [0.0] * n
    ph = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        ph += 2 * math.pi * (95.0 + 360.0 * math.exp(-t * 55.0)) / SAMPLE_RATE
        v = (math.sin(ph) * 0.85 + math.exp(-t * 140.0) * math.sin(2 * math.pi * 1600.0 * t) * 0.35) * math.exp(-t * 22.0) * min(1.0, t / 0.004)
        l[i] = r[i] = v
    write_stereo_wav(tmp_dir / "pop.wav", l, r)
    apply_ffmpeg_fx(tmp_dir / "pop.wav", sfx_dir / "pop_stamp.wav", "lowpass=f=5000,afade=t=out:st=0.18:d=0.10")

    # 4. impact_crash
    n = int(1.7 * SAMPLE_RATE)
    l, r = [0.0] * n, [0.0] * n
    rng = random.Random(101)
    ph = prev_n = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        ph += 2 * math.pi * (34.0 + 130.0 * math.exp(-t * 16.0)) / SAMPLE_RATE
        sub = math.sin(ph) * math.exp(-t * 2.6) * 0.9
        w = rng.uniform(-1.0, 1.0)
        hp = w - 0.85 * prev_n
        prev_n = w
        crunch = math.tanh(w * 2.2) * math.exp(-t * 8.0) * 0.7
        glass = sum(math.sin(2 * math.pi * gf * (t - dl)) * math.exp(-(t - dl) * 11.0) * 0.22 for gf, dl in [(2850.0, 0.02), (3720.0, 0.06), (4610.0, 0.11)] if t >= dl)
        fade = env_ad(i, n, 0.002, 0.35)
        l[i] = (sub + crunch + hp * math.exp(-t * 5.0) * 0.55 + glass * 0.9) * fade
        r[i] = (sub + crunch + hp * math.exp(-t * 5.0) * 0.55 + glass * 1.1) * fade
    write_stereo_wav(tmp_dir / "crash.wav", l, r)
    apply_ffmpeg_fx(tmp_dir / "crash.wav", sfx_dir / "impact_crash.wav", "aecho=0.8:0.8:35|65:0.35|0.2,alimiter=limit=0.95")

    # 5. sub_drop
    n = int(1.45 * SAMPLE_RATE)
    l, r = [0.0] * n, [0.0] * n
    ph = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        ph += 2 * math.pi * (32.0 + 88.0 * math.exp(-t * 3.8)) / SAMPLE_RATE
        v = (math.tanh(1.4 * math.sin(ph)) * 0.8 + 0.25 * math.sin(ph * 2.0)) * env_ad(i, n, 0.01, 0.45) * math.exp(-t * 1.5)
        l[i] = r[i] = v
    write_stereo_wav(tmp_dir / "subdrop.wav", l, r)
    apply_ffmpeg_fx(tmp_dir / "subdrop.wav", sfx_dir / "sub_drop.wav", "lowpass=f=240,afade=t=out:st=0.95:d=0.5")

    # 6. mystic_chime
    n = int(2.4 * SAMPLE_RATE)
    l, r = [0.0] * n, [0.0] * n
    for i in range(n):
        t = i / SAMPLE_RATE
        env = min(1.0, t / 0.015) * env_ad(i, n, 0.01, 0.6) * 0.5
        for idx, (f, amp, dec) in enumerate([(293.66, 1.0, 1.3), (587.33, 0.5, 1.8), (830.61, 0.35, 2.3), (1174.66, 0.22, 2.9)]):
            v = math.sin(2 * math.pi * f * t) * math.exp(-t * dec) * amp
            l[i] += v * (1.0 if idx % 2 == 0 else 0.75) * env
            r[i] += v * (0.75 if idx % 2 == 0 else 1.0) * env
    write_stereo_wav(tmp_dir / "chime.wav", l, r)
    apply_ffmpeg_fx(tmp_dir / "chime.wav", sfx_dir / "mystic_chime.wav", "aecho=0.8:0.88:55|95:0.4|0.25")

    # 7. portal_riser
    n = int(2.8 * SAMPLE_RATE)
    l, r = [0.0] * n, [0.0] * n
    rng = random.Random(303)
    ph1 = ph2 = lp = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        p = t / 2.8
        ph1 += 2 * math.pi * (70.0 * (2.0 ** (2.8 * p))) / SAMPLE_RATE
        ph2 += 2 * math.pi * (105.0 * (2.0 ** (2.8 * p))) / SAMPLE_RATE
        lp = (1.0 - (0.02 + 0.35 * p * p)) * lp + (0.02 + 0.35 * p * p) * rng.uniform(-1.0, 1.0)
        env = (p ** 1.8) * (1.0 if p < 0.94 else max(0.0, (1.0 - p) / 0.06))
        l[i] = r[i] = (0.5 * math.sin(ph1) + 0.35 * math.sin(ph2) + lp * 0.65) * env
    write_stereo_wav(tmp_dir / "riser.wav", l, r)
    apply_ffmpeg_fx(tmp_dir / "riser.wav", sfx_dir / "portal_riser.wav", "aecho=0.8:0.85:40|70:0.35|0.2")

    # 8. epic_braam
    n = int(2.7 * SAMPLE_RATE)
    l, r = [0.0] * n, [0.0] * n
    for i in range(n):
        t = i / SAMPLE_RATE
        env = min(1.0, t / 0.06) * math.exp(-t * 1.05) * env_ad(i, n, 0.04, 0.7) * 0.35
        for idx, f in enumerate([36.71, 73.42, 110.0, 146.83]):
            det = 1.0 + (0.004 if idx % 2 == 0 else -0.004)
            l[i] += math.tanh(sum(math.sin(2 * math.pi * f * h * t) / h for h in range(1, 7)) * 0.9) * (0.85 ** idx) * env
            r[i] += math.tanh(sum(math.sin(2 * math.pi * f * det * h * t) / h for h in range(1, 7)) * 0.9) * (0.85 ** idx) * env
    write_stereo_wav(tmp_dir / "braam.wav", l, r)
    apply_ffmpeg_fx(tmp_dir / "braam.wav", sfx_dir / "epic_braam.wav", "lowpass=f=1800,aecho=0.8:0.88:50|95:0.45|0.3,alimiter=limit=0.95")

    # 9. forge_clang
    n = int(1.45 * SAMPLE_RATE)
    l, r = [0.0] * n, [0.0] * n
    rng = random.Random(512)
    for i in range(n):
        t = i / SAMPLE_RATE
        env = min(1.0, t / 0.002) * env_ad(i, n, 0.002, 0.35) * 0.36
        click = rng.uniform(-1.0, 1.0) * math.exp(-t * 85.0) * 0.55
        l[i] = click * env
        r[i] = click * 0.9 * env
        for idx, (f, amp, dec) in enumerate([(418.0, 0.9, 3.1), (782.0, 0.72, 3.8), (1195.0, 0.58, 4.6), (1742.0, 0.44, 5.8)]):
            v = math.sin(2 * math.pi * f * t + idx * 0.4) * math.exp(-t * dec) * amp * env
            l[i] += v * (1.0 if idx % 2 == 0 else 0.72)
            r[i] += v * (0.72 if idx % 2 == 0 else 1.0)
    write_stereo_wav(tmp_dir / "forge.wav", l, r)
    apply_ffmpeg_fx(tmp_dir / "forge.wav", sfx_dir / "forge_clang.wav", "highpass=f=180,aecho=0.8:0.86:35|65:0.35|0.22,alimiter=limit=0.95")

    # 10. metal_sizzle
    n = int(2.25 * SAMPLE_RATE)
    l, r = [0.0] * n, [0.0] * n
    rng = random.Random(888)
    pl = pr = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        env = min(1.0, t / 0.04) * math.exp(-t * 1.35) * env_ad(i, n, 0.03, 0.65)
        wl, wr = rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0)
        hpl = (wl - 0.9 * pl) * (1.35 if rng.random() < 0.035 else 0.75)
        hpr = (wr - 0.9 * pr) * (1.35 if rng.random() < 0.035 else 0.75)
        pl, pr = wl, wr
        ring = math.sin(2 * math.pi * 2420.0 * t) * math.exp(-t * 2.2) * 0.12
        l[i] = (hpl * 0.55 + ring) * env
        r[i] = (hpr * 0.55 + ring * 0.85) * env
    write_stereo_wav(tmp_dir / "sizzle.wav", l, r)
    apply_ffmpeg_fx(tmp_dir / "sizzle.wav", sfx_dir / "metal_sizzle.wav", "highpass=f=1600,lowpass=f=9500,aecho=0.8:0.8:25|45:0.25|0.15,alimiter=limit=0.95")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate procedural BGM + 10 SFX assets.")
    parser.add_argument("--out-dir", default="assets", help="Target directory (creates bgm/ and sfx/)")
    args = parser.parse_args()
    out_dir = Path(args.out_dir).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        generate_mystic_bgm(tmp_dir, out_dir / "bgm")
        generate_sfx_bank(tmp_dir, out_dir / "sfx")
    print(f"Generated BGM & 10 SFX in {out_dir}")


if __name__ == "__main__":
    main()
