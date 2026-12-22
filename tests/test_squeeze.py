"""Run with build_env/Scripts/python -B tests/test_squeeze.py."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import sprite_rig as rig
from motion_presets import PRESETS


class SqueezeTests(unittest.TestCase):
    def setUp(self):
        self.pal = np.array([[8, 14, 32], [40, 108, 172], [66, 157, 215],
                             [172, 212, 247], [255, 24, 93]], dtype=np.uint8)
        self.part = np.full((24, 24), -1, int)
        self.part[6:18, 6:18] = 0
        self.part[7:17, 7:17] = 2
        self.part[14:17, 7:17] = 1
        self.part[8:10, 8:10] = 3

    def deform(self, preset, step=3, **options):
        return rig.squeeze_part(self.part, self.pal, dict(PRESETS[preset], **options), step)

    def test_cycle_hold_and_phase(self):
        def steps(n, **settings):
            return [rig.squeeze_step(settings, i, n) for i in range(n)]
        self.assertEqual(steps(7), [0, 1, 2, 3, 2, 1, 0])
        self.assertEqual(steps(9), [0, 1, 2, 3, 3, 3, 2, 1, 0])
        self.assertEqual(steps(2), [0, 3])
        self.assertEqual(steps(12, amount=0), [0] * 12)
        self.assertEqual(steps(12, phase=.25), steps(12)[3:] + steps(12)[:3])
        self.assertGreater(steps(24, hold=55).count(3), steps(24, hold=0).count(3))
        for n in range(3, 49):
            self.assertEqual(steps(n), steps(n)[::-1])
            self.assertEqual(max(steps(n)), 3)

    def test_pinch_squash_and_radial_spread(self):
        pinch = self.deform("squeeze", bulge=2)
        self.assertEqual(np.count_nonzero(pinch[12] >= 0), 6)
        self.assertEqual(np.nonzero(pinch >= 0)[0].min(), 4)
        self.assertEqual(np.nonzero(pinch >= 0)[0].max(), 19)
        down = self.deform("press", bulge=2)
        y, x = np.nonzero(down >= 0)
        self.assertEqual((y.min(), y.max(), x.min(), x.max()), (9, 17, 4, 19))
        y, x = np.nonzero(self.deform("dent") >= 0)
        self.assertEqual((y.min(), y.max(), x.min(), x.max()), (3, 20, 3, 20))

    def test_auto_bulge_and_one_pixel_ink(self):
        for preset in ("squeeze", "press", "dent"):
            for step in (1, 2, 3):
                g = self.deform(preset, step)
                opaque = g >= 0
                interior = rig._inside(opaque)
                self.assertTrue(np.all(g[opaque & ~interior] == 0))
                self.assertTrue(np.all(g[interior] != 0))
                self.assertLessEqual(set(np.unique(g)), set(np.unique(self.part)))
                if preset != "dent":
                    self.assertLessEqual(abs(int(opaque.sum()) - 144), 12)

    def test_only_lighting_preserves_boundaries_and_holes(self):
        glint = self.deform("press", 1, lighting="only", amount=1)
        np.testing.assert_array_equal(np.argwhere(glint == 3), np.argwhere(self.part == 3) + [1, 0])
        self.part[11:13, 12] = -1
        original = self.part.copy()
        fixed = ~rig._inside(original >= 0)
        for preset in ("squeeze", "press", "dent"):
            g = self.deform(preset, lighting="only")
            np.testing.assert_array_equal(original[fixed], g[fixed])
            np.testing.assert_array_equal(original >= 0, g >= 0)
            self.assertFalse(np.array_equal(g, original))
            np.testing.assert_array_equal(self.deform(preset, 0), original)
            np.testing.assert_array_equal(self.part, original)

    def test_clipping_and_tiny_parts(self):
        self.part[:] = -1
        for preset in ("squeeze", "press", "dent"):
            self.assertTrue((self.deform(preset) < 0).all())
        self.part[0, 0] = 1
        for preset in ("squeeze", "press", "dent"):
            g = self.deform(preset, 6, amount=6)
            self.assertTrue((g[0, 0] >= 0))
            self.assertTrue((g[-1, :] < 0).all() and (g[:, -1] < 0).all())

    def test_pose_preview_and_export_use_the_same_frames(self):
        source = self.part.copy()
        source[1, 1] = 4
        with tempfile.TemporaryDirectory() as folder:
            sprite = Path(folder) / "part.png"
            rig.render_rgba(source, self.pal).save(sprite)
            y, x = np.nonzero(self.part >= 0)
            p = dict(name="jelly", mask=np.stack([x, y], axis=1).tolist(), pivot=[12, 12],
                     layer="front", motion=PRESETS["press"], keys=[dict(f=0, x=1)])
            spec = dict(sprite=str(sprite), frames=9, fps=8, parts=[p], room=3,
                        timeline=[dict(g=i, ms=ms) for i, ms in [(0, 120), (4, 320), (8, 150)]])
            png, report = rig.preview_sheet(spec)
            self.assertIn("jelly", report["pivots"])
            self.assertEqual(report["durations"], [120, 320, 150])
            preview = np.asarray(Image.open(io.BytesIO(png)))
            first, peak, last = np.split(preview, 3, axis=1)
            np.testing.assert_array_equal(first, last)
            self.assertFalse(np.array_equal(first, peak))
            m = rig.MARGIN + 3
            np.testing.assert_array_equal(first[m+6, m+7, :3], self.pal[0])
            self.assertEqual(first[m+6, m+6, 3], 0)
            np.testing.assert_array_equal(peak[m+1, m+1, :3], self.pal[4])
            out = rig.export(spec, folder, scale=1)
            with Image.open(out["sheet"]) as sheet:
                np.testing.assert_array_equal(preview, np.asarray(sheet))
            meta = json.loads(Path(out["json"]).read_text(encoding="utf8"))
            self.assertEqual([f["duration"] for f in meta["frames"].values()], report["durations"])
            with Image.open(out["gif"]) as gif:
                self.assertEqual(gif.n_frames, 3)
                for i, expected in enumerate((first, peak, last)):
                    gif.seek(i)
                    self.assertEqual(gif.info["duration"], report["durations"][i])
                    np.testing.assert_array_equal(np.asarray(gif.convert("RGBA")), expected)


if __name__ == "__main__":
    unittest.main()
