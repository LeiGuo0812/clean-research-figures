"""Regression tests for group meaning, display contrast and stable plot keys.

Run python -B tests/test_roles.py. Set CLEANFIG_MODULE to the installed
skill's scripts directory to exercise that copy instead of the working tree.
"""
from dataclasses import replace
from itertools import permutations
import json
import hashlib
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

MULTI_B = ("B5", "B7", "B11")
PREFERRED = ("D", "H", "B2") + MULTI_B
CHOSEN = (
    "CR01", "CR02", "CR03", "CR04", "CR05", "CR06", "CR07", "CR08", "CR10", "CR12",
    "CR14", "CR16", "CR22", "CR24", "CR27", "CR28", "CR29", "CR30", "CR34", "CR35",
) + MULTI_B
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
        self.assertEqual(cf.style().name, "B5")
        self.assertEqual(tuple(cf.palettes()), CHOSEN)
        self.assertEqual(tuple(cf.bio_palettes()), MULTI_B)
        self.assertEqual(tuple(cf.coloristr_palettes()), CHOSEN[:-3])
        self.assertEqual(cf.CATEGORICAL_PALETTES, CHOSEN)
        self.assertEqual(cf.palette_codes("g"), CHOSEN)

    def test_binary_default_and_review_order(self):
        codes = PREFERRED + CHOSEN[:-3]
        self.assertEqual(cf.BINARY_PALETTES, codes)
        self.assertEqual(tuple(cf.binary_palettes()), codes)
        self.assertEqual(cf.style(n_groups=2).name, "D")
        for code in codes:
            theme = cf.style(code.lower(), n_groups=2)
            self.assertEqual(cf.style(cf.binary_palettes()[code]["name"]).name, code)
            groups = ["对照组", "干预组"]
            keys = cf.group_styles(theme, groups)
            self.assertEqual(keys, cf.group_styles(theme, groups[::-1]))
            self.assertTrue(all(key.color in theme.c for key in keys.values()))
            if code in REVIEWED:
                self.assert_pair(keys[groups[0]], keys[groups[1]], code)
        for base in (cf.style(), cf.style(n_groups=2)):
            for names in (["A", "B"], ["B", "A"]):
                self.assertEqual(cf.group_styles(base, names), cf.group_styles(cf.style("D"), names))
        pinned = {"Control": "#EFC000", "Intervention": "#0073C2"}
        bound = cf.group_styles(cf.style(), list(pinned), color_map=pinned)
        self.assertEqual({k: v.color for k, v in bound.items()}, pinned)

    def test_binary_only_choices_never_expand_to_other_scenes(self):
        for code in PREFERRED[:3]:
            self.assertEqual(tuple(cf.style(code).c), REVIEWED[code])
            self.assertNotIn(code, cf.palettes())
            self.assertNotIn(code, cf.neuro_category_palettes())
            with self.assertRaises(ValueError):
                cf.style(code, theme_scales=True)
            for n in (1, 3):
                with self.assertRaises(ValueError):
                    cf.style(code, n_groups=n)
                with self.assertRaises(ValueError):
                    cf.group_styles(cf.style(code), list("ABC"[:n]))
        self.assertEqual(cf.select_categorical(2, neural=True), "CR01")

    def test_auto_groups_use_first_fitting_coloristr_palette(self):
        theme = cf.style()
        for n in range(1, 16):
            with self.subTest(n=n):
                code = "B5" if n == 1 else "D" if n == 2 else "CR01" if n <= 7 else "CR12" if n <= 10 else "CR28"
                names = [f"G{i:02d}" for i in range(n)]
                self.assertEqual(cf.select_categorical(n), code)
                self.assertEqual(cf.style(n_groups=n).name, code)
                explicit = cf.style(code)
                expected = cf.group_styles(explicit, names)
                self.assertEqual(cf.group_styles(theme, names[::-1]), expected)
                if n >= 3:
                    roles = dict(reference=names[0], focus=names[1:3])
                    self.assertEqual(cf.group_styles(theme, names, **roles),
                                     cf.group_styles(explicit, names, **roles))
        self.assertEqual(theme.name, "B5")
        pair = cf.group_styles(theme, ["Intervention", "Control"])
        self.assert_pair(pair["Control"], pair["Intervention"], "D")

    def test_auto_selection_respects_fixed_keys_and_explicit_themes(self):
        theme = cf.style()
        names = ["A", "B", "C"]
        fixed = dict(zip(names, reversed(theme.c[:3])))
        styles = cf.group_styles(theme, names, color_map=fixed)
        self.assertEqual({k: v.color for k, v in styles.items()}, fixed)
        for explicit in (cf.style("B5"), cf.style("jco-sun"), cf.style("B5", n_groups=3)):
            assigned = cf.group_styles(explicit, names)
            self.assertEqual(tuple(s.color for s in assigned.values()), theme.c[:3])
        with self.assertRaises(ValueError):
            cf.style("B5", n_groups=7)
        for n in (0, -1, True, 2.5, "7", 16, 400):
            with self.subTest(n=n), self.assertRaises(ValueError):
                cf.select_categorical(n)
            with self.subTest(n=n), self.assertRaises(ValueError):
                cf.style(n_groups=n)
        with self.assertRaises(ValueError):
            cf.group_styles(theme, [f"G{i}" for i in range(16)])

    def test_only_selected_codes_and_full_names(self):
        for code, item in cf.palettes().items():
            self.assertEqual(cf.style(code.lower()).name, code)
            self.assertEqual(cf.style(item["name"]).name, code)
            self.assertEqual(tuple(cf.style(code).c), tuple(item["colors"]))
        retired = ["A", "neuro", "K17", "K19",
                   "nature.breeze_light", "nature.vivid_light", "loyel.fc",
                   "cell.dopamine"]
        retired += [f"CR{i:02d}" for i in range(1, 36) if f"CR{i:02d}" not in CHOSEN]
        retired += [f"P{i}" for i in range(1, 7)]
        retired += [f"B{i}" for i in range(1, 13) if f"B{i}" not in PREFERRED]
        for code in retired:
            with self.subTest(code=code), self.assertRaises(ValueError):
                cf.style(code)
        self.assertFalse(hasattr(cf, "blind_eeg_colors"))

    def test_original_palettes_and_signed_fields(self):
        for k,item in cf.palettes().items():
            colors = item["colors"]
            with self.subTest(palette=k):
                t = cf.style(k, neural_maps=True)
                self.assertEqual(tuple(t.c), tuple(colors))
                cf.group_styles(t, ["Target", "Standard"])
                self.assertEqual(tuple(t.c), tuple(colors))
                self.assertEqual(cf.style(k).c, t.c)
                self.assertEqual(t.div.name, "RdBu_r_light")
                self.assertEqual(t.seq.name, "G04")
                for position in (0., .25, .5, .75, 1.):
                    source = mpl.colormaps["RdBu_r"](position)
                    if cf.lightness(source) >= 52:
                        self.assertEqual(t.div(position), source)
                    else:
                        self.assertGreater(cf.lightness(t.div(position)), cf.lightness(source))

    def test_small_text_advice_preserves_eight_digit_hex(self):
        for code in ("CR34", "CR35", "B5"):
            theme = cf.style(code)
            fig = plt.figure()
            try:
                labels = [fig.text(.1, .2, str(i), color=c, fontsize=8, alpha=.8)
                          for i, c in enumerate(theme.c)]
                expected = [(label, "#000000") for label, c in zip(labels, theme.c)
                            if 1.05 / (.05 + luminance(c)) < 4.5]
                self.assertTrue(expected)
                self.assertEqual(cf.group_text(fig, theme), expected)
                self.assertEqual(tuple(t.get_color() for t in labels), theme.c)
                self.assertTrue(all(t.get_alpha() == .8 for t in labels))
            finally:
                plt.close(fig)

    def test_approved_snapshot(self):
        # Ordered source colors from the round-six catalog, including all alpha bytes.
        snapshot = {k: {"name": v["name"], "colors": v["colors"]}
                    for k,v in cf.palettes().items()}
        raw = json.dumps(snapshot, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "1df806a6c5dd9cf2060d61ee592c903bca70eef05320fac088007ace44c061c5")
        all_colors = [c for item in snapshot.values() for c in item["colors"]]
        self.assertEqual((len(all_colors), sum(len(c)==9 for c in all_colors)), (155, 20))

    def test_four_group_review_snapshot(self):
        # Actual four-group samples in the round-six gallery's discrete_check.json.
        samples = {}
        names = ["A", "B", "C", "D"]
        for code in CHOSEN:
            styles = cf.group_styles(cf.style(code), names, focus=[])
            samples[code] = [styles[name].color for name in names]
        raw = json.dumps(samples, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "d88aa8525e882c4e8bb81c4411aeef854292e48ae485b4d08923a2f7c957e834")

    def test_sampled_peer_inks_match_review_at_all_capacities(self):
        for code in CHOSEN:
            t = cf.style(code)
            m = len(t.c)
            for n in range(1, m+1):
                names = [f"G{i:02d}" for i in range(n)]
                if code.startswith("CR"):
                    # R rounds one-based indices to even before indexing.
                    ix = [round(1+i*(m-1)/max(1,n-1))-1 for i in range(n)]
                    expected = tuple(t.c[i] for i in ix)
                    self.assertEqual(cf.coloristr_colors(code,n), expected)
                    self.assertEqual(cf.coloristr_colors(code,n,reverse=True), expected[::-1])
                else:
                    expected = t.c[:n]
                forward = cf.group_styles(t,names,focus=[])
                backward = cf.group_styles(t,names[::-1],focus=[])
                self.assertEqual(forward, backward)
                self.assertEqual(tuple(forward[g].color for g in names), expected)
                self.assertEqual(len({x.marker for x in forward.values()}), n)
                fixed = dict(zip(names, reversed(t.c)))
                assigned = cf.group_styles(t,names,focus=[],color_map=fixed)
                self.assertEqual({k:v.color for k,v in assigned.items()}, fixed)
            with self.assertRaises(ValueError):
                cf.group_styles(t,names+["overflow"],focus=[])

    def test_coloristr_capacity_and_order(self):
        self.assertEqual(cf.coloristr_colors("CR01",4),
                         ("#ff3b30","#ffcc00","#5ac8fa","#5856d6"))
        self.assertEqual(cf.coloristr_colors("akun.ukiyo",3),
                         ("#1F466F","#FEE6B5","#E86254"))
        self.assertEqual(cf.coloristr_colors("CR01",0), ())
        for n in (-1,8,3.2,True,"2"):
            with self.assertRaises(ValueError):
                cf.coloristr_colors("CR01", n)
        with self.assertRaises(ValueError):
            cf.coloristr_colors("CR15")
        with self.assertRaises(ValueError):
            cf.style("CR01",theme_scales=True)

    def test_roles_permute_source_swatches_without_recoloring(self):
        for code in CHOSEN:
            with self.subTest(code=code):
                theme = cf.style(code)
                pair = cf.group_styles(theme, ["Control", "Intervention"])
                self.assertCountEqual([s.color for s in pair.values()], theme.c[:2])
                names = [f"G{i:02d}" for i in range(len(theme.c))]
                for k in range(len(names)):
                    styles = cf.group_styles(theme, names, reference=names[0], focus=names[1:1+k])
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
        for code in CHOSEN:
            t = cf.style(code)
            pair = cf.group_styles(t, ["干预组", "对照组"])
            cool, warm = pair["对照组"].color, pair["干预组"].color
            self.assertCountEqual([cool, warm], t.c[:2])
            self.assertLessEqual(cf._relative_warmth(cool), cf._relative_warmth(warm))
            if code in PREFERRED:
                self.assertEqual((cool, warm), t.c[:2])
            self.assertEqual(cf.group_styles(t, ["干预组", "对照组"], focus=[])["干预组"].role, "other")

    def test_project_binding_takes_precedence(self):
        t = cf.style("B5")
        fixed = {"Control": "#EFC000", "Intervention": "#0073C2"}
        for order in permutations(fixed):
            styles = cf.group_styles(t, list(order), color_map=fixed)
            self.assertEqual({n: v.color.upper() for n, v in styles.items()}, fixed)
            self.assertEqual(styles["Intervention"].role, "focus")
        for bad in [{}, {"Control": t.c[0]}, {n: t.c[0] for n in fixed},
                    {**fixed, "Control": "#2E4E79"}]:
            with self.assertRaises(ValueError):
                cf.group_styles(t, list(fixed), color_map=bad)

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
        for k in MULTI_B:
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
        for k in MULTI_B:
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
