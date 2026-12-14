#!/usr/bin/env python3
"""Deterministic verification gate: 2s contact sheet (Pillow) + ffprobe streams + ffmpeg loudnorm metrics -> written report."""
import argparse, json, math, os, pathlib, re, shutil, subprocess, sys
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw


def make_contact_sheet(video_path, out_dir, step_sec=2.0, cols=5):
    frames_dir = out_dir / "_verify_frames"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(video_path),
        "-vf", f"fps=1/{step_sec}", "-start_number", "0",
        str(frames_dir / "f_%04d.jpg"),
    ], check=True)

    imgs = sorted(frames_dir.glob("f_*.jpg"))
    sample = Image.open(imgs[0])
    tw = 270
    th = int(round(tw * sample.height / sample.width))
    rows = math.ceil(len(imgs) / cols)
    pad = 12
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad + 24) + pad), (12, 12, 16))
    draw = ImageDraw.Draw(sheet)

    for idx, p in enumerate(imgs):
        thumb = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(idx, cols)
        x = pad + c * (tw + pad)
        y = pad + r * (th + pad + 24)
        sheet.paste(thumb, (x, y))
        sec = int(round(idx * step_sec))
        draw.text((x + 6, y + th + 4), f"{sec // 60:02d}:{sec % 60:02d}", fill=(240, 232, 220))

    sheet_path = out_dir / "contact_sheet.jpg"
    sheet.save(sheet_path, quality=92)
    shutil.rmtree(frames_dir, ignore_errors=True)
    return sheet_path, len(imgs)


def run_ffprobe(video_path):
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
         "-of", "json", str(video_path)],
        capture_output=True, text=True, check=True,
    )
    data = json.loads(p.stdout)
    v_stream = next((s for s in data["streams"] if s["codec_type"] == "video"), {})
    a_stream = next((s for s in data["streams"] if s["codec_type"] == "audio"), {})
    return {
        "duration": float(data["format"]["duration"]),
        "size_mb": float(data["format"]["size"]) / (1024 * 1024),
        "width": int(v_stream.get("width", 0)),
        "height": int(v_stream.get("height", 0)),
        "fps": v_stream.get("r_frame_rate", ""),
        "v_codec": v_stream.get("codec_name", ""),
        "a_codec": a_stream.get("codec_name", ""),
        "sample_rate": int(a_stream.get("sample_rate", 0)),
        "channels": int(a_stream.get("channels", 0)),
    }


def measure_loudnorm(video_path):
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path),
         "-vn", "-af", "loudnorm=I=-16:TP=-3.5:LRA=11:print_format=json",
         "-f", "null", os.devnull],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[\s\S]*\}", p.stderr)
    return json.loads(m.group(0)) if m else {}


def main():
    ap = argparse.ArgumentParser(description="Verify POV MP4: 2s contact sheet + ffprobe + loudnorm + written report")
    ap.add_argument("--video", required=True, help="Final MP4 path to verify")
    ap.add_argument("--out-dir", required=True, help="Directory to write contact_sheet.jpg and verification_report.md")
    ap.add_argument("--step", type=float, default=2.0, help="Frame interval for contact sheet (default: 2.0s)")
    args = ap.parse_args()

    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    vp = pathlib.Path(args.video).resolve()

    probe = run_ffprobe(vp)
    loud = measure_loudnorm(vp)
    sheet_path, tiles = make_contact_sheet(vp, out_dir, step_sec=args.step)

    i_val = float(loud.get("input_i", -99))
    tp_val = float(loud.get("input_tp", 0))
    lufs_ok = -18.0 <= i_val <= -14.0 and tp_val <= -1.0
    res_ok = probe["width"] >= 900 and probe["height"] >= 1600
    aud_ok = probe["sample_rate"] == 48000 and probe["channels"] == 2

    report = f"""# POV Verification Report — {vp.name}

- **Video**: `{vp}` ({probe['size_mb']:.2f} MB)
- **ffprobe Resolution & Codec**: `{probe['width']}x{probe['height']}` | `{probe['v_codec']}` @ `{probe['fps']}` -> `{'PASS' if res_ok else 'FAIL (min 900x1600)'}`
- **ffprobe Duration**: `{probe['duration']:.3f}s`
- **ffprobe Audio**: `{probe['a_codec']}` | `{probe['sample_rate']} Hz` | `{probe['channels']} ch` -> `{'PASS' if aud_ok else 'FAIL'}`
- **ffmpeg loudnorm**: `I = {loud.get('input_i', 'N/A')} LUFS` | `TP = {loud.get('input_tp', 'N/A')} dBTP` | `LRA = {loud.get('input_lra', 'N/A')} LU` -> `{'PASS' if lufs_ok else 'WARN (target ~-16 LUFS)'}`
- **Contact Sheet ({tiles} frames @ {args.step:.1f}s)**: `{sheet_path}`

## Visual Contact-Sheet Checklist (Inspect `contact_sheet.jpg` & Record Notes)
- [ ] No text overlap or clipped HUD units (`--- BPM` / metric spacing clean)
- [ ] Close-up face/reaction frame readable and expressive
- [ ] Transitions, flashes, and ending reflective prompt land cleanly within safe zones
"""
    rep_path = out_dir / "verification_report.md"
    rep_path.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
