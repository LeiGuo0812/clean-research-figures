"""Paired, simulated P3 scalp potentials on MNE's BioSemi 64 montage.

    python -m pip install mne
    python templates/eeg_topomap.py --out outputs
"""
import argparse
import csv
from pathlib import Path
import sys

import matplotlib as mpl
if __name__ == "__main__":
    mpl.use("Agg")
import matplotlib.pyplot as plt
import mne
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import cleanfig as cf
finally:
    sys.path.pop(0)

N = 64
LIMIT = 6.0  # µV, identical for all three panels
LABELS = ("Standard", "Target", "Target − Standard")


def montage():
    """Project the template from the vertex, preserving azimuth and radial order."""
    template = mne.channels.make_standard_montage("biosemi64")
    names = template.ch_names
    xyz = template.get_positions()["ch_pos"]
    x, y, z = np.array([xyz[name] for name in names]).T
    azimuth = np.arctan2(y, x)
    angle = np.arctan2(np.hypot(x, y), z)
    # Scale the whole equidistant projection once to fit the outermost sites.
    radius = 0.96 * angle / angle.max()
    xy = np.column_stack((np.cos(azimuth), np.sin(azimuth))) * radius[:, None]
    return names, xy


def simulate(xy):
    """Simulate paired participant × channel window means directly in µV."""
    rng = np.random.default_rng(73)
    x, y = xy.T

    def field(cx, cy, width):
        return np.exp(-((x - cx)**2 + (y - cy)**2) / (2 * width**2))

    def gain():
        return rng.normal(1, .16, (N, 1))

    def noise():
        return rng.normal(0, .45, (N, len(x)))

    common = (2.7 * gain() * field(-.10, -.24, .36)
              - 1.9 * gain() * field(.12, .43, .30) + noise())
    effect = (4.6 * gain() * field(.07, -.42, .29)
              - 2.6 * gain() * field(-.22, .25, .34))
    standard = common + noise()
    target = common + effect + noise()
    return tuple(a - a.mean(axis=1, keepdims=True) for a in (standard, target))


def draw(names, xy, values):
    """Draw channel means in montage order. Keep the labels and electrodes vector."""
    theme = cf.style(neural_maps=True)
    norm = cf.signed_norm(limit=LIMIT)
    fig = plt.figure(figsize=(183 / 25.4, 66 / 25.4))
    pz_index = names.index("Pz")
    pz = xy[pz_index]
    for i, (label, data) in enumerate(zip(LABELS, values, strict=True)):
        left = .012 + i * .295
        ax = fig.add_axes([left, .088, .281, .88])
        im, contours = mne.viz.plot_topomap(
            data, xy, axes=ax, show=False, sensors=False, sphere=(0., 0., 0., 1.),
            extrapolate="head", border="mean", image_interp="cubic", res=256,
            contours=np.arange(1 - LIMIT, LIMIT), cmap=theme.div, cnorm=norm,
        )
        if contours is not None:
            # Matplotlib 3.7 exposes separate collections for individual levels.
            lines = [contours] if hasattr(contours, "set_linewidth") else contours.collections
            for line in lines:
                line.set_linewidth(.42)
                line.set_alpha(.60)
        ax.set(xlim=(-1.17, 1.17), ylim=(-1.16, 1.18), aspect="equal")
        ax.scatter(*xy.T, s=6.8, c="black", edgecolor="white", linewidth=.34, zorder=4)
        ax.scatter(*pz, s=47, facecolors="none", edgecolors="black", linewidth=.95, zorder=6)
        ax.annotate("Pz", xy=pz, xytext=(.92, -.73), va="center", ha="left",
                    fontsize=8, fontweight="bold",
                    arrowprops=dict(arrowstyle="-", color="black", lw=.78, shrinkB=3.8, relpos=(0, .5)),
                    zorder=5)
        ax.text(1.12, -.924, f"{data[pz_index]:+.1f} µV",
                ha="right", va="center", fontsize=7.1)
        cf.panel(fig, "ABC"[i], left, .974)
        cf.key_label(fig.text(left + .1405, .075, label, ha="center", va="center", size=8.2))
    bar = fig.colorbar(im, cax=fig.add_axes([.905, .205, .018, .65]),
                       ticks=np.arange(-LIMIT, LIMIT + 1, 2))
    bar.set_label("300–500 ms (µV)")
    return fig


@mpl.rc_context({"contour.negative_linestyle": "dashed"})
def render(out):
    names, xy = montage()
    standard, target = simulate(xy)
    means = [v.mean(axis=0) for v in (standard, target, target - standard)]
    fig = draw(names, xy, means)
    caption = (
        f"Simulated P3 scalp potentials for {N} participants measured under both conditions. "
        "Maps show the group means for (A) standard and (B) target stimuli and "
        "(C) the mean within-participant difference (target minus standard). "
        "We simulated 300–500 ms post-stimulus window means in µV directly and "
        "subtracted the mean across all 64 channels for each participant and condition. "
        "All panels share the same scale. Blue indicates negative potentials and red positive. "
        "Dots show the BioSemi 64 template in an azimuthal equidistant projection centered on Cz, nose up. "
        "Rings mark Pz. The labeled means are rounded after computing the paired contrast. MNE-Python uses cubic interpolation between sensors "
        "and extrapolates to the head outline. Contours are 1 µV apart, with dashed lines for negative values. "
        "These fields depict scalp potentials and do not localize neural sources."
    )
    base = out / "eeg_topomap"
    try:
        cf.export(fig, base, caption)
    finally:
        plt.close(fig)
    with base.with_suffix(".csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["channel", "standard_uV", "target_uV", "target_minus_standard_uV"])
        for name, *row in zip(names, *means, strict=True):
            writer.writerow([name, *(f"{v:.8f}" for v in row)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    render(parser.parse_args().out)


if __name__ == "__main__":
    main()
