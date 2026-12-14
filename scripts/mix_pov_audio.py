#!/usr/bin/env python3
"""Zero-VO cinematic audio mixer for pov-sejarah-skills: earshot SFX + layered explosions + meteor dives + synced heartbeat + cinema piano -> -16 LUFS."""
import argparse, json, math, os, pathlib, re, subprocess, sys, tempfile
sys.dont_write_bytecode = True
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000


def lp(x, f, order=2):
    b, a = signal.butter(order, float(np.clip(f, 30, SR / 2 - 100)) / (SR / 2))
    return signal.lfilter(b, a, x)


def hp(x, f, order=2):
    b, a = signal.butter(order, float(np.clip(f, 20, SR / 2 - 100)) / (SR / 2), btype="high")
    return signal.lfilter(b, a, x)


def load_stereo(path):
    with tempfile.TemporaryDirectory() as tmp:
        w = pathlib.Path(tmp) / "a.wav"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(path), "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le", str(w)],
            check=True,
        )
        _, a = wavfile.read(str(w))
        a = a.astype(np.float32) / 32768.0
        if a.ndim == 1:
            a = np.stack([a, a], axis=1)
        return a / (float(np.abs(a).max()) + 1e-9)


def place(buf, clip, t0, gain=1.0, pan=0.0, fi=0.02, fo=0.15):
    c = clip.copy()
    n = len(c)
    nfi, nfo = min(n, int(fi * SR)), min(n, int(fo * SR))
    if nfi > 1:
        c[:nfi] *= np.linspace(0.0, 1.0, nfi)[:, None]
    if nfo > 1:
        c[-nfo:] *= np.linspace(1.0, 0.0, nfo)[:, None]
    i0 = int(round(max(0.0, t0) * SR))
    i1 = min(len(buf), i0 + n)
    if i1 <= i0:
        return
    gL, gR = math.cos((pan + 1) * math.pi / 4) * gain, math.sin((pan + 1) * math.pi / 4) * gain
    seg = c[: i1 - i0]
    buf[i0:i1, 0] += seg[:, 0] * gL
    buf[i0:i1, 1] += seg[:, 1] * gR


def synth_explosion(dur=3.4, intensity=1.0, seed=1):
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.arange(n) / SR
    crack = rng.standard_normal(n) * np.exp(-t * 28.0) * 1.15
    sub_f = 110.0 * np.exp(-t * 3.8) + 24.0
    sub = np.sin(np.cumsum(2 * np.pi * sub_f / SR)) * np.minimum(1.0, t / 0.008) * np.exp(-t * 1.35) * 1.35
    bL = lp(rng.standard_normal(n), 420) * np.minimum(1.0, t / 0.02) * np.exp(-t * 1.15) * 0.95
    bR = lp(rng.standard_normal(n), 390) * np.minimum(1.0, t / 0.02) * np.exp(-t * 1.15) * 0.95
    return np.stack([np.tanh((crack + sub + bL) * 1.15) * intensity, np.tanh((crack + sub + bR) * 1.15) * intensity], axis=1).astype(np.float32)


def synth_meteor_dive(dur=2.6, seed=99):
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.arange(n) / SR
    u = t / dur
    whoosh = lp(hp(rng.standard_normal(n), 220), 2600) * (u ** 2.1) * 0.95
    whistle = np.sin(np.cumsum(2 * np.pi * (180.0 + 620.0 * (u ** 2.6)) / SR)) * (u ** 2.2) * 0.35
    return np.stack([lp(whoosh + whistle, 3200), lp(whoosh * 0.96 + whistle, 3000)], axis=1).astype(np.float32)


def eval_curve(pts, t):
    if not pts:
        return 0.0
    if t <= pts[0][0]:
        return float(pts[0][1])
    for i in range(len(pts) - 1):
        t0, v0 = pts[i]
        t1, v1 = pts[i + 1]
        if t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            return v0 + (v1 - v0) * u
    return float(pts[-1][1])


def synth_heartbeat(dur, bpm_curve, stop_t):
    n_tot = int(round(dur * SR))
    out = np.zeros((n_tot, 2), dtype=np.float32)

    def thump(f0, f1, d, amp):
        n = int(SR * d)
        tt = np.arange(n) / SR
        freq = f0 * ((f1 / f0) ** (tt / d))
        s = (np.sin(np.cumsum(2 * np.pi * freq / SR)) * np.minimum(1.0, tt / 0.012) * np.exp(-tt * 14.0) * amp).astype(np.float32)
        return np.stack([s, s], axis=1)

    lub, dub = thump(78, 36, 0.22, 1.0), thump(64, 32, 0.18, 0.65)
    t = 0.6
    while t < stop_t:
        bpm = eval_curve(bpm_curve, t)
        if bpm <= 1:
            break
        g = 0.08 if bpm < 80 else (0.24 if bpm < 130 else 0.36)
        place(out, lub, t, gain=g, fi=0.004, fo=0.04)
        place(out, dub, t + min(0.24, 18.0 / bpm), gain=g * 0.85, fi=0.004, fo=0.04)
        t += 60.0 / bpm
    return out


def synth_piano_and_ring(dur, notes, tinnitus_t=None):
    n_tot = int(round(dur * SR))
    out = np.zeros((n_tot, 2), dtype=np.float64)

    for note in notes:
        t0, midi, d, vel = float(note["t"]), int(note["midi"]), float(note.get("dur", 4.0)), float(note.get("vel", 0.18))
        f = 440.0 * (2.0 ** ((midi - 69) / 12.0))
        n = int(SR * d)
        tt = np.arange(n) / SR
        s = (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 0.9) + 0.35 * np.sin(2 * np.pi * f * 2 * tt) * np.exp(-tt * 1.9)) * np.minimum(1.0, tt / 0.015) * vel
        p = lp(s, 2600)
        i0 = int(t0 * SR)
        i1 = min(n_tot, i0 + len(p))
        if i1 > i0:
            out[i0:i1, 0] += p[: i1 - i0]
            out[i0:i1, 1] += p[: i1 - i0]

    if tinnitus_t is not None:
        tt = np.arange(n_tot) / SR
        rt = np.maximum(0.0, tt - float(tinnitus_t))
        m = (tt >= float(tinnitus_t)) & (tt < float(tinnitus_t) + 3.6)
        ring = np.sin(2 * np.pi * 2450.0 * rt) * np.minimum(1.0, rt / 0.04) * np.exp(-rt * 1.25) * 0.055 * m
        out[:, 0] += ring
        out[:, 1] += ring

    rng = np.random.default_rng(77)
    t_ir = np.arange(int(SR * 1.8)) / SR
    irL = lp(rng.standard_normal(len(t_ir)) * np.exp(-6.9 * t_ir / 1.5), 2800)
    irR = lp(rng.standard_normal(len(t_ir)) * np.exp(-6.9 * t_ir / 1.5), 2600)
    wL = signal.fftconvolve(out[:, 0], irL)[:n_tot]
    wR = signal.fftconvolve(out[:, 1], irR)[:n_tot]
    res = np.stack([out[:, 0] * 0.68 + wL * 0.38, out[:, 1] * 0.68 + wR * 0.38], axis=1)
    fo = min(n_tot, int(1.0 * SR))
    res[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
    return res.astype(np.float32)


def loudnorm_two_pass(raw_wav, out_wav):
    p1 = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(raw_wav),
         "-af", "loudnorm=I=-16:TP=-3.5:LRA=11:print_format=json", "-f", "null", os.devnull],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[\s\S]*\}", p1.stderr)
    if m:
        st = json.loads(m.group(0))
        af = (f"loudnorm=I=-16:TP=-3.5:LRA=11:measured_I={st['input_i']}:"
              f"measured_TP={st['input_tp']}:measured_LRA={st['input_lra']}:"
              f"measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true")
    else:
        af = "loudnorm=I=-16:TP=-3.5:LRA=11"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw_wav), "-af", af, "-ar", str(SR), str(out_wav)], check=True)


def main():
    ap = argparse.ArgumentParser(description="Build zero-VO POV audio master from audio_plan.json")
    ap.add_argument("--plan", required=True, help="JSON audio plan")
    ap.add_argument("--sfx-dir", required=True, help="Directory with earshot WAVs")
    ap.add_argument("--out", required=True, help="Output mastered WAV (mix.wav)")
    args = ap.parse_args()

    plan = json.loads(pathlib.Path(args.plan).read_text(encoding="utf-8"))
    dur = float(plan["duration"])
    sfx_dir = pathlib.Path(args.sfx_dir)
    n_tot = int(round(dur * SR))
    mix = np.zeros((n_tot, 2), dtype=np.float32)

    cache = {}
    for cue in plan.get("sfx_cues", []):
        fn = cue["file"]
        if fn not in cache:
            p = sfx_dir / fn
            if p.exists():
                cache[fn] = load_stereo(p)
        if fn in cache:
            place(mix, cache[fn], float(cue["time"]), gain=float(cue.get("gain", 0.5)),
                  pan=float(cue.get("pan", 0.0)), fi=float(cue.get("fi", 0.02)), fo=float(cue.get("fo", 0.2)))

    for idx, ex in enumerate(plan.get("explosions", []), 1):
        place(mix, synth_explosion(float(ex.get("dur", 3.0)), float(ex.get("intensity", 0.9)), seed=100 + idx),
              float(ex["time"]), gain=float(ex.get("gain", 0.9)), pan=float(ex.get("pan", 0.0)), fi=0.004, fo=0.6)

    for idx, dv in enumerate(plan.get("meteor_dives", []), 1):
        place(mix, synth_meteor_dive(float(dv.get("dur", 2.6)), seed=300 + idx),
              float(dv["time"]), gain=float(dv.get("gain", 0.75)), pan=float(dv.get("pan", 0.0)), fi=0.35, fo=0.03)

    if plan.get("cut_silence_t") is not None:
        ci = int(float(plan["cut_silence_t"]) * SR)
        fi = min(n_tot - ci, int(0.45 * SR))
        if fi > 1:
            mix[ci : ci + fi] *= np.linspace(1.0, 0.25, fi)[:, None]
        if ci + fi < n_tot:
            mix[ci + fi :] *= 0.18

    if plan.get("bpm_curve"):
        stop_t = float(plan.get("heartbeat_stop_t", dur))
        mix += synth_heartbeat(dur, plan["bpm_curve"], stop_t)

    if plan.get("piano_notes") or plan.get("tinnitus_t") is not None:
        mix += synth_piano_and_ring(dur, plan.get("piano_notes", []), plan.get("tinnitus_t")) * 0.78

    peak = float(np.abs(mix).max())
    if peak > 0.94:
        mix *= (0.94 / peak)

    out_wav = pathlib.Path(args.out)
    raw_wav = out_wav.with_name("raw_mix.wav")
    wavfile.write(str(raw_wav), SR, (np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16))
    loudnorm_two_pass(raw_wav, out_wav)
    raw_wav.unlink(missing_ok=True)
    print(f"Wrote mastered POV audio: {out_wav} ({dur:.1f}s, -16 LUFS)")


if __name__ == "__main__":
    main()

