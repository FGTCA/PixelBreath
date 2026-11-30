# Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
"""Build the browser version into build/web_out: a static site (any static host, e.g. GitHub Pages).

    python build/build_web.py            -> build/web_out/
    python build/build_web.py --serve    -> also serve it on http://127.0.0.1:9150/ to try it

The site is the desktop app itself: Pyodide runs the same Python backend (tools/segui/server.py) in a web worker and
a service worker hands it the pages' requests (see web/). What changes for the web is done here, on copies:
  * the pages use addresses from the server root ("/anim", "/api/..."); on a host the site lives in a folder
    (user.github.io/PixelBreath/app/), so they become relative ("anim", "api/..."), and /help/en becomes help_en
    so that every page sits one level deep;
  * "open folder" buttons become downloads, and the home page gets "restore a backup".
Every replacement must match exactly as often as expected, so a change to a page cannot silently break the web build.
"""
import argparse
import hashlib
import io
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "web_out"
sys.path.insert(0, str(ROOT / "tools"))
import version  # noqa: E402

ENGINE = ["paths.py", "version.py", "motion_presets.py", "sprite_rig.py", "normalize_sprite.py"]
PAGE_EXT = {".html", ".js", ".css"}

ROUTES = r"(?:api/|anim\b|grid\b|help/en\b|help\b|draw\b|start\b|theme\.css|icons\.js|i18n\.js|lang_en\.js|pixelpad\.js|smartwand\.js)"
ABS = re.compile(r"""(["'`])/(?=%s)""" % ROUTES)                # "/anim?x" -> "anim?x"
HOME = [(re.compile(r"""href="/\""""), 'href="./"'),            # links to the home page
        (re.compile(r"""location\.href\s*=\s*'/'"""), "location.href = './'"),
        (re.compile(r"""location\.assign\('/'\)"""), "location.assign('./')")]

# page -> [(old, new, times)]
WEB_EDITS = {
    "home.html": [
        ('<span>项目、部件和导出文件都在</span><code id="dataDir"></code>',
         '<span>项目、部件和导出文件都存在这个浏览器里，换浏览器或清除网站数据会丢失。记得常下载备份。</span><code id="dataDir" hidden></code>', 1),
        ('<i data-i="folder"></i>打开文件夹</button>',
         '<i data-i="export"></i>下载全部（备份）</button>'
         '<button class="sm" id="restoreData" style="align-self:flex-start"><i data-i="import"></i>恢复备份</button>'
         '<input type="file" id="restoreFile" accept=".zip,application/zip" hidden>', 1),
        ("""title="在文件夹中显示">${PXI.icon('folder')}""", """title="下载这个项目">${PXI.icon('export')}""", 1),
        ("</body>", """<script>
/* web build: put a backup (.zip from "download all", or a zip of the desktop app's PixelBreath folder) back */
$('restoreData').onclick = ()=>$('restoreFile').click();
$('restoreFile').onchange = async e=>{
  const f = e.target.files[0]; e.target.value = ''; if(!f) return;
  if(!await dialog(PB.t('把备份里的项目放回来？同名的项目会被备份里的版本替换。'), {yes: PB.t('恢复')})) return;
  try{
    const r = await fetch('api/web/restore', {method: 'POST', body: f});
    const j = await r.json(); if(!r.ok) throw new Error(j.error || r.status);
    await dialog(PB.t('已恢复 {0} 个文件。', j.files), {hideNo: true}); load();
  }catch(err){ await dialog(PB.t('恢复失败：{0}', err.message), {hideNo: true}); }
};
</script>
</body>""", 1),
    ],
    "index.html": [
        ("PXI.icon('folder')+'打开所在文件夹</button>", "PXI.icon('export')+'下载</button>", 1),
        ('<i data-i="folder"></i>在文件夹中显示</button>', '<i data-i="export"></i>下载这个项目</button>', 1),
        ("${a.data}", "${PB.t(a.data)}", 1),
        ("PB.t('全部在本机运行，不联网、不上传。')", "PB.t('程序在你的浏览器里运行，作品不会上传。')", 1),
    ],
}

EN = {
    "项目、部件和导出文件都存在这个浏览器里，换浏览器或清除网站数据会丢失。记得常下载备份。":
        "Projects, parts and exports are kept in this browser: another browser, or clearing the site's data, won't have them. Download a backup now and then.",
    "下载全部（备份）": "Download all (backup)",
    "恢复备份": "Restore a backup",
    "下载这个项目": "Download this project",
    "下载": "Download",
    "程序在你的浏览器里运行，作品不会上传。": "It runs in your browser; your work is never uploaded.",
    "这个浏览器里（换浏览器、清除网站数据会丢失，记得在首页「下载全部」备份）":
        "this browser (another browser, or clearing the site's data, won't have it: use “Download all” on the home page for a backup)",
    "把备份里的项目放回来？同名的项目会被备份里的版本替换。": "Put the projects from the backup back? Projects of the same name are replaced by the backup's version.",
    "恢复": "Restore",
    "已恢复 {0} 个文件。": "{0} files restored.",
    "恢复失败：{0}": "Could not restore: {0}",
}


def web_page(name, text):
    text, n = ABS.subn(r"\1", text)
    text = re.sub(r"""(["'`])help/en\b""", r"\1help_en", text)
    for rx, new in HOME:
        text = rx.sub(new, text)
    for old, new, times in WEB_EDITS.get(name, []):
        got = text.count(old)
        if got != times:
            raise SystemExit(f"web build: {name}: expected {times}× {old[:60]!r}, found {got}× (the page changed: update WEB_EDITS)")
        text = text.replace(old, new)
    if name == "lang_en.js":
        import json
        have = set(re.findall(r'^"((?:[^"\\]|\\.)*)":', text, re.M))
        add = "".join(f",\n{json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}" for k, v in EN.items() if k not in have)
        i = text.rstrip().rfind("};")
        text = text[:i].rstrip() + add + "\n};\n"
    return text, n


def leftovers(name, text):
    """Absolute addresses the rewrite did not catch (they would leave the site's folder)."""
    bad = []
    for m in re.finditer(r"""(?:href|src|action)\s*=\s*["']/|location\.(?:href\s*=\s*|assign\(|replace\()['"`]/|fetch\(\s*['"`]/[^/]|api\(\s*['"`]/""", text):
        bad.append(text[max(0, m.start() - 30):m.end() + 30].replace("\n", " "))
    return bad


def bundle():
    buf = io.BytesIO()
    report = []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in ENGINE:
            z.write(ROOT / "tools" / f, f"tools/{f}")
        seg = ROOT / "tools" / "segui"
        for f in sorted(seg.iterdir()):
            if f.suffix in PAGE_EXT:
                text, n = web_page(f.name, f.read_text(encoding="utf-8"))
                bad = leftovers(f.name, text)
                if bad:
                    raise SystemExit(f"web build: {f.name}: absolute addresses left:\n  " + "\n  ".join(bad))
                report.append(f"{f.name}: {n} addresses")
                z.writestr(f"tools/segui/{f.name}", text.encode("utf-8"))
        z.write(seg / "server.py", "tools/segui/server.py")
        for f in sorted((ROOT / "samples").iterdir()):
            if f.is_file():
                z.write(f, f"samples/{f.name}")
        z.write(ROOT / "web" / "webhost.py", "web/webhost.py")
    return buf.getvalue(), report


def build():
    data, report = bundle()
    tag = f"{version.VERSION}-{hashlib.sha1(data + b''.join((ROOT / 'web' / f).read_bytes() for f in ('index.html', 'sw.js', 'worker.js'))).hexdigest()[:8]}"
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    (OUT / "app.zip").write_bytes(data)
    for f in ("index.html", "sw.js", "worker.js"):
        (OUT / f).write_text((ROOT / "web" / f).read_text(encoding="utf-8").replace("__BUILD__", tag), encoding="utf-8")
    shutil.copy(ROOT / "build" / "icon.png", OUT / "favicon.png")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")         # GitHub Pages: serve the files as they are
    print("\n".join(report))
    print(f"web build {tag}: {OUT}  (app.zip {len(data) / 1024:.0f} KB)")
    return tag


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serve", action="store_true")
    ap.add_argument("--port", type=int, default=9150)
    ap.add_argument("--prefix", default="/PixelBreath/", help="serve the site in this folder, as GitHub Pages does")
    a = ap.parse_args()
    build()
    if a.serve:
        import http.server
        pre = "/" + a.prefix.strip("/") + "/" if a.prefix.strip("/") else "/"

        class Here(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kw):
                super().__init__(*args, directory=str(OUT), **kw)

            def translate_path(self, path):
                return super().translate_path("/" + path[len(pre):] if path.startswith(pre) else "/__outside__")

            def log_message(self, *args):
                pass
        print(f"http://127.0.0.1:{a.port}{pre}", flush=True)
        http.server.ThreadingHTTPServer(("127.0.0.1", a.port), Here).serve_forever()


if __name__ == "__main__":
    main()
