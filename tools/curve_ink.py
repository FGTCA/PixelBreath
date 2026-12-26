"""Independent ink fitting, spacing and per-stroke guides on indexed pixels."""
import numpy as np


def natural_widths(rows, ys, widths):
    """Fit measured widths before filling gaps. Missing rows are not evidence."""
    # Estimate direction from the ends, ignoring one stray endpoint pixel.
    head, tail = np.median(widths[:3]), np.median(widths[-3:])
    if head == tail:
        # Preserve sustained swells, reject short isolated lumps.
        window = min(5, (len(widths)-1)//2)
        padded = np.pad(widths, window, mode="edge")
        fit = np.median(np.lib.stride_tricks.sliding_window_view(padded, 2*window+1), axis=1)
    else:
        # Pool adjacent violations of the observed taper, weighting each
        # original cross-section once. Reverse for decreasing strokes.
        reverse = head > tail
        blocks = []
        for width in (widths[::-1] if reverse else widths):
            total, count = width, 1
            while blocks and blocks[-1][0]*count > total*blocks[-1][1]:
                value, n = blocks.pop()
                total += value
                count += n
            blocks.append((total, count))
        fit = [total/count for total, count in blocks for _ in range(count)]
        if reverse:
            fit.reverse()
    dense = np.interp(rows, ys, fit)
    smooth = np.convolve(np.pad(dense, 2, mode="edge"), [1,2,3,2,1], "valid")/9
    return np.rint(smooth).astype(int)


def stroke_voids(ys, spacing, strength=1., origin=0):
    """Keep the density budget, but grow contiguous runs in long gaps."""
    sparse = len(ys) / (ys[-1] - ys[0] + 1) < 0.8
    voids = set()
    for a, b in zip(ys, ys[1:]):
        gap = b-a-1
        if gap <= 0:
            continue
        if isinstance(spacing, int):
            count = round(gap*max(0, min(100, spacing))/100)
        elif spacing == "keep":
            count = 0
        elif spacing == "solid" or (not sparse and gap <= 4):
            count = gap
        else:
            count = gap//3
        # Use the same row thresholds as the original fade, but apply them
        # to length, so the disappearing pixels cannot perforate a stroke.
        filled = {a + round(k*(gap+1)/(count+1)) for k in range(1, count+1)}
        if strength < 1:
            filled = {y for y in filled if (y-origin)*0.61803398875 % 1 < strength}
        if gap >= 5 and count >= 2:
            length = len(filled)
            if count >= 8 and gap-count >= 2:
                # Extend both ends with a slightly longer trailing run.
                first = round(length*3/8)
                filled = set(range(a+1, a+1+first)) | set(range(b-length+first, b))
            else:
                start = a+1+(gap-length)//2
                filled = set(range(start, start+length))
        voids.update(y for y in range(a+1, b) if y not in filled)
    return voids


def guide_trace(handles, vertical, field=None, offset=0):
    """Sample a quadratic through the dragged midpoint, rounding only at output."""
    a, m, b = np.asarray(handles, dtype=float)
    axis = int(vertical)
    t = np.linspace(0, 1, max(3, int(abs(b[axis]-a[axis])*2)+1))[:, None]
    xy = a + t*(b-a) + 4*t*(1-t)*(m-(a+b)/2)
    if field is not None:
        h, w = field[0].shape
        x,y = np.rint(xy+offset).astype(int).T
        x,y = x.clip(0,w-1), y.clip(0,h-1)
        drift = np.column_stack([f[y,x] for f in field])
        xy += drift
        # Follow-through: retain the root direction as the tip swings.
        # A rigid translation must not introduce any bend.
        cross = 1-axis
        limit = min(2.5, abs(b[axis]-a[axis])*.06)
        # The more stationary end acts as the root. Blend through ties so
        # opposite endpoint velocities cannot suddenly flip the bend.
        balance = np.clip(np.linalg.norm(drift[0])-np.linalg.norm(drift[-1]), -1., 1.)
        lag = np.clip(.48*balance*(drift[-1,cross]-drift[0,cross]), -limit, limit)
        xy[:,cross] += lag*4*t[:,0]*(1-t[:,0])
    if xy[0,axis] > xy[-1,axis]:
        xy = xy[::-1]
    if np.any(np.diff(xy[:,axis]) < 0):
        # A folded path cannot be represented as one position per scanline.
        return {}
    rows = np.arange(round(xy[0,axis]), round(xy[-1,axis])+1)
    return dict(zip(rows, np.interp(rows, xy[:,axis], xy[:,1-axis])))


def protect_curves(piece, pal, gap=8, mode="natural", spacing="solid", dots=None, overrides=None, paths=None, origin=0, guides=None, strength=1.):
    """Join thin dark strokes between matching banks, without crossing a mask edge."""
    out = piece.copy()
    light = np.asarray(pal, float) @ [0.299, 0.587, 0.114]
    candidates = []
    manual = []
    traces = {}
    for src, dst in ((piece, out), (piece.T, out.T)):
        # Scan both orientations. Follow only 1-4 cell valleys in a uniform field.
        tracks = []
        active = {}
        points = []
        for width in range(1, min(5, src.shape[1]-1)):
            bank, ink, other = src[:, :-width-1], src[:, 1:-width], src[:, width+1:]
            ok = (bank >= 0) & (ink >= 0) & (bank == other) & (light[bank] - light[ink] >= 9)
            for k in range(1, width):
                ok &= ink == src[:, 1+k:k-width]
            for y, x in zip(*np.nonzero(ok)):
                points.append((int(y), int(x)+1, width, int(ink[y,x]), int(bank[y,x])))
        # Manually indicated spans can group sparse fragments that would
        # otherwise fall below the automatic length and continuity thresholds.
        for name, hint in (guides or {}).items():
            if not name.startswith("span:"):
                continue
            a, b = hint["span"]
            vertical = abs(a[1]-b[1]) >= abs(a[0]-b[0])
            if vertical != (dst is out):
                continue
            (x0,y0),(x1,y1) = sorted((a,b) if vertical else (a[::-1],b[::-1]), key=lambda q:q[1])
            if y1 == y0:
                continue
            trace = {}
            if hint.get("handles") and not hint.get("width"):
                trace = {v if vertical else u: u if vertical else v for u,v in hint.get("cells", [])}
                traces[name] = hint.get("_trace") or guide_trace(hint["handles"], vertical)
            groups = {}
            for y,x,w,ink,bank in points:
                row = y-origin
                if not y0 <= row <= y1:
                    continue
                expected = origin+trace.get(row, x0+(row-y0)*(x1-x0)/(y1-y0))
                delta = abs(x+(w-1)/2-expected)
                if delta <= 2.5:
                    group = groups.setdefault((ink,bank), {})
                    if y not in group or delta < group[y][0]:
                        group[y] = (delta,x,w)
            if groups:
                (ink,bank), group = max(groups.items(), key=lambda item: (len(item[1]),-sum(v[0] for v in item[1].values())))
                if len(group) >= 2:
                    track = [(y,group[y][1],group[y][2]) for y in sorted(group)]
                    manual.append((track,ink,bank,vertical,name))
        for y, x, width, ink, bank in sorted(points):
            key = ink, bank
            live = [t for t in active.get(key, []) if y - t[-1][0] <= gap+1]
            active[key] = live
            # Prefer adjacent evidence. Never guess between equally close folds.
            choices = []
            for t in live:
                yy, xx, prev_width = t[-1]
                dy, dx = y-yy, abs(x-xx + (width-prev_width)/2)
                if dy and dx <= max(2.5, 1+dy/3):
                    # Reject the whole bridge if any intervening row is
                    # transparent, highlighted or already part of another line.
                    if all((src[yy+k, j-1:j+2] == bank).all()
                           for k in range(1, dy)
                           for j in [round(xx + (x-xx)*k/dy)]):
                        choices.append((dy + dx, t))
            choices.sort(key=lambda a: a[0])
            if choices and (len(choices)==1 or choices[0][0] < choices[1][0]):
                track = choices[0][1]
            else:
                track = []
                live.append(track)
                tracks.append((track, ink, bank))
            track.append((y,x,width))

        candidates.extend((track, ink, bank, dst is out, None) for track, ink, bank in tracks)

    # At steep bends both scans may see the same stroke. Give the longer
    # path priority so the transverse scan cannot redraw its staircase.
    used = np.zeros(piece.shape, bool)
    for track, ink, bank, vertical, span in manual + sorted(candidates, key=lambda t: -len(t[0])):
        dst, locked = (out, used) if vertical else (out.T, used.T)
        if any(locked[y,x:x+w].any() for y,x,w in track):
            continue
        key = span or f"{int(vertical)}:{track[0][1]-origin},{track[0][0]-origin}:{track[-1][1]-origin},{track[-1][0]-origin}"
        guide = (guides or {}).get(key)
        if len(track) < 5 or track[-1][0]-track[0][0] < 5:
            if len(track) < 2 or (not span and track[-1][0]-track[0][0]<3):
                continue
            if not guide:
                if paths is not None:
                    paths[key] = [[x-origin,y-origin] if vertical else [y-origin,x-origin]
                                  for y,x,_ in track]
                continue
        # Fit a short moving average on the integer grid. Erase displaced
        # samples only if the replacement stays inside this same field.
        ys, xs, widths = zip(*track)
        # Fit the center independently of the requested stroke width.
        rows = np.arange(ys[0], ys[-1]+1)
        def envelope(values):
            v = np.pad(values, 1, mode="edge")
            clean = np.median([v[:-2], v[1:-1], v[2:]], axis=0)
            dense = np.interp(rows, ys, clean)
            curve = np.convolve(np.pad(dense, 4, mode="edge"), [1,2,3,4,5,4,3,2,1], "valid")/25
            curve[0], curve[-1] = values[0], values[-1]
            return curve

        centers = envelope([x+(w-1)/2 for x,w in zip(xs,widths)])
        # Long, gently bending strokes: fit before rounding so isolated
        # offsets cannot introduce a second bend in the pixel staircase.
        if len(ys) >= 10 and len(rows) >= 14 and not guide:
            u = np.linspace(-1, 1, len(rows))
            samples = u[np.asarray(ys)-ys[0]]
            observed = np.asarray(xs)+(np.asarray(widths)-1)/2
            for degree in (1, 2):
                fit = np.polynomial.polynomial.polyfit(samples, observed, degree)
                residual = abs(np.polynomial.polynomial.polyval(samples, fit)-observed)
                if np.quantile(residual, .85) <= .85 and residual.max() <= 2.25:
                    centers = np.polynomial.polynomial.polyval(u, fit)
                    break
        # A taper has at most one transition, never a local width oscillation.
        sizes = np.full(len(rows), 2 if mode == "double" else 1)
        if mode in (None, "natural"):
            sizes = natural_widths(rows, ys, widths)
        elif mode == "taper":
            start = np.median(widths[:3]) > 1
            end = np.median(widths[-3:]) > 1
            sizes[:len(rows)//2] = 1 + int(start)
            sizes[len(rows)//2:] = 1 + int(end)
        # The guide changes geometry only. Colors and source gaps belong
        # to the matched stroke, never to the user's clicks.
        soft = bool(span and guide.get("handles") and not guide.get("width") and mode in (None, "natural"))
        target = {}
        if guide:
            for u,v in guide.get("cells", []):
                col, row = (u,v) if vertical else (v,u)
                target.setdefault(row+origin, []).append(col+origin)
            for i,row in enumerate(rows):
                if row in target:
                    aim = np.mean(target[row])
                    centers[i] = aim
                    if guide.get("width"):
                        sizes[i] = min(4, len(target[row]))
        if soft:
            trace = traces[span]
            for i, row in enumerate(rows):
                if row-origin in trace:
                    centers[i] = origin + trace[row-origin]
        # Quantize the center as a connected path, not independent dots.
        positions = np.floor(centers-(sizes-1)/2 + 0.5).astype(int)
        for i in range(1, len(rows)):
            positions[i] = max(positions[i-1]-1, min(positions[i-1]+1, positions[i]))
        density = (overrides or {}).get(key, spacing)
        voids = stroke_voids(ys, density, strength, origin)
        path = [] if paths is not None else None
        anchors = {y:(x,w) for y,x,w in track}
        for y, x, size in zip(rows, positions, sizes):
            old, w = anchors.get(y, (x, 0))
            if soft:
                # Translate the entire source run. Gap samples cost one pixel.
                size = w or 1
                x = int(np.floor(centers[y-ys[0]]-(size-1)/2+.5))
                if w:
                    # Ease distance, not visibility, for existing material.
                    delta = x-old
                    phase = (y-origin)*0.61803398875 % 1
                    x = old + int(np.sign(delta))*int(np.ceil(strength*abs(delta)-phase))
            if x < 1 or x+size >= dst.shape[1] or abs(x-old) > (6 if y in target else 3):
                continue
            lo, hi = min(x, old), max(x+size, old+w)
            # Only replace the original run and its matching surroundings.
            if not ((dst[y,lo-1:old] == bank).all() and
                    (dst[y,old:old+w] == ink).all() and
                    (dst[y,old+w:hi+1] == bank).all()):
                continue
            if path is not None:
                for col in range(lo, hi):
                    u, v = (col, y) if vertical else (y, col)
                    path.append([int(u-origin), int(v-origin)])
            locked[y,lo:hi] = True
            # Fade in whole runs, never separating a move from its erasure.
            # A fixed low-discrepancy order avoids randomized flicker.
            if w and not soft and strength < 1 and (y-origin)*0.61803398875 % 1 >= strength:
                continue
            if soft and w:
                if x != old:
                    dst[y,lo:hi] = np.roll(dst[y,lo:hi], x-old)
                continue
            dst[y,old:old+w] = bank
            if y not in voids:
                if voids and not w and y-1 in voids and y+1 in voids:
                    col = x + size//2
                    dst[y,col] = ink
                    if dots is not None:
                        dots.append((y, col, bank) if vertical else (col, y, bank))
                else:
                    dst[y,x:x+size] = ink
        if path:
            paths[key] = path
    return out


def corrected_layer(piece, pal, edits, offset, mode="natural", spacing="solid", dots=None, overrides=None, paths=None, guides=None):
    """Manual overrides sample source cells before motion. Never paint outside the part."""
    out = protect_curves(piece, pal, mode=mode, spacing=spacing, dots=dots,
                         overrides=overrides, paths=paths, origin=offset, guides=guides)
    h, w = piece.shape
    for x, y, sx, sy in edits or ():
        x, y, sx, sy = x+offset, y+offset, sx+offset, sy+offset
        if 0 <= x < w and 0 <= y < h and 0 <= sx < w and 0 <= sy < h:
            if piece[y,x] >= 0 and piece[sy,sx] >= 0:
                out[y,x] = piece[sy,sx]
    return out


def picked_lines(piece, palette, guides, density, spacing, offset, paths=None):
    """Explicit selections use original pigment, never the automatic candidate list."""
    h, w = piece.shape
    mask = piece >= 0
    border = np.pad(mask, 1)
    interior = mask & border[:-2, 1:-1] & border[2:, 1:-1] & border[1:-1, :-2] & border[1:-1, 2:]
    rgb = np.asarray(palette, float)
    lum = rgb @ [.299, .587, .114]
    patch = np.full_like(piece, -1)
    rim = np.full_like(piece, -1)
    for key, guide in guides.items():
        if not key.startswith("pick:"):
            continue
        edge = guide.get("kind") == "edge"
        region = mask & ~interior if edge else mask
        def cells(points):
            return [(x+offset, y+offset) for x, y in points
                    if 0 <= x+offset < w and 0 <= y+offset < h and region[y+offset, x+offset]]
        path = cells(guide.get("cells", []))
        if len(path) < 2:
            continue
        if paths is not None:
            paths[key] = [[x-offset, y-offset] for x, y in path]
        if edge:
            # Repair light holes with a nearby rim shade, without extending the silhouette.
            tones = [piece[y, x] for x, y in path]
            for j, (x, y) in enumerate(path):
                window = sorted(tones[max(0, j-3):j+4], key=lum.__getitem__)
                pigment = window[len(window)//3]
                rim[y, x] = pigment if lum[pigment]+5 < lum[tones[j]] else tones[j]
            continue
        # The user's first point supplies the pigment. Find shifted samples
        # across each section, even if the banks differ or the line is bright.
        anchors = cells(guide.get("span", []))
        if len(anchors) != 2:
            continue
        (ax, ay), (bx, by) = anchors
        vertical = abs(by-ay) >= abs(bx-ax)
        seed = piece[ay, ax]
        error = np.max(np.abs(rgb-rgb[seed]), axis=1)
        groups = {}
        for x, y in path:
            groups.setdefault(y if vertical else x, []).append((x, y))
        rows = sorted(groups)
        hits = {}
        for row in rows:
            x, y = groups[row][0]
            candidates = []
            for d in (0, -1, 1, -2, 2):
                u, v = (x+d, y) if vertical else (x, y+d)
                if 0 <= u < w and 0 <= v < h and mask[v, u] and error[piece[v, u]] <= 18:
                    candidates.append((error[piece[v, u]]+4*abs(d), u, v))
            if candidates:
                _, u, v = min(candidates)
                hits[row] = (u, v)
        hits.setdefault(ay if vertical else ax, (ax, ay))
        hits.setdefault(by if vertical else bx, (bx, by))
        gaps = stroke_voids(sorted(hits), density.get(key, spacing))
        for row, targets in groups.items():
            if row in gaps:
                continue
            pigment = seed
            if row in hits:
                u, v = hits[row]
                pigment = piece[v, u]
                if (u, v) not in targets and interior[v, u]:
                    x, y = targets[0]
                    patch[v, u] = piece[y, x]
            for x, y in targets:
                patch[y, x] = pigment
    return patch, rim


def projected_rim(coords, rim, mask, original):
    """Keep the selected pigment on the new one-cell rim after nearest sampling."""
    from sprite_rig import _inside
    edge = mask & ~_inside(mask)
    colour = np.where(coords >= 0, rim.ravel()[coords], -1)
    repair = edge & (coords >= 0) & _inside(original).ravel()[coords]
    padded = np.pad(colour, 1, constant_values=-1)
    for near in (padded[:-2, 1:-1], padded[2:, 1:-1], padded[1:-1, :-2], padded[1:-1, 2:]):
        take = repair & (colour < 0) & (near >= 0)
        colour[take] = near[take]
    return np.where(edge, colour, -1)
