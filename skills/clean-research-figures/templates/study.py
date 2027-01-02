"""Render a synthetic longitudinal study with no external datasets.

    python templates/study.py --palette D --out outputs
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

N = 48
WEEKS = np.arange(0, 13, 2)
MS = np.arange(-200, 801, 4)
GROUPS = ("Intervention", "Control")


def simulate():
    """One row per participant. Use the same observations in every palette."""
    rng = np.random.default_rng(2025)
    changes, waves = {}, {}
    for group, gain, peak in zip(GROUPS, (10, 3), (6.4, 3.8)):
        slope = rng.normal(gain, 3.4, size=(N, 1))
        scores = slope * (1 - np.exp(-WEEKS / 5))
        scores += rng.normal(0, 1.8, scores.shape)
        changes[group] = scores - scores[:, :1]

        # A synthetic evoked waveform with varying latency and amplitude.
        latency = rng.normal(0, 12, size=(N, 1))
        wave = np.zeros((N, len(MS)))
        for t, width, amplitude in [(100, 27, -2.8), (165, 32, 2.6),
                                    (235, 42, -3.3), (387, 85, peak)]:
            pulse = np.exp(-0.5 * ((MS - t - latency) / width) ** 2)
            wave += pulse * rng.normal(amplitude, 1.3, size=(N, 1))
        noise = rng.normal(size=wave.shape)
        kernel = np.hanning(25)
        kernel /= np.linalg.norm(kernel)
        wave += np.array([np.convolve(row, kernel, mode="same") for row in noise])
        waves[group] = wave - wave[:, MS < 0].mean(axis=1, keepdims=True)
    return changes, waves


def summarize(rows):
    return rows.mean(axis=0), rows.std(axis=0, ddof=1) / np.sqrt(len(rows))


def traces(ax, x, values, styles, *, markers=False):
    for group in GROUPS:
        s = styles[group]
        mean, se = summarize(values[group])
        ax.fill_between(x, mean - 1.96 * se, mean + 1.96 * se,
                        color=s.color, alpha=.18, lw=0)
        ax.plot(x, mean, color=s.color, ls=s.linestyle, lw=s.linewidth,
                path_effects=s.stroke(), marker=s.marker if markers else None,
                ms=3.6, mec=s.edge, mew=.6, label=group)
        if markers:
            ax.annotate(f"{mean[-1]:.1f}", (x[-1], mean[-1]), (6, 0),
                        textcoords="offset points", va="center",
                        color=s.label_color, weight="bold")


def follow_up(ax, changes, styles):
    ax.axhline(0, color="#CAD0D7", lw=.6)
    traces(ax, WEEKS, changes, styles, markers=True)
    ax.set(xlim=(-.25, 13.9), xticks=WEEKS, ylim=(-1.5, 13), yticks=[0, 3, 6, 9, 12],
           xlabel="Week", ylabel="Change from baseline (points)")
    ax.legend(loc="upper left", borderaxespad=.3)


def sample_boxes(ax, values, styles, *, density=False, seed=77):
    """Keep the group order and every observation. Jitter only along the group axis."""
    rng = np.random.default_rng(seed)
    flanked = density and any(np.ptp(values[g]) > 0 for g in GROUPS)
    for i, group in enumerate(GROUPS):
        s, y = styles[group], values[group]
        if density and np.ptp(y) > 0:
            h = 1.06 * y.std(ddof=1) * len(y) ** (-.2)
            grid = np.linspace(y.min(), y.max(), 160)
            mass = np.exp(-.5 * ((grid[:, None] - y) / h) ** 2).mean(axis=1)
            boundary = i - .145 - .285 * mass / mass.max()
            ax.fill_betweenx(grid, boundary, i - .145, fc=s.color, alpha=.30, lw=0)
            ax.plot(boundary, grid, color=s.edge, lw=.85)
        center, width, start = (i, .18, .18) if density else (i - .185, .265, .065)
        ax.scatter(i + rng.uniform(start, .415 if density else .36, len(y)), y,
                   s=9, c=s.color, marker=s.marker, edgecolors=s.edge,
                   linewidths=.25, alpha=.85)
        cf.distribution_box(ax, center, y, color=s.color, width=width,
                            points_shown=True, flanked=flanked)
    ax.set_xticks([0, 1], [f"{g}\n(n = {len(values[g])})" for g in GROUPS])
    ax.set_xlim(-.53, 1.53)


def distributions(ax, changes, styles):
    ax.axhline(0, color="#CAD0D7", lw=.6)
    sample_boxes(ax, {g: changes[g][:, -1] for g in GROUPS}, styles, density=True)
    ax.set(ylim=(-10, 22), yticks=[-10, 0, 10, 20], ylabel="Week 12 change (points)")


def potentials(ax, waves, styles):
    ax.axhline(0, color="#CAD0D7", lw=.6)
    ax.axvline(0, color="#596570", lw=.7, ls="--")
    ax.axvspan(300, 500, fc="#E8EDF2", lw=0)
    traces(ax, MS, waves, styles)
    ax.set(xlim=(-200, 800), ylim=(-5, 9.5), yticks=[-4, 0, 4, 8],
           xlabel="Time from stimulus (ms)", ylabel="Pz amplitude (µV)")
    # Keep a clear band above the confidence envelopes and space below for the key.
    low, high = ax.dataLim.intervaly
    label_y = 8.5
    if high > 7.2 or low < -4.7:
        from matplotlib.ticker import MaxNLocator
        span = (high - low) / .56
        ax.set_ylim(low - .27 * span, high + .17 * span)
        ax.yaxis.set_major_locator(MaxNLocator(5))
        label_y = high + .10 * span
    ax.text(400, label_y, "P3", ha="center", va="center", weight="bold")
    ax.text(20, label_y, "Onset", va="center", fontsize=7)
    ax.legend(loc="lower right", borderaxespad=.20)


def contrasts(ax, changes):
    a, se_a = summarize(changes["Intervention"][:, 1:])
    b, se_b = summarize(changes["Control"][:, 1:])
    delta = a - b
    margin = 1.96 * np.hypot(se_a, se_b)
    rows = np.arange(len(delta))
    ax.axvline(0, color="#596570", lw=.8, ls="--")
    ax.errorbar(delta, rows, xerr=margin, fmt="D", color="black", ms=3.7,
                capsize=2.5, lw=.9, mew=.9)
    ax.set(yticks=rows, yticklabels=WEEKS[1:], xlim=(-1.5, 9.5),
           xticks=[0, 3, 6, 9], ylim=(len(rows) - .5, -.5),
           xlabel="Intervention − control (points)")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=1.5)
    values = [f"{d:.2f} [{d-m:.2f}, {d+m:.2f}]".replace("-", "−")
              for d, m in zip(delta, margin)]
    cf.forest_columns(ax, rows, "Week", [("Estimate [95% CI]", values)],
                      right=.99, header_size=7.3, value_size=7.4)


CAPTION = (
    f"Synthetic data from two independent groups of {N} participants each. "
    "(A) Mean within-person score change from baseline over 12 weeks. "
    "(B) Week 12 changes for individual participants, with Gaussian kernel "
    f"densities truncated at the observed range for nonconstant samples. {cf.BOX_CAPTION} "
    "(C) Mean week 12 stimulus-locked event-related potentials at Pz, "
    "positive upward, after subtracting each participant's mean in the 200 ms "
    "before onset. The shaded P3 window spans 300–500 ms. "
    "(D) At each follow-up, Δ is the mean change in the intervention group minus "
    "the mean change in the control group. For these independent groups, "
    "SE(Δ) = √(SE₁² + SE₂²), where SE₁ and SE₂ are the standard errors of the "
    "respective group means. Bands in A and C and error bars in D show pointwise approximate "
    "95% confidence intervals (estimate ± 1.96 SE)."
)


def validate_inputs(changes, waves):
    """Validate the two aligned study matrices per group."""
    for group in GROUPS:
        scores, erp = changes[group], waves[group]
        if (scores.ndim != 2 or scores.shape[0] < 2 or scores.shape[1] != len(WEEKS)
                or erp.shape != (scores.shape[0], len(MS))):
            raise ValueError("Align the subjects and the visit and time grids first.")
        if not np.isfinite(scores).all() or not np.isfinite(erp).all():
            raise ValueError("This template assumes complete observations.")


def study_figure(changes, waves, palette=cf.PREFERRED_PALETTES[0]):
    """Two independent arms with paired visits, already baseline corrected.

    Supply group -> subject-by-visit scores and subject-by-time Pz amplitudes.
    Verify WEEKS, MS, the P3 window and plot limits for your study. Supply your
    own caption to cf.export. Adapt contrasts for paired arms or modeled CIs.
    """
    validate_inputs(changes, waves)
    theme = cf.style(palette, neural_maps=True)
    styles = cf.group_styles(theme, GROUPS, reference="Control", focus="Intervention")
    fig = plt.figure(figsize=(183 / 25.4, 137 / 25.4))
    fig._cleanfig_compact = True  # also fit the native size on the first auto layout
    for tag, x, y in [("A", .012, .99), ("B", .515, .99),
                      ("C", .012, .49), ("D", .515, .49)]:
        cf.panel(fig, tag, x, y)
    follow_up(fig.add_axes([.093, .600, .370, .350]), changes, styles)
    distributions(fig.add_axes([.600, .600, .374, .350]), changes, styles)
    potentials(fig.add_axes([.093, .105, .370, .350]), waves, styles)
    contrasts(fig.add_axes([.605, .105, .205, .310]), changes)
    # Do not clip values when the template is reused on a different scale.
    for index, ax in enumerate(fig.axes):
        coordinate = "x" if index == 3 else "y"
        lo, hi = getattr(ax.dataLim, "interval" + coordinate)
        a, b = getattr(ax, "get_" + coordinate + "lim")()
        if lo < a or hi > b:
            from matplotlib.ticker import MaxNLocator
            pad = .08 * (hi - lo)
            getattr(ax, coordinate + "axis").set_major_locator(MaxNLocator(5))
            getattr(ax, "set_" + coordinate + "lim")(min(a, lo-pad), max(b, hi+pad))
    return fig


def render(palette, out, *, width_mm=None, min_pt=None, grow=False):
    fig = study_figure(*simulate(), palette)
    try:
        cf.export(fig, out / f"study_{palette}", CAPTION,
                  width_mm=width_mm, min_pt=min_pt, grow=grow)
    finally:
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--palette", type=str.upper, choices=cf.BINARY_PALETTES,
                        default=cf.PREFERRED_PALETTES[0])
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--width-mm", type=float, help="Final figure width in mm (default 183)")
    parser.add_argument("--min-pt", type=float, help="Optional minimum text size in points")
    parser.add_argument("--grow", action="store_true", help="Allow extra height when panels wrap")
    args = parser.parse_args()
    render(args.palette, args.out, width_mm=args.width_mm, min_pt=args.min_pt, grow=args.grow)


if __name__ == "__main__":
    main()
