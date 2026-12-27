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

    def test_standalone_numeric_summaries_move_and_reference_line_survives(self):
        notes = ["训练集 80 人，测试集 40 人", "虚线为 AUC = 0.50", "两组整体检验P = 0.031",
                 "交互 p < 0.01", "距随访中位数为 8 个月", "OR = 1 表示无关联",
                 "暴露量 每翻倍", "每增加 1 个标准差 · 调整差值", "Interaction P = 0.03"]
        artists = [self.fig.text(.14, .94, s, va="top", color="#631d7b", alpha=.72) for s in notes]
        line = self.ax.axhline(.5, ls="--")
        cf.export(self.fig, self.base, "（A）模拟结果。（B）另一次实验。", dpi=80)
        words = svg_text(self.base)
        a, b = self.base.with_suffix(".md").read_text("utf8").split("（B）")
        for item in artists:
            s = item.get_text()
            self.assertNotIn(s, words)
            self.assertIn(s, a)
            self.assertNotIn(s, b)
            self.assertTrue(item.get_visible())
            self.assertEqual((item.get_color(), item.get_alpha()), ("#631d7b", .72))
        self.assertTrue(line.get_visible())
        self.assertIn("stroke-dasharray", self.base.with_suffix(".svg").read_text("utf8"))

    def test_keep_readouts_in_columns_at_points_and_next_to_keys(self):
        header = self.fig.text(.15, .94, "每翻倍的 OR（对数坐标）", va="top")
        scale = self.fig.text(.58, .94, "q（对数轴，虚线为 0.05）", va="top")
        key = cf.mark_label(self.fig.text(.15, .82, "交互 P = 0.031"), "statistic")
        cell = self.ax.text(1.01, .4, "交互 P=.03", transform=self.ax.transAxes, size=7)
        point = self.ax.annotate("整体检验 P=.12", (.32, .69))
        cf.export(self.fig, self.base, "（A）模拟数据。", dpi=80)
        for t in (header, scale, key, cell, point):
            self.assertIn(t.get_text(), svg_text(self.base))

    def test_split_notes_go_to_their_panel_even_if_another_has_the_same_text(self):
        cf.panel(self.fig, "B", .53, .95)
        items = ["两次测量均达标", "48 人，56 段", "P = 0.04"]
        for s in items:
            cf.panel_note(self.fig.text(.64, .94, s), panel="b")
        auto = self.fig.text(.65, .91, "虚线为 0.50", va="top")
        cf.export(self.fig, self.base, "（A）48 人，56 段。（B）P = 0.041。（C）其他。", dpi=80)
        a, rest = self.base.with_suffix(".md").read_text("utf8").split("（B）")
        b, c = rest.split("（C）")
        self.assertIn(items[1], a)
        self.assertIn("P = 0.041", b)
        self.assertIn("P = 0.04 ", b)
        for s in items + [auto.get_text()]:
            self.assertNotIn(s, svg_text(self.base))
            self.assertIn(s, b)
            self.assertNotIn(s, c)

    def test_single_caption_and_distinct_numerical_tokens(self):
        original = "Interaction P = 0.04"
        tag = cf.panel_note(self.fig.text(.82, .85, original), "A")
        cf.export(self.fig, self.base, original, dpi=80)
        self.assertEqual(self.base.with_suffix(".md").read_text("utf8").strip(), original)
        cf.export(self.fig, self.base, "(A) Interaction P = 0.04e-3.", dpi=80)
        self.assertEqual(self.base.with_suffix(".md").read_text("utf8").count(original), 2)
        self.assertTrue(tag.get_visible())

    def test_latest_role_wins_and_does_not_affect_new_labels(self):
        t = self.fig.text(.18, .94, "Reference line marks 0.5", va="top")
        cf.panel_note(t, "A")
        cf.mark_label(t, "key")
        self.assertNotIn(t, dict(cf.text_issues(self.fig)))
        cf.panel_note(t, "A")
        self.assertIn(t, dict(cf.text_issues(self.fig)))
        t.set_text("n = 72")
        cf.export(self.fig, self.base, "(A) Simulated data.", dpi=80)
        self.assertIn(t.get_text(), svg_text(self.base))

    def test_protect_native_labels_letters_and_arrows(self):
        for t in [self.fig.texts[0], self.ax.xaxis.label, self.fig.supxlabel("Group"),
                  self.ax.annotate("p = .04", (.5, .5)), self.ax.set_title("Measure")]:
            with self.assertRaises(ValueError):
                cf.panel_note(t, "A")
        with self.assertRaises(ValueError):
            cf.panel_note(self.fig.text(.2, .15, "Trial"), "AX")

    def test_panel_note_restored_after_failed_save(self):
        t = cf.panel_note(self.fig.text(.12, .89, "40 participants"), "A")
        with patch.object(self.fig, "savefig", side_effect=OSError("write failed")):
            with self.assertRaises(OSError):
                cf.export(self.fig, self.base, "Simulated data.", dpi=80)
        self.assertTrue(t.get_visible())
        self.assertFalse(self.base.with_suffix(".md").exists())

    def test_do_not_absorb_mixed_readouts_into_panel_notes(self):
        mixed = self.fig.text(.15, .92, "Pz · 300–500 ms | Interaction P = .03")
        cf.export(self.fig, self.base, "(A) Synthetic data.", dpi=80)
        self.assertIn(mixed.get_text(), svg_text(self.base))

    def test_deduplication_respects_measure_names(self):
        for s in ("n = 42", "P = 0.04"):
            cf.panel_note(self.fig.text(.15, .92, s), "A")
        cf.export(self.fig, self.base, "(A) Mean = 42. AP = 0.04.", dpi=80)
        actual = self.base.with_suffix(".md").read_text("utf8")
        self.assertIn(" n = 42", actual)
        self.assertIn(" P = 0.04", actual)

    def test_inventory_includes_unflagged_short_values_and_tracks_changes(self):
        title = self.ax.set_title("Accuracy")
        n = self.fig.text(.87, .95, "42")
        effect = self.ax.text(.2, .8, "p = .03")
        hidden = self.fig.text(.5, .2, "Unused", visible=False)
        self.assertNotIn(n, dict(cf.text_issues(self.fig)))
        items = dict(cf.text_inventory(self.fig))
        self.assertEqual(items[self.fig.texts[0]], "panel")
        self.assertEqual(items[title], "title")
        self.assertEqual(items[n], "review")
        self.assertNotIn(hidden, items)
        cf.panel_note(n, "A")
        cf.mark_label(effect, "statistic")
        items = dict(cf.text_inventory(self.fig))
        self.assertEqual(items[n], "caption:A")
        self.assertEqual(items[effect], "label:statistic")
        effect.set_text("Other")
        self.assertEqual(dict(cf.text_inventory(self.fig))[effect], "review")

    def test_same_strings_different_targets_in_eight_panels(self):
        fig = plt.figure(figsize=(9, 8))
        self.addCleanup(plt.close, fig)
        pairs = ["n = 84", "Week 12", "OR = 1", "P < .01",
                 "300–500 ms", "MNI z = +12 mm", "2-back", "42 人"]
        for i, s in enumerate(pairs):
            x, y = .03 + .5 * (i % 2), .97 - .24 * (i // 2)
            letter = chr(65 + i)
            cf.panel(fig, letter, x, y)
            ax = fig.add_axes([x + .08, y - .17, .31, .13])
            ax.set_axis_off()
            ax.scatter([.1], [.5], transform=ax.transAxes)
            # A labeled mark in one panel, an independent summary in another.
            cf.mark_label(ax.text(.2, .5, s, transform=ax.transAxes), "measure")
            cf.panel_note(fig.text(x + .12, y, pairs[i - 1]), letter)
        caption = " ".join(f"({c}) Simulated." for c in "ABCDEFGH")
        cf.export(fig, self.base, caption, dpi=72)
        words = svg_text(self.base)
        md = self.base.with_suffix(".md").read_text("utf8")
        for i, s in enumerate(pairs):
            self.assertEqual(words.count(s), 1)
            self.assertIn(f"({chr(65 + i)}) Simulated. {pairs[i - 1]}", md)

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
