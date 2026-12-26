"""Explicit picks must work without an automatic stroke candidate."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from curve_ink import picked_lines, projected_rim


class ManualPicks(unittest.TestCase):
    def setUp(self):
        self.pal = [(10, 20, 30), (140, 20, 80), (250, 245, 220)]
        self.source = np.zeros((9, 9), dtype=int)
        self.source[:, 5:] = 1
        self.source[[1, 7], 4] = 2
        self.source[3, 3] = 2
        self.path = [[4, y] for y in range(1, 8)]
        self.guides = {"pick:inner": dict(kind="inner", cells=self.path, span=self.path[::6])}

    def test_bright_line_between_different_colours(self):
        original = self.source.copy()
        paths = {}
        patch, rim = picked_lines(self.source, self.pal, self.guides, {}, "solid", 0, paths)
        self.assertEqual(paths["pick:inner"], self.path)
        self.assertTrue((patch[1:8, 4] == 2).all())
        self.assertEqual(patch[3, 3], 0)
        self.assertFalse((rim >= 0).any())
        np.testing.assert_array_equal(self.source, original)

    def test_no_fill(self):
        patch, _ = picked_lines(self.source, self.pal, self.guides, {"pick:inner": 0}, "solid", 0)
        self.assertEqual((patch == 2).sum(), 3)

    def test_rim_does_not_extend_past_selection(self):
        self.source[4, 0] = 2
        guides = {"pick:edge": dict(kind="edge", cells=[[0, y] for y in range(2, 7)])}
        _, rim = picked_lines(self.source, self.pal, guides, {}, "solid", 0)
        self.assertEqual(rim[4, 0], 0)
        mask = self.source >= 0
        coords = np.arange(mask.size).reshape(mask.shape)
        np.testing.assert_array_equal(projected_rim(coords, rim, mask, mask), rim)

    def test_clip_to_part(self):
        self.source[4, 4] = -1
        patch, _ = picked_lines(self.source, self.pal, self.guides, {}, "solid", 0)
        self.assertEqual(patch[4, 4], -1)
