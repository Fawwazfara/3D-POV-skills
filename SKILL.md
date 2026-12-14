---
name: pov-sejarah-skills
description: >-
  End-to-end First-Person 3D Low-Poly / Voxel POV vertical video (1080x1920) pipeline
  for Earth history, prehistoric disasters, and "What If / Gimana Kalau" survival shorts
  (zero voice-over: Three.js WebGL POV + dynamic top-left telemetry HUD + InstrumentSerif
  editorial captions + earshot & layered sub-bass explosion SFX). Use whenever the user
  asks for a first-person 3D POV video, prehistoric/historical disaster simulation
  (dinosaurs, meteor, Carnian rain, 536 AD, Snowball Earth, Carboniferous), or a
  zero-VO SFX-driven Short/Reel/TikTok.
---

# POV Sejarah 3D Skills — First-Person Low-Poly Earth History Pipeline

Modular pipeline to produce immersive **First-Person 3D Low-Poly POV** vertical videos (`1080×1920 @ 24fps`, zero voice-over) with dynamic telemetry HUD (`GeistMono`), crisp editorial captions (`InstrumentSerif` — distinct from Fraunces), and visceral `earshot` + synthesized cinema SFX.

Check dependencies before starting a fresh project:
```bash
python scripts/check_env.py
```

---

## 1. Workflow Steps

1. **Plan the 5-Act POV Beat Sheet**: Read [pov-formula.md](./references/pov-formula.md) to structure the episode (Calm Hook → First Anomaly → Catastrophe Hit → Panic/Overtaking Stampede → Direct Climax Fall & Blackout) and pick the HUD metrics (Era/Year, BPM, Temperature/Oxygen/Rainfall).
2. **Stage SFX & Build Zero-VO Audio Master (`-16 LUFS`)**:
   - Run [gen_sfx.py](./scripts/gen_sfx.py) (`--out-dir <project>/audio/sfx`, optionally `--spec sfx_spec.json` using `earshot make`).
   - Author `<project>/audio/audio_plan.json` (SFX cues, layered explosions synced to exact impact frames, meteor dives, HUD-synced `bpm_curve`, `cut_silence_t`, tinnitus & final piano chord).
   - Run [mix_pov_audio.py](./scripts/mix_pov_audio.py) to generate `<project>/audio/mix.wav`.
3. **Build 3D Low-Poly POV Scene & 2D HUD Overlay**:
   - Read [3d-visual-grammar.md](./references/3d-visual-grammar.md) before authoring the scene.
   - Start from [scene_3d_template.html](./templates/scene_3d_template.html) using bundled [three.min.js](./lib/three.min.js) and [pov_kit.js](./lib/pov_kit.js) (`720×1280` WebGL fast render, `fog: false` on sky hazards/explosions, overtaking actors from behind, first-person fall climax).
   - Build `<project>/overlay_2d.html` from [overlay_2d_template.html](./templates/overlay_2d_template.html) with `InstrumentSerif` captions and `GeistMono` HUD telemetry.
4. **Render Single Video by Default (`--langs id`)**:
   - Render **1 video only** during drafts/revisions to save time and quota:
     ```bash
     python scripts/render_pov.py --scene scene_3d.html --overlay overlay_2d.html --audio audio/mix.wav --out-prefix ./episode --dur 36 --langs id
     ```
   - When the user approves the visual & audio and requests multi-language release, pass `--langs id,en` (or `--langs id,en,clean`) to reuse a single 3D render across all language overlays!

---

## 2. Verification Gate (Mandatory Before Final Delivery)

1. Run `ffprobe` on the output MP4 (`1080x1920`, `24fps`, `48000 Hz` stereo AAC, exact expected duration).
2. Watch and listen to the rendered MP4 (via `read_file`) to verify:
   - Sky hazards/explosions are vividly visible (never washed out by fog), overtaking actors & camera fall read clearly, and `InstrumentSerif` captions + HUD (`--- BPM` spacing) never overlap or clip.
   - Explosions, shockwaves, footsteps, and final direct impact hit on the exact visual frame with clean silence/piano transition at blackout.

