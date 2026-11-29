# Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
"""Where things live.

  code   the program itself (the install folder, or the PyInstaller bundle)      -> read only
  data   the user's work: sprites, parts files, exports, previews, logs           -> Documents\\PixelBreath

Keeping them apart means an update or an uninstall never touches the user's work.
Override the data folder with the environment variable PIXELBREATH_DATA (tests, portable use; PIXELSPRITE_DATA still works).
"""
import os
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))


def code_dir():
    if FROZEN:
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def page_dir():
    """The folder with the HTML pages."""
    return code_dir() / ("segui" if FROZEN else "tools/segui")


def _documents():
    if os.name == "nt":
        try:                                            # the real Documents folder (it may be moved, e.g. into OneDrive)
            import ctypes
            from ctypes import wintypes
            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                return Path(buf.value)
        except Exception:
            pass
    d = Path.home() / "Documents"
    return d if d.exists() else Path.home()


def data_root():
    env = os.environ.get("PIXELBREATH_DATA") or os.environ.get("PIXELSPRITE_DATA")
    if env:
        return Path(env).resolve()
    if FROZEN:
        return installed_data_root(_documents())
    return code_dir()


def installed_data_root(docs):
    """Documents\\PixelBreath. The work of an earlier version (Documents\\像素精灵) is moved there on the first start;
    if it cannot be moved (a file in it is open elsewhere), the old folder keeps being used as it is."""
    import version
    new = Path(docs) / version.APP_NAME
    if not new.exists():
        for old_name in version.LEGACY_NAMES:
            old = Path(docs) / old_name
            if old.is_dir():
                try:
                    old.rename(new)
                except OSError:
                    return old
                break
    return new


def ensure_data_dirs(root):
    for sub in ("data/sprites", "data/inputs/uploads", "data/parts", "exports", "out", "logs"):
        (root / sub).mkdir(parents=True, exist_ok=True)
