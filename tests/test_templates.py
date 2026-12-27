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
