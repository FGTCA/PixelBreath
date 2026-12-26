import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import fx_path_light as light
import fx_swing
import fx_shadow
from sprite_rig import _inside


class LightTests(unittest.TestCase):
    def test_width_and_direction(self):
        y, x = np.indices((64, 64))
        mask = (abs(x-32) <= 12-y//6) & (y > 2) & (y < 60)
        points = [[32, 4], [32, 58]]
        def shade(angle):
            profile = light.Sections(mask, fx_swing.coordinates, dict(points=points, amount=0),
                                     0, 10, dict(light_angle=angle))
            return profile.paint(0, _inside, fx_shadow._stairs)
        left, right = shade(270), shade(90)
        self.assertTrue(np.all(left <= _inside(mask)))
        self.assertGreater(left[:,33:].sum(), left[:,:32].sum())
        self.assertGreater(right[:,:32].sum(), right[:,33:].sum())
        self.assertGreater(left[10:18].sum(), left[43:51].sum())

    def test_point_light_is_stationary_and_margin_independent(self):
        path = np.array([[4., 2.], [8., 2.], [12., 2.]])
        normal = np.array([[1., 0.]]*3)
        settings = dict(light_point=[8, 2])
        def boundaries(points, margin):
            return light.limits(normal, np.zeros(3), np.ones(3)*2, settings, points, margin)
        limits = boundaries(path, 0)
        self.assertTrue(np.isfinite(limits).all())
        self.assertTrue(np.all(np.diff(limits.mean(axis=1)) < 0))
        np.testing.assert_allclose(boundaries(path+9, 9), limits)
        self.assertTrue((boundaries(path+[12, 0], 0).mean(axis=1) < 0).all())

    def test_signed_curvature(self):
        n = np.array([[1., 0.]]*3)
        edges = light.limits(n, np.array([-.1, 0., .1]), np.ones(3)*6, {})
        self.assertTrue(np.all(np.diff(edges, axis=0) < 0))

    def test_order_and_geometry(self):
        mask = np.zeros((80, 80), bool)
        mask[12:59, 32:45] = True
        settings = dict(points=[[38,12],[38,34],[38,58]])
        for driver in (fx_swing.coordinates,):
            s = light.Sections(mask, driver, settings, 0, 12, dict(light_angle=315))
            snapshots = {}
            for i in [0,1,2,11,6,0,11,1]:
                actual = s.paint(i, _inside, fx_shadow._stairs)
                ids = driver(mask, settings, 0, i, 12)
                np.testing.assert_array_equal(ids, s.frame(i)[0])
                self.assertFalse((actual & ~_inside(ids>=0)).any())
                if i in snapshots:
                    np.testing.assert_array_equal(actual, snapshots[i])
                snapshots[i] = actual

    def test_no_spine(self):
        mask = np.ones((8, 8), bool)
        s = light.Sections(mask, fx_swing.coordinates, {}, 0, 1, {})
        self.assertFalse(s.paint(0, _inside, fx_shadow._stairs).any())
