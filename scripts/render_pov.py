#!/usr/bin/env python3
"""Render First-Person 3D POV scene ONCE (720x1280 WebGL -> Lanczos 1080x1920) + requested language overlays (default: id only)."""
import argparse, asyncio, base64, multiprocessing, os, pathlib, shutil, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from playwright.async_api import async_playwright


async def _worker_async(job):
    k, nw, N, fps, dur, uri, fr, ext, is_gl, vw, vh = (
        job["k"], job["nw"], job["N"], job["fps"], job["dur"],
        job["uri"], job["fr"], job["ext"], job["is_gl"], job["vw"], job["vh"],
    )
    dt = 1.0 / fps
    frames = list(range(k, N, nw))
    launch_args = ["--no-sandbox"] if sys.platform.startswith("linux") else []
    if is_gl:
        launch_args += ["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"]
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=launch_args)
        page = await browser.new_page(viewport={"width": vw, "height": vh}, device_scale_factor=1)
        await page.goto(uri, wait_until="load")
        await page.evaluate("window.__seek(0)")
        for idx in frames:
            t = min(dur, idx * dt)
            b64 = await page.evaluate(f"window.__renderFrameB64({t:.6f})")
            with open(os.path.join(fr, f"{idx:05d}.{ext}"), "wb") as f:
                f.write(base64.b64decode(b64))
        await browser.close()
    return len(frames)


def _worker_entry(job):
    return asyncio.run(_worker_async(job))


def _auto_workers():
    cpus = os.cpu_count() or 2
    return max(1, min(4, cpus - 1 if cpus > 2 else cpus))


def render_seq(uri, out_dir, ext, dur, fps, workers, is_gl=False):
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    N = int(round(dur * fps))
    vw, vh = (720, 1280) if is_gl else (1080, 1920)
    t0 = time.time()
    jobs = [dict(k=k, nw=workers, N=N, fps=fps, dur=dur, uri=uri, fr=str(out_dir), ext=ext, is_gl=is_gl, vw=vw, vh=vh) for k in range(workers)]
    with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as ex:
        tot = sum(ex.map(_worker_entry, jobs))
    print(f"Rendered {tot} {ext.upper()} frames ({'3D WebGL' if is_gl else '2D Overlay'}) in {time.time() - t0:.1f}s", flush=True)


def main():
    ap = argparse.ArgumentParser(description="Render 3D POV scene + language overlays into 1080x1920 MP4")
    ap.add_argument("--scene", required=True, help="Path to scene_3d.html")
    ap.add_argument("--overlay", help="Path to overlay_2d.html (required for non-clean outputs)")
    ap.add_argument("--audio", required=True, help="Path to mastered mix.wav")
    ap.add_argument("--out-prefix", required=True, help="Output prefix e.g. ./dino-pov (writes <prefix>-id.mp4 etc.)")
    ap.add_argument("--dur", type=float, required=True, help="Video duration in seconds")
    ap.add_argument("--langs", default="id", help="Comma-separated outputs: id | en | clean | id,en,clean (default: id)")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--crf", type=int, default=17)
    args = ap.parse_args()

    workers = args.workers or _auto_workers()
    targets = [x.strip().lower() for x in args.langs.split(",") if x.strip()]
    out_base = pathlib.Path(args.out_prefix).resolve()
    work_dir = out_base.parent
    fr3d = work_dir / f"_frames_3d_{out_base.name}"

    print(f"=== Rendering 3D Base ({int(round(args.dur * args.fps))} frames @ {args.fps}fps on {workers} workers) ===", flush=True)
    render_seq(pathlib.Path(args.scene).resolve().as_uri(), fr3d, "jpg", args.dur, args.fps, workers, is_gl=True)

    # Single target shortcut (e.g., --langs id): direct composite without intermediate clean MP4!
    if len(targets) == 1 and targets[0] != "clean":
        lang = targets[0]
        fr_ov = work_dir / f"_frames_ov_{out_base.name}_{lang}"
        ov_uri = f"{pathlib.Path(args.overlay).resolve().as_uri()}?lang={lang}"
        render_seq(ov_uri, fr_ov, "png", args.dur, args.fps, workers, is_gl=False)
        out_mp4 = pathlib.Path(f"{out_base}-{lang}.mp4")
        subprocess.run([
            "ffmpeg", "-v", "error", "-y",
            "-framerate", str(args.fps), "-i", f"{fr3d}/%05d.jpg",
            "-framerate", str(args.fps), "-i", f"{fr_ov}/%05d.png",
            "-i", str(pathlib.Path(args.audio).resolve()),
            "-filter_complex", "[0:v]scale=1080:1920:flags=lanczos[bg];[bg][1:v]overlay=0:0:shortest=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[v]",
            "-map", "[v]", "-map", "2:a",
            "-c:v", "libx264", "-preset", "fast", "-crf", str(args.crf),
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "5.1",
            "-movflags", "+faststart", "-af", "apad", "-c:a", "aac", "-b:a", "256k", "-shortest",
            str(out_mp4),
        ], check=True)
        shutil.rmtree(fr3d, ignore_errors=True)
        shutil.rmtree(fr_ov, ignore_errors=True)
        print(f"DONE: {out_mp4} ({out_mp4.stat().st_size / 1048576:.2f} MB)")
        return

    # Multi-target or clean requested: encode clean master ONCE, then fast-overlay each language!
    clean_mp4 = pathlib.Path(f"{out_base}-clean.mp4")
    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-framerate", str(args.fps), "-i", f"{fr3d}/%05d.jpg",
        "-i", str(pathlib.Path(args.audio).resolve()),
        "-vf", "scale=1080:1920:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
        "-c:v", "libx264", "-preset", "fast", "-crf", str(args.crf),
        "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "5.1",
        "-movflags", "+faststart", "-af", "apad", "-c:a", "aac", "-b:a", "256k", "-shortest",
        str(clean_mp4),
    ], check=True)
    shutil.rmtree(fr3d, ignore_errors=True)
    print(f"DONE clean master: {clean_mp4} ({clean_mp4.stat().st_size / 1048576:.2f} MB)")

    for lang in targets:
        if lang == "clean":
            continue
        fr_ov = work_dir / f"_frames_ov_{out_base.name}_{lang}"
        ov_uri = f"{pathlib.Path(args.overlay).resolve().as_uri()}?lang={lang}"
        render_seq(ov_uri, fr_ov, "png", args.dur, args.fps, workers, is_gl=False)
        out_mp4 = pathlib.Path(f"{out_base}-{lang}.mp4")
        subprocess.run([
            "ffmpeg", "-v", "error", "-y",
            "-i", str(clean_mp4),
            "-framerate", str(args.fps), "-i", f"{fr_ov}/%05d.png",
            "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[v]",
            "-map", "[v]", "-map", "0:a",
            "-c:v", "libx264", "-preset", "fast", "-crf", str(args.crf),
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "5.1",
            "-movflags", "+faststart", "-c:a", "copy",
            str(out_mp4),
        ], check=True)
        shutil.rmtree(fr_ov, ignore_errors=True)
        print(f"DONE {lang.upper()}: {out_mp4} ({out_mp4.stat().st_size / 1048576:.2f} MB)")

    if "clean" not in targets:
        clean_mp4.unlink(missing_ok=True)


if __name__ == "__main__":
    main()

