# Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
"""What the installer and the uninstaller share: where the program goes, shortcuts, the 'Apps & features' entry."""
import base64
import os
import subprocess
from pathlib import Path

APP_NAME = "PixelBreath"
APP_ID = "PixelBreath"
EXE = "PixelBreath.exe"
REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\PixelBreath"
# the same program under an earlier name: (its shortcut / start-menu name, its exe, its 'Apps & features' key)
LEGACY = [("像素精灵", "PixelSprite.exe", r"Software\Microsoft\Windows\CurrentVersion\Uninstall\PixelSprite")]
NO_WINDOW = 0x08000000


def zh():
    """Is Windows shown in Chinese? The installer, the uninstaller and start-up errors follow it."""
    try:
        import ctypes
        return (ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF) == 0x04
    except Exception:
        return False


def tr(zh_text, en_text):
    return zh_text if zh() else en_text


def default_install_dir():
    return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Programs" / APP_NAME


def start_menu_dir():
    return Path(os.environ.get("APPDATA", str(Path.home()))) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / APP_NAME


def desktop_dir():
    try:
        import ctypes
        from ctypes import wintypes
        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf) == 0 and buf.value:
            return Path(buf.value)
    except Exception:
        pass
    return Path.home() / "Desktop"


def make_shortcut(lnk, target, workdir, description=""):
    """A .lnk file through the Windows scripting host (PowerShell is on every Windows; -EncodedCommand keeps Chinese paths intact)."""
    Path(lnk).parent.mkdir(parents=True, exist_ok=True)
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');$s.TargetPath='%s';$s.WorkingDirectory='%s';"
          "$s.IconLocation='%s,0';$s.Description='%s';$s.Save()") % tuple(str(x).replace("'", "''") for x in (lnk, target, workdir, target, description))
    enc = base64.b64encode(ps.encode("utf-16-le")).decode()
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", enc], creationflags=NO_WINDOW, check=True, timeout=60)


def register(install_dir, version, size_kb):
    import winreg
    exe = str(Path(install_dir) / EXE)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_KEY) as k:
        for name, val in (("DisplayName", APP_NAME), ("DisplayVersion", version), ("Publisher", "PixelBreath contributors"),
                          ("InstallLocation", str(install_dir)), ("DisplayIcon", exe), ("UninstallString", f'"{exe}" --uninstall')):
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, val)
        for name, val in (("NoModify", 1), ("NoRepair", 1), ("EstimatedSize", int(size_kb))):
            winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, val)


def unregister():
    import winreg
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, REG_KEY)
    except OSError:
        pass


def remove_legacy():
    """Remove the program installed under an earlier name: its files, shortcuts and 'Apps & features' entry.
    The user's work (Documents\\<old name>) is never touched; PixelBreath moves it to Documents\\PixelBreath on its next start."""
    import shutil
    import winreg
    for name, exe, key in LEGACY:
        loc = None
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
                loc = winreg.QueryValueEx(k, "InstallLocation")[0]
        except OSError:
            pass
        if loc and (Path(loc) / exe).is_file():               # only a folder that really is the old program
            shutil.rmtree(loc, ignore_errors=True)
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)
        except OSError:
            pass
        shutil.rmtree(start_menu_dir().parent / name, ignore_errors=True)
        try:
            (desktop_dir() / f"{name}.lnk").unlink()
        except OSError:
            pass


def remove_shortcuts():
    import shutil
    shutil.rmtree(start_menu_dir(), ignore_errors=True)
    try:
        (desktop_dir() / f"{APP_NAME}.lnk").unlink()
    except OSError:
        pass
