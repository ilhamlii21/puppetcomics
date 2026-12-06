# PuppetComic Requirements & Tool Stack

Semua kebutuhan software lokal, sumber aset eksternal (Voiceover, BGM, SFX, Background), serta alternatif gratis vs berbayar untuk menjalankan skill **`puppetcomic`**.

---

## 1. Software Lokal (Wajib Terpasang)

| Software | Versi Minimal | Fungsi | Cek Instalasi |
|---|---|---|---|
| **Node.js** | `18+` | Menjalankan Playwright + Chromium headless frame renderer | `node -v` |
| **Python** | `3.9+` | Menjalankan script build, align captions, audio mixer, generator SFX, dan safe-area sheet | `python --version` |
| **FFmpeg & FFprobe** | Terbaru (full build) | Encoding H.264/AAC, `silencedetect`, mixing BGM/SFX, dan generate contact sheet | `ffmpeg -version` |
| **Google Chrome / Chromium** | Lokal atau via Playwright | Merender HTML/SVG + GSAP pada resolusi `1080×1920` | Otomatis dideteksi `kit/render.mjs` |
| **GSAP (`3.12.5`) & Fonts** | *Sudah dibundel* | Disertakan langsung di `kit/vendor/gsap.min.js` dan `fonts/` | Tidak perlu install manual |

> **Setup sekali di folder repo `puppetcomic/`:**
> ```bash
> npm install
> ```
> Jika tidak ada Google Chrome terpasang di sistem, jalankan juga:
> ```bash
> npx playwright install chromium
> ```

---

## 2. Voiceover (Narasi Suara)

Pilih salah satu sesuai budget & kebutuhan ekspresi:

| Engine / Layanan | Biaya | Kelebihan | Cocok Untuk |
|---|---|---|---|
| **ElevenLabs** | Berbayar (ada free trial terbatas) | Kualitas akting & *voice cloning* terbaik di industri; mendukung audio tags `[whispers]`, `[dramatic]` | Produksi profesional & konsisten suara khas channel |
| **Google AI Studio (Gemini TTS)** | **Gratis (Free Tier)** | Mendukung tag emosi `[...]` dalam skrip, Bahasa Indonesia sangat natural, pelafalan istilah Inggris (Marvel/Lore) fasih | **Alternatif gratis terbaik ElevenLabs** |
| **Edge-TTS (`edge-tts`)** | **100% Gratis Unlimited** | Tanpa API key, jalan lewat CLI Python, otomatis mengeluarkan timestamp kata (`WordBoundary`) | Produksi massal cepat / testing pipeline |
| **Rekaman Suara Asli + Adobe Podcast Enhance** | **Gratis** | 100% unik, aman dari kebijakan konten berulang (*reused content*) platform | Personal branding jangka panjang |

**Format output yang disarankan:** `.wav` (`48 kHz`) atau `.mp3` disimpan di `<episode>/audio/voiceover.wav` (atau `.mp3`).

---

## 3. Backsound / BGM (Musik Latar)

| Sumber | Biaya | Cara Pakai di `puppetcomic` |
|---|---|---|
| **Suno AI** | Gratis (kuota harian) / Berbayar | Generate musik sinematik/orkestral custom. Jika BGM sudah digabung dengan VO di editor lain, set `"bgm": ""` di `episode.json` |
| **Google Lyria (AI Studio)** | Gratis (Free Tier) | Generate musik instrumental bebas royalti sesuai mood |
| **Pixabay Music / YouTube Audio Library** | **100% Gratis (Bebas Copyright)** | Download `.mp3`/`.wav`, taruh di `assets/bgm/`, lalu `kit/mix-audio.py` akan otomatis mengecilkan BGM saat narator bicara (*sidechain ducking*) |
| **Built-in Generator (`kit/generate-sfx.py`)** | **100% Gratis & Offline** | Menghasilkan BGM dark cinematic D-minor secara prosedural tanpa internet |

---

## 4. SFX (Efek Suara / "Partikel Suara Kecil")

| Sumber | Biaya | Keterangan |
|---|---|---|
| **Built-in (`kit/generate-sfx.py`)** | **100% Gratis & Offline** | Langsung membuat 10 file SFX 48kHz stereo: `shimmer`, `whoosh`, `pop_stamp`, `impact_crash`, `sub_drop`, `mystic_chime`, `portal_riser`, `epic_braam`, `forge_clang`, `metal_sizzle` |
| **ElevenLabs Sound Effects** | Berbayar | Generate SFX spesifik berbasis prompt (misal *"heavy iron mask sizzling on skin"*) |
| **Pixabay SFX / Mixkit** | **100% Gratis** | Download efek transisi (`whoosh`, `riser`, `boom`, `glass shatter`) lalu taruh di `assets/sfx/` |

---

## 5. Background AI Komik Halftone (*Scenery-Only*)

Agar karakter HTML/SVG tetap konsisten dan bebas filter IP karakter:
- **Gunakan AI image generator hanya untuk latar belakang/lingkungan** (tanpa tokoh/karakter manusia di dalam gambar).
- **Layanan yang bisa dipakai:** Google AI Studio / Imagen, Gemini Image, Midjourney, Flux, Leonardo AI, atau Stable Diffusion lokal.
- **Format:** Vertikal `9:16` (`1080×1920` atau rasio 9:16), ekstensi `.png` atau `.jpg`, tanpa teks/watermark.
- Lihat kumpulan prompt siap pakai di [`templates/background-prompts.md`](./templates/background-prompts.md).

---

## 6. Checklist File Sebelum Render Satu Episode

```text
<episode>/
├── audio/
│   ├── voiceover.wav (atau .mp3)   # Narasi suara (ElevenLabs / Gemini TTS / Edge-TTS)
│   └── master-audio.wav            # Hasil mix VO + BGM + SFX dari kit/mix-audio.py
├── bg_cosmos.png                   # 1 atau beberapa gambar background scenery-only 9:16
├── script.txt                      # Naskah dengan tag emosi [...]
├── spec.json                       # Timing subtitle per kata + konfigurasi episode
└── template.html                   # Rig karakter SVG full artikulasi + koreografi GSAP
```
