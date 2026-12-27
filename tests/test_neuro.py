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
                ramp = cf.neuro_cmap(code.lower(), original=True)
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

    def test_continuous_dark_ends_and_reference_colors(self):
        endpoints = {"N03":"#63396e", "G01":"#712f93", "G02":"#40597a",
                     "G04":"#984e67", "G07":"#8b339d", "G08":"#8b329d"}
        for code in cf.neuro_palettes(include_variants=True):
            with self.subTest(code=code):
                original = cf.neuro_cmap(code, original=True)
                current = cf.neuro_cmap(code)
                indices = np.arange(current.N)
                before, after = original(indices), current(indices)
                if code in endpoints:
                    self.assertEqual(mpl.colors.to_hex(current(1.)), endpoints[code])
                    self.assertGreater(cf.lightness(current(1.)), cf.lightness(original(1.)))
                    self.assertGreater(cf.lightness(current(1.)), 30.)
                else:
                    np.testing.assert_array_equal(before, after)
                # Test the entire curve. Allow sub-unit luminosity errors from sRGB rounding.
                def L(colors):
                    c = colors[:, :3]
                    linear = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
                    return 116*np.cbrt(linear @ [.2126729, .7151522, .0721750])-16
                prior = L(before)
                gap = np.maximum(52-prior, 0)
                np.testing.assert_allclose(L(after), prior+.52*gap**2/(gap+5), atol=.48, rtol=0)
                np.testing.assert_array_equal(before[prior>52.3], after[prior>52.3])
                np.testing.assert_array_equal(after[:, 3], before[:, 3])
                np.testing.assert_array_equal(cf.neuro_cmap(code+"_r", original=True)(indices), before[::-1])
                np.testing.assert_array_equal(cf.neuro_cmap(code, discrete=True).colors,
                                              cf.neuro_cmap(code, discrete=True, original=True).colors)
        self.assertEqual(mpl.colors.to_hex(cf.neuro_cmap("G08", original=True)(1.)), "#6f1282")

    def test_neural_theme_shadows_without_group_or_midpoint_changes(self):
        with mpl.rc_context():
            for code in ("neuro", *cf.PREFERRED_PALETTES):
                options = dict(neural_maps=(code != "neuro"))
                old = cf.style(code, **options, theme_scales=True)
                new = cf.style(code, **options)
                self.assertEqual(new.c, old.c)
                for source, display in [(old.seq, new.seq), (old.div, new.div)]:
                    self.assertEqual(source.N, display.N)
                    np.testing.assert_allclose(display.get_bad(), source.get_bad())
                    for t in (0., .5, 1.):
                        if cf.lightness(source(t)) >= 52.1:
                            np.testing.assert_array_equal(display(t), source(t))
                        else:
                            self.assertGreater(cf.lightness(display(t)), cf.lightness(source(t)))
                self.assertEqual(old.div.name, "RdBu_r")
                self.assertEqual(new.div.name, "RdBu_r_light")
                self.assertEqual(new.div(.5), old.div(.5))
            self.assertEqual(cf.style().seq.name, "S01")
            self.assertEqual(cf.style().div.name, "V01")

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
                             ["#ffc125", "#ffffff", "#8b329d"])
            reverse = cf.neuro_cmap("G08_r")
            self.assertEqual([mpl.colors.to_hex(reverse(norm(v))) for v in (-3, 0, 3)],
                             ["#8b329d", "#ffffff", "#ffc125"])
            self.assertEqual(reverse(np.ma.masked)[-1], 0)
            self.assertEqual(theme.div.name, "RdBu_r_light")
            self.assertEqual(cf.group_styles(theme, ["Intervention", "Control"]), before)
            self.assertEqual(ramp(np.ma.masked)[-1], 0)

    def test_invalid_code(self):
        for code in ("G05", "D", "", None, "G03_r_r", "G05_r"):
            with self.assertRaises(ValueError):
                cf.neuro_cmap(code)


if __name__ == "__main__":
    unittest.main()
