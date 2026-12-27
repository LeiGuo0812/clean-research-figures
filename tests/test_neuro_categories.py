"""Freeze both the source order and the specific network colors seen at review."""

import hashlib
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(
    0, str(os.environ.get("CLEANFIG_MODULE", ROOT / "skills/clean-research-figures/scripts"))
)
import cleanfig as cf

# Round-six discrete_check.json, preserving case, alpha bytes and reviewed Yeo7 slots.
RAW = {
    "CR01": "ff3b30 ff9500 ffcc00 4cd964 5ac8fa 007aff 5856d6",
    "CR03": "0072B2 56B4E9 009E73 F5C710 E69F00 D55E00",
    "CR04": "CC79A7 0072B2 56B4E9 009E73 F5C710 E69F00 D55E00",
    "CR07": "E69F00 56B4E9 009E73 F0E442 0072B2 D55E00 CC79A7",
    "CR09": "0D0887 501F80 92377A D25172 DD8B57 E7C33C F3FB40",
    "CR12": "364B9A E8EFF6 6EA5CD 97CAE1 C2E4EE EAECCC FEDA8A FDB366 F67E4B DD3C2D",
    "CR23": "D43E4F FC8D58 FFF58D 97D492 3186BC FFDBA1 F65A6F 7D1D67 089292 58A35A",
    "CR27": "1F466F 386795 528FAC 73BCD5 ABDCE0 FEE6B5 FFD06E F8AA59 EF8A46 E86254",
    "CR28": ("4D6097 5F6FA7 767FB5 9594C4 B7A5CD DAB4CC F0C5C3 "
             "FBCEA0 F1AE89 F09771 E3825C D46C49 C55635 B44021 AF3D21"),
    "CR31": "1E90FF 3E9BFF 5FA6FF 80B1FF A1BCFF C2C7FF E3D2FF FFDDAA FFE877 FFD700",
    "CR35": ("3A9AB2FF 6FB2C1FF 91BAB6FF A5C2A3FF BDC881FF DCCB4EFF E3B710FF "
             "E79805FF EC7A05FF EF5703FF F11B00FF"),
    "K17": "197EC0 179993 D2AF81 D5E3A1 FED43A C71F26 F37448 F38CB9",
    "B5": "0073C2 EFC000 CD534C 7AA6DC 003C67 868686",
}
SLOTS = {
    "CR01": [1, 2, 3, 4, 5, 6, 7],
    "CR03": [1, 2, 3, 4, 5, 6, 1],
    "CR04": [1, 2, 3, 4, 5, 6, 7],
    "CR07": [1, 2, 3, 4, 5, 6, 7],
    "CR09": [1, 2, 3, 4, 5, 6, 7],
    "CR12": [1, 2, 4, 6, 7, 8, 10],
    "CR23": [1, 2, 4, 6, 7, 8, 10],
    "CR27": [1, 2, 4, 6, 7, 8, 10],
    "CR28": [1, 3, 6, 8, 10, 13, 15],
    "CR31": [1, 2, 4, 6, 7, 8, 10],
    "CR35": [1, 3, 4, 6, 8, 9, 11],
    "K17": [1, 2, 3, 5, 6, 7, 8],
    "B5": [1, 2, 3, 4, 5, 6, 1],
}
# Each digest covers the 541 assignments for one palette in discrete_check.json.
# Hash atlas, label and original HEX, tab-separated with an LF after each row.
# Schaefer400_7 is external, so use its one-based label position as the ID.
REVIEW_HASHES = {
    "CR01": "7ac2dc952e0a7f78752f8d021fd5e0ee2d28100fdb52bf8bba73a8886e2c789d",
    "CR03": "d3b4b852f16cb6b443e5fb6ece53c4d35b109f9f160081abf1849701157f0ce7",
    "CR04": "ea3025c5db39fb3b4bcf916f76aa5f5919a61dd52e389f3a981fd42829e4680b",
    "CR07": "14f75a3611cbfd90a58993e60b71b3d6fbcd3313cfbff09d496c3329e2decc59",
    "CR09": "30f1fb7c43663071c6d53224eaf372edec5f09a230f43a8178ce49162c8956d6",
    "CR12": "1abe7da9415e43634eab9493fed9512d309cca88a8a56c1f829940a780642988",
    "CR23": "e196e00be5e458af18502018f965ca9215fbc54d1fc2af2aa40249f52e623e60",
    "CR27": "68b31879db88ab0993df8097db5d0339c520b112e43613de222ccf29f2f6bf7b",
    "CR28": "e689662de64fbb52613f62a2220b2ca04837b63a91802a425c39b7b59abbd4d8",
    "CR31": "f8e8ea7788de4f3fac2403fe1c39239192c6397a6a5ad608bd5827d617ae56cc",
    "CR35": "95ea7fe4bfbb915b7f2e058f0d5ba25d763048788be86a99da9fe28e2434d5fe",
    "K17": "aa5bc997d7bb519fca622aa9e0d24b211003e80bc61029245bb646742989e006",
    "B5": "cf5d629d6e6b43d4327c923419b146cc629060429df4b1f070d2683d33d75864",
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
        self.assertEqual(tuple(cf.SELECTED_NEURO_CATEGORIES), tuple(RAW))
        self.assertEqual(cf.palette_codes("n"), tuple(RAW))
        self.assertEqual(list(SLOTS), list(RAW))
        ordinary = cf.palettes()
        self.assertEqual(set(RAW) - set(ordinary), {"CR09", "CR23", "CR31", "K17"})
        for code, raw in RAW.items():
            self.assertEqual(catalog[code]["colors"], ["#" + c for c in raw.split()])
            self.assertEqual(catalog[code]["alpha"], 1)
            self.assertEqual(catalog[code]["yeo7_indices"], SLOTS[code])
            if code in ordinary:
                self.assertEqual(catalog[code]["colors"], ordinary[code]["colors"])
        catalog["CR01"]["colors"][0] = "#AAAAAA"
        self.assertEqual(cf.neuro_category_palettes()["CR01"]["colors"][0], "#ff3b30")
        self.assertEqual(cf.palettes()["CR01"]["colors"][0], "#ff3b30")

    def test_network_assignments_are_stable_for_subsets(self):
        official = cf.neuro_categories("Yeo7")
        self.assertEqual(list(official), LABELS)
        for code, slots in SLOTS.items():
            expected = {
                label: "#" + RAW[code].split()[i - 1]
                for label, i in zip(LABELS, slots, strict=True)
            }
            self.assertEqual(cf.neuro_categories("Yeo7", palette=code), expected)
            self.assertEqual(cf.neuro_categories("Yeo7", palette=code, cycle=True), expected)
            subset = ["Default", "Limbic", "Visual"]
            result = cf.neuro_categories("Yeo7", subset, palette=code)
            self.assertEqual(result, {k: expected[k] for k in subset})
            self.assertEqual(list(result), subset)
        self.assertEqual(cf.neuro_categories("Yeo7"), official)
        self.assertEqual(official["Visual"], "#781286")

    def test_only_reviewed_palettes_are_available_for_brain_categories(self):
        ordinary = cf.palettes()
        self.assertEqual(len(ordinary), 23)
        self.assertEqual(tuple(ordinary["CR16"]["colors"]), cf.style("CR16").c)
        self.assertFalse({"K17", "K19"}.intersection(ordinary))
        candidates = {"K01", "K19", "K20", "K44", *ordinary}
        candidates.update(f"CR{i:02d}" for i in range(1, 36))
        for code in candidates - set(RAW):
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    cf.neuro_categories("Yeo7", palette=code)
                with self.assertRaises(ValueError):
                    cf.neuro_categories("DK34", palette=code, cycle=True)
                with self.assertRaises(ValueError):
                    cf.neuro_group_colors(code, [1, 2], cycle=True)

    def test_auto_prioritizes_coloristr_and_reuses_only_with_explicit_cycle(self):
        for n in (*range(1, 17), 34, 100, 400):
            with self.subTest(n=n):
                expected = "CR01" if n <= 7 or n > 15 else "CR12" if n <= 10 else "CR28"
                self.assertEqual(cf.select_categorical(n, neural=True), expected)
                labels = list(range(n))
                self.assertEqual(cf.neuro_group_colors("auto", labels, cycle=n > 15),
                                 cf.neuro_group_colors(expected, labels, cycle=n > 15))
                if n > 15:
                    with self.assertRaises(ValueError):
                        cf.neuro_group_colors("auto", labels)
        for atlas in ("Yeo7", "DK34", "Schaefer100_7"):
            cycle = atlas != "Yeo7"
            expected = cf.neuro_categories(atlas, palette="CR01", cycle=cycle)
            self.assertEqual(cf.neuro_categories(atlas, palette="auto", cycle=cycle), expected)
            subset = list(expected)[-3:]
            self.assertEqual(cf.neuro_categories(atlas, subset, palette="auto", cycle=cycle),
                             {label: expected[label] for label in subset})

    def test_custom_ids_and_capacity(self):
        for code, raw in RAW.items():
            colors = ["#" + c for c in raw.split()]
            ids = list(reversed(range(len(colors))))
            self.assertEqual(cf.neuro_group_colors(code, ids), dict(zip(ids, colors)))
            with self.assertRaises(ValueError):
                cf.neuro_group_colors(code, ids + ["extra"])
        for labels in ([], ["M", "M"], [" "], [None], {"A", "B"}, "AB"):
            with self.assertRaises(ValueError):
                cf.neuro_group_colors("K17", labels)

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
            cf.neuro_group_colors("CR12", ["a", "a"], cycle=True)

    def test_atlas_subsets_do_not_restart_the_cycle(self):
        for atlas in ("Schaefer100_7", "Schaefer100_17", "Yeo17", "NETTE32"):
            original = cf.neuro_categories(atlas)
            labels = list(original)
            selected = [labels[-1], labels[len(labels) // 2], labels[1]]
            for code, raw in RAW.items():
                colors = raw.split()
                full = cf.neuro_categories(atlas, palette=code, cycle=True)
                partial = cf.neuro_categories(atlas, selected, palette=code, cycle=True)
                self.assertEqual(list(partial), selected)
                self.assertEqual(partial, {k: full[k] for k in selected})
                for i, label in enumerate(labels):
                    self.assertEqual(full[label], "#" + colors[i % len(colors)])
            self.assertEqual(cf.neuro_categories(atlas), original)
        for params in ({"cycle": True}, {"cycle": True, "palette": "K17", "labels": "unknown"}):
            with self.assertRaises(ValueError):
                cf.neuro_categories("DK34", **params)

    def test_dk34_uses_the_reviewed_parcel_order(self):
        labels = ["superiorfrontal", "rostralmiddlefrontal", "lateraloccipital", "bankssts"]
        actual = cf.neuro_categories("DK34", labels, palette="K17", cycle=True)
        self.assertEqual(list(actual.values()), ["#197EC0", "#179993", "#F38CB9", "#C71F26"])

    def test_all_reviewed_region_mappings(self):
        for code in RAW:
            with self.subTest(code=code):
                tables = {
                    "Yeo7": cf.neuro_categories("Yeo7", palette=code),
                    "DK34": cf.neuro_categories("DK34", palette=code, cycle=True),
                    "Schaefer100_7": cf.neuro_categories("Schaefer100_7", palette=code, cycle=True),
                    "Schaefer400_7": cf.neuro_group_colors(code, range(1, 401), cycle=True),
                }
                rows = "".join(
                    f"{atlas}\t{label}\t{color}\n"
                    for atlas, table in tables.items()
                    for label, color in table.items()
                )
                self.assertEqual(hashlib.sha256(rows.encode()).hexdigest(), REVIEW_HASHES[code])

    def test_invalid_palettes_and_labels(self):
        for atlas, label, palette in [
            ("Yeo17", None, "K17"),
            ("DK34", None, "CR28"),
            ("Yeo7", "unknown", "CR01"),
            ("Yeo7", None, "K02"),
        ]:
            with self.assertRaises(ValueError):
                cf.neuro_categories(atlas, label, palette=palette)


if __name__ == "__main__":
    unittest.main()
