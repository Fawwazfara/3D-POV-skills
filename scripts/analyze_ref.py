#!/usr/bin/env python3
"""Step 0: Mandatory Reference Analysis — extract 2s frames, build contact sheet, sample palette, write style_bible.md."""
import argparse, json, math, os, pathlib, re, shutil, subprocess, sys
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw


def build_contact_sheet(frames_dir, out_jpg, step_sec=2.0, cols=5):
    imgs = sorted(pathlib.Path(frames_dir).glob("frame_*.jpg"))
    if not imgs:
        raise RuntimeError(f"No frames extracted in {frames_dir}")
    sample = Image.open(imgs[0])
    tw = 270
    th = int(round(tw * sample.height / sample.width))
    rows = math.ceil(len(imgs) / cols)
    pad = 12
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad + 24) + pad), (14, 14, 18))
    draw = ImageDraw.Draw(sheet)

    swatches = []
    for idx, p in enumerate(imgs):
        im = Image.open(p).convert("RGB")
        # Sample dominant average RGB of center & upper regions
        small = im.resize((16, 16))
        px = list(small.get_flattened_data()) if hasattr(small, "get_flattened_data") else list(small.getdata())
        avg = tuple(sum(c[i] for c in px) // len(px) for i in range(3))
        swatches.append(f"#{avg[0]:02X}{avg[1]:02X}{avg[2]:02X}")

        thumb = im.resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(idx, cols)
        x = pad + c * (tw + pad)
        y = pad + r * (th + pad + 24)
        sheet.paste(thumb, (x, y))
        sec = int(round(idx * step_sec))
        draw.text((x + 6, y + th + 4), f"{sec // 60:02d}:{sec % 60:02d}", fill=(235, 225, 210))

    sheet.save(out_jpg, quality=90)
    return len(imgs), swatches


def probe_video(video_path):
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height,r_frame_rate,codec_type",
         "-of", "json", str(video_path)],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(p.stdout)
    dur = float(info["format"]["duration"])

    p_lufs = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path), "-vn", "-af", "loudnorm=I=-16:TP=-3.5:LRA=11:print_format=json",
         "-f", "null", os.devnull],
        capture_output=True, text=True,
    )
    m = re.search(r"\{[\s\S]*\}", p_lufs.stderr or "")
    lufs = json.loads(m.group(0)) if m else {}
    return dur, info.get("streams", []), lufs


def main():
    ap = argparse.ArgumentParser(description="Extract 2s contact sheet and create style_bible.md template from a reference video")
    ap.add_argument("--video", required=True, help="Reference MP4 path")
    ap.add_argument("--out-dir", required=True, help="Output directory for contact sheet + style_bible.md")
    ap.add_argument("--step", type=float, default=2.0, help="Frame extraction interval in seconds (default: 2.0)")
    args = ap.parse_args()

    out_dir = pathlib.Path(args.out_dir)
    frames_dir = out_dir / "_ref_frames"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(args.video),
        "-vf", f"fps=1/{args.step}", "-start_number", "0",
        str(frames_dir / "frame_%04d.jpg"),
    ], check=True)

    sheet_path = out_dir / "ref_contact_sheet.jpg"
    count, swatches = build_contact_sheet(frames_dir, sheet_path, step_sec=args.step)
    shutil.rmtree(frames_dir, ignore_errors=True)

    dur, streams, lufs = probe_video(args.video)
    uniq_swatches = list(dict.fromkeys(swatches))[:8]
    bible_path = out_dir / "style_bible.md"
    bible = f"""# Style Bible — Reference Analysis

- **Reference File**: `{pathlib.Path(args.video).name}`
- **Duration**: `{dur:.2f}s` ({count} frames sampled @ {args.step:.1f}s)
- **Measured Loudness**: `I={lufs.get('input_i', 'N/A')} LUFS` | `TP={lufs.get('input_tp', 'N/A')} dBTP` | `LRA={lufs.get('input_lra', 'N/A')} LU`
- **Contact Sheet**: `{sheet_path.name}` (inspect visually before editing below!)
- **Sampled Average Frame Colors**: {', '.join(f'`{h}`' for h in uniq_swatches)}

---

## Observed Visual & Narrative Targets (Fill After Inspecting Contact Sheet)

1. **Color Palette & Lighting Mood**:
   - Act 1 (Calm / Hook): `<e.g. warm dusk amber + soft shadow>`
   - Act 2+ (Crisis / Emotion): `<fill from contact sheet>`
2. **Average Shot Length & Camera Cadence**:
   - `<e.g. 2.5–4.5s per cut; first-person look-down hands + slow tilt-up close-up faces>`
3. **Character Stakes & Emotional Core**:
   - `<What does the POV character have at stake? Where is the close-up reaction?>`
4. **Caption Timing & Safe Zones**:
   - Entry/exit cadence: `<e.g. 1 short line every 3–4s, centered or lower-third, pause >0.4s before hard cut>`
5. **Transitions**:
   - `<e.g. dip-to-black 0.4s, hard impact flash, match-cut on motion>`
"""
    bible_path.write_text(bible, encoding="utf-8")
    print(f"Wrote reference contact sheet ({count} tiles): {sheet_path}")
    print(f"Wrote Style Bible template: {bible_path}")


if __name__ == "__main__":
    main()
