---
name: pov-sejarah-skills
description: >-
  End-to-end First-Person 3D Low-Poly / AI-Footage POV vertical video (1080x1920) pipeline
  for Earth history and survival storytelling (zero voice-over: Impact & Slow-burn story
  templates, reference style-bible analysis, 1080x1920 Three.js MSAA+PostFX or AI-footage
  compositing, dynamic telemetry HUD, InstrumentSerif captions, earshot SFX, contact-sheet &
  loudnorm verification). Use whenever the user asks for a first-person POV history/disaster
  video, prehistoric survival Short/Reel/TikTok, or zero-VO SFX-driven story video.
---

# POV Sejarah 3D Skills — Emotional First-Person Earth History Pipeline

Create emotionally resonant **First-Person POV** vertical videos (`1080×1920 @ 24fps`, zero voice-over) combining either **Three.js 3D Low-Poly scenes (MSAA + 2048px shadows + Bloom/DoF/Vignette/Grain)** OR **AI-generated footage** with a dynamic telemetry HUD (`GeistMono`), `InstrumentSerif` captions, and `earshot` + cinema audio.

Check dependencies before starting:
```bash
python -B scripts/check_env.py
```

---

## 0. Mandatory Reference Analysis (Do Before Building Any Scene)

Before designing shots or writing code, extract frames every 2 seconds from any user-provided reference video (`nitip/` or `--video`) and generate a `style_bible.md` template:
```bash
python -B scripts/analyze_ref.py --video <ref.mp4> --out-dir <project>/ref_analysis
```
Inspect `<project>/ref_analysis/ref_contact_sheet.jpg` (`read_file`), then fill `<project>/style_bible.md` with exact observed targets:
- Color palette (hex swatches & lighting contrast)
- Average shot lengths & pacing rhythm
- Camera movement & close-up framing style
- Caption entry timestamps & duration
- Transitions (hard cut, flash, dip-to-black, match-cut)

**Follow `<project>/style_bible.md` as your primary creative target** rather than defaulting blindly to generic presets.

---

## 1. Workflow Steps

1. **Choose Template & Scientific Check**: Read [pov-formula.md](./references/pov-formula.md):
   - Pick **`"Impact"`** (2-part: Victim POV + Time-Jump to *Sisi yang Ditinggalkan*) OR **`"Slow-burn"`** (single character + creeping time/metric shifts, no explosions).
   - Verify **all 5 mandatory rules**: character stakes, close-up face/reaction shot, viewer-connecting closing reflection, biological HUD check (NO `BPM` if creature lacks a heart), and cross-episode structural variation.
   - Verify scientific accuracy & certainty level (`Tinggi` / `Sedang` / `Hipotesis`) and write `<project>/video_description.txt` including the required scientific reconstruction/hypothesis disclosure.
2. **Stage SFX & Master Audio (`-16 LUFS`)**:
   - Run [gen_sfx.py](./scripts/gen_sfx.py) (`--out-dir <project>/audio/sfx`).
   - Author `<project>/audio/audio_plan.json` and run [mix_pov_audio.py](./scripts/mix_pov_audio.py).
3. **Build Visual Stage (`3D` OR `AI footage` Mode) + `2D HUD Overlay`**:
   - Read [3d-visual-grammar.md](./references/3d-visual-grammar.md).
   - **3D Mode**: Build `scene_3d.html` from [scene_3d_template.html](./templates/scene_3d_template.html) using [pov_kit.js](./lib/pov_kit.js) (`1080×1920` default, `antialias: true`, shadow `2048`, `createPostFX` Bloom/DoF/Vignette/Grain, `makePixelTexture`, `setFaceExpression` for close-up reactions).
   - **AI Footage Mode**: Prepare `--ai-footage <clip_or_image>` (supports MP4/PNG/JPG) so HUD, captions, and audio composite over AI visuals.
   - Build `overlay_2d.html` from [overlay_2d_template.html](./templates/overlay_2d_template.html) (`InstrumentSerif` captions + varied telemetry HUD).
4. **Render Single Video by Default (`--langs id`)**:
   ```bash
   # 3D Mode (1080x1920, single language during drafts):
   python -B scripts/render_pov.py --scene scene_3d.html --overlay overlay_2d.html --audio audio/mix.wav --out-prefix ./episode --dur 36 --langs id

   # AI Footage Mode:
   python -B scripts/render_pov.py --ai-footage bg_clip.mp4 --overlay overlay_2d.html --audio audio/mix.wav --out-prefix ./episode --dur 36 --langs id
   ```
   Pass `--langs id,en` (or `id,en,clean`) only when releasing multi-language finals.

---

## 2. Mandatory Verification Gate (Written Report Required)

Never rely on raw intuition alone. Run [verify_pov.py](./scripts/verify_pov.py) on every final MP4:
```bash
python -B scripts/verify_pov.py --video episode-id.mp4 --out-dir ./verify
```
This script:
1. Extracts a frame every **2 seconds** into `<out-dir>/contact_sheet.jpg` (`ffmpeg` + Pillow timestamped grid).
2. Measures exact duration, resolution (`1080x1920` / min `900x1600`), fps, and audio stream via `ffprobe`.
3. Measures integrated loudness (`I`), true peak (`TP`), and `LRA` via `ffmpeg loudnorm`.
4. Read `<out-dir>/contact_sheet.jpg` (`read_file`) to inspect every 2s tile for text overlap, HUD clipping, close-up clarity, and transition timing, then report **exact `ffprobe`, `loudnorm`, and visual inspection findings in writing**.

---

## 3. Clean Skill Packaging

Ensure `__pycache__/` and `.git/` are never bundled into an exported or installed skill package (`python -B scripts/package_skill.py --install-global` or `--zip dist/pov-sejarah-skills.zip`).
