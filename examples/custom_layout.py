"""Reproduce a 3:2 row above a full-width plot using only the public helpers."""
import argparse
from pathlib import Path
import sys

import matplotlib as mpl
if __name__ == "__main__":
    mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/clean-research-figures/scripts"))
import cleanfig as cf


def simulate():
    rng = np.random.default_rng(1705)
    hours = rng.uniform(1, 12, (3, 32))
    shifts = np.array([[0]*4, [2, 3, -1, 2], [5, 3, 0, -2]])
    scores = 55 + 1.1*(hours[:, :, None]-6) + rng.normal(0, 7, (3, 32, 4)) + shifts[:, None, :]
    return hours, scores


def effects(west, east):
    # Equal group sizes in this simulation. Resample participants, keeping outcomes paired.
    def standardized(a, b):
        pooled = np.sqrt((a.var(-2, ddof=1) + b.var(-2, ddof=1))/2)
        return (a.mean(-2) - b.mean(-2)) / pooled

    rng = np.random.default_rng(583)
    n = len(west)
    draws = standardized(west[rng.integers(n, size=(5000, n))],
                         east[rng.integers(n, size=(5000, n))])
    low, high = np.percentile(draws, [2.5, 97.5], axis=0)
    return standardized(west, east), low, high


def render(out):
    groups = ["East", "North", "West"]
    measures = ["Attention", "Recall", "Planning", "Flexibility"]
    theme = cf.style(n_groups=len(groups))
    styles = cf.group_styles(theme, groups, focus=[])
    hours, scores = simulate()
    attention = scores[:, :, 0]
    d, low, high = effects(scores[2], scores[0])

    # These initial rectangles identify panel ownership and reading order.
    fig = plt.figure(figsize=(210/25.4, 136/25.4))
    for tag, x, y in [("A", .01, .99), ("B", .46, .99), ("C", .01, .49)]:
        cf.panel(fig, tag, x, y)
    a = fig.add_axes([.075, .595, .35, .34])
    b = fig.add_axes([.57, .595, .235, .34])
    c = fig.add_axes([.075, .095, .9, .345])

    jitter = np.random.default_rng(41)
    for i, group in enumerate(groups):
        style = styles[group]
        values = attention[i]
        y = np.linspace(values.min(), values.max(), 160)
        h = 1.06 * values.std(ddof=1) * len(values)**(-.2)
        density = np.exp(-.5 * ((y[:, None] - values)/h)**2).mean(axis=1)
        edge = i - .14 - .29*density/density.max()
        a.fill_betweenx(y, edge, i-.14, color=style.color, alpha=.32, lw=0)
        a.plot(edge, y, color=style.color, lw=1.1)
        marker = dict(marker=style.marker, color=style.color, edgecolors="white")
        a.scatter(i+jitter.uniform(.15, .43, len(values)), values, s=12, linewidths=.3, **marker)
        cf.distribution_box(a, i, values, color=style.color, flanked=True, points_shown=True)
        c.scatter(hours[i], values, s=19, linewidths=.4, label=group, **marker)
    a.set_xticks(range(3), [f"{g}\n(n = {len(v)})" for g, v in zip(groups, attention)])
    a.set_xlim(-.5, 2.5)
    for ax in (a, c):
        ax.set(ylabel="Attention score (points)", ylim=(30, 90), yticks=range(30, 91, 10))

    def fmt(value):
        return f"{value:.2f}".replace("-", "−")

    rows = np.arange(len(measures))
    b.axvline(0, ls="--", color=theme.muted, lw=.85)
    b.hlines(rows, low, high, color="black", lw=1.55)
    b.plot(d, rows, "D", color="black", ms=5, mec="white", mew=.4)
    b.set(ylim=(3.55, -.55), xlabel="Cohen’s d")
    b.set_yticks(rows, measures)
    b.spines["left"].set_visible(False)
    b.tick_params(axis="y", length=0, pad=6)
    cf.forest_columns(b, rows, "Outcome", [
        ("Estimate", [fmt(v) for v in d]),
        ("95% CI", [f"[{fmt(l)}, {fmt(h)}]" for l, h in zip(low, high)]),
    ])

    slope, intercept = np.polyfit(hours.ravel(), attention.ravel(), 1)
    domain = np.array([hours.min(), hours.max()])
    r = np.corrcoef(hours.ravel(), attention.ravel())[0, 1]
    c.plot(domain, intercept+slope*domain, color="black", lw=1.3, zorder=0)
    c.text(.02, .92, f"Pearson r = {r:.2f}", transform=c.transAxes, ha="left", va="center")
    c.set(xlabel="Practice time (h)", xlim=(0, 13), xticks=range(0, 13, 2))
    c.legend(loc="upper right", ncol=3)

    caption = (
        "Simulated data from 96 independent participants in three cohorts. "
        "(A) The half-violins show Gaussian kernel densities over the observed range. "
        "Each point represents one participant. " + cf.BOX_CAPTION + " "
        "(B) Diamonds show the mean difference (West minus East) divided by the pooled "
        "within-cohort standard deviation for each outcome. Lines show pointwise 95% "
        "percentile bootstrap intervals from 5,000 resamples of participants within cohorts. "
        "The dashed line marks zero. (C) Practice time and attention score for each participant. "
        "Circles, squares and triangles denote East, North and West in both A and C. "
        "The line shows the pooled ordinary least squares fit with an intercept. "
        "Pearson’s r is the unadjusted correlation across all participants."
    )
    try:
        cf.export(fig, Path(out)/"custom_layout", caption, row_ratios=((3, 2), (1,)), grow=True)
    finally:
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    render(parser.parse_args().out)
