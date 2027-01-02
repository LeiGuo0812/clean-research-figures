"""Read-only review of exported PDF pages and optional same-stem companions.

Run python scripts/audit_output.py figure.pdf [--min-pt 7] [--json-out report.json].
Locations use points from the displayed page's top left. Overlap candidates
cover more than 20% of the smaller span box. Text boxes are estimates.
Check rotated labels, intentional overprinting, images and outlines in the render.
"""
import argparse
import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET


def _svg(path):
    if not path.is_file():
        return {"status": "missing"}
    try:
        root = ET.parse(path).getroot()
        if root.tag.split("}")[-1] != "svg":
            return {"status": "unavailable"}
        count = sum(bool("".join(node.itertext()).strip()) for node in root.iter()
                    if node.tag.split("}")[-1] == "text")
        return {"status": "checked" if count else "review", "text_nodes": count}
    except (ET.ParseError, OSError, LookupError, ValueError):
        return {"status": "unavailable"}


def _fonts(page, cache):
    # A page resource may be unused. Type 3 uses glyph procedures, not a font file.
    fonts = {}
    for xref, _, kind, name, *_ in page.get_fonts():
        if xref not in cache:
            embedded = None
            if xref and kind != "Type3":
                try:
                    embedded = bool(page.parent.extract_font(xref)[3])
                except (ValueError, RuntimeError):
                    pass
            cache[xref] = embedded
        fonts[xref, name] = {"name": name, "embedded": cache[xref]}
    return list(fonts.values())


def _ticked_edge(box, frames, strokes):
    """A plot spine can sit directly above a letter in a staggered next row."""
    vertical = box.height > box.width
    def coords(b):
        return (b.y0, b.x0, b.y1, b.x1) if vertical else tuple(b)
    start, y, end, _ = coords(box)
    if not any(abs(left-start) < .25 and abs(right-end) < .25
               and min(abs(y-top), abs(y-bottom)) < .25
               for left, top, right, bottom in map(coords, frames)):
        return False
    ticks = [x for x, top, x1, bottom in map(coords, strokes)
             if start-.25 <= x <= end+.25 and x1-x < .1 and 1 <= bottom-top <= 8
             and min(abs(y-top), abs(y-bottom)) < .25]
    return len(ticks) >= 2 and max(ticks)-min(ticks) > .25*(end-start)


def _dividers(page, blocks, fitz):
    """Find thin vector rules adjacent to standalone panel IDs. No OCR."""
    from cleanfig_panels import candidate, panel_labels

    rotation = page.rotation_matrix
    labels = []
    for block in blocks:
        for line in block.get("lines", []):
            for s in line["spans"]:
                text = s["text"].strip()
                if len(text) == 1 and s.get("alpha", 255):
                    box = fitz.Rect(s["bbox"]) * rotation
                    labels.append((text, box.x0, box.y0, box.height))
    letters = panel_labels(labels)
    if not letters:
        return
    # Single-segment paths avoid treating every edge of a plot or table
    # grid as a separate rule. Skip transparent paths and filled plots.
    frames, strokes, possible = [], [], []
    for path in page.get_cdrawings():
        if len(path["items"]) != 1:
            continue
        kind = path["items"][0][0]
        if kind not in ("l", "re"):
            continue
        stroke = "s" in path["type"] and path.get("stroke_opacity", 1)
        fill = kind == "re" and "f" in path["type"] and path.get("fill_opacity", 1)
        if not (stroke or fill):
            continue
        box = fitz.Rect(path["rect"]) * rotation
        if fill and min(box.width, box.height) > 20:
            frames.append(box)
        if kind == "l" and max(box.width, box.height) <= 8:
            strokes.append(box)
        if candidate(box, letters):
            possible.append(box)
    for box in possible:
        if not _ticked_edge(box, frames, strokes):
            yield box


def _page(page, fitz, min_pt, cache):
    bounds = page.rect
    fonts = _fonts(page, cache)
    # Keep spans crossing the crop box, skip image payloads. Extract in unrotated
    # coordinates, then transform to the same orientation as the displayed page.
    blocks = page.get_text("dict", flags=0, clip=fitz.INFINITE_RECT())["blocks"]
    rotation = page.rotation_matrix
    spans = [(fitz.Rect(s["bbox"]) * rotation, s["size"])
             for b in blocks for line in b.get("lines", []) for s in line["spans"]
             if s["text"].replace("\ufffd", "").strip() and s.get("alpha", 255) and s["size"] > 0]
    issues = {}

    def note(kind, box):
        issue = issues.setdefault(kind, {"count": 0, "examples_pt": []})
        issue["count"] += 1
        if issue["count"] <= 5:
            issue["examples_pt"].append([round(v, 2) for v in box])

    active = []
    for box, size in sorted(spans, key=lambda item: item[0].x0):
        if min_pt is not None and size < min_pt - 0.001:
            note("below_min_pt", box)
        if not bounds.contains(box):
            note("outside", box)
        # Ignore small intersections between adjacent font metrics. Store the
        # intersection itself so each candidate can be located without labels.
        active = [other for other in active if other.x1 > box.x0]
        for other in active:
            if other.y1 <= box.y0 or other.y0 >= box.y1:
                continue
            intersection = box & other
            if intersection.get_area() > 0.20 * min(box.get_area(), other.get_area()):
                note("overlap", intersection)
        active.append(box)

    for box in _dividers(page, blocks, fitz):
        note("panel-divider", box)

    status = "checked"
    if not spans:
        status = "unavailable"
    elif issues or not fonts or any(f["embedded"] is not True for f in fonts):
        status = "review"
    return {"page": page.number + 1, "status": status,
            "size_mm": [round(v * 25.4 / 72, 2) for v in (bounds.width, bounds.height)],
            "spans": len(spans), "min_pt": round(min(s for _, s in spans), 3) if spans else None,
            "fonts": fonts, "issues": issues}


def audit(path, *, min_pt=None):
    """Return diagnostics only. No caption text or extracted labels enter the report.

    'checked' means no candidates in measured items. 'review' includes partial
    coverage. 'unavailable' means PDF text could not be assessed on any page.
    Font embedding is true for extracted font programs, null if indeterminate.
    """
    path = Path(path)
    if min_pt is not None and not (math.isfinite(min_pt) and min_pt > 0):
        raise ValueError("min_pt must be finite and positive")
    if not path.is_file():
        raise FileNotFoundError(path)
    svg = _svg(path.with_suffix(".svg"))
    report = {"status": "unavailable", "requested_min_pt": min_pt, "pages": [],
              "svg": svg, "markdown": path.with_suffix(".md").is_file()}
    try:
        import pymupdf as fitz
    except ImportError:
        report["reason"] = "PDF review needs optional pymupdf>=1.24.3"
        return report
    with fitz.open(path) as doc:
        if not doc.is_pdf or doc.needs_pass:
            raise ValueError("Supply a readable, unlocked PDF")
        cache = {}
        pages = report["pages"] = [_page(p, fitz, min_pt, cache) for p in doc]
    if all(p["status"] == "unavailable" for p in pages):
        report["reason"] = "No extractable PDF text. Inspect rendered pages."
    elif any(p["status"] != "checked" for p in pages) or svg["status"] in ("review", "unavailable"):
        report["status"] = "review"
    else:
        report["status"] = "checked"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--min-pt", type=float, help="Optional project-specific size floor")
    parser.add_argument("--json-out", type=Path, help="Also write the report to a JSON file")
    args = parser.parse_args()
    try:
        result = json.dumps(audit(args.pdf, min_pt=args.min_pt), indent=2, allow_nan=False)
        if args.json_out:
            out = args.json_out
            sources = [args.pdf] + [args.pdf.with_suffix(s) for s in (".svg", ".md", ".png")]
            if any(out.resolve() == p.resolve() or (out.exists() and p.exists() and out.samefile(p))
                   for p in sources):
                parser.error("Use a separate report file")
            out.write_text(result + "\n", encoding="utf-8")
        print(result)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
