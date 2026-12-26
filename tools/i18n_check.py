# Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
"""List the Chinese text of the interface and what the English dictionary (tools/segui/lang_en.js) still lacks.

    python tools/i18n_check.py            report: how many strings, which have no English yet
    python tools/i18n_check.py --todo F   also write the missing ones to F as a JSON skeleton {"中文": ""}

What is collected: text and title / placeholder / aria-label / alt attributes of the HTML pages, Chinese string
literals in their scripts and in the shared .js files (template literals: ${...} becomes {0}, {1}, ...; strings with
HTML markup are split into their text pieces), and the user-facing strings of the Python server and motion presets.
Text glued together at run time ('a' + x + 'b') cannot be found this way: open the pages in English and look at
PB.missing in the browser console for those.
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAGES = ROOT / "segui"
HAN = re.compile(r"[㐀-鿿]")
ATTRS = {"title", "placeholder", "aria-label", "alt", "data-tip"}


class Texts(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.scripts, self.stack = [], [], []

    def handle_starttag(self, tag, attrs):
        self.stack.append(tag)
        for k, v in attrs:
            if k in ATTRS and v and HAN.search(v):
                self.out.append(v.strip())

    def handle_endtag(self, tag):
        while self.stack and self.stack.pop() != tag:
            pass

    def handle_data(self, data):
        top = self.stack[-1] if self.stack else ""
        if top == "script":
            self.scripts.append(data)
        elif top != "style" and HAN.search(data):
            self.out.append(" ".join(data.split()))


def html_pieces(s):
    p = Texts()
    p.feed(s)
    return p.out


REGEX_AFTER = set("(,=:[!&|?{};+-*%<>~^")                              # a '/' after these starts a regex literal
ESC = {"n": "\n", "t": "\t", "r": "\r"}


def js_strings(src):
    """Chinese string literals of a script. A small tokenizer: comments, regex literals, '...', "...", and `...` whose
    ${ } expressions are scanned the same way (their own strings are collected too)."""
    out = []
    n = len(src)

    def keep(s):
        if HAN.search(s):
            if "<" in s and ">" in s:
                out.extend(html_pieces(s))
            else:
                out.append(s.strip())

    def scan(i, stop_at_brace):
        depth, prev = 0, "("
        while i < n:
            c = src[i]
            if c == "/" and src.startswith("//", i):
                j = src.find("\n", i)
                i = n if j < 0 else j
                continue
            if c == "/" and src.startswith("/*", i):
                j = src.find("*/", i + 2)
                i = n if j < 0 else j + 2
                continue
            if c == "/" and prev in REGEX_AFTER:                         # regex literal
                j, cls = i + 1, False
                while j < n and (src[j] != "/" or cls):
                    if src[j] == "\\":
                        j += 1
                    elif src[j] == "[":
                        cls = True
                    elif src[j] == "]":
                        cls = False
                    elif src[j] == "\n":
                        break
                    j += 1
                i, prev = j + 1, "a"
                continue
            if c in "'\"":
                j, buf = i + 1, []
                while j < n and src[j] != c and src[j] != "\n":
                    if src[j] == "\\" and j + 1 < n:
                        buf.append(ESC.get(src[j + 1], src[j + 1]))
                        j += 2
                        continue
                    buf.append(src[j])
                    j += 1
                keep("".join(buf))
                i, prev = j + 1, "a"
                continue
            if c == "`":
                j, buf, k = i + 1, [], 0
                while j < n and src[j] != "`":
                    if src[j] == "\\" and j + 1 < n:
                        buf.append(ESC.get(src[j + 1], src[j + 1]))
                        j += 2
                        continue
                    if src.startswith("${", j):
                        j = scan(j + 2, True)                            # returns just past the closing }
                        buf.append("{%d}" % k)
                        k += 1
                        continue
                    buf.append(src[j])
                    j += 1
                keep("".join(buf))
                i, prev = j + 1, "a"
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                if stop_at_brace and depth == 0:
                    return i + 1
                depth -= 1
            if not c.isspace():
                prev = c if not (c.isalnum() or c in "_$") else "a"
            i += 1
        return i

    scan(0, False)
    return out


def py_strings(path):
    import ast
    out = []
    tree = ast.parse(path.read_text(encoding="utf-8"))
    inside_f = {id(v) for n in ast.walk(tree) if isinstance(n, ast.JoinedStr) for v in n.values}
    docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
            and n.body and isinstance(n.body[0], ast.Expr)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and HAN.search(node.value):
            if id(node) in inside_f or id(node) in docs or node.value.startswith("[^"):   # f-string pieces, docstrings, regexes
                continue
            out.append(node.value.strip())
        elif isinstance(node, ast.JoinedStr):                               # f"..." -> {0}, {1}
            parts, k = [], 0
            for v in node.values:
                if isinstance(v, ast.Constant):
                    parts.append(str(v.value))
                else:
                    parts.append("{%d}" % k)
                    k += 1
            s = "".join(parts)
            if HAN.search(s):
                out.append(s.strip())
    return out


def collect():
    found = {}
    for f in sorted(PAGES.glob("*.html")):
        if f.name.startswith("help"):                                     # the guide has an English page of its own
            continue
        src = f.read_text(encoding="utf-8")
        p = Texts()
        p.feed(src)
        for s in p.out:
            found.setdefault(s, set()).add(f.name)
        for sc in p.scripts:
            for s in js_strings(sc):
                found.setdefault(s, set()).add(f.name)
    for f in ("icons.js", "pixel_fx.js"):
        for s in js_strings((PAGES / f).read_text(encoding="utf-8")):
            found.setdefault(s, set()).add(f)
    for f in (PAGES / "server.py", ROOT / "motion_presets.py"):
        for s in py_strings(f):
            found.setdefault(s, set()).add(f.name)
    found.pop("", None)
    return found


def dictionary():
    f = PAGES / "lang_en.js"
    if not f.exists():
        return {}
    src = f.read_text(encoding="utf-8")
    src = src[src.index("window.PB_EN"):]
    return json.loads(src[src.index("{"):src.rindex("}") + 1])


def write_dictionary(d):
    body = json.dumps(dict(sorted(d.items())), ensure_ascii=False, indent=0)
    (PAGES / "lang_en.js").write_text(
        "/* English for the interface: Chinese original -> English. {0} {1} ... stand for numbers or names.\n"
        "   Maintained with tools/i18n_check.py (it lists what is missing). */\n"
        "window.PB_EN = " + body + ";\n", encoding="utf-8")


def main():
    if "--merge" in sys.argv:                                             # add translations from a JSON file
        d = dictionary()
        new = json.loads(Path(sys.argv[sys.argv.index("--merge") + 1]).read_text(encoding="utf-8"))
        for k, v in new.items():                                          # null = remove the entry
            if v is None:
                d.pop(k, None)
            else:
                d[k] = v
        write_dictionary(d)
        print(f"dictionary: {len(d)} entries")
    found, d = collect(), dictionary()
    todo = {s: "" for s in sorted(found) if s not in d}
    by_file = {}
    for s in todo:
        for f in found[s]:
            by_file[f] = by_file.get(f, 0) + 1
    print(f"{len(found)} Chinese strings, {len(found) - len(todo)} translated, {len(todo)} missing  {by_file}")
    if "--todo" in sys.argv:
        Path(sys.argv[sys.argv.index("--todo") + 1]).write_text(json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
