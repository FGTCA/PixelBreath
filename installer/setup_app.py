# Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
"""PixelBreath installer: one window, no administrator rights (installs for the current user).

  Setup.exe                         the installation wizard
  Setup.exe /S [/D=PATH] [/NOSC]    silent install (PATH = folder, /NOSC = no shortcuts)
The program files come from payload.zip, bundled inside this exe. The user's work lives in Documents\\PixelBreath and is never touched.
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import zipfile
from pathlib import Path

HERE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import install_common as ic  # noqa: E402
from install_common import tr  # noqa: E402

META = json.loads((HERE / "meta.json").read_text(encoding="utf-8")) if (HERE / "meta.json").exists() else {"version": "dev"}
PAYLOAD = HERE / "payload.zip"


def install(dest, shortcuts=True, desktop=True, progress=lambda f, t: None):
    dest = Path(dest)
    exe = dest / ic.EXE
    if dest.exists():                                          # an upgrade: replace the program files, keep nothing of the old ones
        try:
            shutil.rmtree(dest)
        except OSError as e:
            raise RuntimeError(tr(f"没法替换旧版本（{e}）。请先关闭正在运行的 PixelBreath，再重试。",
                                  f"Could not replace the old version ({e}). Close PixelBreath if it is running and try again."))
    try:
        ic.remove_legacy()                                     # the same program installed under its earlier name
    except Exception:
        pass
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(PAYLOAD) as z:
        names = z.namelist()
        total = sum(i.file_size for i in z.infolist()) or 1
        done = 0
        for i in z.infolist():
            z.extract(i, dest)
            done += i.file_size
            progress(done, total)
    if shortcuts:
        ic.make_shortcut(ic.start_menu_dir() / f"{ic.APP_NAME}.lnk", exe, dest, ic.APP_NAME)
        if desktop:
            ic.make_shortcut(ic.desktop_dir() / f"{ic.APP_NAME}.lnk", exe, dest, ic.APP_NAME)
    ic.register(dest, META["version"], sum(f.stat().st_size for f in dest.rglob("*") if f.is_file()) // 1024)
    return exe


def silent(argv):
    dest = ic.default_install_dir()
    for a in argv:
        if a.upper().startswith("/D="):
            dest = Path(a[3:].strip('"'))
        elif a == "--dir":
            dest = Path(argv[argv.index(a) + 1])
    exe = install(dest, shortcuts="/NOSC" not in [a.upper() for a in argv])
    print("installed:", exe)
    return 0


def wizard():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    try:                                                       # crisp text on high-DPI screens
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    root.title(tr(f"{ic.APP_NAME} 安装向导", f"{ic.APP_NAME} Setup"))
    try:
        root.iconbitmap(str(HERE / "icon.ico"))
    except Exception:
        pass
    root.geometry("580x430")
    root.resizable(False, False)
    BG = "#ffffff"
    root.configure(bg=BG)
    head = tk.Frame(root, bg="#23252d", height=84)
    head.pack(fill="x")
    tk.Label(head, text=f"PixelBreath  v{META['version']}", bg="#23252d", fg="#ffffff", font=("Microsoft YaHei UI", 17, "bold")).place(x=24, y=14)
    tk.Label(head, text=tr("呼吸像素 · 让静态像素立绘动起来：固定网格、拆部件、物理待机动画、导出 GIF",
                                "Bring a still pixel sprite to life: fix the grid, cut parts, physics idle animation, export GIF"), bg="#23252d", fg="#b8bccd", font=("Microsoft YaHei UI", 9)).place(x=26, y=52)
    body = tk.Frame(root, bg=BG)
    body.pack(fill="both", expand=True, padx=24, pady=14)
    tk.Label(body, text=tr("安装位置", "Install to"), bg=BG, font=("Microsoft YaHei UI", 10, "bold")).grid(row=0, column=0, sticky="w")
    path_var = tk.StringVar(value=str(ic.default_install_dir()))
    ent = tk.Entry(body, textvariable=path_var, width=58, font=("Microsoft YaHei UI", 9))
    ent.grid(row=1, column=0, sticky="we", pady=(4, 0))

    def browse():
        d = filedialog.askdirectory(initialdir=str(Path(path_var.get()).parent), title=tr("选择安装位置", "Choose the install folder"))
        if d:
            path_var.set(str(Path(d) / ic.APP_NAME) if Path(d).name != ic.APP_NAME else d)
    tk.Button(body, text=tr("浏览…", "Browse…"), command=browse, font=("Microsoft YaHei UI", 9)).grid(row=1, column=1, padx=(8, 0), pady=(4, 0))
    sc_var, desk_var, run_var = tk.BooleanVar(value=True), tk.BooleanVar(value=True), tk.BooleanVar(value=True)
    tk.Checkbutton(body, text=tr("在开始菜单创建快捷方式", "Add to the Start menu"), variable=sc_var, bg=BG, font=("Microsoft YaHei UI", 9)).grid(row=2, column=0, sticky="w", pady=(14, 0))
    tk.Checkbutton(body, text=tr("在桌面创建快捷方式", "Add a desktop shortcut"), variable=desk_var, bg=BG, font=("Microsoft YaHei UI", 9)).grid(row=3, column=0, sticky="w")
    note = tr("安装不需要管理员权限。\n你的作品（项目、部件、导出的 GIF）保存在“文档\\PixelBreath”，升级和卸载都不会删除它们。\n"
              "以前装过“像素精灵”的话，旧版本会被替换，作品会自动搬过来。全部在本机运行，不联网、不上传。",
              "No administrator rights needed.\nYour work (projects, parts, exported GIFs) is kept in Documents\\PixelBreath; "
              "updating or uninstalling never deletes it.\nEverything runs on this computer: nothing is uploaded.")
    tk.Label(body, text=note, bg=BG, fg="#555", justify="left", font=("Microsoft YaHei UI", 9)).grid(row=4, column=0, columnspan=2, sticky="w", pady=(14, 0))
    bar = ttk.Progressbar(body, length=500, mode="determinate")
    bar.grid(row=5, column=0, columnspan=2, pady=(16, 0), sticky="we")
    status = tk.Label(body, text="", bg=BG, fg="#555", font=("Microsoft YaHei UI", 9))
    status.grid(row=6, column=0, columnspan=2, sticky="w")
    foot = tk.Frame(root, bg="#f0f0f0", height=52)
    foot.pack(fill="x", side="bottom")
    btn = tk.Button(foot, text=tr("安装", "Install"), width=12, font=("Microsoft YaHei UI", 10, "bold"))
    cancel = tk.Button(foot, text=tr("取消", "Cancel"), width=10, command=root.destroy, font=("Microsoft YaHei UI", 10))
    btn.pack(side="right", padx=(8, 20), pady=10)
    cancel.pack(side="right", pady=10)
    state = {"exe": None}

    def work():
        try:
            def prog(a, b):
                root.after(0, lambda: bar.configure(value=100 * a / b))
            root.after(0, lambda: status.configure(text=tr("正在复制文件…", "Copying files…")))
            exe = install(path_var.get(), sc_var.get(), desk_var.get(), prog)
            state["exe"] = exe
            root.after(0, finished)
        except Exception as e:
            root.after(0, lambda: failed(str(e)))

    def finished():
        bar.configure(value=100)
        status.configure(text=tr("安装完成。", "Installed."))
        tk.Checkbutton(body, text=tr("立即启动 PixelBreath", "Start PixelBreath now"), variable=run_var, bg=BG, font=("Microsoft YaHei UI", 9)).grid(row=7, column=0, sticky="w", pady=(8, 0))
        cancel.pack_forget()
        btn.configure(text=tr("完成", "Finish"), state="normal", command=close)

    def failed(msg):
        status.configure(text="")
        messagebox.showerror(tr("安装失败", "Setup failed"), msg)
        btn.configure(state="normal")
        ent.configure(state="normal")

    def close():
        if run_var.get() and state["exe"]:
            subprocess.Popen([str(state["exe"])], cwd=str(Path(state["exe"]).parent), creationflags=ic.NO_WINDOW)
        root.destroy()

    def go():
        btn.configure(state="disabled")
        ent.configure(state="disabled")
        threading.Thread(target=work, daemon=True).start()
    btn.configure(command=go)
    root.mainloop()
    return 0


def main():
    argv = sys.argv[1:]
    if any(a.upper() in ("/S", "/SILENT", "--SILENT") for a in argv):
        return silent(argv)
    return wizard()


if __name__ == "__main__":
    sys.exit(main())
