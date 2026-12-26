"""Behavioral tests for the selected continuous and discrete brain palettes."""
import os
from pathlib import Path
import sys
import unittest

import matplotlib as mpl
mpl.use("Agg")
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(os.environ.get("CLEANFIG_MODULE", ROOT / "skills/clean-research-figures/scripts")))
import cleanfig as cf


class BrainPalettes(unittest.TestCase):
    def test_anchors_and_interpolation(self):
        self.assertEqual(list(cf.neuro_palettes()), "N03 G01 G02 G03 G04 G07 G08".split())
        records = cf.neuro_palettes(include_variants=True)
        self.assertEqual(set(records), set("N03 N10 G01 G02 G03 G04 G07 G08".split()))
        for code, row in records.items():
            with self.subTest(code=code):
                colors = row["colors"]
                ramp = cf.neuro_cmap(code.lower())
                stops = np.linspace(0, 1, len(colors))
                self.assertEqual([mpl.colors.to_hex(c).upper() for c in ramp(stops)], colors)
                expected = mpl.colors.to_rgba_array(colors)[:, :3] * 255
                sample = np.arange(4096)
                rgb = ramp(sample, bytes=True)[:, :3]
                for k in range(3):
                    target = np.interp(sample / 4095, stops, expected[:, k])
                    np.testing.assert_allclose(rgb[:, k], target, atol=.500001, rtol=0)
                discrete = cf.neuro_cmap(code, discrete=True)
                self.assertEqual(discrete.N, len(colors))
                np.testing.assert_allclose(discrete(np.arange(discrete.N))[:, :3], expected / 255)

    def test_exact_reverse_in_both_modes(self):
        for code in cf.neuro_palettes(include_variants=True):
            for discrete in (True, False):
                with self.subTest(code=code, discrete=discrete):
                    forward = cf.neuro_cmap(code, discrete=discrete)
                    ix = np.arange(forward.N)
                    original = forward(ix, bytes=True)
                    for key, flag in [(code, True), (code.lower() + "_r", False), (code + "_r", True)]:
                        rev = cf.neuro_cmap(key, discrete=discrete, reverse=flag)
                        np.testing.assert_array_equal(rev(ix, bytes=True), original[::-1])
                    np.testing.assert_array_equal(cf.neuro_cmap(code, discrete=discrete)(ix, bytes=True),
                                                  original)

    def test_legacy_variant_retains_its_own_endpoints(self):
        n10 = cf.neuro_cmap("N10")
        self.assertEqual([mpl.colors.to_hex(n10(x)) for x in [0., 1.]], ["#c777b0", "#6fcbdc"])
        g03r = cf.neuro_cmap("G03_r")
        self.assertEqual([mpl.colors.to_hex(g03r(x)) for x in [0., 1.]], ["#ce7db3", "#a0d9e7"])
        self.assertEqual(cf.neuro_cmap("G03_r", discrete=True).N, 5)
        self.assertEqual(cf.neuro_cmap("N10", discrete=True).N, 2)

    def test_signed_scale_and_group_independence(self):
        with mpl.rc_context():
            theme = cf.style("H", neural_maps=True)
            before = cf.group_styles(theme, ["Control", "Intervention"])
            norm = cf.signed_norm([-2, 0], [1, 3])
            ramp = cf.neuro_cmap("G08")
            self.assertEqual([mpl.colors.to_hex(ramp(norm(v))) for v in (-3, 0, 3)],
                             ["#ffc125", "#ffffff", "#6f1282"])
            reverse = cf.neuro_cmap("G08_r")
            self.assertEqual([mpl.colors.to_hex(reverse(norm(v))) for v in (-3, 0, 3)],
                             ["#6f1282", "#ffffff", "#ffc125"])
            self.assertEqual(reverse(np.ma.masked)[-1], 0)
            self.assertEqual(theme.div.name, "RdBu_r")
            self.assertEqual(cf.group_styles(theme, ["Intervention", "Control"]), before)
            self.assertEqual(ramp(np.ma.masked)[-1], 0)

    def test_invalid_code(self):
        for code in ("G05", "D", "", None, "G03_r_r", "G05_r"):
            with self.assertRaises(ValueError):
                cf.neuro_cmap(code)


if __name__ == "__main__":
    unittest.main()
