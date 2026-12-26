"""Optional part-local passes. No writes to the source, timeline or native motion settings."""
import math
import numpy as np

import fx_swing
import fx_shadow
import fx_path_light

from curve_ink import corrected_layer, protect_curves, picked_lines, projected_rim


DRIVERS = {"swing": fx_swing.coordinates}


def driver(part):
    return DRIVERS.get((part.get("fx") or {}).get("driver"))


def prepare(spec):
    """A render-only view. Original attributes and keyframes stay in the saved part."""
    if not any(driver(p) for p in spec["parts"]):
        return spec
    return dict(spec, parts=[
        dict(p, motion={"type": "none"}, keys=[], parent=None, head=False, breath=False,
             # A native long-hair preset may hide the strand behind the body.
             # Keep the original layer for switching back to native motion.
             layer="back" if p["fx"].get("swing", {}).get("behind") else "front")
        if driver(p) else p for p in spec["parts"]])


def active(part):
    return bool(part.get("curve_ink") or driver(part))


def tracked_wave(source, mask, motion, pivot, t, dots):
    """Project isolated dabs once without changing the native wave or its amplitude."""
    from sprite_rig import wave_geometry, wave_part, wv
    if not dots:
        return wave_part(source, mask, motion, pivot, t)
    y, x, banks = np.asarray(dots, dtype=int).T
    clean = source.copy()
    clean[y, x] = banks
    result = wave_part(clean, mask, motion, pivot, t)
    origin, axis, cross, length = wave_geometry(mask, pivot, motion.get("axis"))
    coords = np.column_stack((x, y)) - origin
    u, v = coords @ axis, coords @ cross
    pw = motion.get("pw", 1.5)
    scale = np.clip(u/length, 0, 1)**pw if pw > 0 else np.ones_like(u)
    phase = 2*math.pi*motion.get("freq", 1)*t + motion.get("phase", 0)
    phase = phase - motion.get("kax", 0)*u - motion.get("ktan", 0)*v
    for j, theta in enumerate(phase):
        shape = motion.get("shape", "sin")
        lateral = motion.get("amp", 0)*wv(shape, theta)
        lift = motion.get("lift", 0)*wv(shape, theta + motion.get("lift_phase", 1.57))
        dx, dy = np.rint(scale[j]*(lateral*cross + lift*axis)).astype(int)
        a, b = y[j]+dy, x[j]+dx
        if 0 <= a < mask.shape[0] and 0 <= b < mask.shape[1] and result[a,b] == banks[j]:
            result[a,b] = source[y[j],x[j]]
    return result


class Pipeline:
    active = staticmethod(active)

    def __init__(self, spec, palette, paths, margin, physics):
        self.spec = spec
        self.n = int(spec.get("frames", 8))
        self.pal = palette
        self.colors = {}
        for part in spec["parts"]:
            if not driver(part):
                continue
            shadow = part["fx"].get("shadow") or {}
            rgb = shadow.get("shadow_color")
            if shadow.get("enabled") and type(rgb) is int and 0 <= rgb <= 0xffffff:
                color = [rgb >> 16, rgb >> 8 & 255, rgb & 255]
                hits = np.flatnonzero(np.all(self.pal == color, axis=1))
                if not len(hits):
                    self.pal = np.vstack((self.pal, np.array(color, np.uint8)))
                self.colors[part["name"]] = int(hits[0]) if len(hits) else len(self.pal)-1
        self.paths = paths
        self.offset = margin + (spec.get("_room") or 0)
        self.physics = physics
        self.cache = {}

    def reference(self, p, source):
        """Keep manual stroke IDs in rest coordinates, even while an arm rotates."""
        name = p["name"]
        if name not in self.cache:
            dots = [] if p["motion"]["type"] == "wave" and not p.get("curve_edits") else None
            aligned = corrected_layer(source, self.pal, p.get("curve_edits"), self.offset,
                                      p.get("curve_width"), p.get("curve_spacing", "solid"),
                                      dots, p.get("curve_density"), self.paths, p.get("curve_guides"))
            guides = p.get("curve_guides") or {}
            if (not driver(p) or self.spec.get("inspect_curves")) and any(k.startswith("pick:") for k in guides):
                patch, rim = picked_lines(source, self.pal, guides, p.get("curve_density") or {},
                                          p.get("curve_spacing", "solid"), self.offset, self.paths)
                aligned = np.where(patch >= 0, patch, aligned)
                aligned = np.where(rim >= 0, rim, aligned)
            self.cache[name] = aligned, dots
        return self.cache[name]

    def ink(self, p, source, moved, i, native):
        if self.spec.get("inspect_curves"):
            return self.reference(p, source)[0]
        if np.array_equal(moved, source):
            return moved
        spacing = p.get("curve_spacing", "solid")
        kind = p["motion"]["type"]
        # Independent drivers project explicit picks separately. Adding a pick
        # must not change the automatic fitting strategy for unrelated strokes.
        density = p.get("curve_density") or {}
        guides = p.get("curve_guides") or {}
        if driver(p):
            density = {k: v for k, v in density.items() if not k.startswith("pick:")}
            guides = {k: v for k, v in guides.items() if not k.startswith("pick:")}
        manual = p.get("curve_edits") or guides or density
        if not manual and kind != "wave":
            return protect_curves(moved, self.pal, mode=p.get("curve_width"), spacing=spacing)
        aligned, dots = self.reference(p, source)
        if kind == "phys":
            key = ("guide", p["name"])
            if key not in self.cache:
                self.cache[key] = self.physics(aligned, source >= 0, p, self.spec, self.n)[0]
            aligned = self.cache[key][i]
        elif kind == "wave":
            aligned = tracked_wave(aligned, source >= 0, p["motion"], p.get("pivot"), i/self.n, dots)
        projected = native(p, aligned)
        if not p.get("curve_edits"):
            gaps = "keep" if density or spacing != "solid" else "solid"
            projected = protect_curves(projected, self.pal, gap=1, mode=p.get("curve_width"), spacing=gaps)
        # The reference can change pigment only. The actual moving silhouette always wins.
        return np.where((moved >= 0) & (projected >= 0), projected, moved)

    def render(self, p, source, i, native):
        mode = driver(p)
        if mode and not self.spec.get("inspect_curves"):
            fx = p["fx"]
            path_light = p["name"] in self.colors
            settings = fx.get(fx["driver"], {})
            if path_light:
                key = ("light", p["name"])
                if key not in self.cache:
                    self.cache[key] = fx_path_light.Sections(
                        source >= 0, mode, settings, self.offset, self.n, fx["shadow"])
                sections = self.cache[key]
                coords = sections.frame(i)[0]
            else:
                coords = mode(source >= 0, settings, self.offset, i, self.n)

            def project(part, alternate=None):
                layer = source if alternate is None else alternate
                return np.where(coords >= 0, layer.ravel()[coords], -1)

            native = project
        moved = native(p)
        color = self.colors.get(p["name"])
        clean = self.ink(p, source, moved, i, native) if p.get("curve_ink") else moved
        pinned = False
        guides = p.get("curve_guides") or {}
        if (mode and p.get("curve_ink") and not self.spec.get("inspect_curves")
                and any(k.startswith("pick:") for k in guides) and not np.array_equal(moved, source)):
            key = ("picked", p["name"])
            if key not in self.cache:
                self.cache[key] = picked_lines(source, self.pal, guides, p.get("curve_density") or {},
                                               p.get("curve_spacing", "solid"), self.offset, self.paths)
            patch, rim = self.cache[key]
            paint = native(p, patch)
            line = projected_rim(coords, rim, moved >= 0, source >= 0)
            pinned = (paint >= 0) | (line >= 0)
            clean = np.where(line >= 0, line, np.where(paint >= 0, paint, clean))
        counts = self.spec.get("_fx_counts")
        if counts is not None:
            stats = counts.setdefault(p["name"], dict(ink=0, shadow=0, moved=0))
            stats["moved"] += int(not np.array_equal(moved, source))
            stats["ink"] += int(not np.array_equal(clean, moved))
        if color is None or self.spec.get("inspect_curves"):
            return clean
        from sprite_rig import _inside
        points = fx.get(fx["driver"], {}).get("points") or []
        if len(points) < 2:
            return clean
        paint = sections.paint(i, _inside, fx_shadow._stairs)
        shaded = np.where(paint, -2, moved)
        if not p.get("curve_ink"):
            if counts is not None:
                stats["shadow"] += int(np.any((shaded == -2) & (moved != color)))
            return np.where(shaded == -2, color, moved)
        # Detect ink on unlit pigment. Never feed a shadow boundary to the line fitter.
        light = self.pal @ [.299, .587, .114]
        lum = np.where(clean >= 0, light[clean], -255)
        protected = (clean != moved) & (lum < light[moved])
        for axis in (0, 1):
            for width in (1, 2, 3):
                for d in range(1, width+1):
                    banks = np.minimum(np.roll(lum, d, axis), np.roll(lum, d-width-1, axis))
                    protected |= (clean >= 0) & (lum + 12 < banks)
        result = np.where(pinned | protected | (shaded != -2), clean, color)
        if counts is not None:
            stats["shadow"] += int(not np.array_equal(result, clean))
        return result
