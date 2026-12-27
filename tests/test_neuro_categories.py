"""Freeze both the source order and the specific network colors seen at review."""

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(
    0, str(os.environ.get("CLEANFIG_MODULE", ROOT / "skills/clean-research-figures/scripts"))
)
import cleanfig as cf

RAW = {
    "K01": "64769F A97DB0 A7D8CB 9DA6C1 32B19D 73C9DB EC6D5C",
    "K17": "197EC0 179993 D2AF81 D5E3A1 FED43A C71F26 F37448 F38CB9",
    "K19": "5EBE81 B4DBAE 5FCCF2 F06696 BB5AA2 FEBD19 FEE124 F9C3CF",
    "K20": "073B4C 118AB2 06D6A0 FFD166 F78C6B EF476F",
    "K44": "568BC9 DEB34B D52928 D5868F 3C6BB3 84C347 66458C F47E20 A63994 78CAE5 7053A1 9F4123",
}
SLOTS = {
    "K01": [1, 2, 3, 4, 5, 6, 7],
    "K17": [1, 2, 3, 5, 6, 7, 8],
    "K19": [1, 2, 3, 4, 5, 6, 8],
    "K20": [1, 2, 3, 4, None, 5, 6],
    "K44": [1, 2, 3, 4, 6, 7, 10],
}
LABELS = [
    "Visual",
    "Somatomotor",
    "Dorsal Attention",
    "Salience / Ventral Attention",
    "Limbic",
    "Control",
    "Default",
]


class SelectedBrainColors(unittest.TestCase):
    def test_source_values_opacity_and_order(self):
        catalog = cf.neuro_category_palettes()
        self.assertEqual(list(catalog), list(RAW))
        for code, raw in RAW.items():
            self.assertEqual(catalog[code]["colors"], ["#" + c for c in raw.split()])
            self.assertEqual(catalog[code]["alpha"], None if code == "K44" else 1)
            self.assertEqual(catalog[code]["yeo7_indices"], SLOTS[code])
        catalog["K01"]["colors"][0] = "#AAAAAA"
        self.assertEqual(cf.neuro_category_palettes()["K01"]["colors"][0], "#64769F")

    def test_network_assignments_are_stable_for_subsets(self):
        official = cf.neuro_categories("Yeo7")
        self.assertEqual(list(official), LABELS)
        for code, slots in SLOTS.items():
            expected = {
                label: "#" + RAW[code].split()[i - 1]
                for label, i in zip(LABELS, slots)
                if i is not None
            }
            if code != "K20":
                self.assertEqual(cf.neuro_categories("Yeo7", palette=code), expected)
            result = cf.neuro_categories("Yeo7", reversed(expected), palette=code)
            self.assertEqual(result, expected)
            self.assertEqual(list(result), list(reversed(expected)))
        self.assertEqual(cf.neuro_categories("Yeo7"), official)
        self.assertEqual(official["Visual"], "#781286")

    def test_k20_never_invents_a_seventh_color(self):
        for labels in (None, ["Limbic"], ["Visual", "Limbic"]):
            with self.assertRaisesRegex(ValueError, "Limbic"):
                cf.neuro_categories("Yeo7", labels, palette="K20")
        self.assertEqual(
            cf.neuro_categories("Yeo7", ["Default", "Control"], palette="K20"),
            {"Default": "#EF476F", "Control": "#F78C6B"},
        )

    def test_custom_ids_and_capacity(self):
        for code, raw in RAW.items():
            colors = ["#" + c for c in raw.split()]
            ids = list(reversed(range(len(colors))))
            self.assertEqual(cf.neuro_group_colors(code, ids), dict(zip(ids, colors)))
            with self.assertRaises(ValueError):
                cf.neuro_group_colors(code, ids + ["extra"])
        for labels in ([], ["M", "M"], [" "], [None], {"A", "B"}, "AB"):
            with self.assertRaises(ValueError):
                cf.neuro_group_colors("K01", labels)

    def test_large_custom_region_lists_cycle_only_original_swatches(self):
        for code, raw in RAW.items():
            palette = ["#" + s for s in raw.split()]
            for n in (34, 100, 400):
                ids = [f"region-{j}" for j in range(n, 0, -1)]
                actual = cf.neuro_group_colors(code, ids, cycle=True)
                self.assertEqual(list(actual), ids)
                self.assertEqual(
                    list(actual.values()), [palette[i % len(palette)] for i in range(n)]
                )
        with self.assertRaises(ValueError):
            cf.neuro_group_colors("K01", ["a", "a"], cycle=True)

    def test_atlas_subsets_do_not_restart_the_cycle(self):
        for atlas in ("Schaefer100_7", "Schaefer100_17", "Yeo17", "NETTE32"):
            original = cf.neuro_categories(atlas)
            labels = list(original)
            selected = [labels[-1], labels[len(labels) // 2], labels[1]]
            full = cf.neuro_categories(atlas, palette="K44", cycle=True)
            partial = cf.neuro_categories(atlas, selected, palette="K44", cycle=True)
            self.assertEqual(list(partial), selected)
            self.assertEqual(partial, {k: full[k] for k in selected})
            for i, label in enumerate(labels):
                self.assertEqual(full[label], "#" + RAW["K44"].split()[i % 12])
            self.assertEqual(cf.neuro_categories(atlas), original)
        for params in ({"cycle": True}, {"cycle": True, "palette": "K17", "labels": "unknown"}):
            with self.assertRaises(ValueError):
                cf.neuro_categories("DK34", **params)

    def test_dk34_uses_the_reviewed_parcel_order(self):
        labels = ["superiorfrontal", "rostralmiddlefrontal", "lateraloccipital", "bankssts"]
        actual = cf.neuro_categories("DK34", labels, palette="K01", cycle=True)
        self.assertEqual(list(actual.values()), ["#64769F", "#A97DB0", "#64769F", "#A97DB0"])

    def test_yeo7_cycle_only_fills_the_unassigned_slot(self):
        for code in RAW:
            actual = cf.neuro_categories("Yeo7", palette=code, cycle=True)
            self.assertEqual(list(actual), LABELS)
            if code == "K20":
                self.assertEqual(actual.pop("Limbic"), "#073B4C")
            self.assertEqual(actual, cf.neuro_categories("Yeo7", list(actual), palette=code))

    def test_invalid_palettes_and_labels(self):
        for atlas, label, palette in [
            ("Yeo17", None, "K17"),
            ("DK34", None, "K44"),
            ("Yeo7", "unknown", "K19"),
            ("Yeo7", None, "K02"),
        ]:
            with self.assertRaises(ValueError):
                cf.neuro_categories(atlas, label, palette=palette)


if __name__ == "__main__":
    unittest.main()
