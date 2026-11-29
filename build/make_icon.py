# Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
"""Draw the app icon (a little pixel character with a swishing tail) and save build/icon.ico + build/icon.png."""
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
# 16x16 pixel art; letters are palette entries
ART = [
    "................",
    "......hhhh......",
    ".....hHHHHh.....",
    "....hHHHHHHh....",
    "....hHsssSHh....",
    "....hsKssKsh....",
    "....hsssssSh....",
    ".....hsssSh.....",
    "....bbbBBbb.....",
    "...bbbBBBbbb.TT.",
    "...bbbbbbbbbTTt.",
    "...bwwwwwwbTTt..",
    "....bbbbbbTt....",
    "....ss..ss......",
    "....ss..ss......",
    "...kkk..kkk.....",
]
PAL = {".": None, "h": (40, 30, 90), "H": (86, 70, 170), "s": (253, 226, 208), "S": (232, 190, 170), "K": (30, 24, 50),
       "b": (50, 100, 200), "B": (110, 168, 255), "w": (255, 255, 255), "T": (240, 110, 150), "t": (180, 60, 110), "k": (40, 36, 56)}


def build(size=256):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(ART):
        for x, ch in enumerate(row):
            c = PAL[ch]
            if c:
                im.putpixel((x, y), c + (255,))
    # a soft rounded tile behind the sprite so it reads on any taskbar colour
    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    from PIL import ImageDraw
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=size // 5, fill=(32, 34, 46, 255))
    k = (size * 3 // 4) // 16
    big = im.resize((16 * k, 16 * k), Image.NEAREST)
    off = (size - big.width) // 2
    tile.alpha_composite(big, (off, off))
    return tile


if __name__ == "__main__":
    img = build(256)
    img.save(HERE / "icon.png")
    img.save(HERE / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("icon written")
