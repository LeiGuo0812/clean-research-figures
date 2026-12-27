"""Descriptive survival and binary prediction plots. Only the demos simulate data."""
from collections.abc import Mapping

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

import cleanfig as cf


def _vector(x, *, binary=False):
    x = np.ma.asarray(x, dtype=float).filled(np.nan)
    if x.ndim != 1 or not x.size or not np.isfinite(x).all():
        raise ValueError("Supply nonempty finite vectors with no missing values.")
    if binary and not np.isin(x, (0, 1)).all():
        raise ValueError("Use 0 and 1 for binary outcomes or event indicators.")
    return x


def _km(group):
    time, event = group
    time, event = _vector(time), _vector(event, binary=True)
    if len(time) != len(event) or (time < 0).any():
        raise ValueError("Each nonnegative follow-up time needs one event indicator.")
    t, index, counts = np.unique(time, return_inverse=True, return_counts=True)
    events = np.bincount(index.ravel(), weights=event)
    # All subjects leaving at t are still at risk just before the events at t.
    risk = counts[::-1].cumsum()[::-1]
    return t, np.cumprod(1 - events / risk), counts > events, np.sort(time)


def survival(reference, focus, *, names=("Control", "Intervention"),
             ticks=None, xlabel="Time (months)", ax=None):
    """Two (time, event) pairs, one row per person, common origin, no delayed entry.

    Event 1 indicates failure, 0 right censoring. Assume independent censoring.
    Plot a tick at the post-event survival for each distinct censoring time.
    Counts at t include every participant whose observed time is at least t.
    """
    if isinstance(names, str) or len(names) != 2:
        raise ValueError("Provide two group names, reference then focus.")
    styles = cf.group_styles(cf.style(), names, reference=names[0], focus=names[1])
    curves = [_km(reference), _km(focus)]
    end = max(curve[0][-1] for curve in curves)
    ticks = np.linspace(0, end or 1, 7) if ticks is None else _vector(ticks)
    if len(ticks) < 2 or ticks[0] < 0 or (np.diff(ticks) <= 0).any():
        raise ValueError("Choose at least two increasing nonnegative time ticks.")
    if ax is None:
        ax = plt.figure(figsize=(5.5, 3.68)).add_axes([.21, .32, .74, .55])
    keys = []
    for j, (name, (t, prob, censored, observed)) in enumerate(zip(names, curves)):
        s = styles[name]
        line, = ax.step(np.r_[0, t], np.r_[1, prob], where="post", label=name,
                        color=s.color, lw=s.linewidth, ls=s.linestyle)
        keys.append(line)
        ax.plot(t[censored], prob[censored], "|", color=s.color, ms=6, mew=1, clip_on=False)
        y = -.35 - .12 * j
        label = ax.text(-.06, y, name, transform=ax.transAxes, ha="right", va="center")
        cf.mark_label(cf.key_label(label), "condition")
        for x, count in zip(ticks, len(observed) - np.searchsorted(observed, ticks)):
            ax.text(x, y, str(count), transform=ax.get_xaxis_transform(), ha="center", va="center")
    header = ax.text(-.06, -.23, "No. at risk", transform=ax.transAxes, ha="right", va="center")
    cf.mark_label(cf.key_label(header), "header")
    if any(curve[2].any() for curve in curves):
        keys.append(Line2D([], [], marker="|", ms=6, color="black", ls="none", label="Censored"))
    ax.legend(handles=keys, ncol=len(keys), loc="lower center", bbox_to_anchor=(.5, 1))
    ax.set(xlim=(0, max(end, ticks[-1]) * 1.018), xticks=ticks, xlabel=xlabel,
           ylim=(0, 1.04), yticks=np.linspace(0, 1, 6), ylabel="Survival probability")
    return ax.figure


def _roc(y, p):
    # Move all observations tied at a threshold together. Trapezoids give ties half credit.
    _, index, counts = np.unique(p, return_inverse=True, return_counts=True)
    positive = np.bincount(index.ravel(), weights=y)
    tp = np.r_[0, positive[::-1].cumsum()]
    fp = np.r_[0, (counts - positive)[::-1].cumsum()]
    fpr, tpr = fp / fp[-1], tp / tp[-1]
    auc = np.diff(fpr) @ ((tpr[1:] + tpr[:-1]) / 2)
    return fpr, tpr, auc


def _calibration(y, p, bins):
    index = np.searchsorted(np.arange(1, bins) / bins, p, side="right")
    counts = np.bincount(index, minlength=bins)
    means = np.full((2, bins), np.nan)
    for row, values in zip(means, (p, y)):
        np.divide(np.bincount(index, weights=values, minlength=bins), counts,
                  out=row, where=counts > 0)
    return means


def validation(y_true, predictions, *, bins=10):
    """One binary test outcome vector and a mapping of 2–3 model names to P(Y=1).

    Supply held-out predictions in identical participant order. Calibration uses
    equal-width bins [left, right), including 1 in the final bin. Empty bins leave gaps.
    """
    y = _vector(y_true, binary=True)
    if np.ptp(y) == 0:
        raise ValueError("ROC curves require both outcome classes.")
    if not isinstance(predictions, Mapping) or len(predictions) not in (2, 3):
        raise ValueError("Supply predicted probabilities for two or three named models.")
    if isinstance(bins, bool) or not isinstance(bins, (int, np.integer)) or bins < 2:
        raise ValueError("Choose an integer number of bins of at least 2.")
    models = {name: _vector(p) for name, p in predictions.items()}
    if any(len(p) != len(y) or p.min() < 0 or p.max() > 1 for p in models.values()):
        raise ValueError("Each model must supply one probability in [0, 1] per test outcome.")
    theme = cf.style(n_groups=len(models))
    styles = cf.group_styles(theme, list(models), focus=[])
    fig, (roc, calibration) = plt.subplots(1, 2, figsize=(7.12, 3.78))
    fig.subplots_adjust(left=.10, right=.97, bottom=.25, top=.94, wspace=.32)
    for letter, x, ax in zip("AB", (.014, .51), (roc, calibration)):
        cf.panel(fig, letter, x, .98)
        ax.plot([0, 1], [0, 1], ls=":", lw=1, color=theme.muted)
        ticks = np.linspace(0, 1, 6)
        ax.set(aspect="equal", xlim=(-.015, 1.02), ylim=(-.015, 1.02), xticks=ticks, yticks=ticks)
    roc.set(xlabel="False positive rate", ylabel="True positive rate")
    calibration.set(xlabel="Mean predicted probability", ylabel="Observed event fraction")
    keys = []
    for name, p in models.items():
        s = styles[name]
        fpr, tpr, auc = _roc(y, p)
        line = dict(color=s.color, ls=s.linestyle, lw=s.linewidth)
        roc.plot(fpr, tpr, **line)
        key, = calibration.plot(*_calibration(y, p, bins), **line, marker=s.marker, ms=4.5,
                                label=f"{name} (AUC = {auc:.3f})")
        keys.append(key)
    fig.legend(handles=keys, loc="lower center", ncol=len(keys), bbox_to_anchor=(.5, .01))
    return fig


def _demo_survival():
    rng = np.random.default_rng(310)

    def cohort(n, scale):
        failure = np.ceil(rng.exponential(scale, n))
        censor = np.minimum(24, rng.integers(3, 39, size=n))
        return np.minimum(failure, censor), failure <= censor

    fig = survival(cohort(94, 19), cohort(96, 33), ticks=np.arange(0, 25, 4))
    return fig, ("Simulated follow-up of 190 participants. Kaplan–Meier estimates assume independent "
                 "right censoring. Vertical ticks mark distinct censoring times after any events "
                 "at that month. The table counts participants at risk immediately before each month.")


def _demo_validation():
    rng = np.random.default_rng(311)
    a, b, c = rng.normal(size=(3, 800))

    def probability(score):
        return 1 / (1 + np.exp(-score))

    score = .8 * a + b + 1.1 * c - .4
    y = rng.binomial(1, probability(score))
    models = {"Model A": probability(.8 * a - .8), "Model B": probability(1.35 * (a + b)),
              "Model C": probability(score)}
    fig = validation(y, models)
    return fig, ("Simulated predictions for the same 800 test observations. Model C uses the "
                 "probabilities that generated the outcomes. (A) Empirical ROC "
                 "curves use distinct thresholds and half credit for tied scores in the AUC. "
                 "(B) Each point shows the event fraction versus mean prediction in one of ten "
                 "equal-width probability bins. Dotted lines indicate chance discrimination "
                 "and perfect calibration, respectively.")


DEMOS = {"survival": _demo_survival, "validation": _demo_validation}
