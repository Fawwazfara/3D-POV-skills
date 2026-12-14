#!/usr/bin/env python3
"""Clean packaging & global installation helper: guarantees zero .git and zero __pycache__ in exported/installed skills."""
import argparse, pathlib, shutil, sys, zipfile
sys.dont_write_bytecode = True

SKILL_ROOT = pathlib.Path(__file__).resolve().parent.parent
EXCLUDE_DIRS = {".git", "__pycache__", "dist", "_frames", ".venv", "venv"}
EXCLUDE_EXTS = {".pyc", ".pyo", ".mp4", ".wav"}  # Keep bundled assets/sfx/*.wav explicitly


def clean_pycache(root):
    removed = 0
    for p in list(root.rglob("__pycache__")):
        shutil.rmtree(p, ignore_errors=True)
        removed += 1
    for p in list(root.rglob("*.pyc")) + list(root.rglob("*.pyo")):
        p.unlink(missing_ok=True)
        removed += 1
    return removed


def iter_clean_files(root):
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        if p.is_dir():
            continue
        # Allow bundled assets/sfx/*.wav while skipping stray temporary *.wav/*.mp4 at top/project paths
        if p.suffix.lower() == ".wav" and not (len(rel.parts) >= 2 and rel.parts[0] == "assets"):
            continue
        if p.suffix.lower() in {".pyc", ".pyo", ".mp4"}:
            continue
        yield p, rel


def install_global():
    target = pathlib.Path.home() / ".gemini" / "config" / "skills" / SKILL_ROOT.name
    if target.is_symlink() or target.is_file():
        target.unlink()
    elif target.exists():
        shutil.rmtree(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    for src, rel in iter_clean_files(SKILL_ROOT):
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    assert_clean(target)
    print(f"Installed clean global skill (no .git / __pycache__): {target}")


def build_zip(out_zip):
    out_p = pathlib.Path(out_zip).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_p, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for src, rel in iter_clean_files(SKILL_ROOT):
            zf.write(src, arcname=f"{SKILL_ROOT.name}/{rel.as_posix()}")
    print(f"Built clean distributable zip: {out_p} ({out_p.stat().st_size / 1048576:.2f} MB)")


def assert_clean(path):
    bad = [p for p in pathlib.Path(path).rglob("*") if p.name in {".git", "__pycache__"} or p.suffix in {".pyc", ".pyo"}]
    if bad:
        raise RuntimeError(f"Package hygiene check failed! Found forbidden files: {bad}")
    print(f"Hygiene check PASS (0 .git / __pycache__): {path}")


def main():
    ap = argparse.ArgumentParser(description="Clean __pycache__, install clean global copy, or export distributable zip")
    ap.add_argument("--install-global", action="store_true", help="Sync clean copy (no .git/__pycache__) to ~/.gemini/config/skills/")
    ap.add_argument("--zip", help="Write clean distributable zip package")
    ap.add_argument("--check", help="Assert target directory has zero .git and __pycache__")
    args = ap.parse_args()

    n = clean_pycache(SKILL_ROOT)
    print(f"Cleaned {n} __pycache__/pyc entries from {SKILL_ROOT}")

    if args.install_global:
        install_global()
    if args.zip:
        build_zip(args.zip)
    if args.check:
        assert_clean(args.check)


if __name__ == "__main__":
    main()
