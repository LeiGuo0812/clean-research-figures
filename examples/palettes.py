"""Compare the six preferred pairs and export all selected color keys.

    python examples/palettes.py --out outputs
"""
import argparse
import csv
from pathlib import Path
from xml.sax.saxutils import escape

from matplotlib.colors import to_rgba

from study import cf, plt, simulate, traces, GROUPS, WEEKS


def export_keys(out):
    """List multiclass choices in priority order and write pair roles separately."""
    out.mkdir(exist_ok=True, parents=True)
    entries = cf.palettes()
    codes = cf.palette_codes("g")
    preferred = dict(zip(cf.PREFERRED_PALETTES, "ABCDEF", strict=True))
    height = 110 + 38 * len(codes)
    rows = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="{height}" '
        f'viewBox="0 0 1100 {height}" font-family="Arial, sans-serif" font-size="16">',
        f'<title>Ordinary categorical palettes · {len(codes)} selections</title>',
        '<desc>Multiclass order, with each palette in its original swatch order.</desc>',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-weight="bold" font-size="18">',
        '<text x="30" y="46">ID</text><text x="100" y="46">Name</text>',
        '<text x="349" y="46" text-anchor="end">Size</text>',
        '<text x="370" y="46">Original swatches</text></g>',
        '<path d="M30 63 H1070" stroke="black"/>',
    ]
    with (out / "role_assignments.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["palette", "name", "panel", "group", "role", "source_index",
                         "current_hex", "current_swatch_alpha", "current_label_hex",
                         "line_style", "marker"])
        for i, code in enumerate(codes):
            name = entries[code]["name"]
            colors = entries[code]["colors"]
            count = len(colors)
            rows.extend([
                f'<g transform="translate(0 {78 + i*38})">',
                f'<text x="30" y="20" font-weight="bold">{code}</text>',
                f'<text x="100" y="20">{escape(name)}</text>',
                f'<text x="349" y="20" text-anchor="end">{count}</text>',
            ])
            for j, color in enumerate(colors):
                start, end = round(702*j/count), round(702*(j+1)/count)
                rows.append(f'<rect x="{370+start}" width="{end-start-2}" height="27" '
                            f'fill="{color}"><title>{code} · {j+1} · {color}</title></rect>')
            rows.append("</g>")
        for code, entry in cf.binary_palettes().items():
            name = entry["name"]
            t = cf.style(code)
            keys = cf.group_styles(t, GROUPS, reference="Control", focus="Intervention")
            for group, key in keys.items():
                writer.writerow([code, name, preferred.get(code, ""), group, key.role,
                                 t.c.index(key.color)+1, key.color, to_rgba(key.color)[3],
                                 key.label_color, key.linestyle, key.marker])
    rows.append("</svg>")
    (out / "selected_palettes.svg").write_text("\n".join(rows) + "\n",
                                                encoding="utf-8", newline="\n")


def render(out):
    changes, _ = simulate()
    cf.style()
    fig = plt.figure(figsize=(8.8, 4.8))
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
        cf.mark_label(cf.key_label(code), "key")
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
    export_keys(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    render(parser.parse_args().out)
