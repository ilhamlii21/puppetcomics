#!/usr/bin/env python3
"""
Word-level karaoke caption generator using FFmpeg silencedetect + character-weighted timing.
Usage:
  python kit/align-captions.py --audio <vo.wav> --phrases <phrases.json> --out <spec.json>
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path


def detect_speech_segments(audio_path: Path, noise_db: str = "-35dB", min_silence: float = 0.25) -> tuple[float, list[tuple[float, float]]]:
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(audio_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    total_dur = float(probe.stdout.strip())
    res = subprocess.run(
        ["ffmpeg", "-i", str(audio_path), "-vn", "-af", f"silencedetect=noise={noise_db}:d={min_silence}", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    starts, ends = [], []
    for line in res.stderr.splitlines():
        if "silence_start:" in line:
            starts.append(float(line.split("silence_start:")[1].strip()))
        elif "silence_end:" in line:
            ends.append(float(line.split("silence_end:")[1].split("|")[0].strip()))

    segments: list[tuple[float, float]] = []
    cursor = 0.0
    for s_start, s_end in zip(starts, ends):
        if s_start - cursor > 0.12:
            segments.append((round(cursor, 3), round(s_start, 3)))
        cursor = s_end
    if total_dur - cursor > 0.12:
        segments.append((round(cursor, 3), round(total_dur, 3)))
    return total_dur, segments


def clean_weight(word: str) -> float:
    alnum = re.sub(r"[^a-zA-Z0-9]", "", word)
    punct_bonus = 1.2 if word.endswith((",", ".", "!", "?")) else 0.0
    return max(2.0, float(len(alnum)) + punct_bonus)


def build_word_timings(phrases: list[dict], max_words_per_page: int = 3) -> list[dict]:
    all_words: list[dict] = []
    for p in phrases:
        start, end = float(p["start"]), float(p["end"])
        tokens = p["text"].split()
        highlights = {h.lower() for h in p.get("highlights", [])}
        weights = [clean_weight(tok) for tok in tokens]
        total_w = sum(weights) or 1.0
        dur = max(0.2, end - start)
        cursor = start
        for tok, w in zip(tokens, weights):
            w_dur = dur * (w / total_w)
            norm = tok.lower()
            norm_stripped = re.sub(r"[^a-zA-Z0-9-]", "", norm)
            all_words.append(
                {
                    "text": tok,
                    "start": round(cursor, 3),
                    "end": round(cursor + w_dur, 3),
                    "highlight": (norm in highlights) or (norm_stripped in highlights),
                }
            )
            cursor += w_dur

    pages: list[dict] = []
    idx = 0
    while idx < len(all_words):
        chunk = all_words[idx : idx + max_words_per_page]
        if len(all_words) - (idx + max_words_per_page) == 1 and len(" ".join(w["text"] for w in all_words[idx : idx + 4])) <= 26:
            chunk = all_words[idx : idx + 4]
            idx += 4
        else:
            cut = len(chunk)
            for j, w in enumerate(chunk[:-1]):
                if w["text"].endswith((".", "!", "?")):
                    cut = j + 1
                    break
            chunk = chunk[:cut]
            idx += cut
        pages.append({"start": chunk[0]["start"], "end": chunk[-1]["end"], "words": chunk})

    for i in range(len(pages) - 1):
        gap = pages[i + 1]["start"] - pages[i]["end"]
        if 0 < gap <= 0.35:
            pages[i]["end"] = pages[i + 1]["start"]
    if pages:
        pages[-1]["end"] = round(pages[-1]["end"] + 0.45, 3)
    return pages


def main() -> None:
    parser = argparse.ArgumentParser(description="Build word-level karaoke captionPages into spec.json.")
    parser.add_argument("--audio", required=True, help="Audio file (.wav/.mp3)")
    parser.add_argument("--phrases", required=True, help="JSON file with list of phrase dicts or {phrases: [...]}")
    parser.add_argument("--out", required=True, help="Output spec.json path")
    parser.add_argument("--max-words", type=int, default=3, help="Max words per karaoke caption line")
    args = parser.parse_args()

    audio_path = Path(args.audio).resolve()
    raw = json.loads(Path(args.phrases).read_text(encoding="utf-8"))
    phrases = raw["phrases"] if isinstance(raw, dict) else raw

    total_dur, detected = detect_speech_segments(audio_path)
    if phrases and "start" not in phrases[0]:
        if len(detected) >= len(phrases):
            for p, (st, en) in zip(phrases, detected):
                p["start"], p["end"] = st, en
        else:
            step = total_dur / max(1, len(phrases))
            for i, p in enumerate(phrases):
                p["start"] = round(i * step, 3)
                p["end"] = round((i + 1) * step, 3)

    pages = build_word_timings(phrases, max_words_per_page=args.max_words)
    out_path = Path(args.out).resolve()
    existing = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}
    existing.setdefault("duration", round(total_dur, 2))
    existing["captionPages"] = pages
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(pages)} karaoke pages -> {out_path}")


if __name__ == "__main__":
    main()
