"""Check rendered legend collisions without changing scientific annotations."""
import json
import os
from pathlib import Path
import sys
import unittest

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(os.environ.get("CLEANFIG_MODULE", ROOT / "skills" / "clean-research-figures" / "scripts")))
from cleanfig_marks import check_marks


class MarksTests(unittest.TestCase):
    def setUp(self):
        self.fig, self.ax = plt.subplots(figsize=(4, 3), dpi=110)
        self.addCleanup(plt.close, self.fig)
        self.ax.set(xlim=(0, 1), ylim=(0, 1))

    def scan(self, move=False):
        self.fig.canvas.draw()
        result = check_marks(self.fig, self.fig.canvas.get_renderer(), move=move)
        json.dumps(result)
        return result

    def test_opaque_legend_reveals_hidden_line_without_mutating_it(self):
        line, = self.ax.plot([.1, .1], [0, 1], label="Control", color="#4575b4",
                             alpha=.8, linestyle="--", linewidth=2)
        blocked = self.ax.text(.97, .95, "P = 0.034", ha="right", va="top")
        key = self.ax.legend(loc="upper left", framealpha=1)
        self.assertEqual(self.scan()[0][0]["kind"], "legend-data")
        self.assertEqual(key._loc, 2)
        issues, actions = self.scan(True)
        self.assertEqual(len(actions), 1)
        self.assertNotIn(key._loc, (1, 2, 3))
        self.assertEqual(issues, [])
        self.assertEqual(self.scan(True), ([], []))
        self.assertEqual(blocked.get_position(), (.97, .95))
        self.assertEqual(blocked.get_text(), "P = 0.034")
        self.assertEqual((line.get_color(), line.get_alpha()), ("#4575b4", .8))
        self.assertEqual(key.get_texts()[0].get_text(), "Control")
        self.assertEqual(self.ax.get_xlim(), (0, 1))

    def test_no_empty_region_is_reported_not_hidden(self):
        x, y = np.mgrid[0:1:.02, 0:1:.02]
        self.ax.scatter(x, y, s=16, label="Cloud")
        legend = self.ax.legend(loc="upper right")
        issues, actions = self.scan(True)
        self.assertEqual([q["kind"] for q in issues], ["legend-data"])
        self.assertEqual(actions, [])
        self.assertEqual(legend._loc, 1)

    def test_standard_anchors_occupied_search_between_guides(self):
        # As on the eight-panel ERP plate, a reference line obstructs the
        # upper left corner. A usable gap exists between standard anchors.
        for pos in (.12, .50, .88):
            self.ax.axvline(pos, label="Trial" if pos == .12 else None)
        legend = self.ax.legend(loc="upper left", fontsize=8)
        issues, actions = self.scan(True)
        self.assertEqual(len(actions), 1)
        self.assertEqual(issues, [])
        self.assertIsInstance(legend._loc, tuple)
        self.assertEqual(self.scan(True), ([], []))
        b = legend.get_window_extent(self.fig.canvas.get_renderer())
        self.assertTrue(self.ax.bbox.contains(*b.p0))
        self.assertTrue(self.ax.bbox.contains(*b.p1))
        self.assertEqual(legend.get_texts()[0].get_text(), "Trial")

    def test_custom_anchor_and_xy_loc_are_not_moved(self):
        self.ax.scatter([.12], [.90], label="Observed")
        for kw in (dict(loc="upper left", bbox_to_anchor=(0, 1)), dict(loc=(.01, .84))):
            legend = self.ax.legend(**kw)
            original = legend._loc
            issues, actions = self.scan(True)
            self.assertEqual([q["kind"] for q in issues], ["legend-data"])
            self.assertEqual(actions, [])
            self.assertEqual(legend._loc, original)

    def test_twin_checks_actual_marks_instead_of_whole_axes(self):
        twin = self.ax.twinx()
        self.ax.plot([0, 1], [.3, .3], label="Data")
        self.ax.legend(loc="upper left")
        self.assertEqual(self.scan(True), ([], []))
        twin.axvline(.1)
        self.assertEqual(self.scan()[0][0]["kind"], "legend-data")
        self.assertEqual(len(self.scan(True)[1]), 1)
        self.assertEqual(self.scan(), ([], []))

    def test_marker_id_hidden_artists_and_arrow_are_not_obstructions(self):
        self.ax.scatter([.2], [.2], s=625, color="#4575b4")
        self.ax.text(.2, .2, "1", color="white", ha="center", va="center", zorder=5)
        self.ax.annotate("peak", (.2, .2), xytext=(.55, .73), arrowprops={"arrowstyle": "->"})
        self.ax.plot([0, 1], [.5, .5], alpha=0)
        self.ax.scatter([.5], [.5], visible=False)
        self.ax.text(.5, .5, "n = 14", ha="center", va="center")
        self.assertEqual(self.scan(True), ([], []))

    def test_statistics_crossing_lines_or_scatter_reported_verbatim(self):
        self.ax.plot([0, 1], [.3, .3])
        self.ax.scatter([.5], [.7])
        for y, word in zip((.3, .7), ("r = .43", "p < .001")):
            self.ax.text(.5, y, word, ha="center", va="center")
        issues, actions = self.scan(True)
        self.assertEqual([q["text"] for q in issues], ["r = .43", "p < .001"])
        self.assertTrue(all(q["kind"] == "text-data" for q in issues))
        self.assertEqual(actions, [])
        self.assertEqual([t.get_position() for t in self.ax.texts], [(.5, .3), (.5, .7)])

    def test_matrix_color_conflict_does_not_recolor_a_cell_or_caption(self):
        a = self.ax
        im = a.imshow([[0, 1], [1, 0]], cmap="gray", interpolation="nearest")
        a.set(xlim=(-.5, 1.5), ylim=(1.5, -.5))
        for j in (0, 1):
            a.text(j, 0, str(j), color="black", ha="center", va="center")
        issues, actions = self.scan(True)
        self.assertEqual([(q["text"], q["kind"]) for q in issues], [("0", "low-contrast")])
        self.assertEqual(actions, [])
        self.assertEqual([t.get_color() for t in a.texts], ["black", "black"])
        self.assertEqual(im.get_cmap().name, "gray")


if __name__ == "__main__":
    unittest.main()
