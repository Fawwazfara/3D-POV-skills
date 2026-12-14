#!/usr/bin/env python3
"""Cross-platform environment check (Python, Pillow, ffmpeg/ffprobe, Playwright WebGL 1080x1920, earshot)."""
import importlib, pathlib, shutil, sys
sys.dont_write_bytecode = True

REQUIRED_PY = ["playwright", "numpy", "scipy", "PIL"]
REQUIRED_BIN = ["ffmpeg", "ffprobe"]


def main():
    ok = True
    print(f"Python: {sys.version.split()[0]}")
    for mod in REQUIRED_PY:
        try:
            importlib.import_module(mod)
            print(f"  [OK] python:{mod}")
        except ImportError:
            pkg = "Pillow" if mod == "PIL" else mod
            print(f"  [MISS] python:{mod} -> pip install {pkg}")
            ok = False

    for b in REQUIRED_BIN:
        p = shutil.which(b)
        print(f"  [{'OK' if p else 'MISS'}] bin:{b} -> {p or 'not found'}")
        if not p:
            ok = False

    venv_earshot = pathlib.Path(sys.executable).parent / "earshot"
    earshot = shutil.which("earshot") or (str(venv_earshot) if venv_earshot.exists() else None)
    print(f"  [{'OK' if earshot else 'WARN'}] bin:earshot -> {earshot or 'missing (bundled assets/sfx/*.wav will be used)'}")

    try:
        from playwright.sync_api import sync_playwright
        launch_args = ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"] if sys.platform.startswith("linux") else []
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=launch_args)
            pg = br.new_page(viewport={"width": 1080, "height": 1920})
            pg.set_content("<canvas id=c width=1080 height=1920></canvas><script>const g=c.getContext('webgl2')||c.getContext('webgl');window.__gl=g?g.getParameter(g.RENDERER):'NONE';</script>")
            gl = pg.evaluate("window.__gl")
            br.close()
            print(f"  [{'OK' if gl != 'NONE' else 'MISS'}] playwright WebGL (1080x1920) -> {gl}")
            if gl == "NONE":
                ok = False
    except Exception as exc:
        print(f"  [MISS] playwright WebGL -> {exc}")
        ok = False

    print("\nSTATUS:", "READY" if ok else "INCOMPLETE")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
