---
name: puppetcomic
description: >-
  Create 9:16 vertical hybrid 2D Motion Comic videos combining AI-generated
  comic-halftone scenery backgrounds with full-articulated HTML/SVG puppet rigs
  animated via GSAP, word-by-word karaoke captions, and SFX/BGM mixing.
  Use when building story-time explainer reels, lore videos, or articulated
  2D comic character animations locally with zero watermark.
---

# PuppetComic — Hybrid 2D Motion Comic Video Skill

Create vertical `1080×1920` (30 fps) comic storytelling videos locally with **zero watermark**:
- **AI-generated 2D comic halftone scenery** as the environment background (swirling galaxies, castles, labs, mountain forges — no characters inside the AI image so character consistency never breaks).
- **Full-articulated HTML/SVG puppet rigs** driven by GSAP (hierarchical pivoted joints: head, blinking/glowing eyes, breathing torso, swaying cloak, shoulders, round metallic elbow joints, forearms, and hands).
- **Seek-deterministic word-by-word karaoke captions** + comic callouts, mixed with voiceover, BGM, and SFX.

Works across **Antigravity**, **Claude Code**, **Cursor**, **Codex**, or standalone CLI on Windows, macOS, and Linux.

---

## 3-Layer Architecture

```text
Layer 3 (Front) : Karaoke Captions (active white/accent + dimmed upcoming) + Comic Callouts + Safe-Area Scrim
Layer 2 (Middle): Full-Articulated HTML/SVG Puppet Rig (nested <g> joint pivots + halftone patterns + rim-light)
Layer 1 (Back)  : Scenery-Only AI Comic Halftone Background (Ken Burns zoom/mood tint) + Rotating God-Rays + Particles
```

---

## Required Inputs & External Tools

Before starting a new episode, confirm what the user wants to use for each input (full options, free tiers, and setup links are in [`REQUIREMENTS.md`](./REQUIREMENTS.md)):

| Input | Recommended Options | Notes |
|---|---|---|
| **Voiceover** | **ElevenLabs**, **Gemini TTS** (Google AI Studio), **Edge-TTS** (free), or mic recording | Supports `[emotion]` direction tags; output `.wav` or `.mp3` |
| **BGM (Music)** | **Suno AI**, **Google Lyria**, **Pixabay Audio**, or built-in `kit/generate-sfx.py` | Can be baked into the VO file (`bgm: ""`) or mixed separately with auto-ducking |
| **SFX** | **ElevenLabs SFX**, **Mixkit/Pixabay**, or built-in `kit/generate-sfx.py` | 10 procedural cinematic SFX included out of the box |
| **Scenery Background** | Any AI image tool (Gemini/Imagen, Midjourney, Flux) using [`templates/background-prompts.md`](./templates/background-prompts.md) | **Pure scenery only** — never put characters in the AI prompt |
| **Local Runtime** | **Node.js 18+**, **Python 3.9+**, **FFmpeg**, **Chrome/Chromium** (`playwright`) | GSAP 3.12.5 and WOFF2 fonts are bundled inside `kit/vendor/` and `fonts/` |

---

## End-to-End Agent Workflow (7 Steps)

1. **Write the Script with Acting Tags (`script.txt`)**
   - Aim for ~110–240 words (35–95 seconds at ~2.5 words/sec).
   - Add bracketed `[emotion]` cues (`[deep, intriguing storytelling]`, `[whispers, chilling]`, `[sudden intensity]`) for expressive TTS delivery (ElevenLabs v3 / Gemini TTS).
2. **Acquire Voiceover, BGM & SFX**
   - Place raw narration at `<episode>/audio/voiceover.wav` (or `.mp3`).
   - If you need procedural SFX/BGM, run:
     ```bash
     python kit/generate-sfx.py --out-dir assets
     ```
   - Mix VO + optional ducked BGM + timed SFX cues with:
     ```bash
     python kit/mix-audio.py --episode <episode> --assets assets --out <episode>/audio/master-audio.wav
     ```
3. **Generate Scenery-Only Comic Backgrounds**
   - Generate 1–4 vertical `9:16` comic-book halftone environment images using prompts from [`templates/background-prompts.md`](./templates/background-prompts.md).
   - Keep the bottom ~25% darker for caption legibility and strictly forbid text, watermarks, or characters.
4. **Author or Customize the Articulated SVG Puppet Rig (`template.html`)**
   - Follow [`templates/rig-anatomy.md`](./templates/rig-anatomy.md) to build/adapt characters with heavy black ink outlines (`stroke-width: 7–9`), `<pattern>` Ben-Day halftone fills, and rim-light contours matching the background lighting.
   - Define 3–6 distinct acting beats (idle scan, raised-arm power pose, bowed reflective doubt, climax reveal) synchronized to script timestamps.
5. **Align Word-Level Karaoke Captions (`spec.json`)**
   - Run FFmpeg silence detection + word alignment:
     ```bash
     python kit/align-captions.py --audio <episode>/audio/master-audio.wav --phrases <episode>/phrases.json --out <episode>/spec.json
     ```
6. **Render Fast Stills & Inspect Instagram Safe Area (MANDATORY)**
   - Never render a full MP4 before inspecting stills! Run:
     ```bash
     python kit/build.py <episode> --stills 2.0,6.0,10.0
     ```
   - Visually inspect every generated PNG still to verify:
     - All joints (shoulders, elbows, wrists, neck) remain seamlessly connected across every pose.
     - Faces, badges, and karaoke subtitles stay inside the Instagram/TikTok Safe Area (`x: 100..980`, `y: 220..1500`).
7. **Render Final MP4, Mux Audio & Verify Contact Sheet**
   - Run full build:
     ```bash
     python kit/build.py <episode> --audio <episode>/audio/master-audio.wav --out output/<name>.mp4
     ```
   - Verify with `ffprobe` (`1080×1920`, `30fps`, `h264` + `aac`) and inspect the auto-generated 6-frame Safe-Area contact sheet (`output/<name>-sheet.jpg`).

---

## Critical Engineering Rules (Never Violate)

1. **NEVER use GSAP CSS `rotation` + `transformOrigin` on SVG `<g>` joints.**  
   GSAP computes CSS `transformOrigin` relative to an element's dynamic `getBBox()` (which shifts whenever child limbs rotate or blurred glow orbs appear), causing arms and elbows to detach and float!  
   **Always** position each joint at `(0, 0)` inside a parent `<g transform="translate(x, y)">`, animate a plain JS `joints` proxy object, and apply native SVG transforms inside `onUpdate`:
   ```js
   el.setAttribute('transform', `rotate(${joints.rightShoulder.toFixed(2)})`);
   ```
2. **NEVER use `tl.call()` DOM mutations for karaoke subtitles.**  
   Jumping directly to a timestamp (`--stills`) skips or misorders imperative `tl.call()` hooks. **Always** drive captions through a pure, seek-deterministic function `renderCaptionsAtTime(tl.time())` bound via `tl.eventCallback('onUpdate', ...)`.
3. **Respect the Instagram / TikTok Safe Area (`1080×1920`).**  
   Keep top hero badges at `y >= 240`, bottom karaoke captions around `top: 1200–1380` (well above `y = 1500`), and horizontal margins `>= 110px` on both sides.
4. **Always strip video cover art streams with `-vn` in FFmpeg.**  
   Downloaded `.mp3` files from Suno or TTS portals often embed an `mjpeg` album-art stream that breaks audio filter graphs unless `-vn` is passed.
5. **Always verify stills + contact sheet before delivering the final MP4.**
