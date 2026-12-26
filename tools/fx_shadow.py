import numpy as np


def _stairs(mask, body, score, angle, style):
    """Optimise runs of consecutive rows, moving an internal boundary by at most one pixel."""
    if style == "fine":
        return mask
    out = mask.copy()
    penalty = (0, 4.8, 2.8, 1.5, 0) if style == "long" else (0, 1.65, 0, 0, 0)

    if style == "path-balanced":
        penalty = (0, 2.4, .55, 0, 0)

    def solve(path):
        if len(path) < 4:
            return
        # State is the last column and run length, capped at four cells.
        states = {(None, 0): 0.}
        history = []
        for j, (y, x) in enumerate(path):
            lo, hi = max(0, j-2), min(len(path)-1, j+2)
            slope = abs(path[lo][1]-path[hi][1]) / (hi-lo)
            turn = abs(np.sin(angle[path[lo]]-angle[path[hi]]))
            calm = max(0., 1-3*turn) * min(1., max(0., (1-slope)*2))
            costs, links = {}, {}
            for q in (x-1, x, x+1):
                if q != x and (not body[y, q-1:q+1].all() or mask[y,q-1] != mask[y,q]):
                    continue
                error = abs(q-x)*(.42 + 2*abs(score[y,min(x,q)]))
                for prev, value in states.items():
                    col, run = prev
                    step = 0 if col is None else abs(q-col)
                    if step > 2:
                        continue
                    cost = value + error + (calm*penalty[run] if step else 0) + .6*(step == 2)
                    key = (q, 1 if step else min(4, run+1))
                    if cost < costs.get(key, np.inf):
                        costs[key], links[key] = cost, prev
            states = costs
            history.append(links)
        key = min(states, key=states.get)
        for (y, x), links in zip(reversed(path), reversed(history)):
            q = key[0]
            if q != x:
                out[y, min(q,x)] = mask[y, x if q < x else x-1]
            key = links[key]

    for side in (True, False):
        hit = body[:,1:] & body[:,:-1] & (mask[:,1:] == side) & (mask[:,:-1] != side)
        paths = []
        for y in np.flatnonzero(hit.any(1)):
            for x in np.flatnonzero(hit[y])+1:
                prev = [a for a in paths if a[-1][0] == y-1 and abs(a[-1][1]-x) <= 2]
                if prev:
                    min(prev, key=lambda a: abs(a[-1][1]-x)).append((y,x))
                else:
                    paths.append([(y,x)])
        for path in paths:
            solve(path)
    return out
