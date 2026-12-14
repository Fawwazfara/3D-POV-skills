# Visual, Post-Processing & Audio Grammar — 3D POV & AI-Footage Modes

Every creative choice (palette, shot lengths, camera cuts, caption entry times, transitions) should follow the project's **`style_bible.md`** extracted during Step 0 (`Reference Analysis`), using the specifications below as technical quality floors.

---

## 1. Typography & HUD Discipline
- **Captions (`InstrumentSerif`)**: Thin editorial serif (`62px` italic, warm off-white `#FBF8F3`, warm accent highlight, crisp drop shadow). **Never use `Fraunces`.**
- **Telemetry HUD (`InstrumentSans` + `GeistMono`)**: Uppercase labels (`17–18px`) + tabular live counters (`30–44px`). Leave `>= 96px` horizontal spacing before units (`BPM`, `%`, `°C`) so `---` never collides with the unit label.
- **Biological Accuracy**: Switch off `BPM` (`hrLabel: ""`) whenever the POV subject has no heart (e.g., *Snowball Earth*), displaying alternative physical metrics (`metricLabel` / `metric2Label`: Temperature Anomaly, Sun Brightness `%`, Oxygen `%`, Day/Month Counter, Ice Thickness).

---

## 2. 3D WebGL Rendering Floor (`lib/pov_kit.js` & `scripts/render_pov.py`)
1. **Resolution Floor**: Default **`1080×1920`** (minimum accepted `900×1600`, configurable via `--res 1080x1920` or `900x1600`).
2. **Anti-Aliasing & Shadows**: `antialias: true`, `THREE.WebGLRenderTarget` with `samples: 4` (WebGL2 MSAA), and `PCFSoftShadowMap` with minimum **`2048×2048`** shadow map resolution.
3. **Mandatory Post-Processing Shader (`createPostFX` in `lib/pov_kit.js`)**:
   - **Bloom**: Bright-threshold soft glow around fireballs, lightning, sun haze, and torches.
   - **Light Depth-of-Field (DoF)**: Subtle radial/distance edge softness keeping the focal subject crisp (especially expressive during close-up reaction shots).
   - **Vignette**: Cinematic edge darkening drawing attention toward the center frame.
   - **Film Grain**: Subtle temporal monochrome film grain (`~0.03`) to remove sterile CG smoothness.
4. **Pixel Textures & Expressive Character Faces (`lib/pov_kit.js`)**:
   - Use procedural pixel textures (`makePixelTexture`) across terrain, bark, foliage, skin, fabric, and dino scales so low-poly surfaces look richly handcrafted.
   - Characters (`makeVoxelHuman`, `makeTriceratops`, `makeRaptor`) include articulated **eyes, brows, and expressive mouths** controllable via `setFaceExpression(actor, 'calm' | 'shock' | 'fear' | 'sad' | 'determined')` for mandatory close-up reaction shots!
5. **Hazard Visibility**: Set `fog: false` on blazing sky objects (meteors, lightning bolts, distant sun/moon) so atmospheric fog never washes them out.

---

## 3. Mode `"AI footage"` (`--ai-footage`)
When the user supplies AI-generated video clips or images (e.g., Runway/Kling/Midjourney/Nano Banana output):
- Pass `--ai-footage <clip.mp4|image.png>` (or comma-separated list of clips/images stitched cleanly) to `scripts/render_pov.py`.
- `render_pov.py` scales/crops cleanly to `1080×1920`, optionally applies subtle film grain + vignette, composites the native `1080×1920` HUD & `InstrumentSerif` captions (`overlay_2d.html`), and mixes the `mix.wav` audio track.

---

## 4. Audio Mixing (`scripts/mix_pov_audio.py`)
- Pair `earshot` SFX with layered low-end sub-bass drops for `Impact` stories, OR subtle environmental shifts (wind whistling, muffled snowfall, heavy distant thunder, creaking ice, rising drone) for `Slow-burn` stories without artificial explosions.
- Master all mixes via two-pass EBU R128 `loudnorm` to **`-16 LUFS` / `-3.5 dBTP`**.
