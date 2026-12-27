"""Compare the reviewed palettes on DK34 and two Schaefer fsaverage5 parcellations."""

import argparse
import csv
from pathlib import Path

from matplotlib.patches import Rectangle
from neuro_categories import cf, nib, plt, project, surface


def read_annot(path):
    values, _, names = nib.freesurfer.read_annot(path)
    if values.shape != (10242,) or values.min() < 0 or values.max() >= len(names):
        raise ValueError(f"Check the fsaverage5 annotation and medial wall in {path}")
    return values, [name.decode() for name in names[1:]]


def load_maps(folder):
    values, names = read_annot(folder / "lh.aparc.annot")
    # FreeSurfer's unknown (0) and corpus callosum (4) are excluded from DK34.
    dk = [n for i, n in enumerate(names, 1) if i != 4]
    if dk != list(cf.neuro_categories("DK34")):
        raise ValueError("DK34 annotation order mismatch")
    yield "DK34", dk, names, project(values, parcel_count=len(names))
    for count in (100, 400):
        suffix = f"Schaefer2018_{count}Parcels_7Networks_order.annot"
        values, left = read_annot(folder / ("lh." + suffix))
        _, right = read_annot(folder / ("rh." + suffix))
        full = left + right
        if (
            len(left) != count // 2
            or len(right) != count // 2
            or len(set(full)) != count
            or any(
                not n.startswith(f"7Networks_{side}_")
                for side, items in [("LH", left), ("RH", right)]
                for n in items
            )
        ):
            raise ValueError("Check the atlas version, resolution and hemisphere order")
        if count == 100 and full != list(cf.neuro_categories("Schaefer100_7")):
            raise ValueError("Schaefer 100 annotation order mismatch")
        yield f"Schaefer{count}_7", full, left, project(values, parcel_count=len(left))


def render(folder, out):
    cf.style()
    out.mkdir(exist_ok=True, parents=True)
    maps = list(load_maps(folder))
    palettes = cf.neuro_category_palettes()
    row_height = 135
    height = 36 + row_height * len(palettes)
    fig = plt.figure(figsize=(9, height / 72), facecolor="white")
    for col, title in enumerate(["DK 34", "Schaefer 100", "Schaefer 400"]):
        header = fig.text(
            0.304 + 0.276 * col,
            1 - 17 / height,
            title,
            weight="bold",
            fontsize=12.2,
            ha="center",
            va="center",
        )
        cf.mark_label(header, "header")
    rows = []
    for i, (code, rec) in enumerate(palettes.items()):
        y = 1 - (32 + (i + 0.5) * row_height) / height
        cf.panel(fig, chr(65 + i), 0.016, y + 54 / height, size=14)
        fig.text(0.016, y + 8 / height, code, fontsize=15, weight="bold")
        colors = rec["colors"]
        cols = (len(colors) + 1) // 2
        stride = 0.138 / cols
        for j, c in enumerate(colors):
            x = 0.016 + stride * (j % cols)
            fig.add_artist(
                Rectangle(
                    (x, y - (15 + 16 * (j // cols)) / height),
                    stride - 0.002,
                    14 / height,
                    transform=fig.transFigure,
                    facecolor=c,
                    edgecolor="none",
                )
            )
        for col, (atlas, full, visible, view) in enumerate(maps):
            # Map all atlas labels before selecting the visible hemisphere.
            if atlas == "Schaefer400_7":
                mapping = cf.neuro_group_colors(code, full, cycle=True)
            else:
                mapping = cf.neuro_categories(atlas, palette=code, cycle=True)
            for name in full:
                color = mapping[name]
                rows.append((code, atlas, name, colors.index(color) + 1, color))
            h = (9 * 72 * 0.268) * (11 / 15) / height
            ax = fig.add_axes([0.170 + 0.276 * col, y - h / 2, 0.268, h])
            ax.imshow(surface(view, mapping, visible), interpolation="none")
            ax.set_axis_off()
    keys = ", ".join(f"({chr(65 + i)}) {code}" for i, code in enumerate(palettes))
    caption = (
        f"Rows {keys} show the left lateral fsaverage5 surface. "
        "The color keys show every unshaded source swatch. Colors repeat across distinct "
        "parcels. Use parcel boundaries and the accompanying label table to identify regions. "
        "DK uses 34 cortical names shared across hemispheres. The Schaefer counts "
        "include both hemispheres in 7-network order. The Schaefer mappings list "
        "left-hemisphere IDs before right-hemisphere IDs. Each atlas has its own assignment."
    )
    cf.export(fig, out / "neuro_parcels", caption, dpi=240)
    plt.close(fig)
    with (out / "neuro_parcels.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["palette", "atlas", "label", "swatch", "hex"])
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    render(args.labels, args.out)
