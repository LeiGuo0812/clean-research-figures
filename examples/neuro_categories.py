"""Draw the reviewed category palettes on a shared fsaverage5 left hemisphere.

Supply lh.Yeo2011_7Networks_N1000.annot from the fsaverage5 release.
The swatches use the library values directly. Only the surface has relief.
"""

import argparse
import csv
from pathlib import Path

import sys

if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "clean-research-figures"))
from templates.yeo import cf, fetch_surf_fsaverage, geometry, nib, np, plt, project, surface


def render(out, views):
    cf.style()
    labels = list(cf.neuro_categories("Yeo7"))
    palettes = cf.neuro_category_palettes()
    width, height = 822, 31 + 149 * len(palettes) + 38
    rows = []
    fig = plt.figure(figsize=(width / 72, height / 72), facecolor="white")

    def text(x, y, value, size=10, *, ha="left", ink="black", weight="bold"):
        return fig.text(
            x / width,
            1 - y / height,
            value,
            color=ink,
            fontsize=size,
            weight=weight,
            ha=ha,
            va="center",
        )

    def box(x, y, w, h, color):
        fig.add_artist(
            Rectangle(
                (x / width, 1 - (y + h) / height),
                w / width,
                h / height,
                transform=fig.transFigure,
                fc=color,
                ec="none",
            )
        )

    cf.mark_label(text(126, 17, "Left lateral", 12, ha="center"), "location")
    cf.mark_label(text(311, 17, "Left medial", 12, ha="center"), "location")
    cf.mark_label(text(422, 17, "Yeo 7", 12), "header")
    for j, (x, label) in enumerate(zip((12, 92, 206, 348, 561, 642, 729), labels)):
        text(x, height - 19, f"{j + 1}  {label}", 9.8)
    for i, (key, rec) in enumerate(palettes.items()):
        top = 31 + 149 * i
        indices = rec["yeo7_indices"]
        mapping = cf.neuro_categories("Yeo7", palette=key)
        box(12, top, width - 24, 0.6, "#D8DFE5")
        cf.panel(fig, chr(65 + i), 12 / width, 1 - (top + 10) / height, size=15)
        for x, mp in zip((38, 223), views):
            pixels = surface(mp, mapping)
            w, h = 176, 176 * 11 / 15
            ax = fig.add_axes([x / width, 1 - (top + 10 + h) / height, w / width, h / height])
            ax.imshow(pixels, interpolation="none")
            ax.set_axis_off()
            for j, (u, v, _) in enumerate(mp["xy"]):
                rgb = pixels[int(v * 660), int(u * 900)] / 255
                ink = "white" if cf.luminance(rgb) < 0.18 else "black"
                text(x + w * u, top + 10 + h * v, str(j + 1), 9.5, ha="center", ink=ink)
        text(422, top + 23, key, 16)
        for j, label in enumerate(labels):
            c = mapping[label]
            rows.append((key, "Yeo7", label, indices[j], c))
            x = 490 + j * 46
            box(x, top + 11, 44, 24, c)
            ink = "white" if cf.luminance(c) < 0.18 else "black"
            text(
                x + 22,
                top + 23,
                str(j + 1),
                10.5,
                ha="center",
                ink=ink,
            )
        text(422, top + 51, f"Source swatches  /  {len(rec['colors'])}", 10.4)
        # Fit all source values in two rows, preserving the original HEX strings.
        cols = (len(rec["colors"]) + 1) // 2
        stride = (width - 12 - 422 + 2) / cols
        for pos, color in enumerate(rec["colors"]):
            x, y = 422 + stride * (pos % cols), top + 63 + 40 * (pos // cols)
            box(x, y, stride - 2, 18, color)
            text(x + (stride - 2) / 2, y + 27, color, 9.4, ha="center", weight="normal")
    box(12, height - 38, width - 24, 0.6, "#D8DFE5")
    keys = ", ".join(f"({chr(65 + i)}) {key}" for i, key in enumerate(palettes))
    caption = (
        f"Rows {keys} show the same left fsaverage5 Yeo 7 surface. "
        "Numbers identify networks in both views and the upper strip of each row. "
        "In CR03 and B5, network 7 (Default) reuses the first swatch of network 1 (Visual). "
        "The lower strips list every original swatch in source order. "
        "The accompanying table links each network to its reviewed source swatch. "
        "Gray masks the medial wall. Only the brain surfaces include shading. "
        "These optional display palettes do not replace the official atlas lookup table."
    )
    review = cf.export(fig, Path(out) / "neuro_categories", caption, dpi=216)
    plt.close(fig)
    with (Path(out) / "neuro_categories.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["palette", "atlas", "label", "swatch", "hex"])
        writer.writerows(rows)
    return review


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annot", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    print(render(args.out, geometry(args.annot)))
