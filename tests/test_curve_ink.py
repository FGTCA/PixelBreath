"""Line protection operates only on the selected indexed layer."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from sprite_rig import protect_curves, corrected_layer, wave_part

PAL = [(38, 32, 52), (52, 49, 71), (240, 230, 230)]


class Curves(unittest.TestCase):
    def test_long_fold_does_not_bend_back_around_a_short_offset(self):
        g = np.ones((32, 14), int)
        g[:, 6] = 0
        g[13:16, 6] = 1
        g[13:16, 7] = 0
        expected = np.ones_like(g)
        expected[:, 6] = 0
        np.testing.assert_array_equal(protect_curves(g, PAL), expected)

    def test_weak_broken_stroke(self):
        g = np.ones((13, 12), int)
        g[[1, 3, 4, 8, 10, 11], [5, 5, 6, 5, 5, 5]] = 0
        saved = g.copy()
        expected = np.ones_like(g)
        expected[1:12, 5] = 0
        np.testing.assert_array_equal(protect_curves(g, PAL), expected)
        np.testing.assert_array_equal(protect_curves(g.T, PAL), expected.T)
        np.testing.assert_array_equal(g, saved)

    def test_no_bridge_over_mask_or_highlight(self):
        for barrier in (-1, 2):
            g = np.ones((14, 11), int)
            g[:, 5] = 0
            g[5:9, 5] = 1
            g[7, 5] = barrier
            np.testing.assert_array_equal(protect_curves(g, PAL), g)

    def test_parallel_folds(self):
        g = np.ones((14, 12), int)
        g[:, [3, 7]] = 0
        broken = g.copy()
        broken[5:8, 3] = 1
        broken[7:9, 7] = 1
        np.testing.assert_array_equal(protect_curves(broken, PAL), g)

    def test_taper_both_directions(self):
        g = np.ones((20, 14), int)
        for y in range(20):
            g[y, 4:5+y//5] = 0
        g[2, 5:7] = 0
        for piece in (g, g[::-1]):
            widths = (protect_curves(piece, PAL, mode="taper") == 0).sum(axis=1)
            self.assertEqual(sorted([widths[0], widths[-1]]), [1, 2])
            self.assertTrue((np.abs(np.diff(widths)) <= 1).all())
            self.assertEqual(int(np.abs(np.diff(widths)).sum()), 1)

    def test_manual_lock_and_relocation(self):
        g = np.ones((14, 12), int)
        g[:, 5] = 0
        g[6, 5] = 1
        g[7, 7] = -1
        edits = [[4, 5, 4, 5], [4, 7, 3, 7], [5, 7, 4, 7], [6, 6, 4, 7]]
        out = corrected_layer(g, PAL, edits, 1)
        self.assertEqual(out[6, 5], 1)
        self.assertEqual(out[7, 7], -1)
        self.assertEqual(list(out[8, 5:7]), [1, 0])

    def test_strict_width_and_connected_bends(self):
        g = np.ones((26, 20), int)
        for y in range(26):
            x = 3 + 2*(y//5)
            g[y, x:x+1+y%4] = 0
        for src in (g, g.T):
            for mode, width in (("single", 1), ("double", 2)):
                result = protect_curves(src, PAL, mode=mode)
                mask = (result if src is g else result.T) == 0
                self.assertTrue((mask.sum(axis=1) == width).all())
                self.assertTrue((np.abs(np.diff(mask.argmax(axis=1))) <= 1).all())

    def test_natural_suppresses_bump_but_keeps_flare(self):
        widths = [1]*10 + [2]*4 + [1]*10 + [2]*8 + [3]*4 + [4]*6
        g = np.ones((len(widths), 16), int)
        for y, width in enumerate(widths):
            g[y, 6:6+width] = 0
        for src in (g, g[::-1]):
            result = protect_curves(src, PAL)
            w = (result == 0).sum(axis=1)
            if src is not g:
                w = w[::-1]
            self.assertTrue((w[:22] == 1).all())
            self.assertEqual(set(w), {1, 2, 3, 4})
            self.assertTrue((np.diff(w) >= 0).all())

    def test_natural_preserves_sustained_swell(self):
        g = np.ones((30, 12), int)
        g[:, 5] = 0
        g[9:21, 6] = 0
        g[4, 6] = 0
        result = protect_curves(g, PAL)
        self.assertEqual(result[4, 6], 1)
        self.assertEqual(result[15, 6], 0)

    def test_spacing_and_wave_runs(self):
        g = np.ones((32, 24), int)
        g[3:12, 12] = g[20:29, 12] = 0
        self.assertTrue((protect_curves(g, PAL)[11:21, 12] == 0).all())
        np.testing.assert_array_equal(protect_curves(g, PAL, spacing="keep"), g)
        dots = []
        out = protect_curves(g, PAL, spacing="auto", dots=dots)
        self.assertEqual(dots, [])
        self.assertEqual(np.flatnonzero(out[12:20, 12] == 0).tolist(), [3, 4])
        np.testing.assert_array_equal(protect_curves(g.T, PAL, spacing="auto"), out.T)
        for i in range(24):
            moved = wave_part(out, out >= 0, dict(amp=3, lift=1, axis=90), None, i/24, dots)
            self.assertEqual((moved[13:19] == 0).sum(), 2)

    def test_long_gap_budget_and_fade(self):
        from sprite_rig import stroke_voids
        cells = set(range(1, 17))
        self.assertEqual(cells - stroke_voids([0, 17], 38), set(range(6, 12)))
        self.assertEqual(cells - stroke_voids([0, 17], 50),
                         {1, 2, 3, 12, 13, 14, 15, 16})
        for gap in range(5, 33):
            missing = set(range(1, gap+1))
            for percent in (0, 12, 38, 50, 65, 85, 100):
                previous = set()
                for strength in np.linspace(0, 1, 11):
                    filled = missing - stroke_voids([0, gap+1], percent, strength)
                    self.assertTrue(previous <= filled)
                    runs = sum(y-1 not in filled for y in filled)
                    self.assertLessEqual(runs, 2)
                    previous = filled
                self.assertEqual(len(previous), round(gap*percent/100))

    def test_isolated_dab_remains_tracked(self):
        g = np.ones((32, 24), int)
        g[3:12, 12] = g[20:29, 12] = 0
        dots = []
        out = protect_curves(g, PAL, spacing=12, dots=dots)
        self.assertEqual(dots, [(15, 12, 1)])
        for i in range(24):
            moved = wave_part(out, out >= 0, dict(amp=3, lift=1, axis=90), None, i/24, dots)
            self.assertEqual((moved[13:19] == 0).sum(), 1)

    def test_natural_rests_on_sparse_line(self):
        g = np.ones((19, 9), int)
        g[::3, 4] = 0
        np.testing.assert_array_equal(protect_curves(g, PAL, spacing="auto"), g)

    def test_per_stroke_spacing_survives_padding(self):
        g = np.ones((26, 20), int)
        g[:, [4, 15]] = 0
        g[8:16, [4, 15]] = 1
        paths = {}
        base = protect_curves(g, PAL, paths=paths)
        right, = [k for k,v in paths.items() if [15, 9] in v]
        for percent, expected in ((0, 0), (12, 1), (50, 4), (100, 8)):
            result = corrected_layer(np.pad(g, 3, constant_values=-1), PAL, [], 3,
                                     overrides={right: percent})[3:-3, 3:-3]
            self.assertEqual((result[8:16, 15] == 0).sum(), expected)
            np.testing.assert_array_equal(result[:, :15], base[:, :15])
            np.testing.assert_array_equal(result[:, 16:], base[:, 16:])

    def test_guide_moves_existing_ink_and_respects_gaps(self):
        g = np.ones((24, 20), int)
        g[:, [5, 15]] = 0
        g[9:12, 5] = 1
        paths = {}
        protect_curves(g, PAL, paths=paths)
        key = next(k for k, v in paths.items() if [5, 6] in v)
        guide = {key: dict(cells=[[7, y] for y in range(24)])}
        for density in (0, 100):
            out = protect_curves(g, PAL, guides=guide, overrides={key: density})
            self.assertTrue((out[:, 5] == 1).all())
            self.assertEqual((out[:, 7] == 0).sum(), 21 if not density else 24)
            np.testing.assert_array_equal(out[:, 12:], g[:, 12:])

    def test_soft_guide_moves_runs_without_painting_over_gaps(self):
        g = np.ones((24, 18), int)
        g[2:22, 6] = 0
        g[6:9, 7] = 0
        g[12:15, 6] = 1
        g[17, 6:8] = [1, 0]
        key = "span:6,2:6,21"
        hints = {key: dict(span=[[6, 2], [6, 21]], handles=[[6, 2], [6, 11.5], [6, 21]],
                           cells=[[6, y] for y in range(2, 22)])}
        for strength in [0, .25, .75, 1]:
            out = protect_curves(g, PAL, guides=hints, overrides={key: 0}, strength=strength)
            np.testing.assert_array_equal((out == 0).sum(1), (g == 0).sum(1))
            if not strength:
                np.testing.assert_array_equal(out, g)
        self.assertEqual(out[17, 6], 0)

    def test_guided_arc_preserves_adjacent_stroke_and_gaps_at_multiple_scales(self):
        for length in (12, 24, 48, 80):
            source = np.ones((length+5, 20), int)
            source[2:length+3, 6] = 0
            source[5:length:5, 6] = 1
            source[:, 11] = 0
            for horizontal in (False, True):
                for reverse in (False, True):
                    def point(x,y):
                        return [y,x] if horizontal else [x,y]
                    handles = [point(6, 2), point(8, 2+length/2), point(6, length+2)]
                    if reverse:
                        handles.reverse()
                    cells = [point(6+round(8*i*(length-i)/length**2), 2+i) for i in range(length+1)]
                    hint = dict(span=handles[::2], handles=handles, cells=cells)
                    out = protect_curves(source.T if horizontal else source, PAL,
                                         guides={"span:test": hint}, spacing="keep")
                    if horizontal:
                        out = out.T
                    np.testing.assert_array_equal((source==0).sum(1), (out==0).sum(1))
                    np.testing.assert_array_equal(source[:, 10:], out[:, 10:])
                    for i in range(length+1):
                        if source[i+2, 6] == 0:
                            self.assertEqual(out[i+2, 6+round(8*i*(length-i)/length**2)], 0)

    def test_rigid_translation_keeps_guide_shape(self):
        from sprite_rig import guide_trace
        handles = [[6, 2], [8, 12], [6, 22]]
        field = [np.full((28,20), v) for v in (3., 1.)]
        shifted = guide_trace(handles, True, field)
        for y,x in guide_trace(handles, True).items():
            self.assertAlmostEqual(shifted[y+1], x+3)

    def test_manual_guide_requires_source_pixels(self):
        g = np.ones((20, 16), int)
        key = 'span:6,2:6,17'
        hint = {key: dict(span=[[6, 2], [6, 17]], cells=[[7, y] for y in range(2, 18)])}
        def align():
            return protect_curves(g, PAL, guides=hint, overrides={key: 0})
        np.testing.assert_array_equal(align(), g)
        g[3, 5] = g[15, 6] = 0
        out = align()
        self.assertEqual(np.argwhere(out == 0).tolist(), [[3, 7], [15, 7]])

class CurveTiming(unittest.TestCase):
    def setUp(self):
        from unittest.mock import patch
        self.grid = np.ones((22, 16), int)
        self.grid[:, 6] = 0
        self.grid[9:12, 6] = 1
        self.part = dict(name="fold", layer="front", curve_ink=True, pivot=[6, 0],
                         mask=[[x, y] for y, x in np.ndindex(self.grid.shape)],
                         motion=dict(type="wave", axis=90, amp=3))
        self.spec = dict(parts=[self.part], frames=5)
        patcher = patch("sprite_rig.load_sprite", return_value=(self.grid, PAL))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_only_moving_frames_are_corrected(self):
        from sprite_rig import pad, render_frames
        original = pad(self.grid)
        frames, _ = render_frames(self.spec)
        for i in (0, -1):
            np.testing.assert_array_equal(frames[i], original)
        self.part["curve_ink"] = False
        raw, _ = render_frames(self.spec)
        self.assertFalse(np.array_equal(frames[1], raw[1]))
        self.assertFalse(np.array_equal(raw[-1], original))
        self.part["curve_ink"] = True
        self.part["motion"]["amp"] = 0
        still, _ = render_frames(self.spec)
        for frame in still:
            np.testing.assert_array_equal(frame, original)

    def test_short_loops_timeline_and_guide_preview(self):
        from sprite_rig import pad, timeline_frames
        original = pad(self.grid)
        for n in (1, 2):
            frames = timeline_frames(dict(self.spec, frames=n))[0]
            for frame in frames:
                np.testing.assert_array_equal(frame, original)
        spec = dict(self.spec, timeline=[dict(g=2), dict(g=4), dict(g=1)])
        first, middle, last = timeline_frames(spec)[0]
        np.testing.assert_array_equal(first, original)
        np.testing.assert_array_equal(last, original)
        self.assertFalse(np.array_equal(middle, original))
        self.part["motion"] = dict(type="none")
        preview = timeline_frames(dict(self.spec, inspect_curves=True, frames=1), {})[0]
        self.assertFalse(np.array_equal(preview[0], original))
