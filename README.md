# pov-sejarah-skills

Skill Antigravity reusable untuk memproduksi video **First-Person 3D Low-Poly / Voxel POV Sejarah Bumi & Survival** format vertikal **9:16 (`1080×1920`, 24 fps)** tanpa voice-over narator (*zero-VO*): murni kamera POV 3D (`Three.js`), HUD telemetri real-time (`GeistMono` + `InstrumentSans`), teks sinematik (`InstrumentSerif`), serta audio imersif [`earshot`](https://github.com/Leonxlnx/earshot) + ledakan sub-bass + detak jantung sinkron HUD.

Mendukung render **1 video cepat (`--langs id`)** saat revisi, maupun **1× render 3D → multi-bahasa (`--langs id,en,clean`)** untuk TikTok/Reels (ID) & YouTube Shorts (EN) sekaligus.

---

## Struktur Skill

```text
pov-sejarah-skills/
├── SKILL.md                      # Panduan alur kerja agent Antigravity
├── README.md                     # Dokumentasi instalasi & pemakaian
├── lib/
│   ├── three.min.js              # Three.js r149 UMD offline
│   └── pov_kit.js                # Toolkit 3D Low-Poly (terrain, pohon, komet, jamur api, dinosaurus, manusia voxel, POV loop)
├── looks/fonts/                  # Bundled font SIL OFL (InstrumentSerif, InstrumentSans, GeistMono)
├── assets/sfx/                   # Bundled Foley SFX earshot (jungle, meteor_roar, explosion_near, boom_heavy, stampede, firestorm)
├── templates/
│   ├── scene_3d_template.html    # Starter scene 3D Three.js (720x1280 WebGL cepat)
│   └── overlay_2d_template.html  # Overlay HUD & teks InstrumentSerif native 1080x1920 (ID/EN)
├── references/
│   ├── pov-formula.md            # Formula 5 babak POV Sejarah Bumi + bank ide episode
│   └── 3d-visual-grammar.md      # Aturan visual 3D low-poly (fog: false, overtake dari belakang, fall climax) & audio punch
└── scripts/
    ├── check_env.py              # Cek Python, ffmpeg/ffprobe, Playwright WebGL, earshot
    ├── gen_sfx.py                # Salin SFX bawaan atau generate custom via `earshot make`
    ├── mix_pov_audio.py          # Mixer zero-VO (SFX + ledakan berlapis + meteor dive + detak jantung + piano -> -16 LUFS)
    └── render_pov.py             # Render 3D WebGL -> MP4 (default 1 video: --langs id; atau --langs id,en,clean)
```

---

## Instalasi ke Antigravity

Salin atau symlink folder `pov-sejarah-skills/` ke salah satu lokasi berikut:

- **Per-proyek:** `<root-proyek>/.agents/skills/pov-sejarah-skills/`
- **Global (Linux/macOS):** `~/.gemini/config/skills/pov-sejarah-skills/`
- **Global (Windows):** `%USERPROFILE%\.gemini\config\skills\pov-sejarah-skills\`

---

## Persiapan Environment

1. Pastikan **Python 3.10+** serta **`ffmpeg` & `ffprobe`** tersedia di `PATH`.
2. Pasang dependensi Python + Chromium Playwright:
   ```bash
   pip install playwright numpy scipy
   python -m playwright install chromium
   ```
   *(Opsional untuk generate SFX custom baru: pasang [`Leonxlnx/earshot`](https://github.com/Leonxlnx/earshot)).*
3. Verifikasi environment & dukungan WebGL headless:
   ```bash
   python scripts/check_env.py
   ```

---

## Contoh Pemakaian Cepat

```bash
# 1. Siapkan folder SFX
python scripts/gen_sfx.py --out-dir audio/sfx

# 2. Mix audio master zero-VO (-16 LUFS)
python scripts/mix_pov_audio.py --plan audio/audio_plan.json --sfx-dir audio/sfx --out audio/mix.wav

# 3. Render 1 video Indonesia cepat (default)
python scripts/render_pov.py --scene scene_3d.html --overlay overlay_2d.html --audio audio/mix.wav --out-prefix ./dino-pov --dur 36 --langs id

# Atau render 1x 3D -> langsung dapat versi ID + EN + Clean sekaligus:
python scripts/render_pov.py --scene scene_3d.html --overlay overlay_2d.html --audio audio/mix.wav --out-prefix ./dino-pov --dur 36 --langs id,en,clean
```

---

## Lisensi

- `lib/three.min.js` — Three.js (MIT License).
- `looks/fonts/` — SIL Open Font License 1.1 (lihat [`looks/fonts/LICENSES.txt`](looks/fonts/LICENSES.txt)).
- Seluruh script, `lib/pov_kit.js`, dan dokumentasi dibuat khusus untuk workflow `pov-sejarah-skills`.

