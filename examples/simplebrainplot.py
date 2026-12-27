"""A continuous regional variable on the left DK surface using pySimpleBrainPlot colors."""

import argparse
import csv
from pathlib import Path

import matplotlib as mpl
from neuro_categories import cf, fetch_surf_fsaverage, nib, np, plt, project, surface
from neuro_parcels import read_annot


def simulation(annot):
    ids, names = read_annot(annot)
    if Path(annot).name != "lh.aparc.annot":
        raise ValueError("Supply fsaverage5/label/lh.aparc.annot")
    regions = list(cf.neuro_categories("DK34"))
    if [n for i, n in enumerate(names, 1) if i != 4] != regions:
        raise ValueError("Check the annotation version and parcel order")
    xyz, _ = nib.load(fetch_surf_fsaverage("fsaverage5").pial_left).agg_data()
    centers = np.array([xyz[ids == names.index(n) + 1].mean(axis=0) for n in regions])
    _, y, z = centers.T
    signal = (y + 0.65 * z + 25 * np.sin(y / 19 - z / 21)).astype(float)
    values = 2 * (signal - signal.min()) / np.ptp(signal) - 1
    return ids, names, dict(zip(regions, values))


def render(annot, out):
    cf.style()
    ids, names, values = simulation(annot)
    cmap = cf.neuro_cmap("SBP")
    norm = cf.signed_norm(list(values.values()), limit=1)
    colors = {name: mpl.colors.to_hex(cmap(norm(v))) for name, v in values.items()}
    fig = plt.figure(figsize=(7.3, 3.65), facecolor="white")
    for i, (letter, label) in enumerate([("A", "Left lateral"), ("B", "Left medial")]):
        left = 0.015 + i * 0.50
        cf.panel(fig, letter, left, 0.979, size=12)
        view_label = fig.text(left + 0.233, 0.95, label, ha="center", va="center", weight="bold", fontsize=11)
        cf.mark_label(view_label, "location")
        view = project(ids, medial=bool(i), parcel_count=len(names))
        ax = fig.add_axes([left, 0.229, 0.47, 0.685])
        ax.imshow(surface(view, colors, names), interpolation="none")
        ax.set_axis_off()

    cax = fig.add_axes([0.195, 0.172, 0.61, 0.047])
    bar = fig.colorbar(
        mpl.cm.ScalarMappable(norm=norm, cmap=cmap),
        cax=cax,
        orientation="horizontal",
        ticks=[-1, -0.5, 0, 0.5, 1],
    )
    bar.set_label("Regional value (a.u.)", weight="bold", fontsize=10)
    bar.ax.tick_params(labelsize=9, pad=2, length=3)
    bar.outline.set_visible(False)
    caption = (
        "Simulated continuous values for 34 Desikan–Killiany parcels on the left "
        "fsaverage5 surface in lateral (A) and medial (B) views. Both views use "
        "the pySimpleBrainPlot default range of RdYlGn with common limits of −1 and 1. "
        "Pale yellow marks zero. Gray marks excluded regions and the medial wall. "
        "Surface relief affects only the rendered views. The colorbar and CSV preserve "
        "the underlying colors. No participant data were used."
    )
    cf.export(fig, out / "simplebrainplot", caption, dpi=320)
    plt.close(fig)
    with (out / "simplebrainplot.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["parcel", "simulated_value", "hex"])
        for name, v in values.items():
            writer.writerow(["ctx-lh-" + name, v, colors[name].upper()])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annot", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    render(args.annot, args.out)
