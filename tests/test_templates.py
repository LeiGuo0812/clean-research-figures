"""Regression checks for isolated installation, reusable templates and meaning of marks."""
import ast
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import unittest

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(os.environ.get("CLEANFIG_MODULE", ROOT / "skills/clean-research-figures/scripts"))
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS.parent)]
import cleanfig as cf
import render_template
from templates import clinical, mixed, neuroscience, statistics_plots, study


class CatalogTests(unittest.TestCase):
    def setUp(self):
        style = mpl.rc_context()
        style.__enter__()
        self.addCleanup(style.__exit__, None, None, None)
        self.addCleanup(plt.close, "all")

    def test_catalog_resolves_in_skill(self):
        root = SCRIPTS.parent
        catalog = render_template.catalog()
        for key, rec in catalog.items():
            with self.subTest(key=key):
                self.assertTrue((root / rec["guide"]).is_file())
                code = ast.parse((root / rec["source"]).read_text("utf8"))
                self.assertIn(rec["function"], {n.name for n in code.body if isinstance(n, ast.FunctionDef)})
                image = plt.imread(root / "assets" / (key + ".png"))
                self.assertGreater(min(image.shape[:2]), 180)
                self.assertGreater(np.ptp(image[:, :, :3]), .8)
        for module in (statistics_plots, clinical, neuroscience, mixed):
            for key in module.DEMOS:
                self.assertEqual(Path(catalog[key]["source"]).name, Path(module.__file__).name)

    def test_catalog_without_site_packages(self):
        r = subprocess.run([sys.executable, "-B", "-S", str(SCRIPTS / "render_template.py"),
                            "yeo", "--info"], capture_output=True, check=True,
                           env=dict(os.environ, PYTHONUTF8="1"))
        self.assertIn(b"--annot", r.stdout)

    def test_all_base_demos_have_valid_layout_and_separate_caption(self):
        for module in (statistics_plots, clinical, neuroscience, mixed):
            for name, build in module.DEMOS.items():
                with self.subTest(name=name):
                    fig, caption = build()
                    try:
                        self.assertTrue(caption.strip())
                        self.assertTrue(cf.layout_report(fig)["ok"])
                        self.assertNotIn(caption, [t.get_text() for t in fig.findobj(mpl.text.Text)])
                        self.assertFalse(any(ax.get_title() for ax in fig.axes))
                    finally:
                        plt.close(fig)

    def test_study_reads_observations_without_replacing_the_data(self):
        changes, waves = study.simulate()
        changes["Control"] = changes["Control"][:14].copy()
        waves["Control"] = waves["Control"][:14]
        changes["Control"][:, -1] += 30
        fig = study.study_figure(changes, waves)
        self.assertIn("Control\n(n = 14)", [t.get_text() for t in fig.axes[1].get_xticklabels()])
        self.assertGreater(fig.axes[1].get_ylim()[1], changes["Control"][:, -1].max())
        self.assertLess(fig.axes[3].get_xlim()[0], -15)
        self.assertEqual([t.get_text() for t in fig.texts], list("ABCD"))
        waves["Control"] = waves["Control"][:-1]
        with self.assertRaises(ValueError):
            study.study_figure(changes, waves)

    def test_panel_origins_and_half_height_numbering(self):
        for build, width in [(lambda: study.study_figure(*study.simulate()), 120),
                             (lambda: mixed.demo()[0], 120),
                             (lambda: study.study_figure(*study.simulate()), 183)]:
            fig = build()
            with self.subTest(width=width, panels=len(fig.texts)):
                report = cf.auto_layout(fig, width_mm=width, min_pt=7, grow=True)
                self.assertTrue(report["ok"], report["issues"])
                unit = fig.dpi/72
                tags = [t.get_window_extent() for t in fig.texts]
                for a, b in zip(tags[::2], tags[1::2]):
                    self.assertAlmostEqual(a.x0, tags[0].x0)
                    self.assertAlmostEqual(b.x0, tags[1].x0)
                    self.assertAlmostEqual(a.y1, b.y1)
                for tag, ax in zip(tags[:3], fig.axes[:3]):
                    self.assertAlmostEqual((ax.bbox.y1-tag.y0)/tag.height, .5)
                forest = fig.axes[3]
                header = next(t for t in forest.texts if t.get_text() == "Week").get_window_extent()
                self.assertGreater((header.x0-tags[3].x1)/unit, 3)
                self.assertAlmostEqual(header.y0+header.y1, tags[3].y0+tags[3].y1)
                edge = max(t.get_window_extent().x1 for t in forest.texts)
                self.assertAlmostEqual((fig.bbox.x1-edge)/unit, 5, delta=.5)
                self.assertGreater(forest.bbox.width/unit, 65)
                again = cf.auto_layout(fig, width_mm=width, min_pt=7, grow=True)
                self.assertEqual(again['actions'], [])
                plt.close(fig)

    def test_forest_data_and_readouts_use_available_width(self):
        for ratio in (False, True):
            fig = statistics_plots.forest(["Attention", "Memory", "Working memory"],
                                          [1.15, 1.56, .86], [.98, 1.1, .67], [1.34, 1.8, 1.02],
                                          xlabel="Ratio" if ratio else "Difference", ratio=ratio)
            ax = fig.axes[0]
            original = ax.get_xlim(), ax.get_xscale(), [t.get_text() for t in ax.texts]
            tick_values = [t.get_text() for t in ax.get_xticklabels()]
            for width in (None, 85, 180, 240):
                with self.subTest(ratio=ratio, width=width):
                    cf.auto_layout(fig, width_mm=width, grow=True)
                    self.assertEqual((ax.get_xlim(), ax.get_xscale(), [t.get_text() for t in ax.texts]),
                                     original)
                    unit = fig.dpi/72
                    self.assertEqual(tick_values, [t.get_text() for t in ax.get_xticklabels()])
                    heights = {round(t.get_window_extent().y1, 2) for t in ax.get_xticklabels()}
                    self.assertLessEqual(len(heights), 2 if width == 85 else 1)
                    boxes = [t.get_window_extent() for t in ax.texts if t.get_ha() == 'center']
                    self.assertEqual(len(boxes), 8)
                    self.assertAlmostEqual((fig.bbox.x1-max(b.x1 for b in boxes))/unit, 5, delta=.5)
                    self.assertAlmostEqual((min(b.x0 for b in boxes)-ax.bbox.x1)/unit, 6, delta=.5)
                    split = sorted(boxes, key=lambda b: b.x0+b.x1)
                    gap = min(b.x0 for b in split[4:])-max(b.x1 for b in split[:4])
                    self.assertAlmostEqual(gap/unit, 6, delta=.5)
            plt.close(fig)

    def test_box_width_cap_is_relative_and_only_for_two_sides(self):
        _, ax = plt.subplots()
        for kwargs, expected in [({}, .20), (dict(width=.265, points_shown=True), .265),
                                 (dict(flanked=True), .09),
                                 (dict(flanked=True, group_step=.5), .045),
                                 (dict(flanked=True, width=.06), .06)]:
            box = cf.distribution_box(ax, 0, [1, 3, 6], color="blue", **kwargs)["boxes"][0]
            self.assertAlmostEqual(np.ptp(box.get_path().vertices[:, 0]), expected)
        for step in (0, -1, np.nan, np.inf):
            with self.assertRaises(ValueError):
                cf.distribution_box(ax, 0, [1, 2], color="blue", flanked=True, group_step=step)

    def test_density_boxes_leave_space_on_both_sides_after_layout(self):
        from matplotlib.collections import PathCollection, PolyCollection
        for key, module, width, panel in [("distribution", statistics_plots, 85, 0),
                                           ("mixed", mixed, 183, 1)]:
            fig, _ = module.DEMOS[key]()
            ratios = None
            if key == "mixed":
                cf.auto_layout(fig)
                fig.set_figheight(190 / 25.4)
                ratios = ((1, 1, 1, 1), (1, 1), (3, 1))
            cf.auto_layout(fig, width_mm=width, row_ratios=ratios, min_pt=7, grow=True)
            fig.canvas.draw()
            ax = fig.axes[panel]
            unit = fig.dpi / 72
            clouds = [c for c in ax.collections if isinstance(c, PathCollection)]
            densities = [c for c in ax.collections if isinstance(c, PolyCollection)]
            self.assertEqual((len(ax.patches), len(clouds), len(densities)), (2, 2, 2))
            for box, cloud, density in zip(ax.patches, clouds, densities):
                self.assertAlmostEqual(np.ptp(box.get_path().vertices[:, 0]), .09)
                bounds = box.get_window_extent()
                edge = density.get_paths()[0].get_extents(density.get_transform()).x1
                dots = cloud.get_offset_transform().transform(cloud.get_offsets())
                radius = (np.sqrt(cloud.get_sizes()[0]) + cloud.get_linewidths()[0]) / 2
                stroke = box.get_linewidth() * unit / 2
                self.assertGreater(bounds.x0 - stroke, edge)
                self.assertLess(bounds.x1 + stroke, dots[:, 0].min() - radius * unit)

    def test_filled_boxes_show_quartiles_and_keep_all_points(self):
        from matplotlib.collections import PathCollection
        from matplotlib.colors import to_rgba
        values = np.array([1, 2, 3, 4, 5, 6, 42])
        fig = statistics_plots.distribution(values, [3, 3, 3])
        ax = fig.axes[0]
        boxes = ax.patches
        points = [c for c in ax.collections if isinstance(c, PathCollection)]
        self.assertEqual((len(boxes), len(points)), (2, 2))
        for box, cloud, expected in zip(boxes, points, (values, [3, 3, 3])):
            np.testing.assert_allclose(box.get_facecolor(), cloud.get_facecolors()[0])
            np.testing.assert_allclose(cloud.get_offsets()[:, 1], expected)
            ends = box.get_path().vertices[:, 1]
            np.testing.assert_allclose([ends.min(), ends.max()], np.percentile(expected, [25, 75]))
        _, ax = plt.subplots()
        b = cf.distribution_box(ax, 0, values, color="#4575B4")
        np.testing.assert_allclose(b["boxes"][0].get_facecolor(), to_rgba("#4575B4"))
        np.testing.assert_allclose(b["medians"][0].get_ydata(), [4, 4])
        self.assertEqual([w.get_ydata()[-1] for w in b["whiskers"]], [1, 6])
        np.testing.assert_allclose(b["fliers"][0].get_ydata(), [42])
        for bad in ([], [1, np.nan], [[2, 3]]):
            with self.assertRaises(ValueError):
                cf.distribution_box(ax, 0, bad, color="black")

    def test_study_boxes_follow_group_color_not_scatter_opacity(self):
        from matplotlib.collections import PathCollection
        for palette in cf.PREFERRED_PALETTES:
            fig = study.study_figure(*study.simulate(), palette)
            ax = fig.axes[1]
            clouds = [c for c in ax.collections if isinstance(c, PathCollection)]
            self.assertEqual(len(ax.patches), 2)
            for box, cloud in zip(ax.patches, clouds, strict=True):
                np.testing.assert_allclose(box.get_facecolor()[:3], cloud.get_facecolors()[0, :3])
                self.assertEqual(box.get_facecolor()[3], 1)
                self.assertEqual(cloud.get_alpha(), .85)
                self.assertEqual(len(cloud.get_offsets()), study.N)
            self.assertEqual(len(ax.containers), 0)
            self.assertTrue(fig.axes[3].containers)  # modeled intervals remain intact
            plt.close(fig)

    def test_asymmetric_letter_starts_and_widths(self):
        fig, _ = mixed.asymmetric_demo()
        tags = [t.get_window_extent() for t in fig.texts]
        for i, j in ((0, 4), (0, 6), (2, 5), (3, 7)):
            self.assertAlmostEqual(tags[i].x0, tags[j].x0)
        main = [ax for ax in fig.axes if not hasattr(ax, "_colorbar")]
        self.assertAlmostEqual(main[6].bbox.width / main[7].bbox.width, 3, places=4)
        for tag in tags:
            self.assertFalse(any(tag.overlaps(ax.bbox) for ax in fig.axes))

    def test_reflow_keeps_forest_values_clear_of_intervals(self):
        for width in (115, 120):
            with self.subTest(width=width):
                fig = study.study_figure(*study.simulate())
                result = cf.auto_layout(fig, width_mm=width, min_pt=7, grow=True)
                self.assertTrue(result['ok'], result['issues'])
                self.assertEqual([t.get_text() for t in fig.texts], list("ABCD"))
                self.assertEqual(len(fig.axes[2].get_legend().get_texts()), 2)
                ax = fig.axes[3]
                intervals = next(c.get_segments() for c in ax.collections if hasattr(c, 'get_segments'))
                values = [t for t in ax.texts if t.get_transform() is ax.get_yaxis_transform()]
                self.assertEqual(len(values), 6)
                for seg, value in zip(intervals, values, strict=True):
                    edge = ax.transData.transform(seg[-1])[0]
                    self.assertGreater((value.get_window_extent().x0 - edge)*72/fig.dpi, 1)
                plt.close(fig)

    def test_import_preserves_matplotlib_backend(self):
        code = ("import sys, matplotlib as mpl; mpl.use('svg'); paths = sys.path.copy(); "
                "from templates import study, connectivity, continuous, mixed; "
                "assert mpl.get_backend().lower() == 'svg' and paths == sys.path")
        subprocess.run([sys.executable, "-B", "-c", code], cwd=SCRIPTS.parent,
                       env=dict(os.environ, PYTHONPATH=str(SCRIPTS)), check=True)

    def test_signals_follow_input_order_interval_and_membership(self):
        from templates.connectivity import plot_signals
        colors = cf.neuro_category_palettes()["CR01"]["colors"]
        data = [[1, 0, -1], [-1, 0, 1]]
        groups = {"M1": "motor", "V1": "visual"}
        mapping = dict(motor=colors[1], visual=colors[5])
        fig = plot_signals(data, ["M1", "V1"], groups, mapping, interval=.8)
        np.testing.assert_allclose(fig.axes[0].lines[0].get_xdata(), [0, .8, 1.6])
        self.assertEqual(fig.axes[0].lines[0].get_color(), colors[1])
        np.testing.assert_allclose(fig.axes[1].images[0].get_array(), [[1, -1], [-1, 1]])
        with self.assertRaises(ValueError):
            plot_signals(data, ["M1", "V2"], groups, mapping)

    def test_continuous_fields_use_supplied_values_and_keep_difference_sign(self):
        from templates.continuous import plot_fields
        fig = plot_fields([0, 1], [0, 1], [10, 70], [30, 60], [22, 2])
        np.testing.assert_equal(fig.axes[2].collections[0].get_array(), [-20., 10.])
        with self.assertRaises(ValueError):
            plot_fields([0, 1], [0, 1], [10, 70], [30], [22, 2])

    @unittest.skipUnless(all(importlib.util.find_spec(n) for n in
                            ("nibabel", "nilearn", "scipy", "numba")), "Optional surface plotting")
    def test_yeo_preserves_native_mapping_by_default(self):
        from templates.yeo import plot_yeo
        from unittest.mock import patch
        views = [{"xy": []}, {"xy": []}]
        with patch("templates.yeo.surface", return_value=np.zeros((4, 4, 3))) as surface:
            plot_yeo(views)
            for call in surface.call_args_list:
                self.assertEqual(call.args[1], cf.neuro_categories("Yeo7"))

    def test_erp_key_and_window_label_clear_scaled_or_negative_waves(self):
        scores, waves = study.simulate()
        for factor in (-1., 1.8):
            fig = study.study_figure({g: a[:12] for g, a in scores.items()},
                                     {g: a[:12] * factor for g, a in waves.items()})
            self.assertTrue(cf.layout_report(fig)["ok"])
            ax = fig.axes[2]
            self.assertEqual({txt.get_text() for txt in ax.texts}, {"P3", "Onset"})
            self.assertTrue(all(txt.get_position()[1] > ax.dataLim.ymax for txt in ax.texts))
            renderer = fig.canvas.get_renderer()
            top = ax.get_legend().get_window_extent(renderer).ymax
            self.assertLess(top, ax.transData.transform((0, ax.dataLim.ymin))[1])
            plt.close(fig)

    def test_assumptions_and_endpoints(self):
        with self.assertRaises(ValueError):
            statistics_plots.paired({"s1": 3, "s2": 1}, {"s1": 3, "s3": 2})
        with self.assertRaises(ValueError):
            statistics_plots.forest(["x"], [1.2], [0], [2], xlabel="HR", ratio=True)
        with self.assertRaises(ValueError):
            neuroscience.plot_erp([-1, 0, 1], np.ones((3, 3)), np.ones((4, 3)))
        with self.assertRaises(ValueError):
            clinical.validation([0, 1], {"a": [.2, .5], "b": [.1, 1.1]})
        _, prob, censored, _ = clinical._km(([1, 1, 2, 3], [1, 0, 1, 1]))
        np.testing.assert_allclose(prob, [.75, .375, 0])
        self.assertTrue(censored[0])
        _, _, auc = clinical._roc(np.array([1, 0, 1, 0]), np.array([1., .5, .5, .1]))
        self.assertAlmostEqual(auc, .875)

    @unittest.skipUnless(importlib.util.find_spec("nibabel"), "Optional neuroimaging")
    def test_slices_share_signed_scale_and_reject_misaligned_planes(self):
        import nibabel as nib
        from templates.slices import plot_slices
        data = np.arange(27, dtype=float).reshape(3, 3, 3)
        ref = nib.Nifti1Image(data, np.eye(4))
        z = [0, 1, 2]
        with self.assertRaises(ValueError):
            plot_slices(ref, nib.Nifti1Image(data, np.diag([2., 1, 1, 1])), z, limit=30, unit="t")
        shifted = nib.Nifti1Image(data - 13, np.eye(4))
        fig = plot_slices(ref, shifted, z, limit=15, unit="t")
        for ax in fig.axes[:3]:
            layer = ax.images[1]
            self.assertEqual(layer.get_clim(), (-15, 15))
            lo, hi = layer.to_rgba(np.array([-15., 15.]))
            self.assertGreater(lo[2], lo[0])
            self.assertGreater(hi[0], hi[2])
            self.assertEqual([t.get_text() for t in ax.texts], ["L", "R"])
