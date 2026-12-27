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


def demo():
    changes, waves = study.simulate()
    hz = np.linspace(2, 35, 90)
    t, f = np.meshgrid(study.MS, hz)
    db = (2.6*np.exp(-((t-190)/107)**2-((f-6)/3.1)**2)
          - 2.8*np.exp(-((t-433)/172)**2-((f-11)/3.4)**2)
          + 1.2*np.exp(-((t-610)/118)**2-((f-23)/6.5)**2))
    fig = plot_mixed(changes, waves, hz, db)
    return fig, study.CAPTION + (
        " (E) An illustrative intervention minus control difference in baseline-relative "
        "Pz power was simulated separately, not estimated from the displayed waves. "
        "(F) Each row shows a participant's Pz waveform in the intervention (INT) or "
        "control (CTL) arm. (G, H) Each point pairs that participant's mean Pz amplitude "
        "at 300–500 ms with week 12 change in the intervention and control arms, respectively.")


DEMOS = {"mixed": demo}
