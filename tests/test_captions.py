"""Non-interactive caption separation, explicit labels and post-assembly checks."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import sys
import unittest
import xml.etree.ElementTree as ET

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(os.environ.get("CLEANFIG_MODULE", ROOT / "skills/clean-research-figures/scripts")))
import cleanfig as cf

try:
    import pymupdf as pdf
except ImportError:
    pdf = None


def svg_text(base):
    root = ET.parse(base.with_suffix(".svg"))
    return ["".join(t.itertext()).strip() for t in root.iter("{http://www.w3.org/2000/svg}text")]


class CaptionTests(unittest.TestCase):
    def setUp(self):
        ctx = mpl.rc_context()
        ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name) / "figure"
        cf.style()
        self.fig = plt.figure(figsize=(6, 3.8))
        self.addCleanup(plt.close, self.fig)
        self.ax = self.fig.add_axes([.16, .30, .70, .44])
        self.ax.plot([0, 1], [0, 1])
        self.ax.set(xlabel="Week", ylabel="Score")
        cf.panel(self.fig, "A", .035, .95)

    def test_review_three_free_text_apis_without_deleting_them(self):
        label = "Changes over time"
        for t in [self.fig.text(.15, .95, label, va="top"),
                  self.ax.text(0, 1.23, label, transform=self.ax.transAxes),
                  self.ax.annotate(label, (0., 1.23), xycoords="axes fraction")]:
            with self.subTest(artist=t):
                self.assertIn(t, dict(cf.text_issues(self.fig)))
                self.assertTrue(t.get_visible())
                self.assertEqual(t.get_text(), label)
                t.remove()

    def test_uncertain_text_stays_without_a_confirmation_step(self):
        label = self.fig.text(.14, .95, "Response at initial assessment", va="top",
                              weight="bold", alpha=.71, color="#106392")
        self.assertIn(label, dict(cf.text_issues(self.fig)))
        cf.check(self.fig, strict=True)
        with patch("builtins.input", side_effect=AssertionError("Unexpected prompt")):
            cf.export(self.fig, self.base, "Simulated data.", dpi=80)
        self.assertIn(label.get_text(), svg_text(self.base))
        self.assertEqual((label.get_color(), label.get_alpha()), ("#106392", .71))

    def test_redundant_caption_renders_only_in_the_companion_file(self):
        caption = "The symbols encode the study arms."
        note = self.fig.text(.05, .04, caption)
        for layout in ("auto", "check"):
            cf.export(self.fig, self.base, caption, layout=layout, dpi=80)
            self.assertNotIn(caption, svg_text(self.base))
            self.assertEqual(self.base.with_suffix(".md").read_text("utf8").strip(), caption)
            self.assertTrue(note.get_visible())
            self.assertEqual(note.get_text(), caption)

    def test_role_does_not_mask_an_unrelated_replacement(self):
        t = self.fig.text(.15, .94, "Frontal view", va="top")
        self.assertIs(cf.mark_label(t, "location"), t)
        self.assertNotIn(t, dict(cf.text_issues(self.fig)))
        t.set_text("What changed after training?")
        self.assertIn(t, dict(cf.text_issues(self.fig)))
        cf.export(self.fig, self.base, "Simulated data.", dpi=80)
        self.assertNotIn(t.get_text(), svg_text(self.base))
        self.assertIn(t.get_text(), self.base.with_suffix(".md").read_text("utf8"))
        self.assertTrue(t.get_visible())

    def test_numbers_headers_and_legends_survive(self):
        labels = ["Cohort Alpha", "n = 120", "Pz · 300–500 ms", "95% CI", "q = 0.048"]
        for index, s in enumerate(labels):
            t = self.fig.text(.14 + index * .17, .94, s, va="top", size=7)
            if index == 0:
                cf.mark_label(t, "condition")
        self.ax.legend(["Training"], title="Arm")
        cf.export(self.fig, self.base, "Simulated results.", dpi=80)
        words = svg_text(self.base)
        for s in ["A", "Week", "Score", "Training", "Arm", *labels]:
            self.assertIn(s, words)

    def test_nested_titles_and_measurements(self):
        fig = plt.figure(figsize=(6, 4))
        self.addCleanup(plt.close, fig)
        sub = fig.subfigures()
        ax = sub.add_axes([.14, .22, .7, .48])
        title = sub.suptitle("Does performance improve after practice?")
        label = ax.set_title("Pz · 300–500 ms")
        suspects = dict(cf.text_issues(fig))
        self.assertIn(title, suspects)
        self.assertIn(label, suspects)
        cf.export(fig, self.base, "Simulated response.", dpi=80)
        words = svg_text(self.base)
        self.assertIn(label.get_text(), words)
        self.assertNotIn(title.get_text(), words)
        self.assertIn(title.get_text(), self.base.with_suffix(".md").read_text("utf8"))
        self.assertTrue(title.get_visible())

    def test_stimulus_is_not_a_heading_and_prose_key_is_external(self):
        item = "Can you remember the image?"
        stimulus = self.ax.text(.34, .82, item, ha="center", transform=self.ax.transAxes)
        key = self.ax.text(.77, .12, "95% CI", ha="center", transform=self.ax.transAxes)
        note = self.fig.text(.06, .05, "点表示估计值，横线表示 95% 置信区间。")
        cf.export(self.fig, self.base, "（A）模拟任务。", dpi=80)
        words = svg_text(self.base)
        self.assertIn(item, words)
        self.assertIn(key.get_text(), words)
        self.assertNotIn(note.get_text(), words)
        self.assertIn(note.get_text(), self.base.with_suffix(".md").read_text("utf8"))
        self.assertTrue(all(artist.get_visible() for artist in (key, stimulus, note)))

    def test_footer_keeps_numbers_and_explicit_keys(self):
        label = self.fig.text(.05, .07, "Intercept = 1.2 (95% CI 0.7–1.7)")
        key = self.fig.text(.05, .13, "What is the cue?")
        cf.mark_label(key, "event")
        cf.export(self.fig, self.base, "Simulated task.", dpi=80)
        words = svg_text(self.base)
        self.assertIn(label.get_text(), words)
        self.assertIn(key.get_text(), words)

    def test_restore_after_failed_save(self):
        label = self.fig.text(.12, .05, "The trial was simulated.")
        with patch.object(self.fig, "savefig", side_effect=OSError("write failed")):
            with self.assertRaises(OSError):
                cf.export(self.fig, self.base, label.get_text(), dpi=80)
        self.assertTrue(label.get_visible())
        self.assertFalse(self.base.with_suffix(".md").exists())

    def test_separate_captions_with_inline_references(self):
        path = self.base.with_suffix(".md")
        cf.write_captions(path, [("Figure 1", "## A Accuracy\nThe bars show means."),
                                 ("Figure S1", "（A）各点表示测量值。（B）横线表示均值。")])
        md = path.read_text("utf8")
        self.assertEqual(md.count("## "), 2)
        self.assertIn("(A) Accuracy The bars show means.", md)
        self.assertIn("（B）横线表示均值。", md)
        for invalid in [[], [("1", "One."), ("1", "Two.")], [("B", "")]]:
            with self.assertRaises(ValueError):
                cf.write_captions(path, invalid)
            self.assertEqual(md, path.read_text("utf8"))

    @unittest.skipUnless(pdf, "Optional: PyMuPDF for PDF assembly")
    def test_book_detects_lost_added_and_reordered_text(self):
        root = self.base.parent
        paths = [root / "first.pdf", root / "second.pdf"]
        for p, s in zip(paths, ["Treatment  n = 40", "Control  n = 38"]):
            with pdf.open() as one:
                one.new_page().insert_text((70, 120), s)
                one.save(p)
        md = cf.write_captions(root / "captions.md", {"Fig 1": "First arm.", "Fig 2": "Other arm."})
        for kind in ("ok", "reordered", "extra", "missing"):
            book = root / (kind + ".pdf")
            with pdf.open() as out:
                for i, path in enumerate(reversed(paths) if kind == "reordered" else paths):
                    with pdf.open(path) as one:
                        if kind == "missing" and i == 1:
                            out.new_page().insert_text((70, 120), "Control")
                        else:
                            out.insert_pdf(one)
                if kind == "extra":
                    out[0].insert_text((70, 260), "First arm.")
                out.save(book)
            if kind == "ok":
                self.assertEqual(cf.check_book(book, pages=paths, captions=md), ["Fig 1", "Fig 2"])
            else:
                with self.assertRaisesRegex(ValueError, "Page"):
                    cf.check_book(book, pages=paths, captions=md)


if __name__ == "__main__":
    unittest.main()
