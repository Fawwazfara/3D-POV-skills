# pov-sejarah-skills

Skill Antigravity reusable untuk memproduksi video **First-Person POV Sejarah Bumi & Survival** format vertikal **9:16 (`1080×1920`, 24 fps)** tanpa voice-over narator (*zero-VO*): menggabungkan cerita emosional (*Impact* 2-babak & *Slow-burn*), kamera POV 3D (`Three.js` 1080×1920 MSAA + shadow 2048 + Bloom/DoF/Vignette/Film Grain) **atau** mode latar **AI Footage**, HUD telemetri adaptif (`GeistMono` + `InstrumentSans`), teks sinematik (`InstrumentSerif`), serta audio imersif [`earshot`](https://github.com/Leonxlnx/earshot) (`-16 LUFS`).

---

## Fitur Utama & Alur Kerja

1. **Reference Analysis (`scripts/analyze_ref.py`)**: Ekstrak frame tiap 2 detik dari video referensi menjadi contact sheet & kerangka `style_bible.md` (palet warna, durasi shot, gerakan kamera, waktu teks, transisi).
2. **Dua Templat Cerita + Akurasi Sains (`references/pov-formula.md`)**:
   - **`Impact`**: Babak 1 POV korban (dengan taruhan & close-up reaksi) + Babak 2 *time-jump* ke *sisi yang ditinggalkan*.
   - **`Slow-burn`**: 1 tokoh bertahan melewati perubahan lingkungan bertahap tanpa ledakan (hitung waktu + metrik bergeser).
   - Penjagaan biologis & sains: tanpa `BPM` pada makhluk/era tak berjantung (*Snowball Earth*), *Tahun 536 M* pakai anomali suhu `-2°C` & kecerahan matahari, *Karbon* oksigen `30–35%`, *Carnian* fokus satu momen spesifik, serta label kepastian ilmiah wajib di deskripsi video.
3. **Kualitas Visual 3D & Mode AI Footage (`lib/pov_kit.js`, `scripts/render_pov.py`)**:
   - Render 3D native `1080×1920` (min `900×1600`), anti-aliasing MSAA, shadow map `2048×2048`, tekstur piksel prosedural, wajah karakter ekspresif, serta shader **Bloom + Light DoF + Vignette + Film Grain**.
   - Mode `--ai-footage` untuk menempelkan HUD, `InstrumentSerif` captions, dan audio di atas klip/gambar AI eksternal.
4. **Verifikasi Otomatis (`scripts/verify_pov.py`)**: Contact sheet tiap 2 detik (`ffmpeg` + Pillow), `ffprobe`, dan pengukuran `ffmpeg loudnorm`.
5. **Paket Bersih (`scripts/package_skill.py`)**: Export zip atau sinkronisasi ke instalasi global tanpa `.git/` maupun `__pycache__/`.

---

## Struktur Skill

```text
pov-sejarah-skills/
├── SKILL.md                      # Panduan alur kerja agent Antigravity
├── README.md                     # Dokumentasi instalasi & pemakaian
├── lib/
│   ├── three.min.js              # Three.js r149 UMD offline
│   └── pov_kit.js                # Toolkit 3D: MSAA, shadow 2048, PostFX shader, pixel textures, wajah ekspresif
├── looks/fonts/                  # Bundled font SIL OFL (InstrumentSerif, InstrumentSans, GeistMono)
├── assets/sfx/                   # Bundled Foley SFX earshot
├── templates/
│   ├── scene_3d_template.html    # Starter scene 3D 1080x1920 + PostFX + close-up ekspresi
│   └── overlay_2d_template.html  # Overlay HUD adaptif (optional BPM, metrik alternatif) & InstrumentSerif
├── references/
│   ├── pov-formula.md            # Templat Impact & Slow-burn, aturan emosional, akurasi sains
│   └── 3d-visual-grammar.md      # Spesifikasi 1080x1920, PostFX, AI-footage, & audio
└── scripts/
    ├── check_env.py              # Cek Python, Pillow, ffmpeg/ffprobe, Playwright WebGL 1080x1920, earshot
    ├── analyze_ref.py            # Ekstrak frame 2s video referensi -> ref_contact_sheet.jpg + style_bible.md
    ├── gen_sfx.py                # Salin SFX bawaan / generate via `earshot make`
    ├── mix_pov_audio.py          # Mixer zero-VO -> -16 LUFS
    ├── render_pov.py             # Render 3D (1080x1920 / min 900x1600) atau --ai-footage -> MP4
    ├── verify_pov.py             # Contact sheet 2s + ffprobe + loudnorm verification report
    └── package_skill.py          # Paket/install bersih tanpa .git dan __pycache__
```

---

## Instalasi Bersih ke Antigravity

Jangan menyalin `.git/` atau `__pycache__/` ke folder skill terpasang:

```bash
python -B scripts/package_skill.py --install-global
```

Atau cek kebersihan & buat arsip `.zip` siap distribusi:

```bash
python -B scripts/package_skill.py --zip dist/pov-sejarah-skills.zip
```

---

## Lisensi

- `lib/three.min.js` — Three.js (MIT License).
- `looks/fonts/` — SIL Open Font License 1.1 (lihat [`looks/fonts/LICENSES.txt`](looks/fonts/LICENSES.txt)).
