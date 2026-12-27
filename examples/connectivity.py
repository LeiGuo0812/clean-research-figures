"""Synthetic neural signals and a correlation matrix with a fixed signed scale.

    python examples/connectivity.py --out outputs
"""
import argparse
from pathlib import Path
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "clean-research-figures" / "scripts"))
import cleanfig as cf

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


def render(out):
    # These simulated modules have their own mapping, independent of Yeo7.
    theme = cf.style(neural_maps=True)
    swatches = cf.neuro_category_palettes()["CR01"]["colors"]
    module_colors = {"visual": swatches[5], "sensorimotor": swatches[1],
                     "default-mode": swatches[3]}
    signals = simulate()
    corr = np.corrcoef(signals)
    norm = cf.signed_norm(corr, limit=1)
    fig = plt.figure(figsize=(8.0, 3.15))
    cf.panel(fig, "A", .008, .981)
    cf.panel(fig, "B", .506, .981)

    ax = fig.add_axes([.086, .201, .377, .69])
    offsets = np.arange(len(signals))[::-1] * 5.5
    for region, row, offset in zip(REGIONS, signals, offsets, strict=True):
        ax.plot(row + offset, color=module_colors[REGION_MODULE[region]], lw=.95)
    ax.set(yticks=offsets, yticklabels=REGIONS, xlabel="Time (s)",
           xlim=(0, 240), xticks=np.arange(0, 241, 60),
           ylim=(-3.2, offsets[0] + 3.2))
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=5)

    mat = fig.add_axes([.587, .201, .69 * 3.15 / 8, .69])
    image = mat.imshow(corr, cmap=theme.div, norm=norm, interpolation="nearest")
    mat.set(xticks=range(6), xticklabels=REGIONS, yticks=range(6), yticklabels=REGIONS)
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    render(parser.parse_args().out)
