"""Statistical plots using NumPy and Matplotlib. Put scripts/ on sys.path.

Public functions return the figure. Supply ax= to compose single-axis plots
with room for their keys and labels. For two roles, names=(reference, focus).
Only DEMOS generates observations and pairs the plot with a sample caption.
"""
from collections.abc import Mapping

import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, MaxNLocator
import numpy as np

import cleanfig as cf


def _axis(ax, size=(3.65, 2.85), margins=(.17, .17, .95, .94)):
    if ax is None:
        fig, ax = plt.subplots(figsize=size)
        fig.subplots_adjust(*margins)
    return ax


def _roles(names):
    if isinstance(names, str) or len(names) != 2:
        raise ValueError("Supply reference and focus names.")
    ref, target = names
    return cf.group_styles(cf.style(), names, reference=ref, focus=target)


def _data(a, ndim=1, *, missing=False):
    a = np.ma.asarray(a, dtype=float).filled(np.nan)
    if a.ndim != ndim or not a.size or np.isinf(a).any() or (not missing and np.isnan(a).any()):
        raise ValueError(f"Expected nonempty {ndim}D numeric data. NaN allowed: {missing}.")
    return a


def _labels(labels, n):
    if (isinstance(labels, str) or len(labels) != n or len(set(labels)) != n
            or not all(isinstance(x, str) and x.strip() for x in labels)):
        raise ValueError(f"Supply {n} unique, nonempty labels.")


def paired(before, after, *, names=("Baseline", "Follow-up"), ylabel="Score (points)", ax=None):
    """Two ID-to-value mappings with identical keys. Check duplicate IDs before making dicts."""
    if (not isinstance(before, Mapping) or not isinstance(after, Mapping)
            or before.keys() != after.keys() or not before):
        raise ValueError("Both visits must contain exactly the same participant IDs.")
    values = _data([[before[k], after[k]] for k in before], 2)
    styles = _roles(names)
    ax = _axis(ax)
    ax.plot([0, 1], values.T, color="#ADB6BE", lw=.7, zorder=1)
    means = values.mean(axis=0)
    ax.plot([-.085, 0, 1, 1.085], np.repeat(means, 2), color="black", lw=1.45, zorder=2)
    for j, name in enumerate(names):
        s = styles[name]
        ax.scatter(np.full(len(values), j), values[:, j], s=17, color=s.color,
                   marker=s.marker, edgecolors="white", linewidths=.35, zorder=3)
        x = j + (-.085 if j == 0 else .085)
        ax.plot(x, means[j], "D", color="black", ms=4)
        ax.annotate(f"{means[j]:.1f}", (x, means[j]), (-6 if j == 0 else 6, 0),
                    textcoords="offset points", va="center", ha="right" if j == 0 else "left")
    ax.set_xticks([0, 1], names)
    ax.set(xlim=(-.38, 1.38), ylabel=ylabel)
    ax.margins(y=.09)
    return ax.figure


def distribution(reference, focus, *, names=("Control", "Intervention"),
                 ylabel="Score (points)", seed=41, ax=None):
    """Independent vectors. Equal peak widths. Omit the density for constant samples."""
    groups = (_data(reference), _data(focus))
    styles = _roles(names)
    rng = np.random.default_rng(seed)
    ax = _axis(ax, margins=(.17, .20, .96, .95))
    for j, (name, v) in enumerate(zip(names, groups)):
        s = styles[name]
        if np.ptp(v) > 0:
            h = 1.06 * v.std(ddof=1) * len(v) ** (-.2)
            y = np.linspace(v.min(), v.max(), 160)
            density = np.exp(-.5 * ((y[:, None] - v) / h) ** 2).mean(axis=1)
            edge = j - .07 - .33 * density / density.max()
            ax.fill_betweenx(y, edge, j - .07, color=s.color, alpha=.32, lw=0)
            ax.plot(edge, y, color=s.color, lw=1.1)
        ax.scatter(j + rng.uniform(.10, .38, len(v)), v, marker=s.marker,
                   color=s.color, s=12, linewidths=.3, edgecolors="white")
        _quartiles(ax, j, v)
    ax.set_xticks([0, 1], [f"{name}\n(n = {len(v)})" for name, v in zip(names, groups)])
    ax.set(xlim=(-.50, 1.50), ylabel=ylabel)
    ax.margins(y=.07)
    return ax.figure


def _quartiles(ax, x, v):
    low, median, high = np.percentile(v, [25, 50, 75])
    ax.plot([x, x], [low, high], color="black", lw=2.4)
    ax.plot(x, median, "o", color="black", mfc="white", ms=4)


def association(x, y, *, xlabel, ylabel, ax=None):
    """Aligned independent observations. Descriptive ordinary least squares with intercept."""
    x, y = _data(x), _data(y)
    if len(x) != len(y) or len(x) < 3 or not np.ptp(x) or not np.ptp(y):
        raise ValueError("Need at least three matched observations with variation on both axes.")
    color = cf.style().c[0]
    ax = _axis(ax)
    ax.scatter(x, y, color=color, s=19, edgecolors="white", linewidths=.4)
    slope, intercept = np.polyfit(x, y, 1)
    domain = np.array([x.min(), x.max()])
    ax.plot(domain, intercept + slope * domain, color="black", lw=1.3,
            label=f"OLS  (slope = {slope:.2f})")
    ax.legend(loc="best")
    ax.set(xlabel=xlabel, ylabel=ylabel)
    ax.margins(.08, .12)
    return ax.figure


def forest(labels, estimate, low, high, *, xlabel, row_header="Outcome", interval="95% CI",
           ratio=False, decimals=2, ax=None):
    """Aligned estimates and supplied interval limits. Pass raw positive ratios for a log axis."""
    estimate, low, high = map(_data, (estimate, low, high))
    n = len(estimate)
    _labels(labels, n)
    if len(low) != n or len(high) != n or (low > high).any():
        raise ValueError("Each estimate needs ordered lower and upper bounds.")
    if ratio and min(low.min(), estimate.min()) <= 0:
        raise ValueError("Ratio estimates and interval bounds must be positive.")
    theme = cf.style()
    height = 1.14 + .34 * n
    ax = _axis(ax, (7.05, height), (.22, .45 / height, .67, 1 - .37 / height))
    if ratio:
        ax.set_xscale("log")
    ax.axvline(1 if ratio else 0, ls="--", color=theme.muted, lw=.85)
    rows = np.arange(n)
    ax.hlines(rows, low, high, color=theme.c[0], lw=1.55)
    ax.plot(estimate, rows, "D", color=theme.c[0], ms=5, mec="white", mew=.4)
    if ratio:
        left, right = ax.get_xlim()
        if right / left < 5:
            ticks = 1 + MaxNLocator(5).tick_values(left - 1, right - 1)
            ax.set_xticks(ticks[(ticks >= left) & (ticks <= right)])
        else:
            ax.xaxis.set_major_locator(LogLocator(subs=(1, 2, 5) if right / left < 500 else (1,)))
        ax.xaxis.set_major_formatter("{x:g}")
        ax.minorticks_off()
    ax.set(ylim=(n - .45, -.55), xlabel=xlabel)
    ax.set_yticks(rows, labels)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=10)
    for x, title in [(0, row_header), (1.19, "Estimate"), (1.49, interval)]:
        t = ax.annotate(title, (x, 1), xycoords="axes fraction", va="bottom",
                        ha="right" if x == 0 else "center", textcoords="offset points",
                        xytext=(-10 if x == 0 else 0, 6))
        cf.mark_label(cf.key_label(t), "header")
    for j, v, lo, hi in zip(rows, estimate, low, high):
        for x, value in [(1.19, f"{v:.{decimals}f}"), (1.49, f"[{lo:.{decimals}f}, {hi:.{decimals}f}]")]:
            ax.text(x, j, value.replace("-", "−"), transform=ax.get_yaxis_transform(),
                    ha="center", va="center")
    return ax.figure


def _summaries(reference, focus, n_columns, *, missing=False):
    summaries = []
    for group in (reference, focus):
        data = _data(group, 2, missing=missing)
        count = np.isfinite(data).sum(axis=0)
        if data.shape[1] != n_columns or count.min() < 2:
            raise ValueError("Each group needs one column per level with at least two participants.")
        se = np.nanstd(data, axis=0, ddof=1) / np.sqrt(count)
        summaries.append((np.nanmean(data, axis=0), se, count))
    return summaries


def _profiles(ax, x, summaries, styles, *, counts):
    keys = []
    for j, (name, (mean, se, n)) in enumerate(zip(styles, summaries)):
        s = styles[name]
        label = name if counts else f"{name} (n = {n[0]})"
        positions = x if counts else x + (j - .5) * .09
        bars = ax.errorbar(positions, mean, yerr=se, color=s.color, ls=s.linestyle,
                           lw=s.linewidth, marker=s.marker, ms=5, capsize=3, elinewidth=.95)
        keys.append((bars.lines[0], label))
        if counts:
            y = -.26 - j * .12
            header = ax.text(-.04, y, f"{name}, n", transform=ax.transAxes,
                             va="center", ha="right", fontsize=7.3)
            cf.mark_label(cf.key_label(header), "header")
            for xx, value in zip(x, n):
                ax.text(xx, y, str(value), transform=ax.get_xaxis_transform(),
                        va="center", ha="center")
    ax.legend(*zip(*keys), loc="lower center", bbox_to_anchor=(.5, 1.02), ncol=2, borderaxespad=0)
    ax.margins(.08, .17)


def trajectory(weeks, reference, focus, *, names=("Control", "Intervention"),
               ylabel="Score (points)", ax=None):
    """Participants × weeks, NaN for missed visits. Observed means ± SEM at each week."""
    weeks = _data(weeks)
    if len(weeks) < 2 or (np.diff(weeks) <= 0).any():
        raise ValueError("Supply at least two strictly increasing weeks.")
    stats = _summaries(reference, focus, len(weeks), missing=True)
    styles = _roles(names)
    ax = _axis(ax, (5.05, 3.27), (.23, .29, .96, .85))
    _profiles(ax, weeks, stats, styles, counts=True)
    ax.set(xticks=weeks, xlabel="Week", ylabel=ylabel)
    return ax.figure


def interaction(conditions, reference, focus, *, names=("Control", "Intervention"),
                ylabel="Score (points)", ax=None):
    """Complete participants × conditions per group. Cell means ± SEM, no interaction test."""
    _labels(conditions, len(conditions))
    if len(conditions) < 2:
        raise ValueError("Supply two or more conditions.")
    stats = _summaries(reference, focus, len(conditions))
    styles = _roles(names)
    ax = _axis(ax, (4.42, 2.91), (.15, .14, .95, .84))
    x = np.arange(len(conditions))
    _profiles(ax, x, stats, styles, counts=False)
    ax.set_xticks(x, conditions)
    ax.set(xlim=(-.35, len(x) - .65), ylabel=ylabel)
    return ax.figure


def behavior(conditions, rt_ms, accuracy, *, seed=17):
    """Matched participant × condition summaries. Positive RT in ms, accuracy as fractions."""
    rt, acc = _data(rt_ms, 2), _data(accuracy, 2)
    _labels(conditions, rt.shape[1])
    if rt.shape != acc.shape or rt.min() <= 0 or acc.min() < 0 or acc.max() > 1:
        raise ValueError("Check matching shapes, RT > 0 and accuracy between 0 and 1.")
    k = len(conditions)
    styles = cf.group_styles(cf.style(n_groups=k), conditions, focus=[])
    jitter = np.random.default_rng(seed).uniform(.09, .34, size=rt.shape)
    fig, axes = plt.subplots(1, 2, figsize=(7.12, 2.94))
    fig.subplots_adjust(left=.10, right=.98, bottom=.16, top=.88, wspace=.35)
    for ax, letter, x, data, ylabel in zip(axes, "AB", (.013, .507), (rt, acc * 100),
                                          ("Reaction time (ms)", "Accuracy (%)")):
        cf.panel(fig, letter, x, .98)
        for j, name in enumerate(conditions):
            s = styles[name]
            ax.scatter(j + jitter[:, j] - .16, data[:, j], color=s.color, marker=s.marker,
                       s=13, edgecolors="white", linewidths=.35)
            _quartiles(ax, j - .18, data[:, j])
        ax.set_xticks(range(k), conditions)
        ax.set(xlim=(-.5, k - .5), ylabel=ylabel)
        ax.margins(y=.07)
    return fig


def _demo_paired():
    rng = np.random.default_rng(201)
    before = rng.normal(48, 6, 22)
    after = before + rng.normal(6, 5, len(before))
    fig = paired(dict(enumerate(before)), {i: after[i] for i in rng.permutation(len(before))})
    return fig, ("Simulated scores from 22 participants. Gray lines link each participant’s "
                 "baseline and follow-up scores by ID. The black line and diamonds show means.")


def _demo_distribution():
    rng = np.random.default_rng(202)
    fig = distribution(rng.normal(51, 6, 48), rng.normal(57, 8, 52))
    return fig, ("Simulated scores in two independent groups. Each dot represents one participant. "
                 "Open circles and bars show medians and interquartile ranges. Gaussian kernel "
                 "densities use bandwidth 1.06 SD × n^(−1/5), with equal peak width and tails "
                 "truncated to the observed range.")


def _demo_association():
    rng = np.random.default_rng(203)
    x = rng.uniform(1, 12, 64)
    y = 37 + 1.9 * x + rng.normal(0, 6, len(x))
    fig = association(x, y, xlabel="Practice time (h)", ylabel="Test score (points)")
    return fig, (f"Simulated practice time and scores for 64 participants, one point per person. "
                 f"The ordinary least squares line includes an intercept. Pearson r = "
                 f"{np.corrcoef(x, y)[0, 1]:.2f}.")


def _demo_forest():
    rng = np.random.default_rng(204)
    labels = ["Attention", "Working memory", "Processing speed", "Verbal recall", "Inhibition"]
    change = rng.normal([2, 3, -.7, 1, 2], [5, 7, 6, 4, 8], (56, 5))
    samples = rng.integers(0, len(change), (2000, len(change)))
    low, high = np.percentile(change[samples].mean(axis=1), [2.5, 97.5], axis=0)
    fig = forest(labels, change.mean(axis=0), low, high, xlabel="Mean change (points)")
    return fig, ("Simulated follow-up minus baseline scores for 56 participants. Diamonds show "
                 "mean changes. Lines show pointwise 95% percentile bootstrap confidence intervals "
                 "from 2,000 resamples of participants. The dashed line marks zero change.")


def _demo_trajectory():
    rng = np.random.default_rng(205)
    weeks = np.array([0, 2, 4, 6, 8, 12])

    def visits(n, gain):
        scores = rng.normal(50, 4, (n, 1)) + gain * (1 - np.exp(-weeks / 5))
        scores += rng.normal(0, 2, scores.shape)
        scores[weeks > rng.choice([4, 6, 8, 12], (n, 1), p=[.05, .05, .1, .8])] = np.nan
        return scores

    fig = trajectory(weeks, visits(36, 4), visits(38, 11))
    return fig, ("Simulated longitudinal scores. Circles and squares show observed control and "
                 "intervention means, respectively. Bars span ±1 SEM across participants at each "
                 "week. Counts exclude missed visits. No values were imputed.")


def _demo_behavior():
    rng = np.random.default_rng(206)
    rt = rng.normal(430, 34, (32, 1)) + rng.normal([0, 31, 87], 20, (32, 3))
    acc = rng.binomial(80, [.965, .934, .855], (32, 3)) / 80
    fig = behavior(["Congruent", "Neutral", "Incongruent"], rt, acc)
    return fig, ("Simulated summaries for 32 participants in each condition. Points show "
                 "(A) individual mean correct-trial reaction time and (B) accuracy across 80 trials "
                 "per condition. Open circles and bars show medians and interquartile ranges.")


def _demo_interaction():
    rng = np.random.default_rng(207)

    def scores(n, profile):
        return rng.normal(0, 4, (n, 1)) + rng.normal(profile, 3, (n, 3))

    fig = interaction(["Low load", "Medium load", "High load"],
                      scores(32, [76, 68, 55]), scores(30, [73, 70, 65]))
    return fig, ("Simulated scores for two independent groups. The same participants completed "
                 "all three conditions within each group. Circles and squares show control and "
                 "intervention means, respectively. Bars span ±1 SEM across participants in each cell.")


DEMOS = {
    "paired": _demo_paired,
    "distribution": _demo_distribution,
    "association": _demo_association,
    "forest": _demo_forest,
    "trajectory": _demo_trajectory,
    "behavior": _demo_behavior,
    "interaction": _demo_interaction,
}
