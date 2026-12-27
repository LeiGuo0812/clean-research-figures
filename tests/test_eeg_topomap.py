"""Check the published EEG example and, when MNE is installed, its rendering."""
import csv
from importlib.util import find_spec
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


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


if __name__ == "__main__":
    unittest.main()
