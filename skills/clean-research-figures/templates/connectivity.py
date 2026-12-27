"""Synthetic neural signals and a correlation matrix with a fixed signed scale.

    python templates/connectivity.py --out outputs
"""
import argparse
from pathlib import Path
import sys

import matplotlib as mpl
if __name__ == "__main__":
    mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import cleanfig as cf
finally:
    sys.path.pop(0)

REGIONS = ("V1", "MT", "M1", "S1", "PCC", "mPFC")
REGION_MODULE = {
    "V1": "visual", "MT": "visual",
    "M1": "sensorimotor", "S1": "sensorimotor",
    "PCC": "default-mode", "mPFC": "default-mode",
}


def simulate():
    rng = np.random.default_rng(404)
    n = 240
    kernel = np.hanning(13)
    noise = rng.standard_normal((9, n + len(kernel) - 1))
    z = np.stack([np.convolve(row, kernel, "valid") for row in noise])
    weights = np.array([[1, 0, 0], [.92, .2, 0], [.2, 1, 0], [0, .93, .25],
                        [-.65, .1, .94], [-.6, -.1, .88]])
    signals = weights @ z[:3] + .55 * z[3:]
    return (signals - signals.mean(axis=1, keepdims=True)) / signals.std(axis=1, keepdims=True)


def plot_signals(signals, regions, membership, module_colors, *, interval=1.0):
    """Supply standardized rows in ROI order and the sampling interval in seconds."""
    signals = np.asarray(signals, float)
    if (signals.ndim != 2 or signals.shape[0] != len(regions) or len(regions) < 2
            or signals.shape[1] < 2 or not np.isfinite(signals).all()
            or (np.ptp(signals, axis=1) == 0).any() or not 0 < interval < np.inf):
        raise ValueError("Supply finite nonconstant signals with one row per region.")
    if len(set(regions)) != len(regions) or any(membership.get(r) not in module_colors for r in regions):
        raise ValueError("Supply unique labels and an explicit mapping for every region.")
    theme = cf.style(neural_maps=True)
    corr = np.corrcoef(signals)
    norm = cf.signed_norm(corr, limit=1)
    fig = plt.figure(figsize=(8.0, 3.15))
    cf.panel(fig, "A", .008, .981)
    cf.panel(fig, "B", .506, .981)

    ax = fig.add_axes([.086, .201, .377, .69])
    duration = signals.shape[1] * interval
    times = np.arange(signals.shape[1]) * interval
    pad = max(3.2, float(np.abs(signals).max()) + .1)
    offsets = np.arange(len(signals))[::-1] * (2 * pad if pad > 3.2 else 5.5)
    for region, row, offset in zip(regions, signals, offsets, strict=True):
        ax.plot(times, row + offset, color=module_colors[membership[region]], lw=.95)
    ax.set(yticks=offsets, yticklabels=regions, xlabel="Time (s)",
           xlim=(0, duration), xticks=np.linspace(0, duration, 5),
           ylim=(-pad, offsets[0] + pad))
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=5)

    mat = fig.add_axes([.587, .201, .69 * 3.15 / 8, .69])
    image = mat.imshow(corr, cmap=theme.div, norm=norm, interpolation="nearest")
    mat.set(xticks=range(len(regions)), xticklabels=regions, yticks=range(len(regions)), yticklabels=regions)
    mat.tick_params(length=0)
    for spine in mat.spines.values():
        spine.set_visible(False)
    for (i, j), r in np.ndenumerate(corr):
        ink = "white" if cf.luminance(theme.div(norm(r))) < .18 else "black"
        mat.text(j, i, f"{r:.2f}".replace("-", "−"), ha="center", va="center",
                 color=ink, fontsize=7.05)
    cb = fig.colorbar(image, cax=fig.add_axes([.889, .201, .016, .69]),
                      ticks=[-1, -.5, 0, .5, 1])
    cb.set_label("Pearson r")
    return fig


def render(out):
    swatches = cf.neuro_category_palettes()["CR01"]["colors"]
    colors = {"visual": swatches[5], "sensorimotor": swatches[1], "default-mode": swatches[3]}
    fig = plot_signals(simulate(), REGIONS, REGION_MODULE, colors)
    caption = (
        "Simulated signals. (A) Six standardized traces sampled once per second for "
        "240 s and offset vertically for display. CR01 colors identify visual (blue, V1 and MT), "
        "sensorimotor (orange, M1 and S1) and default-mode (green, PCC and mPFC) examples. "
        "(B) Pearson correlations calculated from the six traces before display offsets. "
        "Blue indicates negative correlations, near-white indicates zero and red "
        "indicates positive correlations. "
        "The mixing weights were chosen for illustration and carry no anatomical inference."
    )
    cf.export(fig, out / "connectivity", caption)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    render(parser.parse_args().out)


if __name__ == "__main__":
    main()
