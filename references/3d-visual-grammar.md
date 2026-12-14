# 3D Low-Poly POV Visual & Audio Grammar

## 1. Typography (Distinct from `duasisi-storyskills`!)
- **NEVER use `Fraunces`** here.
- **Story Captions**: `InstrumentSerif` (thin high-contrast editorial serif, italic `62px`, warm off-white `#FBF8F3`, warm fiery highlight `#FF9A4D`, crisp dark drop shadow).
- **Top-Left Telemetry HUD**: `InstrumentSans` (uppercase `17–18px` labels) + `GeistMono` (tabular `30–44px` live numbers, danger crimson `#FF6B4A`, `--- BPM` offset `>= 96px` so dashes never touch `BPM`).

## 2. Three.js WebGL Performance & Visual Rules (`lib/pov_kit.js`)
1. **720×1280 WebGL → Lanczos 1080×1920**: Render Three.js at `720×1280` with `antialias: false` and `BasicShadowMap (512×512)` (~4–6× faster on CPU SwiftShader WebGL), then upscale with `lanczos` while keeping the 2D HUD & `InstrumentSerif` overlay native **`1080×1920`**.
2. **Always set `fog: false` on Sky Hazards & Explosions**: Comets, meteor tails, lightning, suns, mushroom fireballs, and shockwave rings MUST use `fog: false` so atmospheric haze never washes them out.
3. **Overtaking Motion from Behind**: To sell a true stampede or chase, spawn 3–5 voxel actors starting **behind `camera.position.z` (`camZ + 14`)** and sprint them rapidly past the left and right edges of the lens!
4. **First-Person Fall Climax**: Dropping `camY` to `~0.58`, rolling `~0.24 rad`, and pitching `~+1.18 rad` straight up at the sky creates an unforgettable helpless POV right before a final hazard slams into the camera.

## 3. Zero-VO Audio Punch (`scripts/mix_pov_audio.py`)
- Never rely on `explosion/far` alone (its peak is delayed and soft). Combine **`earshot make --sound explosion/near`** + **`--sound boom/heavy`** + synthesized **shockwave crack & sub-bass pitch drop (`110 Hz → 24 Hz`)** right on the exact frame of impact!
- Sync the lub-dub heartbeat dynamically to the HUD BPM curve, and cut ambient chaos abruptly on the final direct hit (`cut_silence_t`) into a subtle tinnitus ring + haunting piano chord.
- Master every mix with two-pass EBU R128 `loudnorm` at **`-16 LUFS` / `-3.5 dBTP`**.

