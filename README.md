# PuppetComic — Hybrid 2D Motion Comic AI Video Skill

Skill portabel lintas AI harness untuk membuat video vertikal `9:16` (`1080×1920`, `30 fps`) bergaya **2D Motion Comic** (seperti konten *story time* viral di TikTok & IG Reels) secara lokal tanpa watermark:

- **Background AI Komik Halftone (*Scenery-Only*):** Gambar lingkungan bergaya komik bertinta + *Ben-Day halftone* yang bergerak halus (*Ken Burns*) + sinar *god-rays* sinematik.
- **Karakter HTML/SVG Full Artikulasi:** Rig 2D dengan garis tinta tebal, tekstur halftone, dan sendi terpisah (`head`, `eyes`, `torso`, `cloak`, `shoulder -> elbow -> forearm -> hand`) yang digerakkan GSAP tepat di poros sendinya.
- **Subtitle Karaoke Per Kata + Mixing Audio Otomatis:** Kata aktif menyala terang, kata berikutnya redup, dilengkapi *sidechain ducking* BGM dan SFX.

---

## Struktur Repository

```text
puppetcomic/
├── puppetcomic.md               # File skill utama (lintas AI harness)
├── SKILL.md                     # Entrypoint standar skill (untuk auto-discovery)
├── REQUIREMENTS.md              # Daftar lengkap kebutuhan (ElevenLabs/Gemini TTS, Suno, SFX, Software)
├── kit/
│   ├── build.py                 # CLI utama: stage -> render MP4/stills -> mux audio -> cek Safe Area
│   ├── render.mjs               # Renderer Playwright + GSAP -> FFmpeg (Win/macOS/Linux)
│   ├── sheet.py                 # Generator contact sheet 6-frame dengan kotak Safe Area IG/TikTok
│   ├── mix-audio.py             # Mixer FFmpeg (VO + BGM sidechain ducking + SFX, atau VO + musik Suno bawaan)
│   ├── generate-sfx.py          # Generator offline 10 SFX sinematik + BGM dark ambient
│   ├── align-captions.py        # Ekstraktor timing kata otomatis via FFmpeg silencedetect
│   └── vendor/gsap.min.js       # Bundled GSAP 3.12.5
├── fonts/                       # Bundled WOFF2 (Montserrat 900, Inter Tight 800, Poppins 600)
├── templates/
│   ├── rig-anatomy.md           # Panduan membuat rig karakter SVG full artikulasi tanpa sendi lepas
│   └── background-prompts.md    # Kumpulan prompt background komik halftone (scenery-only)
└── examples/
    └── drdoom-sample/           # Contoh kerja lengkap Doctor Doom (14.6s) siap render
```

---

## Instalasi & Pemakaian di Berbagai AI Harness

### 1. Setup Lokal (Sekali Saja)
Pastikan **Node.js 18+**, **Python 3.9+**, dan **FFmpeg** sudah terpasang, lalu jalankan di dalam folder `puppetcomic/`:

```bash
npm install
# Jika tidak ada Google Chrome di komputer:
npx playwright install chromium
```

### 2. Memasang Skill di AI Harness Pilihanmu
Salin `puppetcomic/` (atau file `SKILL.md` / `puppetcomic.md`) ke lokasi discovery masing-masing harness:

- **Antigravity:** Taruh di `<workspace>/.agents/skills/puppetcomic/SKILL.md` (atau global `~/.gemini/config/skills/puppetcomic/SKILL.md`).
- **Claude Code:** Taruh di `~/.claude/skills/puppetcomic/SKILL.md` atau `.claude/skills/puppetcomic/SKILL.md`.
- **Cursor / Codex / Lainnya:** Taruh di `.agents/skills/puppetcomic/SKILL.md` atau referensikan `@puppetcomic.md` langsung di prompt / rules.

---

## Quick Start (Uji Coba Contoh `drdoom-sample`)

1. **Render 3 preview frame + cek posisi sendi:**
   ```bash
   python kit/build.py examples/drdoom-sample --stills 2.2,6.2,10.0
   ```
2. **Generate bank SFX + BGM bawaan (opsional, offline):**
   ```bash
   python kit/generate-sfx.py --out-dir assets
   ```
3. **Render video penuh MP4 + Contact Sheet Safe Area Instagram:**
   ```bash
   python kit/build.py examples/drdoom-sample --out output/drdoom-sample.mp4
   # Tambah audio:
   python kit/build.py examples/drdoom-sample --audio path/to/audio.wav --out output/drdoom-sample.mp4
   ```

Baca [`REQUIREMENTS.md`](./REQUIREMENTS.md) untuk panduan memilih kombinasi **Voiceover (ElevenLabs / Gemini TTS / Edge-TTS)**, **BGM (Suno / Pixabay / Procedural)**, **SFX**, dan **Background AI**.
