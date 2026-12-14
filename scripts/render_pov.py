#!/usr/bin/env python3
"""Render 3D WebGL (1080x1920 / min 900x1600) OR AI-Footage (video/image) + HUD/Caption overlays -> MP4."""
import argparse, asyncio, base64, multiprocessing, os, pathlib, shutil, subprocess, sys, time
sys.dont_write_bytecode = True
from concurrent.futures import ProcessPoolExecutor
from playwright.async_api import async_playwright


def parse_res(res_str):
    parts = res_str.lower().split("x")
    w, h = int(parts[0]), int(parts[1])
    if w < 900 or h < 1600:
        raise ValueError(f"Resolution {w}x{h} below mandatory quality floor (minimum 900x1600; default 1080x1920).")
    return w, h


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


def render_seq(uri, out_dir, ext, dur, fps, workers, vw, vh, is_gl=False):
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    N = int(round(dur * fps))
    t0 = time.time()
    jobs = [dict(k=k, nw=workers, N=N, fps=fps, dur=dur, uri=uri, fr=str(out_dir), ext=ext, is_gl=is_gl, vw=vw, vh=vh)
            for k in range(workers)]
    with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as ex:
        tot = sum(ex.map(_worker_entry, jobs))
    print(f"Rendered {tot} {ext.upper()} frames ({vw}x{vh} {'3D WebGL' if is_gl else '2D Overlay'}) in {time.time() - t0:.1f}s", flush=True)


def build_ai_footage_master(footage_path, audio_path, out_mp4, dur, fps, crf):
    """Mode AI Footage: normalize external AI video clip or still image (Ken Burns zoom) to 1080x1920 + audio."""
    fp = pathlib.Path(footage_path).resolve()
    ext = fp.suffix.lower()
    is_img = ext in {".png", ".jpg", ".jpeg", ".webp"}
    post_vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,vignette=angle=PI/5,noise=alls=7:allf=t+u"

    if is_img:
        n_frames = int(round(dur * fps))
        vf = (f"scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
              f"zoompan=z='min(zoom+0.0008,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n_frames}:s=1080x1920:fps={fps},"
              f"vignette=angle=PI/5,noise=alls=7:allf=t+u,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p")
        cmd = [
            "ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(fp), "-i", str(audio_path),
            "-vf", vf, "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "5.1", "-movflags", "+faststart",
            "-af", "apad", "-c:a", "aac", "-b:a", "256k", "-shortest", str(out_mp4),
        ]
    else:
        vf = f"{post_vf},fps={fps},scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
        cmd = [
            "ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", str(fp), "-i", str(audio_path),
            "-vf", vf, "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "5.1", "-movflags", "+faststart",
            "-map", "0:v:0", "-map", "1:a:0",
            "-af", "apad", "-c:a", "aac", "-b:a", "256k", "-shortest", str(out_mp4),
        ]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description="Render 3D WebGL (min 900x1600) OR AI-footage + HUD overlays into 1080x1920 MP4")
    ap.add_argument("--scene", help="Path to scene_3d.html (3D mode)")
    ap.add_argument("--ai-footage", help="Path to AI video clip (.mp4/.mov) or image (.png/.jpg) (AI-footage mode)")
    ap.add_argument("--overlay", help="Path to overlay_2d.html (required for non-clean outputs)")
    ap.add_argument("--audio", required=True, help="Path to mastered mix.wav")
    ap.add_argument("--out-prefix", required=True, help="Output prefix e.g. ./episode (writes <prefix>-id.mp4 etc.)")
    ap.add_argument("--dur", type=float, required=True, help="Video duration in seconds")
    ap.add_argument("--res", default="1080x1920", help="3D render resolution (default 1080x1920; minimum 900x1600)")
    ap.add_argument("--langs", default="id", help="Comma-separated outputs: id | en | clean | id,en,clean (default: id)")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--crf", type=int, default=17)
    args = ap.parse_args()

    if not args.scene and not args.ai_footage:
        ap.error("Specify either --scene <scene_3d.html> OR --ai-footage <clip_or_image>.")

    rw, rh = parse_res(args.res)
    workers = args.workers or _auto_workers()
    targets = [x.strip().lower() for x in args.langs.split(",") if x.strip()]
    out_base = pathlib.Path(args.out_prefix).resolve()
    work_dir = out_base.parent
    audio_path = pathlib.Path(args.audio).resolve()

    clean_mp4 = pathlib.Path(f"{out_base}-clean.mp4")

    if args.ai_footage:
        print(f"=== Preparing AI Footage Base ({args.dur:.1f}s @ 1080x1920) ===", flush=True)
        build_ai_footage_master(args.ai_footage, audio_path, clean_mp4, args.dur, args.fps, args.crf)
    else:
        fr3d = work_dir / f"_frames_3d_{out_base.name}"
        print(f"=== Rendering 3D Base ({int(round(args.dur * args.fps))} frames @ {rw}x{rh}, {args.fps}fps on {workers} workers) ===", flush=True)
        render_seq(pathlib.Path(args.scene).resolve().as_uri(), fr3d, "jpg", args.dur, args.fps, workers, rw, rh, is_gl=True)

        scale_vf = "scale=1080:1920:flags=lanczos," if (rw, rh) != (1080, 1920) else ""
        if len(targets) == 1 and targets[0] != "clean":
            lang = targets[0]
            fr_ov = work_dir / f"_frames_ov_{out_base.name}_{lang}"
            ov_uri = f"{pathlib.Path(args.overlay).resolve().as_uri()}?lang={lang}"
            render_seq(ov_uri, fr_ov, "png", args.dur, args.fps, workers, 1080, 1920, is_gl=False)
            out_mp4 = pathlib.Path(f"{out_base}-{lang}.mp4")
            subprocess.run([
                "ffmpeg", "-v", "error", "-y",
                "-framerate", str(args.fps), "-i", f"{fr3d}/%05d.jpg",
                "-framerate", str(args.fps), "-i", f"{fr_ov}/%05d.png",
                "-i", str(audio_path),
                "-filter_complex", f"[0:v]{scale_vf}setsar=1[bg];[bg][1:v]overlay=0:0:shortest=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[v]",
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

        subprocess.run([
            "ffmpeg", "-v", "error", "-y",
            "-framerate", str(args.fps), "-i", f"{fr3d}/%05d.jpg",
            "-i", str(audio_path),
            "-vf", f"{scale_vf}scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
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
        render_seq(ov_uri, fr_ov, "png", args.dur, args.fps, workers, 1080, 1920, is_gl=False)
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
