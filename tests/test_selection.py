"""The eight reviewed selections are independent, including shared palette IDs."""
import hashlib
import os
from pathlib import Path
import sys
import unittest

import matplotlib as mpl
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(os.environ.get("CLEANFIG_MODULE", ROOT / "skills/clean-research-figures/scripts"))
sys.path.insert(0, str(SCRIPTS))
import cleanfig as cf

SCENES = {
    "s": "CS09 CS12 S01 S03 S06 S08 S13 S02 S05 S07 S09 S10 S12 B5S B7S B11S G03 G04 N03 G01 G02 G07 N10".split(),
    "v": "CD01 CD04 CD06 CD07 CD10 V01 V08 V12 V02 V03 V04 V05 V06 V09 V10 V11 V13 V14 B5V B7V B11V RDBU G08 SBP".split(),
    "ns": "CS09 CS10 CS11 CS12 G03 G04 N03 G01 G02 G07 N10 S01 S06 S02 S05 S12 B5S".split(),
    "nv": "CD04 CD06 CD07 CD08 CD09 RDBU G08 SBP V01 V12 V09 B5V B7V B11V".split(),
    "c": "C01 C05 C03 C06".split(),
    "x": "X04 X05 X06".split(),
    "g": "CR01 CR02 CR03 CR04 CR05 CR06 CR07 CR08 CR10 CR12 CR14 CR16 CR22 CR24 CR27 CR28 CR29 CR30 CR34 CR35 B5 B7 B11".split(),
    "n": "CR01 CR03 CR04 CR07 CR09 CR12 CR23 CR27 CR28 CR31 CR35 K17 B5".split(),
}

# Reference display tables from the reviewed figures, including opacity.
RGBA_DIGEST = "cfd531542d5e3ee6521fe591489ca2da605751603ad1b7d257fb070bdb70e2f9"
GRID_DIGEST = "db19637aeaa5c1fd518d13ad5e80db09699331e28288d334eba81c6a1739ad06"


class ReviewedSelections(unittest.TestCase):
    def test_order_and_membership(self):
        for scene, codes in SCENES.items():
            self.assertEqual(cf.palette_codes(scene), tuple(codes))
        with self.assertRaises(ValueError):
            cf.palette_codes("unknown")
        self.assertEqual(list(cf.palettes()), SCENES["g"])
        self.assertEqual(list(cf.neuro_category_palettes()), SCENES["n"])
        self.assertEqual(list(cf.neuro_palettes(include_variants=True)), SCENES["ns"] + SCENES["nv"])
        self.assertEqual(list(cf.continuous_palettes()), sum((SCENES[k] for k in "svcx"), []))

    def test_display_tables_and_reversals(self):
        actual = {}
        for scene, family in (("s", "seq"), ("v", "div"), ("ns", "seq"), ("nv", "div"), ("c", "cyc")):
            options = dict(neural=scene.startswith("n"))
            if family == "cyc":
                options.update(period=24.)
            for code in SCENES[scene]:
                with self.subTest(scene=scene, code=code):
                    cm = cf.continuous_scale(family, [-1, 1], palette=code, **options)["cmap"]
                    ix = np.arange(cm.N)
                    rgba = cm(ix)
                    rev = cf.continuous_scale(family, [-1, 1], palette=code + "_r", **options)["cmap"]
                    np.testing.assert_array_equal(rev(ix), rgba[::-1])
                    if options["neural"]:
                        np.testing.assert_array_equal(cf.neuro_cmap(code)(ix), rgba)
                    if code in actual:
                        np.testing.assert_array_equal(actual[code], rgba)
                    actual[code] = rgba
        self.assertEqual(len(actual), 55)
        data = b"".join(np.rint(actual[c] * 255).astype(np.uint8).tobytes() for c in sorted(actual))
        self.assertEqual(hashlib.sha256(data).hexdigest(), RGBA_DIGEST)
        grids = cf.continuous_palettes()
        cells = "".join("".join(row) for c in SCENES["x"] for row in grids[c]["colors"])
        self.assertEqual(hashlib.sha256(cells.lower().encode()).hexdigest(), GRID_DIGEST)

    def test_scope_is_enforced(self):
        for neural, kind, codes in (
            (True, "seq", "S03 B11S S04"),
            (True, "div", "CD01 CD10 V08 V07"),
            (False, "seq", "CS10 CS11 S04 CS01"),
            (False, "div", "CD08 CD09 V07 CD03"),
            (False, "cyc", "C02 C04"),
        ):
            for code in codes.split():
                with self.subTest(code=code, neural=neural), self.assertRaises(ValueError):
                    cf.continuous_scale(kind, [-1, 1], palette=code, neural=neural,
                                        **({"period": 24} if kind == "cyc" else {}))
                if neural:
                    with self.assertRaises(ValueError):
                        cf.neuro_cmap(code)
        with self.assertRaises(ValueError):
            cf.bivariate_colors([1], [1], palette="X01", x_edges=range(6), y_edges=range(6))

    def test_theme_defaults_and_explicit_scope(self):
        with mpl.rc_context():
            theme = cf.style(neural_maps=True)
            for family, default in (("seq", "G04"), ("div", "RdBu_r_light")):
                scale = cf.continuous_scale(family, [-1, 1], theme=theme)
                self.assertEqual(scale["cmap"].name, default)
            with self.assertRaises(ValueError):
                cf.continuous_scale("seq", [1, 2], palette="S03", theme=theme)
            ordinary = cf.continuous_scale("seq", [1, 2], palette="S03", theme=theme, neural=False)
            self.assertEqual(ordinary["cmap"].name, "S03")
            for kind, code in (("log", "CS10"), ("ratio", "CD08")):
                scale = cf.continuous_scale(kind, [.5, 1, 2], theme=theme, palette=code)
                self.assertEqual(scale["cmap"].name, code)
                np.testing.assert_allclose(scale["norm"]([.5, 1, 2]), [0., .5, 1.])

    def test_returned_catalogs_do_not_mutate_reviewed_colors(self):
        for discrete in (True, False):
            old = cf.neuro_cmap("CS09", discrete=discrete)
            first = old.colors[0]
            old.colors[0] = "#000000"
            self.assertEqual(cf.neuro_cmap("CS09", discrete=discrete).colors[0], first)
        cf.continuous_palettes()["CS09"]["colors"][0] = "#000000"
        self.assertEqual(cf.neuro_cmap("CS09", discrete=True).colors[0].upper(), "#1F466F")

    def test_automatic_cycle_matches_peer_mapping(self):
        with mpl.rc_context():
            for count in range(3, 16):
                theme = cf.style(n_groups=count)
                keys = [f"G{i:02d}" for i in range(count)]
                mapping = cf.group_styles(theme, keys, focus=[])
                expected = [mapping[k].color for k in keys]
                self.assertEqual(mpl.rcParams["axes.prop_cycle"].by_key()["color"], expected)


if __name__ == "__main__":
    unittest.main()
