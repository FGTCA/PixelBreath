# PixelBreath 

<p align="center">
  <img src="docs/demo.gif" alt="左：原图 / 右：PixelBreath 做出的待机动画 · Left: the still picture / Right: the idle animation made with PixelBreath" width="480">
</p>

<p align="center">
  一张像素图，不用裁图、不用分图层，涂一涂就能动起来。<br>
  One pixel picture, no cutting, no layers: paint over the parts and it comes to life.
</p>

<p align="center">
  <a href="https://pixel.fgtca.com"><b>在线试用 · Try it online</b></a> ·
  <a href="../../releases/latest">下载 · Download</a> ·
  <a href="#中文">中文</a> ·
  <a href="#english">English</a>
</p>

<p align="center">
  <a href="https://pixel.fgtca.com"><img alt="Web: pixel.fgtca.com" src="https://img.shields.io/badge/web-pixel.fgtca.com-F38020"></a>
  <img alt="Windows 10 / 11" src="https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6">
  <img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-blue">
  <img alt="Python 3.12" src="https://img.shields.io/badge/python-3.12-3776AB">
</p>

---

## 中文

PixelBreath 让静态像素立绘动起来。把一张像素图拖进来，在图上涂出头发、裙摆、尾巴这些会动的部件，它就会自动做出一段待机动画：呼吸、眨眼、头发跟着身体飘。做好的动画可以导出成 GIF 或精灵表，拿去当头像、发表情包，或者放进游戏里。

- **只要一张图**：不用事先把部件裁开，也不用分图层。部件直接在原图上涂出来，被挡住的地方会自动补上。
- **不用会动画**：头发、裙摆、尾巴不是循环播放的小片段，而是像弹簧一样跟着身体的呼吸和晃动飘，节奏自动对得上。
- **全部在本机运行**：桌面版不联网；网页版也只在你的浏览器里运行。都不上传作品、不训练任何模型。
- **中英双语**：标题栏的“EN / 中文”切换，第一次打开跟随系统语言。

![PixelBreath 编辑界面](docs/screenshot_zh.png)

### 能做什么

| | |
|---|---|
| **会飘的部件** | 头发、刘海、马尾、裙摆、丝带、尾巴、呆毛、铃铛……软硬、幅度、甩动的快慢都能调 |
| **小动作** | 身体呼吸起伏、眨眼、左右看、头部微动、猫耳抖动、手臂摆动 |
| **整体感觉** | 一键选整体风格；加风（一直吹或一阵一阵吹）；“立体感”让部件在身体前后穿插 |
| **摆姿势** | 在某一帧上直接拖动部件：把武器举起来、把尾巴弯过去。关键帧之间自动补间，头发和尾巴会慢半拍、甩过头再回来 |
| **逐帧手画** | 时间轴上每一帧都能用铅笔改几笔，或者整帧自己画；带洋葱皮，每帧停留时间可调 |
| **修 AI 图** | AI 画的“伪像素”图先“固定网格”，变成干净的标准像素图再做动画 |
| **导出** | GIF（透明或带底色）、精灵表（PNG + JSON，帧顺序和停留时间都在里面） |

### 在线版（不用安装）

打开 **https://pixel.fgtca.com** 就能用，功能和桌面版一样。

- 第一次打开要下载约 17 MB 的运行环境，之后再开会快很多。请用电脑上的新版 Chrome、Edge 或 Firefox，不要用无痕窗口；手机屏幕太小，用手机打开会显示介绍页。
- 程序在你的浏览器里运行，作品**只保存在这个浏览器里**，不会上传。换浏览器、换电脑或清除网站数据，作品就不在了，所以记得在首页点“下载全部（备份）”。
- 首页的“恢复备份”可以把备份放回来。备份和桌面版通用：把网页版的备份解压到 `文档\PixelBreath`，桌面版就能打开；把 `文档\PixelBreath` 文件夹打成 zip，网页版也能恢复。
- 同一时间只能在一个标签页里打开。
- 桌面版里的“打开所在文件夹”，在网页版里变成直接下载。

### 下载安装（Windows 10 / 11）

到 [Releases](../../releases/latest) 下载最新的 `PixelBreath-<版本号>-Setup.exe`，双击按向导安装，不需要管理员权限。装好后从开始菜单或桌面打开“PixelBreath”。

也有免安装版：`PixelBreath-<版本号>-portable.zip`，解压后双击里面的 `PixelBreath.exe`。

- 需要 Windows 自带的 Edge WebView2 运行库（Windows 11 和更新过的 Windows 10 都有）。没有的话，程序会改用默认浏览器打开。
- 第一次运行时 Windows 可能提示“未知发布者”（安装包没有代码签名），点“更多信息 → 仍要运行”即可。
- 卸载：设置 → 应用 → PixelBreath → 卸载。**你的作品不会被删除。**
- **以前装过“像素精灵”**（这个软件以前的名字）：直接装新版。安装时会移除旧版程序和快捷方式，第一次打开时，`文档\像素精灵` 里的作品会自动搬到 `文档\PixelBreath`。

### 怎么用

在程序里点“使用说明”，或直接看 [`tools/segui/help.html`](tools/segui/help.html)。最基本的三步：

1. **固定网格**（只有 AI 画的伪像素图才需要）：拖入图片，调“像素高度”直到线条最干净，修几个颜色，确定。已经是标准像素图的，在首页直接导入。
2. **圈部件、选动作**：右侧“部件”面板点“新建”，选类型（眼睛、刘海、马尾、裙摆、尾巴、手臂……），用智能魔棒、魔棒或加减像素在图上圈出来，再点一个动作图块。
3. **导出**：点标题栏右上角的“导出”，选 GIF 或精灵表。

想做得更细：左侧工具栏下面可以进入**摆姿模式**（拖部件摆姿势、记关键帧）和**逐帧模式**（在时间轴上逐帧修改或手画）。

### 示例角色

第一次打开会自带两个示例角色（在 [`samples/`](samples)），部件和动作都已经设好，可以直接看、直接改，不需要时删掉即可。

- **猫耳女仆**：作者原创的像素角色（就是上面动图里的这只）。
- **艾莲（同人）**：作者自己画的同人像素图，带一条鲨鱼尾巴，用来演示长尾巴的物理跟随和摆姿。仅作非商业演示，角色版权归原作所有。

### 你的文件在哪

都在 `文档\PixelBreath\` 里：

| 文件夹 | 内容 |
|---|---|
| `data\sprites` | 项目的像素图 |
| `data\parts` | 每个项目的部件和动作设置（`.parts.json`） |
| `exports` | 导出的 GIF、精灵表、部件文件 |
| `logs` | 程序日志（出问题时看这里） |

程序本身装在 `%LOCALAPPDATA%\Programs\PixelBreath`，和作品分开放，升级、卸载都不会碰你的作品。

### 反馈

遇到问题或有想法，欢迎到 [Issues](../../issues) 留言。报告问题时附上 `文档\PixelBreath\logs` 里的日志，能更快找到原因。

---

## English

PixelBreath brings still pixel-art characters to life. Drop a pixel picture in, paint over the parts that move (hair, skirt, tail…), and it makes an idle animation for you: breathing, blinking, hair that follows the body. Export the result as a GIF or a sprite sheet for an avatar, a sticker, or your game.

- **One picture is enough**: no cutting the parts out beforehand, no layers. Parts are painted straight onto the picture, and whatever they covered is filled in for you.
- **No animation skills needed**: hair, skirts and tails are not looping clips. They follow the body's breathing and sway like springs, so the timing always fits.
- **Runs entirely on your computer**: the desktop app needs no internet, and the web version runs inside your browser. Neither uploads your work or trains any model.
- **Chinese and English**: switch with “EN / 中文” in the title bar; the first start follows the system language.

![The PixelBreath editor](docs/screenshot_en.png)

### What it does

| | |
|---|---|
| **Parts that flow** | Hair, bangs, ponytails, skirts, ribbons, tails, ahoge, bells… with adjustable softness, size and speed |
| **Small motions** | Breathing, blinking, glancing left and right, head motion, ear twitches, arm swings |
| **Overall feel** | Pick an overall style in one click; add wind (steady or in gusts); “depth” lets parts swing in front of and behind the body |
| **Posing** | Drag parts on any frame: raise a weapon, bend a tail. Keyframes are tweened for you, and hair and tails trail behind, overshoot and settle |
| **Frame by frame** | Touch up any frame with a pencil on the timeline, or draw whole frames yourself, with onion skin and per-frame hold times |
| **Fix AI art** | “Fix grid” turns AI-made pseudo pixel art into clean pixel art before you animate it |
| **Export** | GIF (transparent or with a background) and sprite sheet (PNG + JSON with the frame order and hold times) |

### Online version (nothing to install)

Open **https://pixel.fgtca.com**: it does everything the desktop app does.

- The first visit downloads about 17 MB; later visits are much faster. Use a current Chrome, Edge or Firefox on a computer, not in a private window; on a phone (too small a screen) the site shows an introduction instead.
- It runs inside your browser and your work is kept **only in this browser**, never uploaded. Another browser, another computer or clearing the site's data won't have it, so use “Download all (backup)” on the home page now and then.
- “Restore a backup” on the home page puts a backup back. Backups work with the desktop app too: unzip a web backup into `Documents\PixelBreath` to open it there, or zip your `Documents\PixelBreath` folder and restore it in the web version.
- Open it in one tab at a time.
- Where the desktop app opens a folder, the web version downloads the files instead.

### Install (Windows 10 / 11)

Download the latest `PixelBreath-<version>-Setup.exe` from [Releases](../../releases/latest), run it and follow the wizard (no administrator rights needed). Then open “PixelBreath” from the Start menu or the desktop.

There is a no-install version too: unzip `PixelBreath-<version>-portable.zip` and run `PixelBreath.exe` inside it.

- Needs the Edge WebView2 runtime that comes with Windows (present on Windows 11 and updated Windows 10). Without it, the app opens in your default browser instead.
- On first start Windows may warn about an “unknown publisher” (the installer is not code-signed): click “More info → Run anyway”.
- Uninstall: Settings → Apps → PixelBreath → Uninstall. **Your work is not deleted.**
- **Had “像素精灵” installed** (the app's earlier name)? Just install the new version. The installer removes the old program and its shortcuts, and on first start your work in `Documents\像素精灵` is moved to `Documents\PixelBreath`.

### How to use it

Click “Guide” in the app, or read [`tools/segui/help_en.html`](tools/segui/help_en.html). The basics take three steps:

1. **Fix grid** (only for AI-made pseudo pixel art): drop the picture in, adjust “Height in pixels” until the lines are cleanest, fix a few colours, OK. Clean pixel art is imported straight from the home page.
2. **Mark parts, pick motions**: in the “Parts” panel on the right click “New” and pick the kind (eyes, bangs, ponytail, skirt, tail, arm…), mark it on the picture with the smart wand, the magic wand or add / remove pixels, and click a motion tile.
3. **Export**: “Export” at the top right of the title bar, GIF or sprite sheet.

To go further, the left toolbar has a **pose mode** (drag parts into poses, set keyframes) and a **frame mode** (touch up or draw frames on the timeline).

### Sample characters

The first start adds two sample characters (in [`samples/`](samples)) with their parts and motions already set up. Look at them, change them, or delete them when you no longer need them.

- **Cat-ear maid**: the author's own original pixel character (the one in the GIF above).
- **Ellen (fan art)**: the author's own fan-art pixel sprite with a shark tail, showing physics on a long tail and posing. Non-commercial demonstration only; the character belongs to its original owners.

### Where your files are

Everything is in `Documents\PixelBreath\`:

| Folder | Contents |
|---|---|
| `data\sprites` | the projects' pixel pictures |
| `data\parts` | each project's parts and motion settings (`.parts.json`) |
| `exports` | exported GIFs, sprite sheets, parts files |
| `logs` | the app's log (look here when something goes wrong) |

The program itself lives in `%LOCALAPPDATA%\Programs\PixelBreath`, apart from your work: updating or uninstalling never touches it.

### Feedback

Problems or ideas are welcome in [Issues](../../issues). When reporting a problem, attaching the log from `Documents\PixelBreath\logs` helps find the cause faster.

---

## 从源码运行 / 自己打包 · Run from source / build

需要 Windows 和 Python 3.12 · Needs Windows and Python 3.12:

    git clone <this repository>
    cd <folder>
    python -m venv build_env
    build_env\Scripts\pip install -r requirements.txt pyinstaller

然后 · Then:

    build_env\Scripts\python app\main.py                  # 桌面窗口 · desktop window
    build_env\Scripts\python app\main.py --browser        # 用浏览器 · in the browser
    build_env\Scripts\python app\main.py --selftest       # 自检 · self-test (exit code 0 = passed)
    build_env\Scripts\python build\build.py               # 打包 · build the installer
    build_env\Scripts\python build\build_web.py --serve   # 网页版 · web version: build/web_out, http://127.0.0.1:9150/PixelBreath/
    build_env\Scripts\python tools\i18n_check.py          # 英文词典还缺什么 · what the English dictionary lacks

也可以双击 `启动.bat`（依次找 `.venv`、`build_env`、系统 Python）· Or double-click `启动.bat` (it looks for `.venv`, then `build_env`, then the system Python).

从源码运行时，项目、部件和导出文件放在项目文件夹里（`data\`、`exports\`），不进 git。When run from source, projects, parts and exports stay in the project folder (`data\`, `exports\`), outside git.

打包产物在 `build\out` · Build output in `build\out`: `PixelBreath-<version>-Setup.exe`, `PixelBreath-<version>-portable.zip`.

网页版是同一套代码：Pyodide 在浏览器里运行 `tools/segui/server.py`，`web/` 里是外壳页、Service Worker 和 Web Worker。每次推送到 main，Cloudflare 按 `wrangler.jsonc` 运行 `build/build_web.py` 并发布 `build/web_out`。The web version is the same code: Pyodide runs `tools/segui/server.py` in the browser, and `web/` holds the shell page, the service worker and the web worker. On every push to main, Cloudflare runs `build/build_web.py` as set in `wrangler.jsonc` and publishes `build/web_out`.

### 中英文 · Translations

页面用中文写；英文在 `tools/segui/lang_en.js`（中文原文 → 英文，`{0}` 代表数字或名字），由 `tools/segui/i18n.js` 在切换语言时替换页面上的文字。改了界面文字后跑 `tools\i18n_check.py` 看缺哪些翻译。使用说明的英文版是单独的 `help_en.html`。

The pages are written in Chinese; English lives in `tools/segui/lang_en.js` (Chinese original → English, `{0}` stands for a number or a name) and `tools/segui/i18n.js` swaps the text on the page. After changing interface text, run `tools\i18n_check.py` to see what is missing. The English guide is its own page, `help_en.html`.

### 目录 · Layout

    app/main.py               桌面外壳 · desktop shell (local server + window + self-test)
    app/install_common.py     安装、快捷方式、卸载入口 · install, shortcuts, uninstall entry
    app/uninstall.py          PixelBreath.exe --uninstall
    installer/setup_app.py    安装向导 · setup wizard
    build/                    构建脚本、图标 · build scripts (desktop, web), icon
    web/                      网页版外壳 · web version: shell page, service worker, Pyodide worker, webhost.py
    samples/                  两个示例角色 · two sample characters
    docs/                     README 用的图 · pictures for this README
    tools/segui/              本地服务和页面 · local server and pages (home / start / index / draw / help / help_en)
    tools/segui/pixelpad.js   画画、逐帧、摆姿 · drawing, frames, posing
    tools/segui/smartwand.js  智能魔棒 · smart wand
    tools/segui/i18n.js       中英切换 · Chinese / English switching
    tools/segui/lang_en.js    英文词典 · English dictionary
    tools/segui/theme.css     共用样式 · shared look
    tools/segui/icons.js      像素图标和 logo · pixel icons and logo
    tools/sprite_rig.py       动画引擎 · animation engine
    tools/motion_presets.py   动作预设和整体风格 · motion presets and styles
    tools/normalize_sprite.py 伪像素重采样、量化 · pseudo-pixel resampling, quantising
    tools/paths.py            程序目录 / 用户数据目录 · program / user data folders
    tools/i18n_check.py       翻译检查 · translation check

## 许可 · License

代码以 Apache-2.0 发布，见 [`LICENSE`](LICENSE) 和 [`NOTICE`](NOTICE)；Windows 版里打包的第三方组件见 [`THIRD_PARTY.txt`](THIRD_PARTY.txt)。

The code is released under Apache-2.0, see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE); third-party components bundled in the Windows build: [`THIRD_PARTY.txt`](THIRD_PARTY.txt).
