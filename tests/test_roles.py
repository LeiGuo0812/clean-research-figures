"""Regression tests for group meaning, display contrast and stable plot keys.

Run python -B tests/test_roles.py. Set CLEANFIG_MODULE to the installed
skill's scripts directory to exercise that copy instead of the working tree.
"""
from dataclasses import replace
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
# Reviewed reference and focus values. These must hold even for a darker focus.
REVIEWED = {
    "D": ("#4575B4", "#D73027"),
    "H": ("#606798", "#B83C72"),
    "B2": ("#00A087", "#E64B35"),
    "B5": ("#0073C2", "#EFC000"),
    "B7": ("#00B0F0", "#B10DA1"),
    "B11": ("#191970", "#FF69B4"),
}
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

    def assert_pair(self, ref, active, palette=None):
        self.assertEqual(ref.role, "reference")
        self.assertEqual(active.role, "focus")
        if palette is not None:
            self.assertEqual((ref.color.upper(), active.color.upper()), REVIEWED[palette])
            self.assertEqual((ref.marker, ref.linestyle), ("o", "--"))
            self.assertEqual((active.marker, active.linestyle), ("s", "-"))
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
            "contrast": "#4575b4 #d73027 #555555 #1b9587 #c47e0b #8856a7".split(),
            "soft": "#606798 #b83c72 #318980 #9165ab #c38346 #495673".split(),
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
                self.assertEqual(t.div.name, "RdBu_r_light")
                for position in (0., .25, .5, .75, 1.):
                    source = mpl.colormaps["RdBu_r"](position)
                    if cf.lightness(source) >= 52:
                        self.assertEqual(t.div(position), source)
                    else:
                        self.assertGreater(cf.lightness(t.div(position)), cf.lightness(source))

    def test_archived_category_swatches(self):
        # Independent snapshots of the original 01–12 tasks and P/B color cards.
        original = {
            "D": "#4575B4 #D73027 #555555 #1B9587 #C47E0B #8856A7",
            "H": "#606798 #B83C72 #318980 #9165AB #C38346 #495673",
            "B2": "#00A087 #E64B35 #3C5488 #4DBBD5 #F39B7F #8491B4",
            "B5": "#0073C2 #EFC000 #CD534C #7AA6DC #003C67 #868686",
            "B7": "#00B0F0 #B10DA1 #FFC000 #00B050 #F8A19F #C00000",
            "B11": "#191970 #FF69B4 #FFD700 #1E90FF #9ACD32 #FF8C00",
            "A": "#0072B2 #D55E00 #009E73 #925B90 #8C6108 #568696",
            "P1": "#28648C #C64E43 #626B80 #278476 #9160A1 #AE741F",
            "P2": "#107A78 #AE386F #60659B #AC6B28 #4472A0 #676D75",
            "P3": "#694D99 #BA5A18 #5B6974 #278378 #A03766 #3977AA",
            "P4": "#145D65 #A37109 #C64F60 #4574AE #8361A0 #617160",
            "P5": "#293F71 #1983A1 #A67212 #BA4953 #277865 #805490",
            "P6": "#1B9E77 #D95F02 #7570B3 #E7298A #66A61E #E6AB02",
            "B1": "#43B9F9 #FF7D7D #1FBF82 #A983F2 #FFB55C #262C6B",
            "B3": "#75659D #DF9DB8 #97C9D3 #E3964E #3F8DC1 #4FA65B",
            "B4": "#54B0E4 #F781BF #8DD3C7 #BC9DCC #FB9A99 #B2DF8A",
            "B6": "#00BF7D #C680FC #00B0F6 #F8766D #E3964E #75659D",
            "B8": "#AEC7E8 #FFBB78 #98DF8A #C5B0D5 #FF9896 #9EDAE5",
            "B9": "#565DFD #FE664D #10686F #4FA9FF #FB34CD #66C102",
            "B10": "#54278F #FE9929 #7BCCC4 #E7298A #B8E186 #B3CDE3",
            "B12": "#455A99 #5CCCCC #CCB05C #3DCC7C #2E8599 #179968",
        }
        for code, colors in original.items():
            self.assertEqual([c.upper() for c in cf.style(code).c], colors.split(), code)

    def test_roles_permute_source_swatches_without_recoloring(self):
        for code in (*PREFERRED, "neuro", *cf.palettes(), *cf.bio_palettes()):
            with self.subTest(code=code):
                theme = cf.style(code)
                pair = cf.group_styles(theme, ["Control", "Intervention"])
                self.assertCountEqual([s.color for s in pair.values()], theme.c[:2])
                names = list("ABCDEF")
                for k in range(6):
                    styles = cf.group_styles(theme, names, reference="A", focus=names[1:1+k])
                    self.assertCountEqual([s.color for s in styles.values()], theme.c)
                    for s in styles.values():
                        self.assertIn(s.edge, (s.color, "#000000"))
                        self.assertIn(s.label_color, (s.color, "#000000"))

    def test_warmth_survives_reversed_swatches_and_neural_context(self):
        for code in PREFERRED:
            for neural in (False, True):
                t = cf.style(code, neural_maps=neural)
                reversed_pair = replace(t, c=t.c[:2][::-1] + t.c[2:])
                for theme in (t, reversed_pair):
                    labels = ["Intervention", "Control"]
                    pair = cf.group_styles(theme, labels, reference="Control", focus="Intervention")
                    self.assert_pair(pair["Control"], pair["Intervention"], code)
                    for kwargs in ({"focus": "Intervention"}, {"reference": "Control"}):
                        one = cf.group_styles(theme, labels, **kwargs)
                        self.assertEqual([one[g].color for g in labels], [pair[g].color for g in labels])
                    self.assertEqual(t.c[:2], reversed_pair.c[:2][::-1])

    def test_all_bundled_pairs_preserve_the_warm_and_cool_assignments(self):
        for code in ("D", "H", "A", *cf.palettes(), *cf.bio_palettes()):
            t = cf.style(code)
            pair = cf.group_styles(t, ["干预组", "对照组"])
            self.assertEqual((pair["对照组"].color, pair["干预组"].color), t.c[:2], code)
            self.assertEqual(cf.group_styles(t, ["干预组", "对照组"], focus=[])["干预组"].role, "other")

    def test_project_binding_takes_precedence(self):
        t = cf.style("D")
        fixed = {"Control": "#D73027", "Intervention": "#4575B4"}
        for order in permutations(fixed):
            styles = cf.group_styles(t, list(order), color_map=fixed)
            self.assertEqual({n: v.color.upper() for n, v in styles.items()}, fixed)
            self.assertEqual(styles["Intervention"].role, "focus")
        for bad in [{}, {"Control": t.c[0]}, {n: t.c[0] for n in fixed},
                    {**fixed, "Control": "#2E4E79"}]:
            with self.assertRaises(ValueError):
                cf.group_styles(t, list(fixed), color_map=bad)
        self.assertEqual(cf.style("A").c, cf.style("neuro").c)
        self.assertEqual(cf.style("A").seq.name, "Blues_light")

    def test_task_zero_is_independent(self):
        self.assertEqual(list(cf.blind_eeg_colors("H").values()),
                         ["#7884B4", "#A13D69", "#B4C0E4", "#F0C0CC", .61])
        self.assertEqual(list(cf.blind_eeg_colors("D").values()),
                         ["#4575B4", "#D73027", "#4575B4", "#D73027", .23])
        self.assertEqual(cf.style("H").c[:2], ("#606798", "#b83c72"))

    def test_explicit_roles_for_intervention_and_sham(self):
        for code in PREFERRED:
            theme = cf.style(code)
            for groups in permutations(("Intervention", "Sham")):
                with self.subTest(palette=code, order=groups):
                    roles = cf.group_styles(theme, groups, reference="Sham", focus="Intervention")
                    self.assert_pair(roles["Sham"], roles["Intervention"], code)
                    partial = cf.group_styles(theme, groups, focus="Intervention")
                    self.assertEqual(partial["Sham"].color, roles["Sham"].color)
                    self.assertEqual((partial["Sham"].role, partial["Sham"].linestyle),
                                     ("other", "-."))

    def test_third_swatch_depends_on_roles_and_focus_order_is_stable(self):
        for code, peer, extra in (("B7", "#FFC000", "#00B050"),
                                  ("B11", "#FFD700", "#1E90FF")):
            t = cf.style(code)
            groups = ["C", "B", "A"]
            self.assertEqual(cf.group_styles(t, groups, focus=[])["C"].color, peer)
            one = cf.group_styles(t, groups, reference="A", focus="B")
            self.assertEqual(one["C"].color, extra)
            first = cf.group_styles(t, groups, reference="A", focus=["C", "B"])
            second = cf.group_styles(t, groups, reference="A", focus=["B", "C"])
            self.assertEqual(first, second)
            self.assert_pair(first["A"], first["B"], code)

    def test_known_pairs_in_both_directions(self):
        for k in PREFERRED:
            t = cf.style(k)
            for ref, active in PAIRS:
                with self.subTest(palette=k, reference=ref, focus=active):
                    a = cf.group_styles(t, [ref, active])
                    b = cf.group_styles(t, [active, ref])
                    self.assertEqual(set(a), {ref, active})
                    self.assert_pair(a[ref], a[active], k)
                    self.assertEqual(signature(a), signature(b))

    def test_bilingual_labels_and_sample_sizes(self):
        for k in PREFERRED:
            t=cf.style(k)
            for names in [("患者组 Patients", "健康对照 Healthy controls"),
                          ("患者组 (n = 3)", "健康对照（n＝3）"),
                          ("Patients / 患者组\n(n=39)", "健康对照 (HC) [N=41]"),
                          ("靶刺激 (Target)", "标准刺激（Standard）")]:
                pair=cf.group_styles(t,names)
                self.assert_pair(pair[names[1]],pair[names[0]], k)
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
                self.assert_pair(styles["Patients"], styles["Healthy controls"], k)

    def test_anonymous_codes_need_study_metadata(self):
        for k in PREFERRED:
            with self.subTest(palette=k):
                t = cf.style(k)
                for labels in (["A", "B", "C"], ["Patients", "Intervention"]):
                    mapped = cf.group_styles(t, labels)
                    self.assertEqual(set(mapped), set(labels))
                    self.assertEqual({v.role for v in mapped.values()}, {"other"})
                mapped = cf.group_styles(t, ["A", "B", "C"], focus="A", reference="C")
                self.assert_pair(mapped["C"], mapped["A"], k)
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
                    self.assert_pair(s[labels[0]], s[labels[1]], k)
                    self.assert_pair(s[labels[0]], s[labels[2]])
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

    def test_followup_lines_bands_labels_and_legends(self):
        import runpy

        original_path = sys.path.copy()
        try:
            study = runpy.run_path(str(ROOT / "examples" / "study.py"))
        finally:
            sys.path[:] = original_path
        data, _ = study["simulate"]()
        for code, (cool, warm) in REVIEWED.items():
            theme = cf.style(code)
            styles = cf.group_styles(theme, ["Control", "Intervention"],
                                     reference="Control", focus="Intervention")
            fig, ax = plt.subplots()
            try:
                study["traces"](ax, study["WEEKS"], data, styles, markers=True)
                legend = ax.legend()
                for i, (name, color) in enumerate([("Intervention", warm), ("Control", cool)]):
                    self.assertEqual(ax.lines[i].get_label(), name)
                    self.assertEqual(to_rgba(ax.lines[i].get_color()), to_rgba(color))
                    self.assertEqual(tuple(ax.collections[i].get_facecolor()[0]), to_rgba(color, .18))
                    self.assertEqual(legend.get_texts()[i].get_text(), name)
                    self.assertEqual(to_rgba(legend.get_lines()[i].get_color()), to_rgba(color))
                    self.assertEqual(ax.texts[i].get_text(), ("8.4", "2.3")[i])
                    self.assertEqual(to_rgba(ax.texts[i].get_color()), to_rgba(cf.label_ink(color)))
            finally:
                plt.close(fig)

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
                    reference, focus = REVIEWED[k]
                    self.assertEqual(left["Active"][0], to_rgba(focus))
                    self.assertEqual(left["Sham"][0], to_rgba(reference))
                    for ax in axes:
                        key = ax.get_legend()
                        self.assertEqual({txt.get_text(): to_rgba(line.get_color()) for txt, line
                                          in zip(key.get_texts(), key.get_lines())},
                                         {name: record[0] for name, record in left.items()})
                finally:
                    plt.close(fig)


if __name__ == "__main__":
    unittest.main(verbosity=2)
