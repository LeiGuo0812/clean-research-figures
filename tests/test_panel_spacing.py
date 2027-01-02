"""Advisory gutter checks on a staggered grid with a full-width table."""
import os
from pathlib import Path
import sys
import tempfile
import unittest

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(os.environ.get("CLEANFIG_MODULE", ROOT/"skills/clean-research-figures/scripts")))
import audit_output
import cleanfig as cf

try:
    import pymupdf as pdf
except ImportError:
    pdf = None


def sheet(dividers):
    fig = plt.figure(figsize=(7.2, 8))
    for char, x, y in zip("ABCDEF", [.02, .71, .02, .52, .02, .02],
                         [.98, .98, .68, .68, .40, .16]):
        cf.panel(fig, char, x, y)
    for x, y, width in [(.08, .76, .55), (.78, .76, .18), (.08, .48, .39), (.58, .48, .38)]:
        ax = fig.add_axes([x, y, width, .15])
        ax.errorbar([0, 1], [.55, .32], yerr=.1, capsize=3)
        ax.axhline(.5, ls="--", color="#DCE2E6")
        ax.set(xticks=[], yticks=[])
    # Preserve the full-width table rule and the threshold inside the last panel.
    fig.text(.10, .38, "Group")
    fig.text(.52, .38, "Effect [95% CI]")
    fig.text(.10, .28, "Control")
    fig.text(.52, .28, "0.4 [0.2, 0.6]")
    fig.add_artist(Line2D([.02, .98], [.35]*2, transform=fig.transFigure, color="#DCE2E6"))
    forest = fig.add_axes([.16, .03, .33, .10])
    forest.axvline(.05, ls="--", color="#DCE2E6")
    forest.scatter([.03, .15], [0, 1])
    forest.set(xticks=[], yticks=[])
    if dividers:
        fig.add_artist(Line2D([.69]*2, [.72, .99], transform=fig.transFigure, color="#DCE2E6"))
        for y in (.71, .43, .19):
            fig.add_artist(Line2D([.02, .98], [y]*2, transform=fig.transFigure, color="#DCE2E6"))
    return fig


def rules(fig):
    return [q for q in cf.layout_report(fig)["issues"] if q["kind"] == "panel-divider"]


class PanelSpacingTests(unittest.TestCase):
    def setUp(self):
        ctx = mpl.rc_context()
        ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        self.addCleanup(plt.close, "all")
        cf.style()

    def test_decorations_only_and_non_destructive_export(self):
        fig = sheet(True)
        before = list(fig.artists)
        issues = rules(fig)
        self.assertEqual(len(issues), 4)
        self.assertTrue(cf.layout_report(fig)["ok"])
        self.assertEqual(sum(i["bounds_pt"][0] == i["bounds_pt"][2] for i in issues), 1)
        with tempfile.TemporaryDirectory() as tmp, self.assertWarnsRegex(UserWarning, "panel-divider"):
            cf.export(fig, Path(tmp)/"test", "Simulated data.", dpi=90)
            self.assertTrue((Path(tmp)/"test.svg").exists())
        self.assertEqual(list(fig.artists), before)
        self.assertTrue(all(a.get_visible() for a in before))
        self.assertEqual(rules(sheet(False)), [])

    def test_unnumbered_axes_hidden_rules_and_figure_overlays(self):
        for shapes in ((1, 2), (2, 1)):
            fig, axs = plt.subplots(*shapes)
            for ax in axs:
                ax.axvline(.45)
                ax.axhline(.4)
                ax.set(xticks=[], yticks=[])
            if shapes == (1, 2):
                bar = Rectangle((.51, .09), .001, .8, transform=fig.transFigure, fc="black")
            else:
                bar = Line2D([.09, .92], [.49]*2, transform=fig.transFigure, ls="--")
            fig.add_artist(bar)
            self.assertEqual(len(rules(fig)), 1)
            bar.set_visible(False)
            self.assertFalse(rules(fig))
            bar.set_visible(True)
            bar.set_alpha(0)
            self.assertFalse(rules(fig))

    def test_wide_gutter_and_floating_reference_line(self):
        fig = plt.figure(figsize=(8, 3))
        for x, name in [(.05, "A"), (.65, "B")]:
            cf.panel(fig, name, x, .97)
            ax = fig.add_axes([x+.05, .14, .25, .65])
            ax.set(xticks=[], yticks=[])
        fig.lines.append(Line2D([.5, .5], [.1, .96], transform=fig.transFigure))
        # A reference drawn on the figure layer but crossing the first plot.
        fig.add_artist(Line2D([.2, .2], [.14, .79], transform=fig.transFigure))
        self.assertEqual(len(rules(fig)), 1)
        self.assertAlmostEqual(rules(fig)[0]["bounds_pt"][0], 288.)

    def test_no_flag_for_one_plot_or_legend_strokes(self):
        fig, ax = plt.subplots()
        ax.axvline(.3)
        ax.axhline(.6)
        cf.panel(fig, "A", .01, .99)
        fig.add_artist(Line2D([.4, .6], [.8]*2, transform=fig.transFigure))
        self.assertEqual(rules(fig), [])
        fig = sheet(False)
        fig.add_artist(Line2D([.67, .69], [.95]*2, transform=fig.transFigure))
        self.assertEqual(rules(fig), [])

    @unittest.skipUnless(pdf, "optional PyMuPDF")
    def test_mixed_row_axis_with_ticks_is_not_a_panel_divider(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = pdf.open()
            p = page.new_page(width=400, height=400)
            p.insert_text((220, 32), "F", fontsize=12)
            p.insert_text((310, 206), "H", fontsize=12)
            p.draw_rect((200, 60, 350, 180), color=None, fill=(1, 1, 1))
            p.draw_line((200, 180), (350, 180))
            for x in (200, 250, 300, 350):
                p.draw_line((x, 180), (x, 183))
            p.draw_line((192, 191), (366, 191))
            path = Path(tmp)/"staggered.pdf"
            page.save(path)
            page.close()
            issues = audit_output.audit(path)["pages"][0]["issues"]
            self.assertEqual(issues["panel-divider"]["count"], 1)
            self.assertEqual(issues["panel-divider"]["examples_pt"][0][1], 191)

    @unittest.skipUnless(pdf, "optional PyMuPDF")
    def test_finished_pdf_scans_each_page_without_touching_the_file(self):
        from matplotlib.backends.backend_pdf import PdfPages
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"assembled.pdf"
            with PdfPages(path) as dest:
                for dividers in (False, True):
                    dest.savefig(sheet(dividers))
            original = path.read_bytes()
            result = audit_output.audit(path)
            self.assertEqual(result["status"], "review")
            clean, ruled = result["pages"]
            self.assertNotIn("panel-divider", clean["issues"])
            self.assertEqual(ruled["issues"]["panel-divider"]["count"], 4)
            self.assertEqual(path.read_bytes(), original)
