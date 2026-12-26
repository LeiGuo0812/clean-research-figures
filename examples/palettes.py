"""Compare six palettes on exactly the same simulated observations.

    python examples/palettes.py --out outputs
"""
import argparse
from pathlib import Path

from study import cf, plt, simulate, traces, GROUPS, WEEKS


def render(out):
    changes, _ = simulate()
    cf.style()
    fig = plt.figure(figsize=(8.7, 4.8))
    for i, palette in enumerate(cf.PREFERRED_PALETTES):
        row, col = divmod(i, 3)
        left, bottom = .075 + col * .315, .589 - row * .485
        theme = cf.style(palette)
        styles = cf.group_styles(theme, GROUPS, reference="Control", focus="Intervention")
        ax = fig.add_axes([left, bottom, .263, .335])
        cf.panel(fig, chr(65 + i), left - .057, bottom + .383)
        ax.axhline(0, color="#CAD0D7", lw=.6)
        traces(ax, WEEKS, changes, styles, markers=True)
        ax.set(xlim=(-.25, 14.6), xticks=WEEKS, ylim=(-1.5, 13.5), yticks=[0, 3, 6, 9, 12])
        if col == 0:
            ax.set_ylabel("Change (points)")
        if row == 1:
            ax.set_xlabel("Week")
        ax.legend(loc="upper left", borderaxespad=.1, fontsize=7, labelspacing=.25)
        code = ax.text(.97, .945, f"Palette {palette}", fontsize=8, ha="right", va="top",
                       transform=ax.transAxes)
        cf.key_label(code)
    caption = (
        "Simulated data. (A–F) Palettes " + ", ".join(cf.PREFERRED_PALETTES) +
        ", respectively, applied to the same two groups of 48 participants each. "
        "Lines show mean change from baseline. Shading indicates pointwise approximate "
        "95% confidence intervals (mean ± 1.96 standard errors). Numbers at week 12 "
        "give the group means. The intervention uses squares and a solid line. "
        "The control uses circles and a dashed line."
    )
    cf.export(fig, out / "palettes", caption)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    render(parser.parse_args().out)
