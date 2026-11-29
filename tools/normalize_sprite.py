# Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
"""Pixel-sprite normalizer: turn a "pseudo pixel art" image (AI output: irregular blocks, hundreds of
colours, soft edges) into a true pixel sprite at a chosen native height with <= N palette colours.

  1. crop to the alpha bbox (or key out a flat background colour),
  2. resample to the target size taking the *representative colour* of each cell (median of the cell's
     core pixels, never a blend, so edges stay crisp),
  3. binarize alpha,
  4. quantize to a shared palette in Lab space (rare but contrasty colours such as eyes are kept),
  5. remove isolated noise pixels (only ones close in colour to their surroundings; contrasty
     single-pixel highlights are kept).

python tools/normalize_sprite.py data/inputs/catmaid_pseudopixel.webp out/norm --heights 64,96,128 --colors 32
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


# ---------- colour helpers -------------------------------------------------------------------
def srgb_to_lab(rgb):
    c = np.asarray(rgb, np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


# ---------- steps ----------------------------------------------------------------------------
def key_background(img, tol=30.0):
    """If the image has no real transparency, flood-fill the border colour (connected only, so white
    clothes enclosed by an outline survive)."""
    a = np.asarray(img.convert("RGBA")).copy()
    if (a[..., 3] < 250).any():
        return Image.fromarray(a)
    from collections import deque
    h, w = a.shape[:2]
    bg = a[0, 0, :3].astype(float)
    ok = np.abs(a[..., :3].astype(float) - bg).sum(-1) <= tol
    seen = np.zeros((h, w), bool)
    q = deque([(y, x) for y in (0, h - 1) for x in range(w)] + [(y, x) for x in (0, w - 1) for y in range(h)])
    while q:
        y, x = q.popleft()
        if 0 <= y < h and 0 <= x < w and ok[y, x] and not seen[y, x]:
            seen[y, x] = True
            q.extend([(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)])
    a[seen, 3] = 0
    return Image.fromarray(a)


def crop_alpha(img, thr=127):
    a = np.asarray(img)[..., 3] > thr
    ys, xs = np.where(a)
    return img.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def resample_cells(img, height, core=0.6):
    """Representative colour per cell (median of the cell's central `core` fraction)."""
    a = np.asarray(img).astype(np.float32)
    H, W = a.shape[:2]
    h = height
    w = max(1, round(h * W / H))
    ys = np.linspace(0, H, h + 1)
    xs = np.linspace(0, W, w + 1)
    rgb = np.zeros((h, w, 3), np.float32)
    al = np.zeros((h, w), bool)
    for i in range(h):
        for j in range(w):
            y0, y1, x0, x1 = ys[i], ys[i + 1], xs[j], xs[j + 1]
            my, mx = (y1 - y0) * (1 - core) / 2, (x1 - x0) * (1 - core) / 2
            cell = a[int(round(y0 + my)):max(int(round(y1 - my)), int(round(y0 + my)) + 1),
                     int(round(x0 + mx)):max(int(round(x1 - mx)), int(round(x0 + mx)) + 1)]
            full = a[int(y0):max(int(y1), int(y0) + 1), int(x0):max(int(x1), int(x0) + 1)]
            al[i, j] = (full[..., 3] > 127).mean() >= 0.5
            op = cell[cell[..., 3] > 127][:, :3]
            if len(op) == 0:
                op = full[full[..., 3] > 127][:, :3]
            if len(op):
                rgb[i, j] = np.median(op, 0)
    return rgb, al


def quantize(rgb, alpha, k, iters=12, seed=0):
    """Lab k-means over the unique colours (count-weighted, farthest-point init so rare colours get a
    slot). Returns (index grid, palette uint8 (k', 3))."""
    px = rgb[alpha].round().astype(np.uint8)
    u, inv, cnt = np.unique(px, axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    lab = srgb_to_lab(u)
    n = min(k, len(u))
    # farthest-point init, mildly count-weighted: the biggest colour first, then the most different
    cent = [lab[cnt.argmax()]]
    for _ in range(n - 1):
        d = np.min([((lab - c) ** 2).sum(1) for c in cent], 0) * (cnt ** 0.25)
        cent.append(lab[d.argmax()])
    cent = np.array(cent)
    for _ in range(iters):
        lab_u = ((lab[:, None] - cent[None]) ** 2).sum(-1).argmin(1)
        for j in range(n):
            m = lab_u == j
            if m.any():
                cent[j] = (lab[m] * cnt[m, None]).sum(0) / cnt[m].sum()
    lab_u = ((lab[:, None] - cent[None]) ** 2).sum(-1).argmin(1)
    # palette colour = the most frequent real colour in each cluster (no invented in-between colours)
    pal = np.zeros((n, 3), np.uint8)
    for j in range(n):
        m = np.flatnonzero(lab_u == j)
        if len(m):
            pal[j] = u[m[cnt[m].argmax()]]
    used = np.unique(lab_u)
    remap = -np.ones(n, int)
    remap[used] = np.arange(len(used))
    grid = -np.ones(alpha.shape, int)
    grid[alpha] = remap[lab_u[inv]]
    return grid, pal[used]


def despeckle(grid, pal, de=14.0):
    """Recolour isolated pixels (no 4-neighbour of the same colour) whose colour is close to the
    neighbourhood's majority; contrasty single pixels (highlights, eyes) are left alone."""
    lab = srgb_to_lab(pal)
    out = grid.copy()
    H, W = grid.shape
    n = 0
    for y in range(H):
        for x in range(W):
            c = grid[y, x]
            if c < 0:
                continue
            nb = [grid[yy, xx] for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
                  if 0 <= yy < H and 0 <= xx < W and grid[yy, xx] >= 0]
            if len(nb) < 3 or c in nb:
                continue
            maj = max(set(nb), key=nb.count)
            if nb.count(maj) >= 3 and np.linalg.norm(lab[c] - lab[maj]) < de:
                out[y, x] = maj
                n += 1
    return out, n


def render(grid, pal):
    rgba = np.zeros(grid.shape + (4,), np.uint8)
    m = grid >= 0
    rgba[m, :3] = pal[grid[m]]
    rgba[m, 3] = 255
    return Image.fromarray(rgba, "RGBA")


def normalize(img, height, colors=32, despeckle_de=14.0):
    img = crop_alpha(key_background(img))
    rgb, al = resample_cells(img, height)
    grid, pal = quantize(rgb, al, colors)
    grid, n_fixed = despeckle(grid, pal, despeckle_de) if despeckle_de > 0 else (grid, 0)
    return render(grid, pal), pal, n_fixed


def preview(im, scale, bg=(70, 70, 80)):
    b = Image.new("RGBA", im.size, bg + (255,))
    b.alpha_composite(im)
    return b.convert("RGB").resize((im.width * scale, im.height * scale), Image.NEAREST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--heights", default="64,96,128")
    ap.add_argument("--colors", type=int, default=32)
    ap.add_argument("--despeckle", type=float, default=14.0, help="max Lab distance for noise removal; 0 = off")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    src = Image.open(a.src).convert("RGBA")
    rep = {}
    ims = []
    for h in map(int, a.heights.split(",")):
        sp, pal, nfix = normalize(src, h, a.colors, a.despeckle)
        sp.save(out / f"sprite_{h}.png")
        rep[h] = {"size": sp.size, "colors": int(len(pal)), "despeckled": nfix,
                  "palette": ["#%02x%02x%02x" % tuple(c) for c in pal]}
        ims.append((h, sp))
        print(h, sp.size, len(pal), "colours,", nfix, "noise px fixed")
    (out / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    # comparison sheet at a common display height
    disp = 512
    tiles = []
    for h, sp in ims:
        s = max(1, disp // sp.height)
        tiles.append(preview(sp, s))
    sheet = Image.new("RGB", (sum(t.width for t in tiles) + 8 * (len(tiles) + 1), max(t.height for t in tiles) + 16), (70, 70, 80))
    x = 8
    for t in tiles:
        sheet.paste(t, (x, 8))
        x += t.width + 8
    sheet.save(out / "compare.png")


if __name__ == "__main__":
    main()
