import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pixel_fx as fx
from sprite_rig import _inside


class DriverTests(unittest.TestCase):
    def setUp(self):
        self.src = np.full((70, 70), -1)
        self.src[10:48, 25:36] = 0
        self.src[10:48, 30] = 1
        self.src.flags.writeable = False
        self.p = dict(name="test", motion=dict(type="wave"), keys=[dict(t=0)],
                      fx=dict(driver="swing",
                              swing=dict(points=[[30,10],[30,47]], return_rest=True)))
        self.spec = dict(parts=[self.p], frames=17)

    def run_frame(self, i):
        view = fx.prepare(self.spec)
        pal = np.array([[220,180,170],[30,20,10]], np.uint8)
        return fx.Pipeline(view, pal, None, 0, None).render(view["parts"][0], self.src, i, None)

    def test_isolation(self):
        for kind in ("swing",):
            self.p["fx"]["driver"] = kind
            for i in (0, 16):
                np.testing.assert_array_equal(self.run_frame(i), self.src)
            self.assertFalse(np.array_equal(self.run_frame(6), self.src))
        self.assertEqual(self.p["motion"]["type"], "wave")
        self.assertTrue(self.p["keys"])
        self.p["fx"]["driver"] = ""
        self.assertIs(fx.prepare(self.spec), self.spec)

    def test_manual_light_and_ink(self):
        base = self.run_frame(6)
        m = self.p["fx"]["shadow"] = dict(enabled=True)
        np.testing.assert_array_equal(self.run_frame(6), base)
        m["shadow_color"] = 0
        for edge in ("fine", "medium", "long"):
            m["shadow_edge"] = edge
            for ink in (False, True):
                self.p["curve_ink"] = ink
                out = self.run_frame(6)
                self.assertTrue((out == 2).any())
                np.testing.assert_array_equal(out >= 0, base >= 0)
                self.assertFalse(((out == 2) & ~_inside(base >= 0)).any())

    def test_independent_layer(self):
        self.p["layer"] = "back"
        self.assertEqual(fx.prepare(self.spec)["parts"][0]["layer"], "front")
        self.assertEqual(self.p["layer"], "back")
        self.p["fx"]["swing"]["behind"] = True
        self.assertEqual(fx.prepare(self.spec)["parts"][0]["layer"], "back")
        self.p["fx"]["driver"] = ""
        self.assertEqual(fx.prepare(self.spec)["parts"][0]["layer"], "back")

    def test_missing_pins(self):
        self.p["fx"]["swing"] = {}
        self.p["fx"]["shadow"] = dict(enabled=True, shadow_color=0)
        np.testing.assert_array_equal(self.run_frame(6), self.src)
