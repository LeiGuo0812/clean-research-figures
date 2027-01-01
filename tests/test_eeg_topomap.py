"""Check the published EEG example and, when MNE is installed, its rendering."""
import csv
import os
from importlib.util import find_spec
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(os.environ.get("CLEANFIG_MODULE", ROOT / "skills/clean-research-figures/scripts"))
TEMPLATE = SCRIPTS.parent / "templates/eeg_topomap.py"


class EEGExample(unittest.TestCase):
    def setUp(self):
        with (ROOT / "docs/eeg_topomap.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))[1:]
        self.names = [row[0] for row in rows]
        self.means = np.array([row[1:] for row in rows], dtype=float).T

    def test_published_means_and_pz_labels(self):
        self.assertEqual(len(set(self.names)), 64)
        self.assertEqual(self.means.shape, (3, 64))
        standard, target, contrast = self.means
        np.testing.assert_allclose(contrast, target - standard, atol=2e-8, rtol=0)
        np.testing.assert_allclose(self.means.mean(axis=1), 0, atol=1e-8)
        svg = ElementTree.parse(ROOT / "docs/eeg_topomap.svg")
        text = ["".join(t.itertext()) for t in svg.iter("{http://www.w3.org/2000/svg}text")]
        self.assertEqual(text.count("Pz"), 3)
        # In the vector export the name stays editable and aligned with the marker.
        dots = [el for el in svg.iter() if "fill: #8b0000" in el.get("style", "").lower()]
        self.assertEqual(len(dots), 3)
        labels = [el for el in svg.iter("{http://www.w3.org/2000/svg}text") if el.text == "Pz"]
        for dot, label in zip(dots, labels, strict=True):
            self.assertIn("stroke: #ffffff", dot.get("style"))
            self.assertIn("stroke-width: 1.1", dot.get("style"))
            self.assertIn("text-anchor: middle", label.get("style"))
            _, x, bottom, *_ = dot.get("d").split()
            self.assertAlmostEqual(float(label.get("x")), float(x), places=4)
            self.assertTrue(5 < float(bottom) - float(label.get("y")) < 12)
        for label in ("A", "B", "C", "Standard", "Target", "Target − Standard", "300–500 ms (µV)"):
            self.assertIn(label, text)
        for value in self.means[:, self.names.index("Pz")]:
            self.assertIn(f"{value:+.1f} µV", text)

    @unittest.skipUnless(find_spec("mne"), "MNE is optional for scalp plots")
    def test_montage_pairing_and_shared_scale(self):
        with patch.object(sys, "path", sys.path.copy()), mpl.rc_context():
            eeg = runpy.run_path(str(ROOT / "examples/eeg_topomap.py"))
            names, xy = eeg["montage"]()
            self.assertEqual(names, self.names)
            self.assertLess(xy[names.index("T7"), 0], 0)
            self.assertGreater(xy[names.index("T8"), 0], 0)
            self.assertGreater(xy[names.index("Fpz"), 1], 0)
            self.assertLess(xy[names.index("Pz"), 1], 0)
            standard, target = eeg["simulate"](xy)
            for field in (standard, target):
                self.assertEqual(field.shape, (64, 64))
                np.testing.assert_allclose(field.mean(axis=1), 0, atol=1e-12)
            means = [a.mean(axis=0) for a in (standard, target, target - standard)]
            np.testing.assert_allclose(means, self.means, atol=1e-8, rtol=0)
            fig = eeg["draw"](names, xy, means)
            self.addCleanup(plt.close, fig)
            norm = fig.axes[0].images[0].norm
            self.assertEqual((norm.vmin, norm.vcenter, norm.vmax), (-6., 0., 6.))
            for ax in fig.axes[:3]:
                image = ax.images[0]
                self.assertIs(image.norm, norm)
                self.assertEqual(image.cmap.name, "RdBu_r_light")
                self.assertLessEqual(np.ma.max(np.abs(image.get_array())), norm.vmax)
                self.assertEqual(ax.get_aspect(), 1)
            self.assertIs(image.colorbar.norm, norm)

    @unittest.skipUnless(find_spec("mne"), "MNE is optional for scalp plots")
    def test_highlights_stay_above_sensors_after_layout(self):
        with patch.object(sys, "path", sys.path.copy()), mpl.rc_context():
            eeg = runpy.run_path(str(TEMPLATE))
            names, xy = eeg["montage"]()
            for keys in (["Pz"], ["Fz", "Cz", "Pz"], ["Fp1", "Fpz", "Fp2", "T7", "T8",
                                                      "P9", "P10", "Iz"], names):
                with self.subTest(n=len(keys)):
                    fig = eeg["draw"](names, xy, self.means, highlight=keys)
                    try:
                        report = eeg["cf"].auto_layout(fig)
                        self.assertTrue(report["ok"], report["issues"])
                        fig.canvas.draw()
                        for i, ax in enumerate(fig.axes[:3]):
                            self.check_markers(ax, names, xy, keys)
                            self.assertIn(f"{self.means[i, names.index(keys[0])]:+.1f} µV",
                                          [t.get_text() for t in ax.texts])
                    finally:
                        plt.close(fig)

    def check_markers(self, ax, names, xy, keys):
        markers = [c for c in ax.collections if isinstance(c, mpl.collections.PathCollection)
                   and c.get_zorder() >= 4]
        self.assertEqual(len(markers), 1)
        dots = markers[0]
        np.testing.assert_allclose(dots.get_offsets(), xy)
        np.testing.assert_allclose(dots.get_edgecolors(), np.ones_like(dots.get_edgecolors()))
        np.testing.assert_allclose(dots.get_linewidths(),
                                   [1.1 if n in keys else .34 for n in names])
        expected = [mpl.colors.to_rgba("#8B0000" if n in keys else "#000000") for n in names]
        np.testing.assert_allclose(dots.get_facecolors(), expected)
        annotations = [t for t in ax.texts if isinstance(t, mpl.text.Annotation)]
        self.assertCountEqual([t.get_text() for t in annotations], keys)
        origin = ax.transData.transform((0, 0))
        radius = ax.transData.transform((1, 0))[0] - origin[0]
        centers = ax.transData.transform(xy)
        rims = (np.sqrt(dots.get_sizes()) + dots.get_linewidths()) * ax.figure.dpi / 144
        for t in annotations:
            idx = names.index(t.get_text())
            self.assertIsNone(t.arrow_patch)
            np.testing.assert_allclose(t.xy, xy[idx])
            x, y = centers[idx]
            self.assertLess(np.linalg.norm(centers[idx] - origin) + rims[idx], radius)
            box = t.get_window_extent()
            self.assertAlmostEqual((box.x0 + box.x1) / 2, x, places=4)
            self.assertGreater(box.y0, y)
            self.assertLess(np.linalg.norm(np.maximum(abs(box.min-origin), abs(box.max-origin))),
                            radius)

    @unittest.skipUnless(find_spec("mne"), "MNE is optional for scalp plots")
    def test_match_by_name_and_preserve_explicit_color(self):
        with patch.object(sys, "path", sys.path.copy()), mpl.rc_context():
            eeg = runpy.run_path(str(TEMPLATE))
            names, xy = eeg["montage"]()
            for invalid in [[], "missing", ("Fz", "Fz")]:
                with self.assertRaises(ValueError):
                    eeg["draw"](names, xy, self.means, highlight=invalid)
            with self.assertRaises(ValueError):
                eeg["draw"](names, xy, self.means, highlight_color="none")
            fig = eeg["draw"](names[::-1], xy[::-1], self.means[:, ::-1],
                              highlight="Fz", highlight_color="#B83C72")
            self.addCleanup(plt.close, fig)
            pos = names[::-1].index("Fz")
            for ax in fig.axes[:3]:
                np.testing.assert_allclose(ax.collections[-1].get_facecolors()[pos],
                                           mpl.colors.to_rgba("#B83C72"))
                self.assertEqual(ax.images[0].cmap.name, "RdBu_r_light")

    @unittest.skipUnless(find_spec("mne"), "MNE is optional for scalp plots")
    def test_export_keeps_first_readout_and_custom_caption(self):
        with patch.object(sys, "path", sys.path.copy()), mpl.rc_context(), tempfile.TemporaryDirectory() as folder:
            eeg = runpy.run_path(str(TEMPLATE))
            out = Path(folder)
            eeg["render"](out, highlight=("Fz", "Pz"), highlight_color="#B83C72")
            caption = (out / "eeg_topomap.md").read_text(encoding="utf-8")
            self.assertIn("Fz, Pz", caption)
            self.assertIn("Fz means", caption)
            self.assertNotIn("dark red", caption.lower())
            svg = ElementTree.parse(out / "eeg_topomap.svg")
            text = [el.text for el in svg.iter("{http://www.w3.org/2000/svg}text")]
            self.assertEqual(text.count("Pz"), 3)
            self.assertEqual(text.count("Fz"), 3)
            for value in self.means[:, self.names.index("Fz")]:
                self.assertIn(f"{value:+.1f} µV", text)
            self.assertEqual(sum("fill: #b83c72" in el.get("style", "").lower()
                                 for el in svg.iter()), 6)


if __name__ == "__main__":
    unittest.main()
