"""Fixed canvas light on cross-sections of the actual driver spine."""
import numpy as np


def smooth(v, passes=1):
    for _ in range(passes):
        v = (np.vstack((v[:1], v[:-1])) + 2*v + np.vstack((v[1:], v[-1:]))) * .25
    return v


def limits(normal, turn, radius, settings, path=None, origin=0):
    # u = sin(phi). Solve .55*cos(phi) + lateral*sin(phi) >= threshold.
    # Both limits matter near grazing light, where either edge can darken.
    point = settings.get("light_point")
    if path is not None and isinstance(point, (list, tuple)) and len(point) == 2:
        # Sprite coordinates are fixed. Only the sampled spine moves per frame.
        delta = np.asarray(point, dtype=float) + origin - path
        # Soften near coincidence to avoid a sign flip across a single cell.
        distance = np.sqrt(np.sum(delta * delta, axis=1) + np.maximum(1., radius)**2)
        lateral = .835 * np.sum(normal * delta, axis=1) / distance
    else:
        light = np.deg2rad(float(settings.get("light_angle", 0)))
        lateral = .835 * (normal[:, 0]*np.sin(light) - normal[:, 1]*np.cos(light))
    threshold = {"light": .27, "full": .47}.get(settings.get("shadow_size"), .37)
    centre = np.arctan2(lateral, .55)
    spread = np.arccos(threshold / np.hypot(lateral, .55))
    phi = np.column_stack((centre-spread, centre+spread))
    # Positive curvature bends toward the positive normal. Shift light away from it.
    offset = .14 * np.tanh(2.4 * turn * radius)
    return np.clip(np.sin(np.clip(phi, -np.pi/2, np.pi/2)) - offset[:, None], -1, 1)


def profile(mask, points, settings, origin=0):
    if len(points) < 2 or not mask.any():
        return None
    path = np.asarray(points)
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    if not 1 <= arc[-1] <= 4*sum(mask.shape):
        return None
    samples = np.linspace(0, arc[-1], round(arc[-1])+1)
    path = np.column_stack([np.interp(samples, arc, a) for a in path.T])
    tangent = smooth(np.gradient(path, axis=0), 4)
    tangent /= np.maximum(1e-8, np.linalg.norm(tangent, axis=1, keepdims=True))
    normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    turn = np.sum(np.gradient(tangent, axis=0)*normal, axis=1)
    # Sample each normal every half cell. Select the contiguous run nearest
    # the centre so gaps between loose strands are not counted as material.
    h, w = mask.shape
    reach = int(np.ceil(np.hypot(h, w)))
    d = np.arange(-2*reach, 2*reach+1)*.5
    hit = np.zeros((len(path), len(d)), bool)
    for start in range(0, len(path), 96):
        rows = slice(start, start+96)
        x, y = (np.rint(p[:, None]+n[:, None]*d).astype(int)
                for p, n in zip(path[rows].T, normal[rows].T))
        hit[rows] = ((x >= 0) & (x < w) & (y >= 0) & (y < h)
                     & mask[y.clip(0, h-1), x.clip(0, w-1)])
    at = np.arange(len(path))
    col = np.where(hit, abs(d), np.inf).argmin(axis=1)
    steps = np.arange(len(d))
    lo = np.maximum.accumulate(np.where(hit, -1, steps), axis=1)[at, col]+1
    hi = np.minimum.accumulate(np.where(hit, len(d), steps)[:, ::-1], axis=1)[:, ::-1][at, col]-1
    good = hit[at, col]
    if not good.any():
        return None
    edges = np.column_stack([np.interp(at, at[good], d[idx[good]]) for idx in (lo, hi)])
    edges += [-.25, .25]
    edges = smooth(edges, 3)
    radius = (edges[:, 1]-edges[:, 0])*.5
    boundary = edges.mean(axis=1)[:, None] + radius[:, None]*limits(normal, turn, radius, settings, path, origin)
    return path, normal, edges, smooth(boundary, 3)


class Sections:
    """Three-frame window in spine coordinates. Seeking never changes the answer."""
    def __init__(self, mask, driver, settings, origin, count, light):
        self.args = mask, driver, settings, origin, count, light
        self.cache = {}
        self.distances = {}

    def frame(self, i):
        mask, driver, settings, origin, count, light = self.args
        i %= count
        if i not in self.cache:
            points = []
            coords = driver(mask, settings, origin, i, count, spine=points)
            self.cache[i] = coords, profile(coords >= 0, points, light, origin)
        return self.cache[i]

    def distances_for(self, i, inside):
        count = self.args[-2]
        coords, data = self.frame(i)
        mask = coords >= 0
        if data is None:
            return None
        path, normal, edges, boundary = data
        # Clamp temporal correction at abrupt turns. Never mix pixel colours.
        stable = boundary.copy()
        for other in (i-1, i+1):
            adjacent = self.frame(other)[1]
            if adjacent is not None and adjacent[-1].shape == boundary.shape:
                stable += .18*np.clip(adjacent[-1]-boundary, -1.25, 1.25)
        y, x = np.nonzero(mask)
        cells = np.column_stack((x, y))
        # Continuous station, including diagonal and horizontal sections.
        nearest = []
        for k in range(0, len(cells), 512):
            xx, yy = cells[k:k+512].T
            dist = (xx[:, None]-path[:, 0])**2 + (yy[:, None]-path[:, 1])**2
            nearest.append(dist.argmin(axis=1))
        k = np.concatenate(nearest)
        delta = cells-path[k]
        n = normal[k]
        u = np.sum(delta*n, axis=1)
        ds = delta[:, 0]*n[:, 1] - delta[:, 1]*n[:, 0]
        station = k + np.clip(ds, -.5, .5)
        low, high = [np.interp(station, np.arange(len(path)), v) for v in stable.T]
        score = np.ones(mask.shape)
        score[y, x] = np.minimum(u-low, high-u)
        angle = np.zeros(mask.shape)
        angle[y, x] = np.arctan2(-n[:, 0], n[:, 1])
        # Do not bridge gaps into detached locks or invent a new outline.
        body = inside(mask)
        body[y, x] &= (u >= edges[k, 0]-.5) & (u <= edges[k, 1]+.5)
        # Index the signed distances by *source* cell, not screen position.
        ids = coords[body]
        counts = np.bincount(ids, minlength=mask.size)
        values = np.bincount(ids, score[body], minlength=mask.size)
        source = np.divide(values, counts, out=np.full(mask.size, np.nan), where=counts > 0)
        return body, score, angle, source, np.abs(normal[:, 1]).mean() > np.abs(normal[:, 0]).mean()

    def paint(self, i, inside, stairs):
        count, light = self.args[-2:]
        frames = [(i-1) % count, i, (i+1) % count]
        for j in frames:
            if j not in self.distances:
                self.distances[j] = self.distances_for(j, inside)
        coords = self.frame(i)[0]
        for cache in (self.cache, self.distances):
            for key in list(cache):
                if key not in frames + [(i+2) % count]:
                    del cache[key]
        current = self.distances[i]
        if current is None:
            return np.zeros_like(coords, dtype=bool)
        body, raw, angle, _, horizontal = current
        score = raw.copy()
        ids = coords[body]
        # Reduce one-frame flips only close to the terminator. Skip disocclusions.
        prev, following = (self.distances.get(j) for j in (frames[0], frames[2]))
        if prev is not None and following is not None:
            a, b = prev[3][ids], following[3][ids]
            v = raw[body]
            valid = np.isfinite(a+b) & (np.abs(v) < 1.25)
            median = np.median([a, v, b], axis=0)
            score[body] = np.where(valid, v + .8*np.clip(median-v, -.7, .7), v)
        style = light.get("shadow_edge", "medium")
        if style == "medium":
            style = "path-balanced"
        if horizontal:
            shade = stairs(score.T < 0, body.T, score.T, angle.T, style).T
        else:
            shade = stairs(score < 0, body, score, angle, style)
        return shade & body
