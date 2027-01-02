"""Eight-panel adaptation of study.py. Shared IDs and scales across modalities."""
import matplotlib.pyplot as plt
import numpy as np

import cleanfig as cf
from . import study, neuroscience


def plot_mixed(changes, waves, hz, db):
    """Fixed visit/time grids and independent arms as in study.py.

    db is a frequency × time matrix of intervention minus control power changes.
    Row order within each arm must be identical for scores and waveforms.
    """
    fig = study.study_figure(changes, waves)
    fig.set_size_inches(183 / 25.4, 255 / 25.4)
    # Compress the original top half in figure coordinates only. Point sizes stay fixed.
    for ax in fig.axes:
        x, y, w, h = ax.get_position().bounds
        ax.set_position([x, .48 + .52*y, w, .52*h])
    for label in fig.texts:
        x, y = label.get_position()
        label.set_position((x, .48 + .52*y))
    for letter, x, y in zip("EFGH", [.012, .515]*2, [.485, .485, .235, .235]):
        cf.panel(fig, letter, x, y)
    theme = cf.style(neural_maps=True)
    ms = study.MS
    p3 = (ms >= 300) & (ms <= 500)
    groups = study.GROUPS
    pooled = np.concatenate([waves[g] for g in groups])
    n = len(waves[groups[0]])
    ax = fig.add_axes([.093, .294, .315, .148])
    limit = max(1, int(np.ceil(np.max(np.abs(db)))))
    neuroscience.plot_time_frequency(ms, hz, db, limit=limit, ax=ax,
                                       cax=fig.add_axes([.42, .294, .011, .148]))
    ax.set_xticks([-200, 0, 200, 400, 600, 800])
    ax = fig.add_axes([.60, .294, .298, .148])
    limit = max(1, int(np.ceil(np.max(np.abs(pooled)))))
    im = ax.imshow(pooled, aspect="auto", extent=(ms[0]-2, ms[-1]+2, len(pooled), 0),
                   interpolation="none", cmap=theme.div, norm=cf.signed_norm(limit=limit))
    ax.axhline(n, color="black", lw=.65)
    ax.axvline(0, color="black", lw=.7, ls="--")
    ax.set_yticks([n/2, (len(pooled)+n)/2], ["INT", "CTL"])
    ax.set(xticks=[-200, 0, 200, 400, 600, 800], xlabel="Time from stimulus (ms)")
    fig.colorbar(im, cax=fig.add_axes([.91, .294, .011, .148]), label="Pz (µV)",
                 ticks=[-limit, 0, limit])
    styles = cf.group_styles(theme, groups, reference="Control", focus="Intervention")
    for letter, g, x in zip("GH", groups, [.093, .60]):
        style = styles[g]
        amp = waves[g][:, p3].mean(axis=1)
        score = changes[g][:, -1]
        ax = fig.add_axes([x, .053, .37, .146])
        ax.scatter(amp, score, s=18, marker=style.marker, c=style.color,
                   edgecolors=style.edge, lw=.45, label=g)
        ax.legend(loc="upper left")
        ax.set(xlabel="P3 amplitude (µV)", ylabel="Week 12 change (points)")
        if letter == "G":
            common = ax
        else:
            ax.sharex(common)
            ax.sharey(common)
    for setter, arrays in [(common.set_xlim, [pooled[:, p3].mean(axis=1)]),
                           (common.set_ylim, [changes[g][:, -1] for g in groups])]:
        v = np.concatenate(arrays)
        setter(v.min() - .09*np.ptp(v), v.max() + .42*np.ptp(v))
    return fig


ROW_WIDTHS = ((1, 1, 1, 1), (1, 1), (3, 1))


def plot_asymmetric(changes, waves, hz, db, *, palette=cf.PREFERRED_PALETTES[0], width_mm=183):
    """Four visits, two time courses and a wide time-frequency map beside P3 scores.

    Supply the same inputs as plot_mixed. Width ratios describe the data axes.
    """
    study.validate_inputs(changes, waves)
    theme = cf.style(palette, neural_maps=True)
    groups = study.GROUPS
    styles = cf.group_styles(theme, groups, reference="Control", focus="Intervention")
    fig = plt.figure(figsize=(183/25.4, 178/25.4))
    # The seed rectangles identify owners and reading order. Reflow measures all labels.
    for i, name in enumerate("ABCD"):
        cf.panel(fig, name, .01+i*.25, .99)
    for tag, x, y in [("E", .01, .666), ("F", .51, .666), ("G", .01, .318), ("H", .75, .318)]:
        cf.panel(fig, tag, x, y)
    visits = (1, 2, 4, 6)
    pooled = np.concatenate([changes[g][:, visits] for g in groups])
    lo, hi = float(pooled.min()), float(pooled.max())
    span = max(hi - lo, 1.)
    for i, visit in enumerate(visits):
        ax = fig.add_axes([.072+i*.25, .723, .164, .235])
        ax.axhline(0, color="#CAD0D7", lw=.6)
        study.sample_boxes(ax, {g: changes[g][:, visit] for g in groups}, styles)
        ax.set(ylim=(min(-10, lo-.05*span), max(22, hi+.05*span)),
               ylabel=f"Week {study.WEEKS[visit]} change (points)")
    ax = fig.add_axes([.08, .36, .39, .285])
    study.follow_up(ax, changes, styles)
    lower, upper = ax.dataLim.intervaly
    if lower < ax.get_ylim()[0] or upper > ax.get_ylim()[1]:
        pad = .08 * (upper - lower)
        ax.set_ylim(min(lower-pad, ax.get_ylim()[0]), max(upper+pad, ax.get_ylim()[1]))
    study.potentials(fig.add_axes([.578, .36, .39, .285]), waves, styles)
    ax = fig.add_axes([.08, .067, .574, .211])
    limit = max(1, int(np.ceil(np.max(np.abs(db)))))
    neuroscience.plot_time_frequency(study.MS, hz, db, limit=limit, ax=ax,
                                      cax=fig.add_axes([.664, .067, .009, .211]))
    ax.set_xticks([-200, 0, 200, 400, 600, 800])
    p3 = (study.MS >= 300) & (study.MS <= 500)
    ax = fig.add_axes([.818, .067, .166, .211])
    study.sample_boxes(ax, {g: waves[g][:, p3].mean(axis=1) for g in groups}, styles)
    ax.set_ylabel("P3 amplitude (µV)")
    ax.margins(y=.08)
    try:
        cf.auto_layout(fig, row_ratios=ROW_WIDTHS, width_mm=width_mm, grow=True)
    except Exception:
        plt.close(fig)
        raise
    return fig


def _example_inputs():
    changes, waves = study.simulate()
    hz = np.linspace(2, 35, 90)
    t, f = np.meshgrid(study.MS, hz)
    db = (2.6*np.exp(-((t-190)/107)**2-((f-6)/3.1)**2)
          - 2.8*np.exp(-((t-433)/172)**2-((f-11)/3.4)**2)
          + 1.2*np.exp(-((t-610)/118)**2-((f-23)/6.5)**2))
    return changes, waves, hz, db


ASYMMETRIC_CAPTION = (
    f"Synthetic data from two independent groups of {study.N} participants each. "
    "(A–D) Change from baseline at weeks 2, 4, 8 and 12 in the same participants. "
    "Points in A–D and H represent individuals. " + cf.BOX_CAPTION + " "
    "(E) Group mean change over 12 weeks. (F) Mean Pz waveforms relative to "
    "the 200 ms prestimulus baseline. The shaded window spans 300–500 ms. "
    "Bands in E and F are pointwise approximate 95% confidence intervals "
    "(mean ± 1.96 SEM across participants). (G) Separately simulated Pz power "
    "change relative to baseline, intervention minus control. "
    "(H) Each participant's mean Pz amplitude during the 300–500 ms window.")


def asymmetric_demo():
    return plot_asymmetric(*_example_inputs()), ASYMMETRIC_CAPTION


def demo():
    fig = plot_mixed(*_example_inputs())
    return fig, study.CAPTION + (
        " (E) An illustrative intervention minus control difference in baseline-relative "
        "Pz power was simulated separately, not estimated from the displayed waves. "
        "(F) Each row shows a participant's Pz waveform in the intervention (INT) or "
        "control (CTL) arm. (G, H) Each point pairs that participant's mean Pz amplitude "
        "at 300–500 ms with week 12 change in the intervention and control arms, respectively.")


DEMOS = {"mixed": demo, "asymmetric": asymmetric_demo}
