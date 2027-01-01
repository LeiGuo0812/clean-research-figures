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
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch
from matplotlib.textpath import TextPath, TextToPath
from matplotlib.transforms import Affine2D, ScaledTranslation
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


# The solid center and its white rim identify a sensor, not a field value.
HIGHLIGHT_COLOR = "#8B0000"
DOT_SIZE, FOCUS_SIZE = 6.8, 5.6 ** 2
DOT_EDGE, FOCUS_EDGE = .34, 1.1
LABEL_GAP = 1.15
X_LIMIT = 1.11


def _labels(names, highlight):
    """Build point-sized outlines and baseline offsets once for all conditions."""
    keys = (highlight,) if isinstance(highlight, str) else tuple(highlight)
    if not keys or len(set(keys)) != len(keys):
        raise ValueError("Specify one or more distinct electrodes.")
    font = FontProperties(size=8, weight="bold")
    metrics = TextToPath()
    labels = {}
    for key in keys:
        if names.count(key) != 1:
            raise ValueError(f"Expected one electrode named {key!r} in the montage.")
        width = metrics.get_text_width_height_descent(key, font, False)[0]
        outline = TextPath((-width / 2, 0), key, prop=font)
        # Keep the lowest ink (including the descender in Fp1) above the dot.
        offset = (np.sqrt(FOCUS_SIZE) + FOCUS_EDGE) / 2 + LABEL_GAP - outline.get_extents().y0
        labels[names.index(key)] = (key, outline, offset)
    return font, labels


def _place(xy, labels, radii, radius):
    """Check glyphs, sensor markers and the unit head in physical points."""
    dots = xy * radius
    boxes, placed = [], {}
    for idx, (name, outline, offset) in labels.items():
        x, y = dots[idx]
        if np.hypot(x, y) + radii[idx] > radius - .6:
            return None
        box = outline.get_extents().translated(x, y + offset).padded(.52)
        # At the lower rim (e.g. P10) clear the head contour vertically only.
        for lift in (0, 1, 2, 3, 4):
            trial = box.translated(0, lift)
            if np.linalg.norm(np.maximum(abs(trial.min), abs(trial.max))) > radius - .6:
                continue
            near = np.clip(dots, trial.min, trial.max)
            if (np.linalg.norm(dots - near, axis=1) < radii).any():
                continue
            if not any(trial.overlaps(other) for other in boxes):
                boxes.append(trial)
                placed[idx] = (name, outline, offset + lift)
                break
        else:
            return None
    return placed


def _sensors(ax, xy, font, labels, sizes, edges, colors):
    # The rim is the marker edge, not a second point or an external callout.
    ax.scatter(*xy.T, s=sizes, c=colors, edgecolor="white", linewidths=edges, zorder=4)
    for idx, (name, outline, offset) in labels.items():
        point = xy[idx]
        # Draw only the white keyline as a path. Keep the name editable in SVG/PDF.
        transform = (Affine2D().translate(0, offset).scale(1 / 72)
                     + ax.figure.dpi_scale_trans + ScaledTranslation(*point, ax.transData))
        ax.add_patch(PathPatch(outline, transform=transform, linewidth=.82, edgecolor="white",
                               facecolor="none", joinstyle="round", zorder=5))
        text = ax.annotate(name, xy=point, xytext=(0, offset), textcoords="offset points",
                           ha="center", va="baseline", fontproperties=font, color="black", zorder=6)
        cf.mark_label(text, "location")


def draw(names, xy, values, *, highlight="Pz", highlight_color=HIGHLIGHT_COLOR):
    """Show one or more sensor names above their actual coordinates on the unit head.

    Values are the three map vectors in channel order. The first highlighted
    sensor supplies the numeric readout in the lower right of each panel.
    """
    theme = cf.style(neural_maps=True)
    norm = cf.signed_norm(limit=LIMIT)
    xy = np.asarray(xy, dtype=float)
    if xy.shape != (len(names), 2) or not np.isfinite(xy).all():
        raise ValueError("Provide one finite projected (x, y) per electrode.")
    font, labels = _labels(list(names), highlight)
    primary = next(iter(labels))
    colors = np.tile(mpl.colors.to_rgba("black"), (len(xy), 1))
    colors[list(labels)] = mpl.colors.to_rgba(highlight_color)
    if colors[primary, 3] == 0:
        raise ValueError("The highlighted sensor must be visible.")
    sizes = np.full(len(xy), DOT_SIZE)
    sizes[list(labels)] = FOCUS_SIZE
    edges = np.full(len(xy), DOT_EDGE)
    edges[list(labels)] = FOCUS_EDGE
    radii = (np.sqrt(sizes) + edges) / 2
    # Grow all maps together if neighboring labels would cover a sensor.
    for cols in (3, 2):
        pitch = .885 / cols
        width = pitch - .014
        radius = 183 / 25.4 * 72 * width / (2 * X_LIMIT)
        placed = _place(xy, labels, radii, radius)
        if placed is not None:
            break
    else:
        raise ValueError("Scalp labels would overlap. Enlarge the maps or split the highlights.")
    rows = (len(LABELS) + cols - 1) // cols
    fig = plt.figure(figsize=(183 / 25.4, 66 / 25.4 * width / .281 * rows))
    for i, (label, data) in enumerate(zip(LABELS, values, strict=True)):
        row, col = divmod(i, cols)
        in_row = min(cols, len(LABELS) - row * cols)
        left = .012 + (col + (cols - in_row) / 2) * pitch
        top = 1 - row / rows
        ax = fig.add_axes([left, top - .912 / rows, width, .88 / rows])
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
        ax.set(xlim=(-X_LIMIT, X_LIMIT), ylim=(-1.16, 1.18), aspect="equal")
        _sensors(ax, xy, font, placed, sizes, edges, colors)
        readout = ax.text(.978, .10, f"{data[primary]:+.1f} µV", transform=ax.transAxes,
                          ha="right", va="center", fontsize=7.1)
        cf.mark_label(readout, "statistic")
        cf.panel(fig, "ABC"[i], left, top - .026 / rows)
        cf.key_label(fig.text(left + width / 2, top - .925 / rows, label,
                              ha="center", va="center", size=8.2))
    height = .65 / rows
    bar = fig.colorbar(im, cax=fig.add_axes([.905, .53 - height / 2, .018, height]),
                       ticks=np.arange(-LIMIT, LIMIT + 1, 2))
    bar.set_label("300–500 ms (µV)")
    return fig


@mpl.rc_context({"contour.negative_linestyle": "dashed"})
def render(out, *, highlight="Pz", highlight_color=HIGHLIGHT_COLOR):
    names, xy = montage()
    standard, target = simulate(xy)
    means = [v.mean(axis=0) for v in (standard, target, target - standard)]
    keys = (highlight,) if isinstance(highlight, str) else tuple(highlight)
    fig = draw(names, xy, means, highlight=keys, highlight_color=highlight_color)
    marker = "Dark red" if mpl.colors.to_hex(highlight_color).upper() == HIGHLIGHT_COLOR else "Enlarged"
    caption = (
        f"Simulated P3 scalp potentials for {N} participants measured under both conditions. "
        "Maps show the group means for (A) standard and (B) target stimuli and "
        "(C) the mean within-participant difference (target minus standard). "
        "We simulated 300–500 ms post-stimulus window means in µV directly and "
        "subtracted the mean across all 64 channels for each participant and condition. "
        "All panels share the same scale. Blue indicates negative potentials and red positive. "
        "Dots show the BioSemi 64 template in an azimuthal equidistant projection centered on Cz, nose up. "
        f"{marker} dots with white rims mark {', '.join(keys)}. Names sit directly above their electrodes. "
        f"The lower-right values give {keys[0]} means rounded after computing the paired contrast. "
        "MNE-Python uses cubic interpolation between sensors "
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
    parser.add_argument("--highlight", nargs="+", default=["Pz"], metavar="CHANNEL",
                        help="Label these sensors. The first supplies the numeric readout.")
    parser.add_argument("--highlight-color", default=HIGHLIGHT_COLOR, help="Solid sensor fill")
    args = parser.parse_args()
    render(args.out, highlight=args.highlight, highlight_color=args.highlight_color)


if __name__ == "__main__":
    main()
