"""Compare unmodified K colors on DK34 and two Schaefer fsaverage5 parcellations."""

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
    fig = plt.figure(figsize=(9, 9.6), facecolor="white")
    for col, title in enumerate(["DK 34", "Schaefer 100", "Schaefer 400"]):
        fig.text(
            0.304 + 0.276 * col,
            0.975,
            title,
            weight="bold",
            fontsize=12.2,
            ha="center",
            va="center",
        )
    rows = []
    for i, (code, rec) in enumerate(cf.neuro_category_palettes().items()):
        y = 0.865 - i * 0.19
        cf.panel(fig, chr(65 + i), 0.016, y + 0.071, size=14)
        fig.text(0.016, y + 0.008, code, fontsize=15, weight="bold")
        colors = rec["colors"]
        for j, c in enumerate(colors):
            x = 0.016 + 0.022 * (j % 6)
            fig.add_artist(
                Rectangle(
                    (x, y - 0.023 - 0.021 * (j // 6)),
                    0.020,
                    0.019,
                    transform=fig.transFigure,
                    facecolor=c,
                    edgecolor="none",
                )
            )
        for col, (atlas, full, visible, view) in enumerate(maps):
            # Map both hemispheres together even when only the left is drawn.
            if atlas == "Schaefer400_7":
                mapping = cf.neuro_group_colors(code, full, cycle=True)
            else:
                mapping = cf.neuro_categories(atlas, palette=code, cycle=True)
            for name in full:
                color = mapping[name]
                rows.append((code, atlas, name, colors.index(color) + 1, color))
            ax = fig.add_axes([0.170 + 0.276 * col, y - 0.092, 0.268, 0.184])
            ax.imshow(surface(view, mapping, visible), interpolation="none")
            ax.set_axis_off()
    caption = (
        "Rows A–E use K01, K17, K19, K20 and K44 on the left lateral fsaverage5 surface. "
        "The color keys show every unshaded source swatch. Colors repeat across distinct "
        "parcels. Use parcel boundaries and the accompanying label table to identify regions. "
        "DK uses the 34 reviewed cortical names. Schaefer counts include both hemispheres "
        "(7-network order). Each mapping uses all left IDs followed by all right IDs, "
        "of which only the left hemisphere is drawn. Each atlas has its own assignment."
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
