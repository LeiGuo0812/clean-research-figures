"""Check the publication outputs in an isolated folder."""
from pathlib import Path
import sys
import os
from xml.etree import ElementTree as ET
import tempfile
import unittest

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(os.environ.get("CLEANFIG_MODULE", ROOT / "skills" / "clean-research-figures" / "scripts")))
import cleanfig as cf


class ExportTests(unittest.TestCase):
    def setUp(self):
        context = mpl.rc_context()
        context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)
        cf.style()
        self.fig, self.ax = plt.subplots(figsize=(3.5, 2.5))
        self.addCleanup(plt.close, self.fig)
        self.ax.plot([0, 1], [0, 1])
        self.ax.set(xlabel="Week", ylabel="Change")

    def test_annotations_and_typography_survive_export(self):
        size = self.ax.xaxis.label.get_fontsize()
        cf.panel(self.fig, "a", .01, .99)
        self.ax.text(.15, .75, "n = 12")
        self.ax.annotate("P = 0.023", (.6, .8))
        self.ax.legend(["Control"], title="Group")
        self.ax.table(cellText=[["95% CI", "1.2–3.8"]], bbox=[.1, .01, .8, .1])
        self.fig.text(.1, .95, "脑区 LH")
        cf.check(self.fig)
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder) / "figure"
            labels = cf.export(self.fig, base, "Synthetic data.", dpi=100)
            self.assertIn("n = 12", labels)
            self.assertIn("1.2–3.8", labels)
            root = ET.parse(base.with_suffix(".svg"))
            words = ["".join(t.itertext()).strip() for t in root.iter("{http://www.w3.org/2000/svg}text")]
            for part in ("A", "Week", "Change", "n = 12", "脑区 LH", "Control", "Group",
                         "95% CI", "1.2–3.8", "P = 0.023"):
                self.assertIn(part, words)
            self.assertEqual(self.fig.texts[0].get_text(), "A")
            self.assertAlmostEqual(self.ax.xaxis.label.get_fontsize(), 1.1 * size)
            self.assertEqual(self.ax.xaxis.label.get_fontweight(), "bold")
            self.assertEqual(mpl.colors.to_hex(self.ax.xaxis.label.get_color()), "#000000")
            for suffix in (".png", ".pdf", ".svg"):
                self.assertGreater(base.with_suffix(suffix).stat().st_size, 100)
            self.assertEqual(base.with_suffix(".md").read_text(encoding="utf-8").strip(),
                             "Synthetic data.")

    def test_review_and_export_preserve_project_colors_and_alpha(self):
        theme = cf.style("B5")
        self.fig.set_facecolor((.2, .3, .4, .4))
        self.ax.spines["left"].set_edgecolor("#4B536688")
        self.ax.tick_params(colors="#495673")
        gray = self.ax.text(.2, .3, "P = .04", color="#596570", alpha=.38)
        hidden = self.ax.text(.3, .4, "Hidden", color="#555555", alpha=0)
        rgba = self.ax.text(.2, .6, "CI", color="#44444480")
        accent = self.ax.text(.2, .7, "Target", color=theme.c[1], alpha=.67, size=8)
        band = self.ax.fill_between([0, 1], [0, .4], [.3, .8], color=theme.c[1], alpha=.17)
        tick = self.ax.xaxis.get_major_ticks()[0]

        def snapshot():
            return (self.fig.get_facecolor(), self.ax.spines["left"].get_edgecolor(),
                    tick.tick1line.get_color(), tick.label1.get_color(),
                    tuple((item.get_color(), item.get_alpha()) for item in (gray, hidden, rgba, accent)),
                    tuple(band.get_facecolor()[0]))

        original = snapshot()
        self.assertIn((accent, "#000000"), cf.group_text(self.fig, theme))
        cf.check(self.fig)
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder) / "locked"
            cf.export(self.fig, base, "Synthetic data.", dpi=100)
            self.assertEqual(snapshot(), original)
            pixel = plt.imread(base.with_suffix(".png"))[3, 3]
            for actual, expected in zip(pixel, original[0]):
                self.assertAlmostEqual(float(actual), expected, delta=1/255)
            svg = base.with_suffix(".svg").read_text(encoding="utf-8").lower()
            for value in ("#596570", "#495673", theme.c[1].lower(), "0.38", "0.67", "0.17"):
                self.assertIn(value, svg)

    def test_new_figure_still_defaults_to_black_on_white(self):
        cf.check(self.fig)
        self.assertEqual(mpl.colors.to_hex(self.fig.get_facecolor()), "#ffffff")
        tick = self.ax.xaxis.get_major_ticks()[0]
        for color in (self.ax.spines["left"].get_edgecolor(), tick.tick1line.get_color(),
                      tick.label1.get_color(), self.ax.yaxis.label.get_color()):
            self.assertEqual(mpl.colors.to_rgba(color), (0., 0., 0., 1.))

    def test_reject_duplicate_identifiers(self):
        cf.panel(self.fig, "A", .01, .99)
        cf.panel(self.fig, "a", .5, .99)
        with self.assertRaisesRegex(ValueError, "Duplicated panel"):
            cf.check(self.fig)

    def test_detect_titles(self):
        self.ax.set_title("Unneeded heading")
        with self.assertRaisesRegex(ValueError, "panel names"):
            cf.check(self.fig)
        self.ax.set_title("")
        self.fig.suptitle("Overall title")
        with self.assertRaisesRegex(ValueError, "figure title"):
            cf.check(self.fig)


if __name__ == "__main__":
    unittest.main()
