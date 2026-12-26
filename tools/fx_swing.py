"""Standalone curve swing. Coordinates are in padded pixels."""
import numpy as np


def coordinates(mask, settings, origin, i, count, spine=None):
    """One inverse map shared by the colour layer and any manual ink reference."""
    points = np.asarray(settings.get("points", []), float)
    ids = np.where(mask, np.arange(mask.size).reshape(mask.shape), -1)
    if len(points) < 2 or not mask.any():
        return ids
    points = points + origin
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    if arc[-1] < 1 or arc[-1] > 4*sum(mask.shape):
        return ids
    s = np.linspace(0, arc[-1], max(3, int(np.ceil(arc[-1])) + 1))
    rest = np.stack([np.interp(s, arc, col) for col in points.T], axis=1)
    gain = float(settings.get("amount", 72)) * .021
    softness = float(settings.get("delay", 65)) / 100
    phase = 2*np.pi*i/count
    if settings.get("return_rest"):
        t = min(1., min(i, count-1-i)/max(1., count*.2))
        gain *= t*t*(3-2*t)
    return swing(ids, rest, phase, gain, softness, spine)


def swing(piece, rest, phase, gain, softness, spine=None):
    """Transport offsets from the rest spine, preserving segment lengths and original colours."""
    if not gain:
        if spine is not None:
            spine.extend(rest)
        return piece.copy()
    n = len(rest) - 1
    u = (np.arange(n) + .5) / n
    pin = np.clip((u - .045) / .22, 0, 1)
    lag = (2.58*u + .88*u**3) * (.48 + .8*softness) * min(1., n/24)
    wave = gain * (.38 + .41*u + .86*u**3) * np.sin(phase - lag)
    theta = -pin**2 * (3 - 2*pin) * 1.31 * np.tanh(wave/1.31)
    cs, sn = np.cos(theta), np.sin(theta)
    x, y = np.diff(rest, axis=0).T
    delta = np.column_stack((cs*x-sn*y, sn*x+cs*y))
    target = np.vstack((rest[0], rest[0] + delta.cumsum(0)))
    if spine is not None:
        spine.extend(target)
    # Bound the search by the maximum rest offset, including cells past the tip.
    yy, xx = np.nonzero(piece >= 0)
    near = np.full(len(xx), np.inf)
    for x, y in rest[::4]:
        np.minimum(near, (xx-x)**2 + (yy-y)**2, out=near)
    radius = int(np.ceil(np.sqrt(near.max(initial=0)))) + 2
    h, w = piece.shape
    out = np.full_like(piece, -1)
    best = np.full(piece.shape, np.inf)
    for k, (x, y) in enumerate(target):
        x0, x1 = max(0, int(x)-radius), min(w, int(x)+radius+1)
        y0, y1 = max(0, int(y)-radius), min(h, int(y)+radius+1)
        if x0 >= x1 or y0 >= y1:
            continue
        box = np.s_[y0:y1, x0:x1]
        dx, dy = np.arange(x0, x1)-x, np.arange(y0, y1)[:, None]-y
        dist = dx**2 + dy**2
        take = dist < best[box]
        best[box][take] = dist[take]
        j = min(k, n-1)
        sx = np.rint(rest[k, 0] + cs[j]*dx + sn[j]*dy).astype(int)
        sy = np.rint(rest[k, 1] - sn[j]*dx + cs[j]*dy).astype(int)
        ok = take & (sx >= 0) & (sx < w) & (sy >= 0) & (sy < h)
        out[box][take] = -1
        out[box][ok] = piece[sy[ok], sx[ok]]
    return out
