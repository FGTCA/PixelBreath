# Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
"""PixelBreath desktop app: starts the local server and shows it in a window of its own (Windows: WebView2, no browser).

  PixelBreath.exe                 normal start
  PixelBreath.exe --selftest      start the server, exercise every endpoint, exit 0 / 1 (used by the build)
  PixelBreath.exe --browser       use the default web browser instead of a window
  PixelBreath.exe --data DIR      keep the user's files in DIR (default: Documents\\PixelBreath)
  PixelBreath.exe --uninstall     remove the program (the user's files are kept)
"""
import argparse
import json
import os
import sys
import threading
import time
import traceback
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
if not getattr(sys, "frozen", False):                      # from source: the engine lives in ../tools
    sys.path.insert(0, str(HERE.parent / "tools"))
    sys.path.insert(0, str(HERE.parent / "tools" / "segui"))
    sys.path.insert(0, str(HERE))
from install_common import tr  # noqa: E402  (dialog texts follow the Windows language)


def parse_args():
    ap = argparse.ArgumentParser(description="PixelBreath")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--browser", action="store_true")
    ap.add_argument("--no-window", action="store_true", help="only run the server (prints the address)")
    ap.add_argument("--data", default="")
    ap.add_argument("--port", type=int, default=9123)
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--yes", action="store_true", help="with --uninstall: do not ask")
    return ap.parse_args()


def log_to_file(root):
    try:
        f = open(Path(root) / "logs" / "app.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = f                          # a windowed exe has no console: keep the messages
        print(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')} start ===")
    except Exception:
        pass


def fatal(msg):
    try:
        import tkinter
        from tkinter import messagebox
        r = tkinter.Tk()
        r.withdraw()
        messagebox.showerror("PixelBreath", msg)
        r.destroy()
    except Exception:
        print(msg)


def get(url, timeout=10):
    return urllib.request.urlopen(url, timeout=timeout).read()


def post(url, body, timeout=60):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def selftest(base):
    """Every part of the pipeline a user touches, on a tiny sprite. Returns a list of failures."""
    import base64
    import io
    from PIL import Image, ImageDraw
    bad = []

    def check(name, fn):
        try:
            fn()
            print("ok  ", name)
        except Exception as e:
            bad.append(name)
            print("FAIL", name, "->", type(e).__name__, e)

    for page in ("/", "/grid", "/anim", "/help", "/help/en", "/draw"):
        check("page " + page, lambda p=page: (b"<html" in get(base + p).lower()) or (_ for _ in ()).throw(AssertionError("not html")))
    for asset, mark in (("/theme.css", b"{"), ("/icons.js", b"PXI"), ("/smartwand.js", b"SmartWand"), ("/i18n.js", b"setLang"), ("/lang_en.js", b"PB_EN"), ("/pixelpad.js", b"PixelPad")):
        check("asset " + asset, lambda a=asset, m=mark: (m in get(base + a)) or (_ for _ in ()).throw(AssertionError("missing")))
    check("api/about", lambda: json.loads(get(base + "/api/about"))["version"])
    check("api/presets", lambda: len(json.loads(get(base + "/api/presets"))["presets"]) > 10 or (_ for _ in ()).throw(AssertionError("few presets")))
    def sample():
        pj = [q for q in json.loads(get(base + "/api/projects"))["projects"] if q["name"].startswith("示例")]
        assert pj, "the sample characters were not installed"
        for q in pj:                                          # every bundled sample: installed with its parts, and it renders
            assert q["parts"] >= 3, f"sample {q['name']} has no parts"
            spec = json.loads(get(base + "/api/parts?sprite=" + urllib.parse.quote(q["path"])))["spec"]
            assert post(base + "/api/render", {"spec": spec})["report"]["frames"] == spec["frames"]
    check("sample characters", sample)
    im = Image.new("RGBA", (40, 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([12, 4, 28, 24], fill=(250, 220, 200, 255), outline=(30, 20, 30, 255))   # head
    d.rectangle([10, 2, 30, 10], fill=(60, 40, 120, 255))                              # hair
    d.rectangle([10, 25, 30, 55], fill=(60, 120, 220, 255), outline=(20, 30, 60, 255))  # dress
    d.rectangle([14, 56, 18, 68], fill=(250, 220, 200, 255))
    d.rectangle([22, 56, 26, 68], fill=(250, 220, 200, 255))
    d.rectangle([28, 30, 38, 52], fill=(200, 60, 90, 255))                              # a ribbon / tail
    buf = io.BytesIO()
    im.save(buf, "PNG")
    data = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    state = {}

    def imp():
        state["p"] = post(base + "/api/project/import", {"name": "selftest.png", "data": data})["path"]
    check("project import", imp)
    if "p" in state:
        sprite = state["p"]
        mask = [[x, y] for x in range(28, 39) for y in range(30, 53)]
        spec = {"sprite": sprite, "frames": 8, "fps": 10, "sway": 3, "wind": 1,
                "bob": {"on": True, "below_row": 40, "amp": 1, "phase": -0.4},
                "parts": [{"name": "ribbon", "mask": mask, "pivot": [0, 0], "layer": "front", "root": [28, 31], "tip": [36, 52],
                           "arrowAuto": False, "motion": {"type": "phys", "soft": 0.8, "amp": 1, "spread": 0, "depth": 0.6}},
                          {"name": "arm", "mask": [[x, y] for x in range(8, 11) for y in range(26, 40)], "pivot": [0, 0], "layer": "front",
                           "root": [9, 26], "tip": [9, 40], "arrowAuto": False, "motion": {"type": "phys", "rigid": True, "soft": 0.3, "amp": 0.5}},
                          {"name": "glint", "mask": [[18, 12], [19, 12], [20, 12]], "pivot": [0, 0], "layer": "front", "motion": {"type": "twinkle", "rate": 2}}]}
        check("render preview", lambda: post(base + "/api/render", {"spec": spec})["report"]["frames"] == 8 or (_ for _ in ()).throw(AssertionError("frames")))
        check("motion tiles", lambda: len(post(base + "/api/tiles", {"spec": spec, "part": "ribbon", "variants": [{"key": "a", "motion": {"type": "phys", "soft": 0.5, "amp": 1}, "root": [28, 31], "tip": [36, 52]}]})["tiles"]) == 1 or (_ for _ in ()).throw(AssertionError("tiles")))
        check("style tiles", lambda: len(post(base + "/api/styles", {"spec": spec})["tiles"]) == 3 or (_ for _ in ()).throw(AssertionError("styles")))
        check("save parts", lambda: post(base + "/api/save", {"spec": spec})["saved"])
        check("projects list", lambda: any(q["name"] == "selftest" and q["parts"] == 3 for q in json.loads(get(base + "/api/projects"))["projects"]) or (_ for _ in ()).throw(AssertionError("project missing")))
        check("export gif", lambda: Path(post(base + "/api/export", {"spec": spec, "scale": 2, "sheet": True})["gif"]).suffix == ".gif")
        check("parts export", lambda: post(base + "/api/parts/export", {"spec": spec})["path"])
        check("rename", lambda: state.update(p=post(base + "/api/project/rename", {"path": sprite, "name": "selftest2"})["path"]))
        check("delete", lambda: post(base + "/api/project/delete", {"path": state["p"]}))
    return bad


def run_server(port):
    import server
    srv, pt = server.make_server(port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, pt, server


def open_window(url, root):
    import webview
    webview.settings["ALLOW_DOWNLOADS"] = True
    import version
    w, h = 1480, 900
    try:                                                              # never open bigger than the screen
        scr = webview.screens[0]
        w, h = min(w, int(scr.width * 0.92)), min(h, int(scr.height * 0.88))
    except Exception:
        pass
    webview.create_window(version.APP_NAME, url, width=w, height=h, min_size=(900, 600), background_color="#1b1c22")
    cache = Path(root) / ".webview"
    cache.mkdir(parents=True, exist_ok=True)
    webview.start(private_mode=False, storage_path=str(cache))       # keeps localStorage (the draft recovery) between runs


def browser_fallback(url, srv):
    """No WebView2 (or --browser): use the default browser and keep a tiny control window open."""
    import webbrowser
    webbrowser.open(url)
    try:
        import tkinter
        r = tkinter.Tk()
        r.title("PixelBreath")
        r.geometry("360x150")
        tkinter.Label(r, text=tr("PixelBreath 正在运行\n已在浏览器中打开：\n", "PixelBreath is running\nOpened in your browser:\n") + url, pady=12).pack()
        tkinter.Button(r, text=tr("再次打开页面", "Open the page again"), command=lambda: webbrowser.open(url)).pack(side="left", padx=30)
        tkinter.Button(r, text=tr("退出", "Quit"), command=r.destroy).pack(side="right", padx=30)
        r.mainloop()
    except Exception:
        while True:
            time.sleep(3600)


def main():
    a = parse_args()
    if a.data:
        os.environ["PIXELBREATH_DATA"] = a.data
    if a.uninstall:
        import uninstall
        return uninstall.run()
    import paths
    root = paths.data_root()
    paths.ensure_data_dirs(root)
    if getattr(sys, "frozen", False) and not a.no_window:           # a windowed exe has no console: keep the messages in logspp.log
        log_to_file(root)
    try:
        srv, port, server = run_server(a.port)
    except Exception:
        traceback.print_exc()
        fatal(tr("PixelBreath 启动失败：\n", "PixelBreath could not start:\n") + traceback.format_exc(limit=3)
              + tr("\n日志：", "\nLog: ") + f"{root}\\logs\\app.log")
        return 1
    url = f"http://127.0.0.1:{port}/"
    print("server:", url, "data:", root, flush=True)
    if a.selftest:
        bad = selftest(url[:-1])
        print("SELFTEST", "FAILED: " + ", ".join(bad) if bad else "PASSED", flush=True)
        return 1 if bad else 0
    if a.no_window:
        print(url, flush=True)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            return 0
    if a.browser:
        browser_fallback(url, srv)
        return 0
    try:
        open_window(url, root)
    except Exception:
        traceback.print_exc()
        browser_fallback(url, srv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
