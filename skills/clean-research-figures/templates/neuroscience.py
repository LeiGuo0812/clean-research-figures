"""Reusable neural plots. The no-argument demos supply synthetic data and captions."""

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
import numpy as np

import cleanfig as cf


def _time_axes(ax):
    if ax is None:
        ax = plt.figure(figsize=(6, 3.1)).add_axes([.115, .18, .705, .74])
    ax.set_xlabel("Time from stimulus (ms)")
    return ax


def _event(ax, x, text, **kwargs):
    label = ax.text(x, 1.03, text, transform=ax.get_xaxis_transform(),
                    va="bottom", fontsize=7.35, **kwargs)
    cf.mark_label(cf.key_label(label), "event")


def plot_erp(ms, standard, target, *, window=(300, 500), channel="Pz", ax=None):
    """Plot two participant × time arrays in µV at increasing times in ms.

    Supply baseline-corrected participant averages with stimulus onset at zero.
    The P3 window is a pair of endpoints in ms. Bands span ±1.96 between-person SEM.
    """
    theme = cf.style()
    styles = cf.group_styles(theme, ["Standard", "Target"], reference="Standard", focus="Target")
    ms = np.asarray(ms, float)
    data = np.asarray([standard, target], float)
    if (ms.ndim != 1 or ms.size < 2 or not np.isfinite(ms).all()
            or not np.all(np.diff(ms) > 0) or data.ndim != 3
            or data.shape[1] < 2 or data.shape[2] != ms.size or not np.isfinite(data).all()):
        raise ValueError("Supply two complete, matched participant × time arrays (n ≥ 2).")
    start, end = window
    if not ms[0] < 0 <= start < end <= ms[-1]:
        raise ValueError("Include pre-stimulus data and a P3 window inside the epoch.")
    ax = _time_axes(ax)
    ax.axvspan(start, end, fc="#E8EDF2", lw=0)
    ax.axhline(0, color=theme.line, lw=.7)
    ax.axvline(0, color=theme.muted, lw=.8, ls="--")
    _event(ax, 0, "Stimulus", ha="center")
    _event(ax, (start + end) / 2, f"P3  {start:g}–{end:g} ms", ha="center")
    for name, samples in zip(("Standard", "Target"), data):
        s = styles[name]
        mean = samples.mean(axis=0)
        margin = 1.96 * samples.std(axis=0, ddof=1) / np.sqrt(len(samples))
        ax.fill_between(ms, mean - margin, mean + margin, color=s.color, lw=0, alpha=.2)
        ax.plot(ms, mean, label=name, color=s.color, ls=s.linestyle, lw=s.linewidth,
                path_effects=s.stroke())
    ax.set(xlim=(ms[0], ms[-1]), ylabel=f"{channel} amplitude (µV)")
    ax.margins(y=.1)
    ax.legend(loc="upper left", bbox_to_anchor=(1.015, 1), borderaxespad=0)
    return ax.figure


def erp():
    rng = np.random.default_rng(720)
    ms = np.arange(-200, 801, 4)
    latency = rng.normal(0, 15, (36, 1))

    def peak(center, width):
        return np.exp(-.5 * ((ms - center - latency) / width) ** 2)

    early = 2.2 * peak(85, 18) - 4 * peak(140, 22) + 3 * peak(198, 26) - 2.6 * peak(255, 33)

    def condition(amplitude):
        noise = rng.normal(0, .83, (36, 41))
        knots = np.linspace(ms[0], ms[-1], noise.shape[1])
        drift = np.array([np.interp(ms, knots, row) for row in noise])
        y = (early + rng.normal(amplitude, 1.6, (36, 1)) * peak(396, 68)
             - 1.05 * peak(603, 40) + drift + rng.normal(0, .24, (36, len(ms))))
        return y - y[:, ms < 0].mean(axis=1, keepdims=True)

    fig = plot_erp(ms, condition(2.1), condition(6.3))
    return fig, (
        "Simulated Pz potentials in 36 participants, positive upward. Each input trace "
        "represents one participant’s condition average, centered on the mean from "
        "−200 ms up to but excluding stimulus onset. The simulation uses an ideal zero "
        "reference. Blue dashed and gold solid curves show standard and target means. "
        "Bands show pointwise approximate 95% confidence intervals (mean ± 1.96 SEM "
        "across participants). Gray shading marks the 300–500 ms P3 window."
    )


def plot_time_frequency(ms, hz, db, *, limit, channel="Pz", ax=None, cax=None):
    """Map signed dB changes [frequency, time] at increasing bin centers.

    Pass the common positive dB limit. When composing panels, provide both
    the data axes and a dedicated vertical colorbar axes to keep time aligned.
    """
    theme = cf.style(neural_maps=True)
    ms, hz = np.asarray(ms, float), np.asarray(hz, float)
    db = np.ma.masked_invalid(np.ma.asarray(db, dtype=float))
    for bins in (ms, hz):
        if (bins.ndim != 1 or bins.size < 2 or not np.isfinite(bins).all()
                or not np.all(np.diff(bins) > 0)):
            raise ValueError("Supply increasing, finite time and frequency centers.")
    if db.shape != (len(hz), len(ms)) or not ms[0] < 0 < ms[-1]:
        raise ValueError("Expected frequency × time samples spanning stimulus onset.")
    if db.count() and np.ma.abs(db).max() > limit:
        raise ValueError("Increase the common dB limit to cover all values.")
    ax = _time_axes(ax)
    if cax is None:
        cax = ax.inset_axes([1.042, 0, .03, 1])
    field = ax.pcolormesh(ms, hz, db, shading="nearest", rasterized=True,
                          cmap=theme.div.with_extremes(bad="#BFBFBF"),
                          norm=cf.signed_norm(limit=limit))
    ax.set(xlim=(ms[0], ms[-1]), ylabel=f"{channel} frequency (Hz)")
    ax.axvline(0, ls="--", color=theme.muted, lw=.8)
    _event(ax, 0, "Stimulus", ha="center")
    ax.figure.colorbar(field, cax=cax, label="Power change (dB)", ticks=np.linspace(-limit, limit, 5))
    return ax.figure


def time_frequency():
    rng = np.random.default_rng(294)
    ms, hz = np.arange(-200, 801, 4), np.linspace(2, 36, 137)
    t, f = np.meshgrid(ms, hz)

    def burst(x, y, dt, df):
        return np.exp(-.5 * (((t - x) / dt) ** 2 + ((f - y) / df) ** 2))

    db = (2.5 * burst(158, 6.5, 70, 2.1) - 2.65 * burst(430, 11, 125, 2.2)
          - 1.4 * burst(270, 22, 94, 4) + 1.5 * burst(653, 20, 84, 3.5))
    for _ in range(28):
        db += .06 * np.sin(t / rng.uniform(10, 44) + f * rng.uniform(-2, 2) + rng.uniform(0, 6))
    db -= 10 * np.log10((10 ** (db[:, ms < 0] / 10)).mean(axis=1, keepdims=True))
    fig = plot_time_frequency(ms, hz, db, limit=3)
    return fig, (
        "Simulated stimulus-locked Pz power. At each frequency, change equals "
        "10 log₁₀(power / mean baseline power), using −200 ≤ time < 0 ms. "
        "Red marks increases and blue decreases from baseline. The dashed line "
        "marks stimulus onset. The field is simulated directly without hypothesis tests."
    )


def plot_roi(regions, left, right, *, xlabel="Cortical thickness (mm)", ax=None):
    """Plot paired participant × region measurements, keeping the supplied ROI order."""
    theme = cf.style()
    styles = cf.group_styles(theme, ["Left", "Right"], focus=[])
    data = np.asarray([left, right], float)
    if (data.ndim != 3 or data.shape[1] < 2 or data.shape[2] != len(regions)
            or not len(regions) or not np.isfinite(data).all()):
        raise ValueError("Supply complete left/right participant × region arrays (n ≥ 2).")
    if ax is None:
        height = max(2.6, 1.15 + .39 * len(regions))
        ax = plt.figure(figsize=(5.3, height)).add_axes([.25, .17, .71, .70])
    rows = np.arange(len(regions))
    for name, samples, dy in zip(("Left", "Right"), data, (-.145, .145)):
        s = styles[name]
        margin = 1.96 * samples.std(axis=0, ddof=1) / np.sqrt(len(samples))
        ax.errorbar(samples.mean(axis=0), rows + dy, xerr=margin, fmt=s.marker,
                    color=s.color, mec=s.edge, ms=5, capsize=2.5, lw=1.4, label=name)
    ax.set(yticks=rows, yticklabels=regions, ylim=(len(rows) - .5, -.5), xlabel=xlabel)
    ax.tick_params(axis="y", length=0, pad=6)
    ax.spines["left"].set_visible(False)
    ax.margins(x=.09)
    ax.legend(ncols=2, loc="lower center", bbox_to_anchor=(.5, 1.01))
    return ax.figure


def roi():
    rng = np.random.default_rng(108)
    regions = ["Superior frontal", "Precentral", "Postcentral", "Inferior parietal",
               "Superior temporal", "Lateral occipital", "Insula"]
    shared = np.array([2.68, 2.53, 2.19, 2.41, 2.72, 2.26, 2.85]) + rng.normal(0, .16, (42, 7))
    left = shared + rng.normal(0, .10, shared.shape)
    right = shared + [.06, -.09, .04, .12, -.06, -.02, .07] + rng.normal(0, .10, shared.shape)
    return plot_roi(regions, left, right), (
        "Simulated cortical thickness in 42 participants with bilateral measurements. "
        "Circles and squares show the left and right hemisphere means. Whiskers give "
        "approximate 95% confidence intervals for each mean (±1.96 SEM across participants). "
        "A hemispheric contrast requires the paired differences."
    )


def _connectivity():
    # A shared illustrative mapping, independent of standard atlas colors.
    colors = cf.neuro_category_palettes()["CR01"]["colors"]
    modules = {"Visual": colors[5], "Sensorimotor": colors[1], "Default mode": colors[3]}
    labels = ["V1", "V2", "MT", "M1", "S1", "SMA", "PCC", "mPFC", "ANG"]
    membership = dict(zip(labels, np.repeat(list(modules), 3)))
    rng = np.random.default_rng(628)
    sources = rng.normal(size=(12, 240))
    weights = np.array([[1, .1, -.35], [1, .15, -.15], [.8, .5, 0],
                        [.4, 1, .15], [.05, 1, 0], [0, 1, .5],
                        [-.5, 0, 1], [-.65, .1, 1], [-.4, .4, .9]])
    corr = np.corrcoef(weights @ sources[:3] + .65 * sources[3:])
    return corr, labels, membership, modules


def _connections(corr, labels, membership, modules):
    r = np.ma.masked_invalid(np.ma.asarray(corr, dtype=float)).filled(np.nan)
    n = len(labels)
    if (n < 2 or len(set(labels)) != n or r.shape != (n, n)
            or not np.allclose(r, r.T, equal_nan=True) or np.any(np.abs(r) > 1)):
        raise ValueError("Expected a symmetric correlation matrix with one unique ID per row.")
    return r, [modules[membership[name]] for name in labels]


def plot_network(corr, labels, membership, modules, *, annotate=True):
    """Plot symmetric Pearson r in supplied ID order. Use short labels for both axes.

    membership maps region IDs to module IDs and modules maps module IDs to
    approved colors. Gray denotes unavailable cells. Use annotate=False only when no existing or requested cell labels need preserving.
    """
    theme = cf.style(neural_maps=True)
    r, colors = _connections(corr, labels, membership, modules)
    fig = plt.figure(figsize=(4.95, 4.35))
    ax = fig.add_axes([.16, .11, .65, .65 * 4.95 / 4.35])
    img = ax.imshow(r, cmap=theme.div.with_extremes(bad="#BFBFBF"),
                    norm=cf.signed_norm(limit=1), interpolation="nearest")
    ids = np.arange(len(labels))
    ax.set(xticks=ids, xticklabels=labels, yticks=ids, yticklabels=labels)
    ax.tick_params(length=0, pad=5)
    ax.tick_params(axis="y", pad=12)
    ax.spines[:].set_visible(False)
    for i, color in enumerate(colors):
        for xy, w, h, transform in [
            ((i - .5, 1.01), 1, .023, ax.get_xaxis_transform()),
            ((-.033, i - .5), .023, 1, ax.get_yaxis_transform()),
        ]:
            ax.add_patch(Rectangle(xy, w, h, transform=transform, fc=color, lw=0, clip_on=False))
    if annotate:
        for (i, j), value in np.ndenumerate(r):
            ink = "white" if cf.luminance(img.to_rgba(value)) < .18 else "black"
            text = f"{value:.2f}".replace("-", "−") if np.isfinite(value) else "NA"
            ax.text(j, i, text, color=ink, ha="center", va="center", fontsize=7.1)
    handles = [Patch(fc=c, label=m) for m, c in modules.items()]
    ax.legend(handles=handles, ncols=len(handles), loc="lower center", bbox_to_anchor=(.5, 1.06),
              handlelength=1.2, columnspacing=1.5)
    fig.colorbar(img, cax=fig.add_axes([.845, .11, .022, .65 * 4.95 / 4.35]),
                 ticks=[-1, -.5, 0, .5, 1], label="Pearson r")
    return fig


def network():
    return plot_network(*_connectivity()), (
        "Pearson correlations of nine simulated regional signals over 240 time points. "
        "Both axes follow the same module order, with blue, orange and green strips "
        "for visual, sensorimotor and default mode regions. Matrix cells use an "
        "independent scale from −1 (blue) through zero (near white) to +1 (red). "
        "The diagonal shows self-correlations. Module assignments are illustrative."
    )


def plot_edges(corr, labels, membership, modules, *, threshold):
    """Draw undirected edges with |r| ≥ threshold in the order used by plot_network.

    Supply the same four inputs as plot_network. Missing and zero edges are omitted.
    Circular positions give no spatial coordinates. All nodes have equal size.
    """
    theme = cf.style(neural_maps=True)
    r, colors = _connections(corr, labels, membership, modules)
    if not 0 <= threshold <= 1:
        raise ValueError("Use a threshold in [0, 1].")
    fig = plt.figure(figsize=(5.15, 3.65))
    ax = fig.add_axes([.035, .025, .67, .95])
    ax.set(aspect="equal", xlim=(-1.3, 1.3), ylim=(-1.3, 1.3))
    ax.set_axis_off()
    theta = np.pi / 2 - np.arange(len(labels)) * 2 * np.pi / len(labels)
    xy = np.stack([np.cos(theta), np.sin(theta)], axis=1)
    sign = {True: (theme.div(1.), "-"), False: (theme.div(0.), "--")}
    for i, j in zip(*np.where(np.triu((np.abs(r) >= threshold) & (r != 0), k=1))):
        color, ls = sign[r[i, j] > 0]
        ax.plot(*xy[[i, j]].T, color=color, ls=ls, lw=3.75 * abs(r[i, j]), zorder=1)
    ax.scatter(*xy.T, s=150, color=colors, edgecolors="white", lw=1, zorder=2)
    for name, (x, y) in zip(labels, xy):
        label = ax.text(1.23 * x, 1.18 * y, name, ha="center", va="center", fontsize=7.35)
        cf.mark_label(cf.key_label(label), "location")
    nodes = [Line2D([], [], ls="", marker="o", ms=11, color=c, label=m) for m, c in modules.items()]
    lines = [Line2D([], [], ls=ls, color=c, label="Positive" if pos else "Negative")
             for pos, (c, ls) in sign.items()]
    widths = [Line2D([], [], color=theme.muted, lw=3.75 * v, label=f"{v:g}") for v in (.4, .8)]
    for y, title, handles in [(.97, "Module", nodes), (.62, "Edge sign", lines),
                              (.34, "Strength |r|", widths)]:
        fig.legend(handles=handles, title=title, loc="upper left", bbox_to_anchor=(.705, y),
                   alignment="left", labelspacing=.68)
    return fig


def edges():
    return plot_edges(*_connectivity(), threshold=.40), (
        "Schematic graph of nine simulated regional signals (240 time points). "
        "Equal-sized nodes denote regions, arranged clockwise by module from V1. "
        "Positions have no anatomical meaning. Each undirected edge represents a "
        "Pearson correlation with |r| ≥ 0.40, excluding self-correlations. "
        "Solid red and dashed blue edges show positive and negative correlations. "
        "Width is proportional to |r|. The display threshold has no inferential role."
    )


DEMOS = {"erp": erp, "time_frequency": time_frequency, "network": network, "roi": roi, "edges": edges}
