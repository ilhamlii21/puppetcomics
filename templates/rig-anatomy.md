# Panduan Rigging Karakter SVG Full Artikulasi (`rig-anatomy.md`)

Gunakan aturan ini saat membuat rig karakter baru (misalnya `Doctor Strange`, `Victor Kecil`, `Reed Richards`, `Thanos`, atau maskot original) agar setiap sendi bergerak mulus di GSAP tanpa pernah lepas (*detached limb*).

---

## 1. Aturan Emas Rotasi Sendi SVG (WAJIB)

**JANGAN PERNAH** memakai GSAP CSS `rotation` + `transformOrigin` langsung pada elemen `<g>` di dalam SVG!  
GSAP menghitung `transformOrigin` berdasarkan *bounding box* dinamis elemen — saat anak sendi bergerak atau ada efek glow (`#energyOrb`), posisi porosnya bergeser dan lengan akan lepas dari bahu.

**SELALU gunakan pola Wrapper `(0, 0)` + Native SVG `rotate(deg)`:**

```xml
<!-- Parent meletakkan pusat sendi bahu tepat di (0, 0) lokal -->
<g transform="translate(134, -92)">
  <g id="rightShoulder">
    <!-- Gambar lengan atas dari (0,0) ke (4, 154) -->
    <path d="..." />

    <!-- Parent siku meletakkan pusat sendi siku tepat di (0, 0) lokal -->
    <g transform="translate(4, 154)">
      <g id="rightElbow">
        <!-- Gambar lengan bawah + tangan + objek efek di tangan -->
        <path d="..." />
        <circle cx="0" cy="0" r="28" /> <!-- Sendi siku bulat -->
      </g>
    </g>

    <!-- Penutup sendi bahu bulat -->
    <circle cx="4" cy="0" r="26" />
  </g>
</g>
```

Lalu gerakkan semua sendi lewat 1 objek JS + `onUpdate`:

```js
const joints = { ls: 12, le: -24, rs: -12, re: 24, headRot: 0, headY: 0 };

function applyJoints() {
  lsEl.setAttribute('transform', `rotate(${joints.ls.toFixed(2)})`);
  leEl.setAttribute('transform', `rotate(${joints.le.toFixed(2)})`);
  rsEl.setAttribute('transform', `rotate(${joints.rs.toFixed(2)})`);
  reEl.setAttribute('transform', `rotate(${joints.re.toFixed(2)})`);
  headEl.setAttribute('transform', `translate(0,${joints.headY.toFixed(2)}) rotate(${joints.headRot.toFixed(2)})`);
}

tl.to(joints, { rs: -122, re: -24, duration: 0.65, ease: 'back.out(1.4)', onUpdate: applyJoints }, 4.2);
```

---

## 2. Daftar Sendi Standar & Urutan Layer SVG (Z-Order)

Susun dari belakang ke depan:
1. `#godRays` & `#particles` — Sinar radial & debu kosmik di belakang karakter.
2. `#cloakBack` — Jubah belakang (diberi goyangan pelan `scaleX` dari `50% 0%`).
3. `#legs` — Kaki/sepatu bot gelap yang menyatu ke vignette bawah.
4. `#torsoGroup` — Tunik + sabuk + gesper + gesper jubah emas + animasi napas (`y: -7` bolak-balik).
5. `#leftShoulder` → `#leftElbow` → `#leftHand` — Lengan kiri penonton.
6. `#rightShoulder` → `#rightElbow` → `#rightHand` (+ `#energyOrb` bila memegang kekuatan) — Lengan kanan penonton.
7. `#headGroup` — Kepala/tudung/topeng/rambut (ditaruh paling atas agar dagu & tudung menimpa bahu secara alami).
   - Di dalam `#headGroup`, siapkan `#eyesGroup` untuk kedipan mata natural (`scaleY: 0.1` selama `0.07s`) dan `.eyeCore` untuk ubah warna mata saat mode kekuatan.

---

## 3. Resep Gaya Komik Tinta + Halftone (Menyatu dengan Background AI)

- **Garis Tinta Tebal:** `stroke="#08090d" stroke-width="7"` hingga `9` dengan `stroke-linejoin="round"`.
- **Tekstur Halftone di Dalam Baju/Armor:** Definisikan `<pattern id="halftoneDark">` & `<pattern id="halftoneLight">` miring `35°`, lalu tumpuk di atas shape warna dasar.
- **Rim-Light (Cahaya Tepi):** Tambahkan garis tipis berwarna cahaya background (`#fde047` / `#facc15` untuk latar emas, `#38bdf8` untuk latar malam dingin) di tepi luar tudung, bahu, dan jubah agar karakter terasa berada di dalam ruangan/dunia yang sama dengan gambar background.
- **Sendi Bulat Gaya Komik/Puppet:** Gunakan lingkaran lapis 3 (`r=28` abu-abu → `r=14` terang → `r=4` titik tengah hitam) di siku untuk mempertahankan ciri khas artikulasi 2D yang ikonik.
