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
    def test_atlas_labels_are_fixed(self):
        expected = dict(Yeo7=7, Yeo17=17, DU15=15, Schaefer100_7=100, Schaefer100_17=100,
                        DK34=34, SUIT34=34, MDTB10=10, NETTE32=32)
        self.assertEqual({k: len(cf.neuro_categories(k)) for k in cf.neuro_atlases()}, expected)
        labels = ["Default", "Visual", "Control"]
        self.assertEqual(list(cf.neuro_categories("Yeo7", labels).values()),
                         ["#CD3E4E", "#781286", "#E69422"])
        for name in expected:
            colors = cf.neuro_categories(name)
            self.assertEqual(cf.neuro_categories(name, reversed(colors)), colors)
            self.assertTrue(all(mpl.colors.is_color_like(c) for c in colors.values()))
        for name, label in [("Yeo17", "Default"), ("DU15", "16"), ("unknown", "Visual")]:
            with self.assertRaises(ValueError):
                cf.neuro_categories(name, [label])
        self.assertEqual(cf.neuro_cmap().name, "G03")
        self.assertEqual(cf.style(neural_maps=True).seq.name, "G04")

    def test_discrete_anchors_and_continuous_resolution(self):
        codes = cf.palette_codes("ns") + cf.palette_codes("nv")
        self.assertEqual(list(cf.neuro_palettes()), [c for c in codes if c != "N10"])
        records = cf.neuro_palettes(include_variants=True)
        self.assertEqual(tuple(records), codes)
        for code, row in records.items():
            with self.subTest(code=code):
                colors = row["colors"]
                expected = mpl.colors.to_rgba_array(colors)[:, :3] * 255
                if code in "N03 N10 G01 G02 G03 G04 G07 G08 SBP".split():
                    self.assertEqual(cf.neuro_cmap(code.lower()).N, 256 if code == "SBP" else 4096)
                discrete = cf.neuro_cmap(code, discrete=True)
                self.assertEqual(discrete.N, len(colors))
                np.testing.assert_allclose(discrete(np.arange(discrete.N))[:, :3], expected / 255)

    def test_simplebrainplot_matches_native_rgba_and_svg_colors(self):
        samples = mpl.colormaps["RdYlGn"](np.linspace(.15, .85, 256))
        reference = mpl.colors.LinearSegmentedColormap.from_list("reference", samples)
        positions = np.arange(256)
        expected = reference(positions)
        for name in ("SBP", "SimpleBrainPlot", "pysimplebrainplot"):
            cmap = cf.neuro_cmap(name)
            np.testing.assert_array_equal(cmap(positions), expected)
            np.testing.assert_array_equal(cf.neuro_cmap(name + "_r")(positions), expected[::-1])
            self.assertEqual(cmap(np.ma.masked)[-1], 0)
        keys = [mpl.colors.to_hex(row).upper() for row in expected]
        self.assertEqual(cf.neuro_palettes()["SBP"]["colors"], keys)
        self.assertEqual([keys[i] for i in (0, 127, 128, 255)],
                         ["#E54E35", "#FFFEBE", "#FEFFBE", "#3FAA59"])

    def test_signed_lookup_masks_invalid_values_and_preserves_endpoints(self):
        field = np.ma.array([-2., 0., 2., np.nan, np.inf, -np.inf, 10.],
                            mask=[False] * 6 + [True])
        norm = cf.signed_norm(field)
        cmap = cf.neuro_cmap("G08").with_extremes(bad="#BFBFBF")
        self.assertEqual((norm.vmin, norm.vmax), (-2., 2.))
        colors = cmap(norm(field))
        np.testing.assert_array_equal(colors[:3], cmap([0., .5, 1.]))
        np.testing.assert_array_equal(colors[3:], np.tile(cmap.get_bad(), (4, 1)))
        for value in (np.nan, np.inf, -np.inf):
            np.testing.assert_array_equal(cmap(norm(value)), cmap.get_bad())

    def test_connectivity_colors_follow_regions_after_reordering(self):
        import runpy
        from unittest.mock import patch

        with mpl.rc_context(), patch.object(sys, "path", sys.path.copy()):
            example = runpy.run_path(str(ROOT / "examples" / "connectivity.py"))
            render = example["render"]
            regions, signals = example["REGIONS"], example["simulate"]()
            order = [4, 1, 3, 0, 5, 2]
            colors = ["#007aff", "#ff9500", "#4cd964"]
            expected = [colors[i // 2] for i in order]
            reordered = tuple(regions[i] for i in order)
            with patch.dict(render.__globals__, REGIONS=reordered, simulate=lambda: signals[order]), \
                    patch.object(cf, "export") as export:
                render(Path("outputs"))
            traces, matrix, _ = export.call_args.args[0].axes
            self.assertEqual([line.get_color() for line in traces.lines], expected)
            self.assertEqual([label.get_text() for label in matrix.get_xticklabels()], list(reordered))
            np.testing.assert_allclose(matrix.images[0].get_array(), np.corrcoef(signals[order]))

    def test_explicit_theme_per_layer(self):
        with mpl.rc_context():
            t = cf.style(neural_maps=True)
            for kind, ordinary, neural in (("seq", "S01", "G04"), ("div", "V01", "RdBu_r_light")):
                data = [0, 1] if kind == "seq" else [-1, 1]
                self.assertEqual(cf.continuous_scale(kind, data)["cmap"].name, ordinary)
                self.assertEqual(cf.continuous_scale(kind, data, theme=t)["cmap"].name, neural)
            self.assertEqual(t.c, cf.style("B5").c)
            self.assertEqual(cf.style("CR16", neural_maps=True).seq.name, "G04")

    def test_builtin_atlas_custom_palette_with_spare_colors(self):
        with self.assertRaises(ValueError):
            cf.neuro_categories("MDTB10", palette="CR28")
        colors = cf.neuro_categories("MDTB10", palette="CR28", cycle=True)
        self.assertEqual(len(set(colors.values())), 10)
        self.assertEqual(list(colors.values()), cf.neuro_category_palettes()["CR28"]["colors"][:10])

    def test_simplebrainplot_numeric_limits(self):
        cm = cf.neuro_cmap("SBP")
        norm = cf.signed_norm([-2, 1], [0, 2])
        np.testing.assert_array_equal(cm(norm([-2, 0, 2])), cm([0., .5, 1.]))
        self.assertEqual(cm(-.1), cm(0.))
        self.assertEqual(cm(1.1), cm(1.))
        self.assertEqual(cf.neuro_cmap().name, "G03")
        self.assertEqual(cf.style(neural_maps=True).seq.name, "G04")

    def test_continuous_dark_ends_and_reference_colors(self):
        endpoints = {"N03":"#63396e", "G01":"#712f93", "G02":"#40597a",
                     "G04":"#984e67", "G07":"#8b339d", "G08":"#8b329d"}
        for code in "N03 N10 G01 G02 G03 G04 G07 G08".split():
            with self.subTest(code=code):
                anchors = cf.neuro_palettes(include_variants=True)[code]["colors"]
                rgb = mpl.colors.to_rgba_array(anchors)
                stops = np.linspace(0., 1., len(rgb))
                before = np.column_stack([
                    np.interp(np.linspace(0., 1., 4096), stops, channel) for channel in rgb.T
                ])
                current = cf.neuro_cmap(code)
                indices = np.arange(current.N)
                after = current(indices)
                if code in endpoints:
                    self.assertEqual(mpl.colors.to_hex(current(1.)), endpoints[code])
                    self.assertGreater(cf.lightness(current(1.)), cf.lightness(anchors[-1]))
                    self.assertGreater(cf.lightness(current(1.)), 30.)
                else:
                    np.testing.assert_allclose(before, after, atol=.501/255, rtol=0)
                # Test the entire curve. Allow sub-unit luminosity errors from sRGB rounding.
                def L(colors):
                    c = colors[:, :3]
                    linear = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
                    return 116*np.cbrt(linear @ [.2126729, .7151522, .0721750])-16
                prior = L(before)
                gap = np.maximum(52-prior, 0)
                np.testing.assert_allclose(L(after), prior+.52*gap**2/(gap+5), atol=.26, rtol=0)
                np.testing.assert_allclose(before[prior>=52], after[prior>=52], atol=.501/255, rtol=0)
                np.testing.assert_array_equal(after[:, 3], before[:, 3])

    def test_neural_scale_cannot_be_downgraded(self):
        import inspect
        self.assertEqual(list(inspect.signature(cf.neuro_cmap).parameters),
                         ["code", "discrete", "reverse"])
        with mpl.rc_context():
            for code in cf.CATEGORICAL_PALETTES:
                with self.subTest(code=code):
                    options = dict(neural_maps=True)
                    neural = cf.style(code, **options)
                    self.assertEqual(neural.div.name, "RdBu_r_light")
                    self.assertEqual(neural.div(.5), mpl.colormaps["RdBu_r"](.5))
                    # A flag for ordinary plots must never bypass the neural lightness rule.
                    other = cf.style(code, **options, theme_scales=True)
                    self.assertEqual(neural.c, other.c)
                    for a, b in [(neural.seq, other.seq), (neural.div, other.div)]:
                        self.assertEqual(a.N, b.N)
                        ix = np.arange(a.N)
                        np.testing.assert_array_equal(a(ix), b(ix))
                        np.testing.assert_array_equal(a.get_bad(), b.get_bad())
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
            theme = cf.style("B7", neural_maps=True)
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
