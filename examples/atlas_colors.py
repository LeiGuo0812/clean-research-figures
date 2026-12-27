"""Render label-specific neuroimaging color tables and their matching CSV.

    python examples/atlas_colors.py --out outputs
"""
import argparse
import csv
from pathlib import Path

from study import cf, plt
from matplotlib.patches import Rectangle


COLUMNS = {"Yeo7": 7, "Yeo17": 17, "DU15": 15,
           "Schaefer100_7": 25, "Schaefer100_17": 25, "DK34": 17,
           "SUIT34": 17, "MDTB10": 10, "NETTE32": 16}

# Only the compact display names change. Preserve every lookup key in the CSV.
SHORT = {
    "Visual": "Visual", "Salience / Ventral Attention": "Sal / Vent Attn",
    "Visual Central (Visual A)": "Vis A", "Visual Peripheral (Visual B)": "Vis B",
    "Temporal Parietal": "TempPar",
    "bankssts": "BanksSTS", "caudalanteriorcingulate": "cACC",
    "caudalmiddlefrontal": "cMFG", "cuneus": "Cuneus", "entorhinal": "Entorh",
    "fusiform": "Fusiform", "inferiorparietal": "IPL", "inferiortemporal": "ITG",
    "isthmuscingulate": "IsthmCG", "lateraloccipital": "LatOcc",
    "lateralorbitofrontal": "lOFC", "lingual": "Lingual",
    "medialorbitofrontal": "mOFC", "middletemporal": "MTG",
    "parahippocampal": "PHG", "paracentral": "Paracent", "parsopercularis": "ParsOp",
    "parsorbitalis": "ParsOrb", "parstriangularis": "ParsTri",
    "pericalcarine": "Pericalc", "postcentral": "PostCG", "posteriorcingulate": "PCC",
    "precentral": "PreCG", "precuneus": "Precun", "rostralanteriorcingulate": "rACC",
    "rostralmiddlefrontal": "rMFG", "superiorfrontal": "SFG", "superiorparietal": "SPL",
    "superiortemporal": "STG", "supramarginal": "SMG", "frontalpole": "FrPole",
    "temporalpole": "TempPole", "transversetemporal": "TTG", "insula": "Insula",
}
for name, short in [("Somatomotor", "SM"), ("Dorsal Attention", "DAN"),
                    ("Salience / Ventral Attention", "Sal/V"),
                    ("Limbic", "Limb"), ("Control", "Ctrl"), ("Default", "Def")]:
    for part in "ABC":
        SHORT[f"{name} {part}"] = f"{short} {part}"


def display(atlas, label, index):
    if atlas.startswith("Schaefer"):
        return str(index)
    if atlas == "SUIT34":
        side, region = label.split("_", 1)
        region = {"I_IV": "I–IV", "Interposed": "Inter", "Fastigial": "Fastig",
                  "Dentate": "Dent"}.get(region, region)
        return f"{side[0]} {region}"
    return SHORT.get(label, label)


def render(out):
    tables = cf.neuro_atlases()
    cf.style()
    width, margin, start, row, gap = 828, 16, 151, 33, 9
    height = 2 * margin + (len(tables) - 1) * gap
    height += row * sum((len(t["colors"]) - 1) // COLUMNS[k] + 1 for k, t in tables.items())
    fig = plt.figure(figsize=(width / 72, height / 72), dpi=144)
    rows = []

    def text(x, y, value, size, ha="center"):
        return fig.text(x / width, 1 - y / height, value, ha=ha, va="center",
                        fontsize=size, color="#000000")

    top = margin
    for i, (atlas, table) in enumerate(tables.items()):
        letter = chr(65 + i)
        cf.panel(fig, letter, margin / width, 1 - (top + 1) / height, size=11)
        header = cf.key_label(text(margin + 19, top + 8, atlas, 9.5, "left"))
        cf.mark_label(header, "header")
        cols = COLUMNS[atlas]
        step = (width - margin - start) / cols
        for j, (label, color) in enumerate(table["colors"].items()):
            r, c = divmod(j, cols)
            x, y = start + c * step, top + r * row
            if atlas.startswith("Schaefer") and c == 0 and j % 50 == 0:
                side = label.split("_")[1]
                cf.key_label(text(start - 6, y + row / 2 + 6, side, 8, "right"))
            patch = Rectangle(((x + 1) / width, 1 - (y + 16) / height),
                              (step - 2) / width, 16 / height, transform=fig.transFigure,
                              facecolor=color, edgecolor="none")
            patch.set_gid(f"swatch-{atlas}-{j + 1}")
            fig.add_artist(patch)
            shown = display(atlas, label, j + 1)
            cf.mark_label(text(x + step / 2, y + 23, shown, 8.2), "key")
            rows.append((letter, atlas, j + 1, shown, label, color, table["article"],
                         table["source"], table.get("labels_source", table["source"])))
        top += row * (r + 1) + gap

    caption = (
        "Each swatch represents a label in its own atlas. Read left to right, then down. "
        "The [CSV](atlas_colors.csv) pairs each printed label with its exact lookup key, "
        "hex color, article and source files. The order column counts swatches within a panel. "
        "Use the lookup key to match data.\n\n"
        "A–C show Yeo 7, Yeo 17 and DU15NET cortical networks. D and E show Schaefer "
        "parcel numbers in the 7- and 17-network orders. LH and RH identify hemispheres. "
        "Adjacent parcels can have very similar colors. F shows Desikan–Killiany cortical "
        "regions, with shared colors across hemispheres. G shows SUIT cerebellar anatomy "
        "(L for left, R for right and V for vermis). H and I show the MDTB and symmetric Nettekoven "
        "cerebellar regions. Background and low-confidence codes are excluded."
    )
    base = out / "atlas_colors"
    cf.export(fig, base, caption, dpi=225)
    plt.close(fig)
    with base.with_suffix(".csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(("panel", "atlas", "order", "display", "label", "hex", "article",
                         "color_source", "label_source"))
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    render(parser.parse_args().out)
