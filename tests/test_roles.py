"""Regression tests for group meaning, display contrast and stable plot keys.

Run python -B tests/test_roles.py. Set CLEANFIG_MODULE to the installed
skill's scripts directory to exercise that copy instead of the working tree.
"""
from itertools import permutations
import json
import os
from pathlib import Path
import sys
import unittest

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(os.environ.get("CLEANFIG_MODULE", ROOT / "skills/clean-research-figures/scripts"))
sys.path.insert(0, str(SCRIPTS))
import cleanfig as cf

PREFERRED = ("D", "H", "B2", "B5", "B7", "B11")
ALIASES = {"D": "contrast", "H": "soft"}
PAIRS = (("Control", "Intervention"), ("Healthy controls", "Patients"),
         ("Sham", "Active"), ("Standard", "Target"),
         ("对照组", "干预组"), ("健康对照", "患者组"))


def luminance(color):
    """Relative luminance of the visible sRGB color against white."""
    r, g, b, alpha = to_rgba(color)
    rgb = [alpha * x + (1 - alpha) for x in (r, g, b)]
    linear = [x / 12.92 if x <= 0.04045 else ((x + .055) / 1.055) ** 2.4
              for x in rgb]
    return sum(x * weight for x, weight in zip(linear, (.2126, .7152, .0722)))


def signature(styles):
    return {name: (s.role, to_rgba(s.color), s.marker, s.linestyle,
                   to_rgba(s.edge), to_rgba(s.label_color))
            for name, s in styles.items()}


class GroupRoles(unittest.TestCase):
    def setUp(self):
        context = mpl.rc_context()
        context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)

    def assert_pair(self, ref, active):
        self.assertEqual(ref.role, "reference")
        self.assertEqual(active.role, "focus")
        self.assertGreater(luminance(active.color), luminance(ref.color))
        self.assertNotEqual((ref.marker, ref.linestyle), (active.marker, active.linestyle))
        for entry in (ref, active):
            self.assertGreaterEqual(1.05 / (.05 + luminance(entry.label_color)), 4.5)

    def test_default_and_preferred(self):
        self.assertEqual(tuple(cf.PREFERRED_PALETTES), PREFERRED)
        self.assertEqual(cf.style().name, "contrast")
        self.assertEqual(cf.style().c, cf.style("D").c)
        for code in PREFERRED:
            self.assertEqual(cf.style(code).name, ALIASES.get(code, code))

    def test_blind_selection_aliases(self):
        groups = ["Control", "Intervention"]
        for code, name in ALIASES.items():
            for neural in (False, True):
                original = cf.style(name, neural_maps=neural)
                expected = cf.group_styles(original, groups)
                for alias in (code, code.lower()):
                    with self.subTest(alias=alias, neural_maps=neural):
                        t = cf.style(alias, neural_maps=neural)
                        self.assertEqual(t.name, name)
                        self.assertEqual(t.c, original.c)
                        self.assertEqual(cf.group_styles(t, groups), expected)
                        for position in (0., .25, .5, .75, 1.):
                            self.assertEqual(t.div(position), original.div(position))
                            self.assertEqual(t.seq(position), original.seq(position))

    def test_original_palettes_and_signed_fields(self):
        # Original category order is independent of a particular contrast.
        originals = {
            "contrast": "#4575b4 #d73027 #555555 #1b9587 #b07812 #8856a7".split(),
            "soft": "#606798 #b83c72 #318980 #9165ab #ac702b #495673".split(),
            "neuro": "#0072b2 #d55e00 #009e73 #925b90 #8c6108 #568696".split(),
        }
        for filename in ("palettes.json", "bio_palettes.json"):
            for code, entry in json.loads((SCRIPTS / filename).read_text("utf-8")).items():
                originals[code] = entry["colors"]
        for k, colors in originals.items():
            with self.subTest(palette=k):
                t = cf.style(k, neural_maps=True)
                self.assertEqual(tuple(t.c), tuple(colors))
                if k in PREFERRED or k in ALIASES.values():
                    cf.group_styles(t, ["Target", "Standard"])
                self.assertEqual(tuple(t.c), tuple(colors))
                self.assertEqual(cf.style(k).c, t.c)
                old = cf.style(k, neural_maps=True, theme_scales=True)
                self.assertEqual(t.c, old.c)
                self.assertEqual(t.div.name, "RdBu_r_light")
                self.assertEqual(old.div.name, "RdBu_r")
                for position in (0., .25, .5, .75, 1.):
                    self.assertEqual(old.div(position), mpl.colormaps["RdBu_r"](position))
                    if cf.lightness(old.div(position)) >= 52:
                        self.assertEqual(t.div(position), old.div(position))
                    else:
                        self.assertGreater(cf.lightness(t.div(position)), cf.lightness(old.div(position)))

    def test_known_pairs_in_both_directions(self):
        for k in PREFERRED:
            t = cf.style(k)
            for ref, active in PAIRS:
                with self.subTest(palette=k, reference=ref, focus=active):
                    a = cf.group_styles(t, [ref, active])
                    b = cf.group_styles(t, [active, ref])
                    self.assertEqual(set(a), {ref, active})
                    self.assert_pair(a[ref], a[active])
                    self.assertEqual(signature(a), signature(b))

    def test_bilingual_labels_and_sample_sizes(self):
        for k in PREFERRED:
            t=cf.style(k)
            for names in [("患者组 Patients", "健康对照 Healthy controls"),
                          ("患者组 (n = 3)", "健康对照（n＝3）"),
                          ("Patients / 患者组\n(n=39)", "健康对照 (HC) [N=41]"),
                          ("靶刺激 (Target)", "标准刺激（Standard）")]:
                pair=cf.group_styles(t,names)
                self.assert_pair(pair[names[1]],pair[names[0]])
            for names in [("患者组 Controls", "健康对照"),
                          ("not patients","Healthy controls"),("Active control","Control")]:
                self.assertEqual({s.role for s in cf.group_styles(t,names).values()},{"other"})
            self.assertEqual({s.role for s in cf.group_styles(t,["患者组","健康对照"],focus=[]).values()},{"other"})

    def test_explicit_meaning_takes_priority(self):
        for k in PREFERRED:
            with self.subTest(palette=k):
                t = cf.style(k)
                styles = cf.group_styles(t, ["Patients", "Healthy controls"],
                                         reference="Patients", focus="Healthy controls")
                self.assert_pair(styles["Patients"], styles["Healthy controls"])

    def test_anonymous_codes_need_study_metadata(self):
        for k in PREFERRED:
            with self.subTest(palette=k):
                t = cf.style(k)
                for labels in (["A", "B", "C"], ["Patients", "Intervention"]):
                    mapped = cf.group_styles(t, labels)
                    self.assertEqual(set(mapped), set(labels))
                    self.assertEqual({v.role for v in mapped.values()}, {"other"})
                mapped = cf.group_styles(t, ["A", "B", "C"], focus="A", reference="C")
                self.assert_pair(mapped["C"], mapped["A"])
                self.assertEqual(mapped["B"].role, "other")

    def test_two_focus_groups_in_all_row_orders(self):
        labels = ["Standard care", "Dose 1", "Dose 2", "Registry"]
        for k in PREFERRED:
            t = cf.style(k)
            expected = None
            for order in permutations(labels):
                with self.subTest(palette=k, order=order):
                    s = cf.group_styles(t, list(order), reference=labels[0], focus=labels[1:3])
                    self.assertEqual(set(s), set(labels))
                    self.assertEqual(s["Registry"].role, "other")
                    for group in labels[1:3]:
                        self.assert_pair(s[labels[0]], s[group])
                    self.assertEqual(len({to_rgba(style.color) for style in s.values()}), 4)
                    if expected is None:
                        expected = signature(s)
                    self.assertEqual(signature(s), expected)

    def test_invalid_mappings(self):
        t = cf.style()
        cases = [(["A", "B", "A"], "A", "B"),
                 (["A", "B"], "missing", "B"),
                 (["A", "B"], "A", "missing"),
                 (["A", "B"], "A", "A"),
                 (["A", "B"], "A", ["B", "A"])]
        for labels, ref, active in cases:
            with self.subTest(labels=labels, reference=ref, focus=active):
                with self.assertRaises(ValueError):
                    cf.group_styles(t, labels, reference=ref, focus=active)

    def test_rendered_panels_with_opposite_drawing_order(self):
        for k in PREFERRED:
            with self.subTest(palette=k):
                t = cf.style(k)
                fig, axes = plt.subplots(1, 2, figsize=(6, 2.5))
                try:
                    for ax, names in zip(axes, (["Sham", "Active"], ["Active", "Sham"])):
                        styles = cf.group_styles(t, names)
                        for name in names:
                            style = styles[name]
                            # The focal curve is intentionally lower than the reference.
                            ax.plot([0, 1], [1, 0 if name == "Active" else 2], label=name,
                                    color=style.color, marker=style.marker,
                                    markeredgecolor=style.edge, linestyle=style.linestyle)
                        ax.legend()
                    cf.check(fig)
                    def artist_key(ax):
                        return {line.get_label(): (to_rgba(line.get_color()), line.get_marker(),
                                                   line.get_linestyle(), to_rgba(line.get_markeredgecolor()))
                                for line in ax.lines}
                    left, right = map(artist_key, axes)
                    self.assertEqual(left, right)
                    self.assertGreater(luminance(left["Active"][0]), luminance(left["Sham"][0]))
                    for ax in axes:
                        key = ax.get_legend()
                        self.assertEqual({txt.get_text(): to_rgba(line.get_color()) for txt, line
                                          in zip(key.get_texts(), key.get_lines())},
                                         {name: record[0] for name, record in left.items()})
                finally:
                    plt.close(fig)


if __name__ == "__main__":
    unittest.main(verbosity=2)
