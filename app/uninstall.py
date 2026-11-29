# Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
"""PixelBreath.exe --uninstall: remove the program, never the user's work (Documents\\PixelBreath)."""
import subprocess
import sys
from pathlib import Path

import install_common as ic
from install_common import tr


def _work_dir():
    try:
        import paths
        return str(paths.data_root())
    except Exception:
        return r"Documents\PixelBreath"


def run():
    install_dir = Path(sys.executable).parent
    yes = "--yes" in sys.argv                                  # no questions (scripts, tests)
    work = _work_dir()
    try:
        import tkinter
        from tkinter import messagebox
        root = tkinter.Tk()
        root.withdraw()
        if not yes and not messagebox.askyesno(tr("卸载 PixelBreath", "Uninstall PixelBreath"),
                                               tr(f"要卸载 PixelBreath 吗？\n\n你的作品（{work} 里的图、部件、导出文件）不会被删除。",
                                                  f"Uninstall PixelBreath?\n\nYour work (the pictures, parts and exports in {work}) is not deleted.")):
            return 0
    except Exception:
        pass
    ic.remove_shortcuts()
    ic.unregister()
    # the program cannot delete the folder it is running from: let a detached shell do it a moment after we exit
    # (one command string, not a list: a list would escape the quotes around the path and cmd.exe would not delete anything)
    subprocess.Popen('cmd /c ping 127.0.0.1 -n 3 >nul & rmdir /s /q "%s"' % install_dir, creationflags=ic.NO_WINDOW | 0x00000200, close_fds=True)
    try:
        if not yes:
            messagebox.showinfo("PixelBreath", tr(f"已卸载。\n\n你的作品还在“{work}”里，想删可以自己删除那个文件夹。",
                                                  f"Uninstalled.\n\nYour work is still in \"{work}\"; delete that folder yourself if you no longer need it."))
    except Exception:
        pass
    return 0
