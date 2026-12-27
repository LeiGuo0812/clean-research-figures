"""Compare four numeric encodings at the same simulated spatial locations.

    python templates/continuous.py --out outputs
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


def simulate():
    """A synthetic section on a hexagonal grid, with two matched response fields."""
    rng = np.random.default_rng(408)
    i, j = np.meshgrid(np.arange(-23, 24), np.arange(-19, 20))
    x, y = .14 * (i + .5 * (j % 2)), .14 * np.sqrt(3) / 2 * j
    angle = np.arctan2(y, x)
    edge = 1 + .08*np.sin(3*angle) + .06*np.cos(5*angle) - .04*np.sin(7*angle)
    keep = np.hypot(x/2.7, (y-.17*np.sin(1.7*x))/1.75) < edge
    x, y = x[keep], y[keep]

    def peak(cx, cy, sx, sy):
        return np.exp(-.5 * (((x-cx)/sx)**2 + ((y-cy)/sy)**2))

    common = .78*peak(-.45, .68, .67, .65) + .72*peak(1.38, -.62, .68, .59)
    test = common + .88*peak(-1.36, -.57, .66, .65) + .77*peak(1.21, .69, .6, .55)
    ref = common + .83*peak(.02, -.93, .68, .65) + .76*peak(-1.75, .67, .6, .65)
    test, ref = [100*np.clip(v+rng.normal(.033, .033, len(x)), 0, 1) for v in (test, ref)]
    phase = np.arctan2(y+.24*np.sin(2*x), x-.28*np.cos(y)) + .64*np.hypot(x, y)
    return x, y, test, ref, (12 * phase / np.pi) % 24


def plot_fields(x, y, test, ref, hours):
    """Draw four fields on a common spatial grid (mm), percentages and peak hours."""
    x, y, test, ref, hours = [np.asarray(v, float) for v in (x, y, test, ref, hours)]
    if x.ndim != 1 or not x.size or any(v.shape != x.shape or not np.isfinite(v).all()
                                      for v in (x, y, test, ref, hours)):
        raise ValueError("Supply one complete row per matched spatial location.")
    if min(test.min(), ref.min()) < 0 or max(test.max(), ref.max()) > 100:
        raise ValueError("Responses must be percentages in [0, 100].")
    if np.any(np.abs(x) > 3) or np.any(np.abs(y) > 2.1):
        raise ValueError("Adapt the shared spatial bounds and aspect to this grid.")
    cf.style()
    fig = plt.figure(figsize=(9.0, 5.4))
    edges = [0, 33, 67, 100]
    bins = dict(x_edges=edges, y_edges=edges)
    layers = [
        (test, cf.continuous_scale("seq", test, limits=(0, 100)),
         "Test response (%)", [0, 25, 50, 75, 100]),
        (test-ref, cf.continuous_scale("div", test-ref, limits=(-100, 100)),
         "Difference (pp)", [-100, -50, 0, 50, 100]),
        (hours, cf.continuous_scale("cyc", hours, period=24),
         "Peak time (h)", [0, 6, 12, 18, 24]),
        (cf.bivariate_colors(test, ref, **bins), {}, None, None),
    ]
    width, height = .287, .287 * 9 / 5.4 * 4.2 / 6
    for n, (data, scale, label, ticks) in enumerate(layers):
        row, col = divmod(n, 2)
        left, bottom = .067 + col*.485, .602 - row*.49
        cf.panel(fig, chr(65+n), left-.061, bottom+height+.045)
        ax = fig.add_axes([left, bottom, width, height])
        mark = ax.scatter(x, y, c=data, marker="h", s=21, linewidths=0, **scale)
        ax.set(xlim=(-3, 3), ylim=(-2.1, 2.1), xticks=np.arange(-3, 4),
               yticks=np.arange(-2, 3), xlabel="x (mm)", ylabel="y (mm)")
        if label:
            cax = fig.add_axes([left+width+.034, bottom+.018, .013, height-.036])
            cb = fig.colorbar(mark, cax=cax, ticks=ticks)
            cb.set_label(label)
            cb.outline.set_visible(False)
        else:
            # Use the same bin edges and axis orientation for the key and the data.
            mid = (np.array(edges[1:]) + edges[:-1]) / 2
            u, v = np.meshgrid(mid, mid)
            key = fig.add_axes([left+width+.047, bottom+.124, .094, .094*9/5.4])
            key.pcolormesh(edges, edges, cf.bivariate_colors(u, v, **bins),
                           edgecolors="white", linewidth=.8)
            key.set(xticks=edges, yticks=edges, xlabel="Test (%)", ylabel="Reference (%)")
            key.tick_params(length=0, labelsize=6.2, pad=2)
            for spine in key.spines.values():
                spine.set_visible(False)
    return fig


def render(out):
    x, y, test, ref, hours = simulate()
    fig = plot_fields(x, y, test, ref, hours)
    caption = (
        f"Simulated spatial measurements at {len(x)} matched locations. "
        "(A) The test response is a probability expressed as a percentage (S01). "
        "(B) The test response minus the reference response is shown in percentage "
        "points (pp) with V01. Blue indicates a decrease and red an increase relative to the reference. "
        "(C) Peak time follows a 24-hour cycle (C01). The colors at 0 and 24 h coincide. "
        "(D) The joint distribution of the two responses uses the X04 color matrix. "
        "Test response increases from left to right in the key and reference response "
        "from bottom to top. Each axis has three bins, [0, 33), [33, 67) and [67, 100]%."
    )
    cf.export(fig, out / "continuous", caption)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    render(parser.parse_args().out)


if __name__ == "__main__":
    main()
