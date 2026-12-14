#!/usr/bin/env python3
"""Prepare Foley SFX folder via bundled assets/sfx or custom `earshot make` prompts/sounds."""
import argparse, json, pathlib, shutil, subprocess, sys
sys.dont_write_bytecode = True

SKILL_ROOT = pathlib.Path(__file__).resolve().parent.parent
BUNDLED_SFX = SKILL_ROOT / "assets" / "sfx"


def find_earshot():
    venv_bin = pathlib.Path(sys.executable).parent / "earshot"
    return shutil.which("earshot") or (str(venv_bin) if venv_bin.exists() else None)


def main():
    ap = argparse.ArgumentParser(description="Copy bundled POV SFX or generate custom SFX using `earshot make`")
    ap.add_argument("--out-dir", required=True, help="Target SFX folder")
    ap.add_argument("--spec", help="Optional JSON list: [{name, want, sound, dur}]")
    args = ap.parse_args()

    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for wav in BUNDLED_SFX.glob("*.wav"):
        dst = out_dir / wav.name
        if not dst.exists():
            shutil.copy2(wav, dst)
    print(f"Ensured bundled POV SFX in {out_dir}")

    if not args.spec:
        return

    earshot = find_earshot()
    if not earshot:
        print("[WARN] earshot not installed; skipping custom SFX generation.")
        return

    items = json.loads(pathlib.Path(args.spec).read_text(encoding="utf-8"))
    for it in items:
        dst = out_dir / f"{it['name']}.wav"
        cmd = [earshot, "make", "-o", str(dst)]
        if it.get("sound"):
            cmd += ["--sound", it["sound"]]
        if it.get("dur"):
            cmd += ["--dur", str(it["dur"])]
        if it.get("want"):
            cmd.append(it["want"])
        subprocess.run(cmd, check=True)
        print(f"Generated {dst.name} via earshot make")


if __name__ == "__main__":
    main()

