"""Export the six non-categorical selections in scene order.

    python examples/scale_catalog.py --out outputs
"""
import argparse
from base64 import b64encode
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image

from study import cf


def strip(cmap):
    """Embed the complete lookup table as a single lossless row of RGBA pixels."""
    rgba = np.rint(cmap(np.arange(cmap.N)) * 255).astype(np.uint8)
    buf = BytesIO()
    Image.fromarray(rgba[None, :, :]).save(buf, format="PNG")
    return "data:image/png;base64," + b64encode(buf.getvalue()).decode("ascii")


def render(out):
    ordinary = cf.continuous_palettes()
    brain = cf.neuro_palettes(include_variants=True)
    sections = (
        ("s", "普通连续", 0), ("v", "普通发散", 1),
        ("ns", "脑图连续", 2), ("nv", "脑图发散", 3),
        ("c", "周期", 2), ("x", "双变量", 3),
    )
    offsets = [24] * 4
    svg = [
        '<title>普通绘图与脑图的连续、发散、周期和双变量色表</title>',
        '<rect width="100%" height="100%" fill="white"/>',
    ]
    for letter, (scene, title, column) in zip("ABCDEF", sections, strict=True):
        codes = cf.palette_codes(scene)
        pitch = 104 if scene == "x" else 40
        top = offsets[column]
        offsets[column] += 80 + pitch * len(codes)
        entries = brain if scene in ("ns", "nv") else ordinary
        svg.extend([
            f'<g transform="translate({32 + column*360} {top})">',
            f'<text y="22" font-weight="bold" font-size="22">{letter}　{title}</text>',
            f'<text x="328" y="22" text-anchor="end">{len(codes)} 套</text>',
            '<path d="M0 35 H328" stroke="black"/>',
        ])
        if scene == "x":
            svg.append('<text x="197" y="58" font-weight="bold" text-anchor="middle">X →　Y ↑</text>')
        else:
            ticks = {"seq": ("低", "", "高"), "div": ("−1", "0", "1"),
                     "cyc": ("0 h", "12 h", "24 h")}[entries[codes[0]]["kind"]]
            for x, anchor, label in zip((66, 197, 328), ("start", "middle", "end"), ticks):
                if label:
                    svg.append(f'<text x="{x}" y="58" text-anchor="{anchor}" '
                               f'font-weight="bold" font-size="15">{label}</text>')
        for i, code in enumerate(codes):
            entry = entries[code]
            y = 69 + i * pitch
            svg.append(f'<g data-scene="{scene}" data-code="{code}" transform="translate(0 {y})">'
                       f'<title>{code} · {escape(entry["name"])}</title>')
            if scene == "x":
                grid = entry["colors"]
                size = len(grid)
                step = 90 / size
                svg.append(f'<text y="42" font-weight="bold">{code}</text>'
                           f'<text y="67">{size} × {size}</text>')
                for j, row in enumerate(reversed(grid)):  # low Y at the bottom
                    for k, color in enumerate(row):
                        svg.append(f'<rect x="{152+k*step:g}" y="{j*step:g}" width="{step:g}" '
                                   f'height="{step:g}" fill="{color}"/>')
            else:
                if entries is brain:
                    cmap = cf.neuro_cmap(code)
                else:
                    params = {"seq": dict(limits=(0, 1)), "div": dict(limits=(-1, 1)),
                              "cyc": dict(period=24)}[entry["kind"]]
                    cmap = cf.continuous_scale(entry["kind"], palette=code, **params)["cmap"]
                svg.append(f'<text y="18" font-weight="bold">{code}</text>'
                           '<image x="66" width="262" height="24" preserveAspectRatio="none" '
                           f'xlink:href="{strip(cmap)}"/>')
            svg.append("</g>")
        svg.append("</g>")
    height = max(offsets)
    svg.insert(0, '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
               f'width="1472" height="{height}" viewBox="0 0 1472 {height}" '
               'font-family="Arial, Microsoft YaHei, sans-serif" fill="#000000" font-size="17">')
    svg.append("</svg>")
    out.mkdir(exist_ok=True, parents=True)
    (out / "scale_catalog.svg").write_text("\n".join(svg) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    render(parser.parse_args().out)
