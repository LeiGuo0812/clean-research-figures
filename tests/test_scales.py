"""Regression tests for numerical color encodings.

Run python -B tests/test_scales.py, or set CLEANFIG_MODULE to
another skill's scripts directory. The tests use a headless in-memory canvas.
"""
import os
from pathlib import Path
import sys
import unittest

import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import to_rgba
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(os.environ.get("CLEANFIG_MODULE", ROOT / "skills/clean-research-figures/scripts"))
sys.path.insert(0, str(SCRIPTS))
import cleanfig as cf


def mapped(scale, values):
    return scale["cmap"](scale["norm"](np.ma.asarray(values, dtype=float)))


class ContinuousScales(unittest.TestCase):
    def setUp(self):
        context = mpl.rc_context()
        context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)

    def test_ordinary_low_lightness_limit(self):
        tables = cf.continuous_palettes()
        self.assertEqual(len(tables), 54)
        self.assertEqual(sum("source_colors" in row for row in tables.values()), 15)
        # This lightness rule was applied only to the original S/V/C/X collection.
        native = {k: row for k, row in tables.items() if "renderer" not in row}
        self.assertEqual(len(native), 31)
        for k, row in native.items():
            with self.subTest(code=k):
                if row["kind"] == "bi":
                    rgb = mpl.colors.to_rgba_array(np.array(row["colors"]).ravel())[:, :3]
                else:
                    cmap = cf._gradient(k, row["kind"])
                    rgb = cmap(np.arange(cmap.N))[:, :3]
                lin = np.where(rgb <= .04045, rgb/12.92, ((rgb + .055)/1.055)**2.4)
                L = 116*np.cbrt(lin @ [.2126, .7152, .0722])-16
                self.assertGreaterEqual(L.min(), 36.)
                if row["kind"] == "seq":
                    self.assertTrue(np.all(np.diff(L) >= -1e-5) or np.all(np.diff(L) <= 1e-5))
                if row["kind"] == "cyc":
                    np.testing.assert_allclose(rgb[0], rgb[-1])

    def test_selected_subset_is_ordered_and_lossless(self):
        chosen = cf.continuous_palettes(preferred_only=True)
        all_maps = cf.continuous_palettes()
        wanted = "S01 S03 S06 S08 S13 V01 V08 V12 C01 C05 X04 X05 X06".split()
        self.assertEqual(list(chosen), wanted)
        self.assertEqual(len(all_maps), 54)
        for family, keys in cf.PREFERRED_CONTINUOUS.items():
            for code in keys:
                self.assertEqual(chosen[code], all_maps[code])
                self.assertEqual(chosen[code]["kind"], family)
                for field in ("article", "source", "figure", "method"):
                    self.assertTrue(chosen[code][field])

    def test_default_directions_and_references(self):
        for kind, ref in (("seq","S01"), ("log","S01"), ("div","V01"),
                          ("ratio","V01"), ("cyc","C01")):
            kw = dict(period=24) if kind == "cyc" else {}
            values = np.array([.25, .5, 1., 2., 4.])
            if kind == "div":
                values -= 1
            with self.subTest(kind=kind):
                automatic = cf.continuous_scale(kind, values, **kw)
                manual = cf.continuous_scale(kind, values, palette=ref, **kw)
                self.assertEqual(automatic["cmap"].name, ref)
                np.testing.assert_array_equal(mapped(automatic, values), mapped(manual, values))
                colors = cf.continuous_palettes()[ref]["colors"]
                np.testing.assert_allclose(automatic["cmap"](np.linspace(0, 1, len(colors))),
                                           [to_rgba(c) for c in colors])
                if ref == "V01":
                    np.testing.assert_allclose(automatic["norm"](values[2]), .5)
                rev = cf.continuous_scale(kind, values, reverse=True, **kw)
                np.testing.assert_allclose(rev["norm"](values), automatic["norm"](values))
                np.testing.assert_allclose(rev["cmap"](0.), automatic["cmap"](1.))

    def test_matrix_defaults_follow_given_bin_edges(self):
        for n, code in ((3, "X04"), (4, "X06"), (5, "X05")):
            edges = np.arange(n+1, dtype=float)**2
            mids = (edges[:-1]+edges[1:])/2
            x, y = np.meshgrid(mids, mids)
            kw = dict(x_edges=edges, y_edges=edges)
            actual = cf.bivariate_colors(x, y, **kw)
            np.testing.assert_allclose(actual, cf.bivariate_colors(x, y, palette=code, **kw))
            np.testing.assert_allclose(actual[::-1,::-1], cf.bivariate_colors(
                x, y, reverse_x=True, reverse_y=True, **kw))
        with self.assertRaises(ValueError):
            cf.bivariate_colors([1], [1], x_edges=[0, 1, 2, 3], y_edges=[0, 1, 2, 3, 4])

    def test_categories_neural_and_legacy_ramps_are_independent(self):
        for name in cf.PREFERRED_PALETTES:
            base = cf.style(name)
            self.assertEqual((base.seq.name, base.div.name), ("S01", "V01"))
            old = cf.style(name, theme_scales=True)
            self.assertEqual(base.c, old.c)
            self.assertNotEqual(old.seq.name, "S01")
            self.assertNotEqual(old.div.name, "V01")
            legacy = cf.continuous_scale("div", [-1, 1], theme=old)
            self.assertEqual(legacy["cmap"].name, old.div.name)
            cf.style(name)
            neural = cf.style(name, neural_maps=True)
            self.assertEqual(neural.c, base.c)
            self.assertEqual(neural.div.name, "RdBu_r_light")
            self.assertEqual(neural.seq.name, "G04")
            t = np.linspace(0, 1, 25)
            np.testing.assert_allclose(mpl.colormaps[mpl.rcParams["image.cmap"]](t), neural.seq(t))

    def test_style_applies_to_scalar_artists_without_cmap(self):
        values = np.arange(6., dtype=float).reshape(2, 3)
        original = mpl.rcParams["image.cmap"]
        for code in (*cf.PREFERRED_PALETTES, "CR28", "CR34"):
            with self.subTest(code=code), mpl.rc_context({"image.cmap": "viridis"}):
                theme = cf.style(code)
                fig, axes = plt.subplots(1, 3, figsize=(6, 2), dpi=90)
                try:
                    sc = axes[0].scatter(range(6), np.ones(6), c=values.ravel())
                    im = axes[1].imshow(values, interpolation="nearest")
                    contour = axes[2].contourf(values, levels=np.arange(6))
                    fig.canvas.draw()
                    points = np.linspace(0., 1., 33)
                    for art in (sc, im, contour):
                        np.testing.assert_allclose(art.get_cmap()(points), theme.seq(points))
                    np.testing.assert_allclose(sc.get_facecolors(), theme.seq(values.ravel()/5))
                    np.testing.assert_allclose(im.to_rgba(values), theme.seq(values/5))
                    np.testing.assert_allclose(contour.to_rgba(contour.cvalues),
                                               theme.seq(contour.cvalues/5))
                finally:
                    plt.close(fig)
            self.assertEqual(mpl.rcParams["image.cmap"], original)

    def test_explicit_palette_overrides_theme_without_changing_it(self):
        theme = cf.style("CR12")
        before = mpl.rcParams["image.cmap"]
        sample = np.linspace(0., 1., 33)
        for kind, code in (("seq", "S01"), ("div", "V01"), ("cyc", "C01")):
            kw = dict(period=24) if kind == "cyc" else {}
            for suffix, reverse in (("_r", False), ("_r", True), ("", True)):
                with self.subTest(kind=kind, suffix=suffix, reverse=reverse):
                    scale = cf.continuous_scale(kind, [1., 2.], palette=code+suffix,
                                                reverse=reverse, theme=theme, **kw)
                    expected = cf.continuous_palettes()[code]["colors"]
                    np.testing.assert_allclose(scale["cmap"]([0., 1.]),
                                               [to_rgba(expected[-1]), to_rgba(expected[0])])
                    self.assertEqual(mpl.rcParams["image.cmap"], before)
                    np.testing.assert_allclose(mpl.colormaps[before](sample), theme.seq(sample))

    def test_combined_mask_and_nonfinite_values(self):
        data = np.ma.array([[1., np.nan, 2.], [np.inf, -np.inf, -7.]],
                           mask=[[False, False, False], [False, False, True]])
        before = np.ma.getmaskarray(data).copy()
        invalid = before | ~np.isfinite(data.data)
        for kind in ("seq", "div", "ratio", "log", "cyc"):
            kw = dict(period=24.) if kind == "cyc" else {}
            with self.subTest(kind=kind):
                scale = cf.continuous_scale(kind, data, bad="#8F867A", **kw)
                rgba = mapped(scale, data)
                np.testing.assert_allclose(rgba[invalid], np.tile(to_rgba("#8F867A"), (4, 1)))
                self.assertFalse(np.allclose(rgba[0, 0], rgba[0, 2]))
                np.testing.assert_array_equal(np.ma.getmaskarray(data), before)

    def test_shared_limits_and_theme(self):
        a = np.ma.array([4., 8., -100.], mask=[False, False, True])
        b = np.array([[np.nan, 2.], [9., np.inf]])
        for code in cf.PREFERRED_PALETTES:
            theme = cf.style(code)
            for kind, cmap, bounds in (("seq", theme.seq, [2, 9]), ("div", theme.div, [-9, 9])):
                with self.subTest(code=code, kind=kind):
                    scale = cf.continuous_scale(kind, a, b, theme=theme)
                    norm = scale["norm"]
                    np.testing.assert_allclose([norm.vmin, norm.vmax], bounds)
                    pts = np.linspace(0, 1, 9)
                    np.testing.assert_allclose(scale["cmap"](pts), cmap(pts))
                    np.testing.assert_allclose(mapped(scale, a)[-1], to_rgba("#BFBFBF"))
                    np.testing.assert_allclose(mapped(scale, b)[0, 0], to_rgba("#BFBFBF"))

    def test_reference_and_explicit_limits(self):
        norm = cf.continuous_scale("div", [9, 11, 14], center=10)["norm"]
        np.testing.assert_allclose(norm([6, 10, 14]), [0, .5, 1])
        norm = cf.continuous_scale("seq", [4, 7], limits=(0, 10))["norm"]
        np.testing.assert_allclose(norm([0, 4, 7, 10]), [0, .4, .7, 1])

    def test_log_and_ratio(self):
        raw = np.ma.array([1., 10., 100., -1., np.nan, np.inf],
                          mask=[False, False, False, True, False, False])
        log = cf.continuous_scale("log", raw, palette="S01")
        np.testing.assert_allclose(log["norm"]([1., 10., 100.]), [0, .5, 1])
        ratio = cf.continuous_scale("ratio", [.5, 1., 2., 4.], palette="V01")
        values = ratio["norm"](np.array([.5, 1., 2., 4.]))
        self.assertAlmostEqual(values[1], .5)
        self.assertGreater(values[2], values[1])
        np.testing.assert_allclose(np.diff(values), np.repeat(values[2] - .5, 3))
        for kind in ("log", "ratio"):
            for bad in (-.1, 0.):
                with self.subTest(kind=kind, bad=bad), self.assertRaises(ValueError):
                    cf.continuous_scale(kind, [1., 2.], [bad, 3.])

    def test_periodic_wrap(self):
        cyc = cf.continuous_scale("cyc", palette="C01", period=360)
        self.assertAlmostEqual(cyc["norm"](-45), cyc["norm"](315))
        rgba = mapped(cyc, [-720, 0, 360, 720, 90, 450, -270])
        np.testing.assert_allclose(rgba[:4], np.tile(rgba[1], (4, 1)))
        np.testing.assert_allclose(rgba[4:], np.tile(rgba[4], (3, 1)))
        self.assertFalse(np.allclose(rgba[1], rgba[4]))

    def test_periodic_origin_and_colorbar(self):
        scale = cf.continuous_scale("cyc", period=2*np.pi, origin=-np.pi)
        norm = scale["norm"]
        np.testing.assert_allclose(norm([-np.pi, -np.pi/2, 0, np.pi/2, np.pi]),
                                   [0., .25, .5, .75, 1.])
        np.testing.assert_allclose(mapped(scale, [-np.pi, 0, np.pi/2]),
                                   mapped(scale, [np.pi, 2*np.pi, -3*np.pi/2]))
        fig, ax = plt.subplots(figsize=(3, 2))
        self.addCleanup(plt.close, fig)
        image = ax.imshow(np.array([[-np.pi, 0, np.pi]]), **scale)
        cb = fig.colorbar(image, ax=ax)
        fig.canvas.draw()
        np.testing.assert_allclose(cb.ax.get_ylim(), [-np.pi, np.pi])

    def test_invalid_limits_and_references(self):
        cases = (("seq", {"limits": (2, 2)}), ("seq", {"limits": (5, 3)}),
                 ("seq", {"center": 0}), ("div", {"limits": (1, 4)}),
                 ("div", {"center": np.nan}), ("log", {"limits": (0, 5)}),
                 ("ratio", {"center": 0}), ("ratio", {"limits": (.2, 4)}),
                 ("cyc", {"period": -1}), ("cyc", {"period": 0}),
                 ("cyc", {"period": 24, "limits": (0, 12)}),
                 ("cyc", {"period": 24, "origin": np.nan}))
        for kind, kw in cases:
            with self.subTest(kind=kind, kw=kw), self.assertRaises(ValueError):
                cf.continuous_scale(kind, [.5, 1., 2.], **kw)
        with self.assertRaises(ValueError):
            cf.continuous_scale("seq", [np.nan, np.inf], np.ma.masked_all(2))
        # An explicit scientific range can still be used for a constant panel.
        norm = cf.continuous_scale("seq", [3., 3.], limits=(1., 5.))["norm"]
        self.assertAlmostEqual(norm(3.), .5)
        ratio = cf.continuous_scale("ratio", [1., 4.], center=2.)["norm"]
        np.testing.assert_allclose(ratio([1., 2., 4.]), [0., .5, 1.])

    def test_palette_families_and_reversal(self):
        registry = cf.continuous_palettes()
        for code, record in registry.items():
            kind = record["kind"]
            if kind == "bi":
                continue
            with self.subTest(code=code):
                extra = dict(period=360) if kind == "cyc" else {}
                forward = cf.continuous_scale(kind, [-1., 0., 1.], palette=code, **extra)
                reverse = cf.continuous_scale(kind, [-1., 0., 1.], palette=code,
                                              reverse=True, **extra)
                colors = record["colors"]
                # The approved N/G gradients use display samples after the existing
                # shadow adjustment. Their discrete anchors keep the original HEX.
                displayed = {
                    "G04": ("#fcf5bb", "#984e67"), "N03": ("#f8b57b", "#63396e"),
                    "G01": ("#fcf6f1", "#712f93"), "G02": ("#fcf6fb", "#40597a"),
                    "G07": ("#ffc228", "#8b339d"), "G08": ("#ffc125", "#8b329d"),
                }
                endpoints = [to_rgba(c) for c in displayed.get(code, (colors[0], colors[-1]))]
                np.testing.assert_allclose(forward["cmap"]([0., 1.]), endpoints, atol=1/255)
                if kind == "cyc":
                    np.testing.assert_allclose(endpoints[0], endpoints[1])
                u = np.linspace(0, 1, 41)
                np.testing.assert_allclose(forward["norm"](u), reverse["norm"](u))
                a, b = forward["cmap"], reverse["cmap"]
                ix = np.arange(a.N)
                np.testing.assert_allclose(a(ix), b(ix[::-1]), atol=1/255)

    def test_incompatible_palettes(self):
        for kind, code in (("seq", "V01"), ("div", "S01"), ("ratio", "C01"),
                           ("log", "V01"), ("cyc", "X05"), ("seq", "unknown")):
            extra = dict(period=360) if kind == "cyc" else {}
            with self.subTest(kind=kind, code=code), self.assertRaises(ValueError):
                cf.continuous_scale(kind, [.5, 1., 2.], palette=code, **extra)

    def test_bivariate_axes_and_edges(self):
        for code, record in cf.continuous_palettes().items():
            if record["kind"] != "bi":
                continue
            with self.subTest(code=code):
                grid = np.array([[to_rgba(v) for v in row] for row in record["colors"]])
                ny, nx, _ = grid.shape
                xe, ye = np.arange(nx + 1.) ** 2, np.arange(ny + 1.) * 3 - 2
                options = dict(palette=code, x_edges=xe, y_edges=ye)
                x, y = np.meshgrid((xe[:-1]+xe[1:])/2, (ye[:-1]+ye[1:])/2)
                for rx, ry in ((False, False), (True, False), (False, True), (True, True)):
                    out = cf.bivariate_colors(x, y, reverse_x=rx, reverse_y=ry, **options)
                    expected = grid[::-1 if ry else 1, ::-1 if rx else 1]
                    np.testing.assert_allclose(out, expected, atol=1/255)
                corners = cf.bivariate_colors(xe[[0, -1]], ye[[0, -1]], **options)
                np.testing.assert_allclose(corners, [grid[0, 0], grid[-1, -1]], atol=1/255)

    def test_bivariate_missing_and_invalid(self):
        grid = cf.continuous_palettes()["X05"]["colors"]
        xe, ye = np.arange(len(grid[0]) + 1.), np.arange(len(grid) + 1.)
        x = np.ma.array([.5, np.nan, .5], mask=[False, False, True])
        y = np.array([np.nan, .5, .5])
        rgba = cf.bivariate_colors(x, y, palette="X05", x_edges=xe, y_edges=ye, bad="#765432")
        np.testing.assert_allclose(rgba, np.tile(to_rgba("#765432"), (3, 1)))
        for invalid in (xe[:-1], xe[::-1], np.zeros_like(xe)):
            with self.assertRaises(ValueError):
                cf.bivariate_colors(x, y, palette="X05", x_edges=invalid, y_edges=ye)
        with self.assertRaises(ValueError):
            cf.bivariate_colors(x, y, palette="S01", x_edges=xe, y_edges=ye)

    def test_bivariate_internal_edges_outliers_and_suffix(self):
        grid = cf.continuous_palettes()["X05"]["colors"]
        xe, ye = np.arange(len(grid[0])+1.), np.arange(len(grid)+1.)
        x = [np.nextafter(1., 0.), 1., -1., 1., xe[-1]+.5, 1.]
        y = [0., 1., 1., ye[-1]+.5, 1., -1.]
        for code, table in [("X05", grid), ("X05_r", [row[::-1] for row in grid[::-1]])]:
            rgba = cf.bivariate_colors(x, y, palette=code, x_edges=xe, y_edges=ye)
            expected = [table[0][0], table[1][1]] + ["#BFBFBF"]*4
            np.testing.assert_allclose(rgba, [to_rgba(c) for c in expected])

    def test_scatter_heatmap_and_colorbars(self):
        fig, axes = plt.subplots(1, 2, figsize=(6, 2.4), dpi=100)
        self.addCleanup(plt.close, fig)
        values = np.array([.5, 1., 2.])
        scale = cf.continuous_scale("ratio", values, palette="V01")
        scatter = axes[0].scatter([0, 1, 2], [1, 2, 0], c=values, **scale)
        image = axes[1].imshow(values[None, :], interpolation="nearest", **scale)
        for mark, ax in zip((scatter, image), axes):
            fig.colorbar(mark, ax=ax)
        fig.canvas.draw()
        np.testing.assert_allclose(scatter.get_facecolors(), mapped(scale, values))
        pixels = np.asarray(fig.canvas.buffer_rgba())
        for i, rgba in enumerate(scatter.get_facecolors()):
            x, y = axes[1].transData.transform((i, 0))
            pixel = pixels[pixels.shape[0] - 1 - int(y), int(x)]
            np.testing.assert_allclose(pixel / 255, rgba, atol=2/255)


if __name__ == "__main__":
    unittest.main()
