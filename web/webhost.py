# Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
"""The desktop server (tools/segui/server.py), run inside the browser by Pyodide.

The page's requests reach the web worker as plain data (method, path, headers, body). Each one is written out as a raw
HTTP request and handed to the desktop server's own request handler, unchanged; its raw HTTP reply is read back. So
the browser version runs exactly the same code as the desktop app.

What only works on a desktop is replaced here:
  "show in folder"   -> the file (or a .zip of the files) is downloaded instead
  /api/about "data"  -> says the work is kept in this browser
  /api/web/restore   -> new: put a backup .zip (from "download all") back
"""
import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path

DATA = Path(os.environ["PIXELBREATH_DATA"])
sys.path.insert(0, "/app/tools/segui")
sys.path.insert(0, "/app/tools")
import server  # noqa: E402

DOWNLOADS = []                    # files the current request asks the page to download: (name, bytes)
ALIASES = {"/help_en": "/help/en"}  # the web build keeps every page one level deep (see build_web.py)


def _zip(files, root):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.relative_to(root).as_posix())
    return buf.getvalue()


def web_reveal(p):
    """'Show in folder' on the desktop; here: download what the user was going to look at."""
    p = Path(p)
    root = server.ROOT
    if p.resolve() == root.resolve():                                   # the whole data folder: a backup of everything
        files = [f for sub in ("data", "exports") for f in sorted((root / sub).rglob("*")) if f.is_file()]
        DOWNLOADS.append((time.strftime("PixelBreath-备份-%Y%m%d-%H%M.zip"), _zip(files, root)))
        return
    if p.is_dir():
        files = [f for f in sorted(p.rglob("*")) if f.is_file()]
        DOWNLOADS.append((p.name + ".zip", _zip(files, p.parent)))
        return
    if p.parent.resolve() == (root / "data/sprites").resolve():          # a project: its picture and its parts file
        files = [p] + [f for f in [server.parts_file(server.rel_of(p))] if f.exists()]
        if len(files) == 1:
            DOWNLOADS.append((p.name, p.read_bytes()))
        else:
            DOWNLOADS.append((p.stem + ".zip", _zip(files, root)))
        return
    if p.suffix == ".gif":                                               # an export: the GIF, with its sprite sheet if one was made
        sheet = [p.with_name(p.stem + "_sheet.png"), p.with_name(p.stem + "_sheet.json")]
        sheet = [f for f in sheet if f.exists() and f.stat().st_mtime >= p.stat().st_mtime - 5]
        if sheet:
            DOWNLOADS.append((p.stem + ".zip", _zip([p] + sheet, p.parent)))
            return
    DOWNLOADS.append((p.name, p.read_bytes()))


server.reveal = web_reveal


def restore(zip_bytes):
    """Unpack a backup into the data folder. Accepts this app's backups and a zip of the desktop data folder
    (Documents\\PixelBreath), with or without that folder itself at the top. Existing files of the same name are replaced."""
    z = zipfile.ZipFile(io.BytesIO(zip_bytes))
    names = [n for n in z.namelist() if not n.endswith("/")]
    prefix = ""
    for n in names:                                                      # find where data/ starts
        i = n.find("data/sprites/")
        if i >= 0:
            prefix = n[:i]
            break
    root = server.ROOT.resolve()
    count = 0
    for n in names:
        if not n.startswith(prefix):
            continue
        rel = n[len(prefix):]
        if not (rel.startswith("data/") or rel.startswith("exports/")):
            continue
        dst = (root / rel).resolve()
        try:
            dst.relative_to(root)
        except ValueError:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(z.read(n))
        count += 1
    return count


class Sock:
    """Just enough of a socket for BaseHTTPRequestHandler."""
    def __init__(self, raw):
        self.rfile, self.wfile = io.BytesIO(raw), io.BytesIO()

    def makefile(self, mode, *a, **k):
        return self.rfile if "r" in mode else self.wfile

    def sendall(self, b):
        self.wfile.write(b)


class WebH(server.H):
    def do_POST(self):
        if self.path == "/api/web/restore":
            n = int(self.headers.get("Content-Length", 0))
            try:
                return self.send(200, {"files": restore(self.rfile.read(n))})
            except Exception as e:
                return self.send(400, {"error": f"这不是有效的备份文件：{e}"})
        return super().do_POST()


def handle(method, path, ctype, body):
    """One request -> (status, headers dict, body bytes, downloads list, wrote: bool)."""
    DOWNLOADS.clear()
    u = path.split("?", 1)
    if u[0] in ALIASES:
        path = ALIASES[u[0]] + ("?" + u[1] if len(u) > 1 else "")
    body = bytes(body or b"")
    head = f"{method} {path} HTTP/1.1\r\nHost: pixelbreath\r\nContent-Length: {len(body)}\r\n"
    if ctype:
        head += f"Content-Type: {ctype}\r\n"
    raw = (head + "\r\n").encode("utf-8") + body
    s = Sock(raw)
    h = WebH.__new__(WebH)
    h.request, h.client_address, h.server = s, ("127.0.0.1", 0), None
    h.setup = lambda: None
    h.rfile, h.wfile = s.rfile, s.wfile
    h.close_connection = True
    h.handle_one_request()
    out = s.wfile.getvalue()
    sep = out.index(b"\r\n\r\n")
    lines = out[:sep].decode("iso-8859-1").split("\r\n")
    status = int(lines[0].split()[1])
    headers = {}
    for ln in lines[1:]:
        k, v = ln.split(":", 1)
        headers[k.strip()] = v.strip()
    data = out[sep + 4:]
    if path.split("?")[0] == "/api/about" and status == 200:
        a = json.loads(data)
        a["data"] = "这个浏览器里（换浏览器、清除网站数据会丢失，记得在首页「下载全部」备份）"
        a["web"] = True
        data = json.dumps(a).encode()
        headers["Content-Length"] = str(len(data))
    return status, headers, data, list(DOWNLOADS), method == "POST"


def start():
    server.paths.ensure_data_dirs(server.ROOT)
    server.install_samples()
    return server.version.VERSION
