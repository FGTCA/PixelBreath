# Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
"""Build the Windows app and its installer.

    build_env\\Scripts\\python.exe build\\build.py

  build/dist/PixelBreath/             the program folder (PyInstaller, no console window)
  build/out/PixelBreath-<ver>-Setup.exe   the installer for other people
  build/out/PixelBreath-<ver>-portable.zip  unzip and run, no install

Needs (in build_env): pyinstaller, pywebview, numpy, pillow.  scipy / torch are NOT needed.
"""
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "build"
sys.path.insert(0, str(ROOT / "tools"))
import version  # noqa: E402

PY = sys.executable


def run(cmd, **kw):
    print(">", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def version_file():
    v = tuple(int(x) for x in version.VERSION.split(".")) + (0,) * (4 - len(version.VERSION.split(".")))
    (B / "version_info.txt").write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={v}, prodvers={v}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('080404B0', [
      StringStruct('CompanyName', '{version.COMPANY}'),
      StringStruct('FileDescription', '{version.APP_NAME}'),
      StringStruct('FileVersion', '{version.VERSION}'),
      StringStruct('InternalName', '{version.APP_ID}'),
      StringStruct('LegalCopyright', 'Apache License 2.0'),
      StringStruct('OriginalFilename', '{version.APP_ID}.exe'),
      StringStruct('ProductName', '{version.APP_NAME}'),
      StringStruct('ProductVersion', '{version.VERSION}')])]),
    VarFileInfo([VarStruct('Translation', [2052, 1200])])])
""", encoding="utf-8")


def main():
    for d in ("dist", "work", "out"):
        shutil.rmtree(B / d, ignore_errors=True)
        (B / d).mkdir(parents=True)
    run([PY, B / "make_icon.py"])
    version_file()
    pages = [f"--add-data={ROOT / 'tools' / 'segui' / n};segui" for n in ("home.html", "start.html", "index.html", "help.html", "help_en.html", "draw.html", "theme.css", "icons.js", "smartwand.js", "i18n.js", "lang_en.js", "pixelpad.js", "pixel_fx.js")]
    pages += [f"--add-data={f};samples" for f in sorted((ROOT / 'samples').glob('*')) if f.suffix in ('.png', '.json')]
    excl = [f"--exclude-module={m}" for m in ("torch", "transformers", "scipy", "matplotlib", "pandas", "IPython", "pytest", "numba", "cv2", "sentence_transformers")]
    run([PY, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--windowed", f"--name={version.APP_ID}",
         f"--icon={B / 'icon.ico'}", f"--version-file={B / 'version_info.txt'}",
         f"--distpath={B / 'dist'}", f"--workpath={B / 'work'}", f"--specpath={B / 'work'}",
         f"--paths={ROOT / 'tools'}", f"--paths={ROOT / 'tools' / 'segui'}", f"--paths={ROOT / 'app'}",
         "--hidden-import=server", "--hidden-import=uninstall", "--hidden-import=install_common", *pages, *excl,
         ROOT / "app" / "main.py"])
    prog = B / "dist" / version.APP_ID
    for n, dst in (("LICENSE", "LICENSE.txt"), ("NOTICE", "NOTICE.txt"), ("THIRD_PARTY.txt", "THIRD_PARTY.txt"), ("README.md", "README.md")):
        if (ROOT / n).exists():
            shutil.copy(ROOT / n, prog / dst)
    size = sum(f.stat().st_size for f in prog.rglob("*") if f.is_file())
    print(f"program folder: {size / 1e6:.0f} MB")

    # payload for the installer + the portable zip
    name = f"{version.APP_NAME}-{version.VERSION}"
    payload = B / "work" / "payload.zip"
    with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(prog.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(prog))
    shutil.copy(payload, B / "out" / f"{name}-portable.zip")
    (B / "work" / "meta.json").write_text(json.dumps({"version": version.VERSION}), encoding="utf-8")
    run([PY, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed", f"--name={name}-Setup",
         f"--icon={B / 'icon.ico'}", f"--version-file={B / 'version_info.txt'}",
         f"--distpath={B / 'out'}", f"--workpath={B / 'work' / 'setup'}", f"--specpath={B / 'work'}",
         f"--paths={ROOT / 'app'}", f"--add-data={payload};.", f"--add-data={B / 'work' / 'meta.json'};.", f"--add-data={B / 'icon.ico'};.",
         "--hidden-import=install_common", *excl, ROOT / "installer" / "setup_app.py"])
    for f in sorted((B / "out").glob("*")):
        print(f"  {f.name}  {f.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
