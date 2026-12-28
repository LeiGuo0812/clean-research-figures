"""Advisory panel dividers. Use rendered coordinates in pt from the top left.

The thresholds here recognize long thin strokes, not recommended gap sizes.
Never remove an artist or infer a line's meaning from its color.
"""


def candidate(box, letters, axes=()):
    """Match a narrow rule before a panel label, or between unlabelled axes."""
    x, y, right, bottom = box
    width, height = right - x, bottom - y
    if min(width, height) > 2 or max(width, height) < 24:
        return False
    vertical = height > width
    # A narrow rule just left of a peer in the same row, or just above
    # a new row. Require content on the other side as well. This also
    # works for a panel made entirely from text (such as a table).
    for u, v, h in letters:
        if vertical:
            if (0 < u - right <= 2.5*h and y <= v + 1.5*h and bottom >= v + 2*h
                    and any(a < x - h and abs(b-v) <= h for a, b, _ in letters)):
                return True
        elif (0 < v - bottom <= 2.5*h and x <= u + h and right >= u + 2*h
              and any(x-h <= a < right and b < y - 2*h for a, b, _ in letters)):
            return True
    # An unmatched panel may be a text-only table between two plots.
    if letters and len(letters) != len(axes):
        return False
    # No labels or one per plot. Require a clear channel between plots.
    sides = set()
    pos, start, far, end = box if vertical else (y, x, bottom, right)
    for bounds in axes:
        x0, y0, x1, y1 = bounds
        near, a, outer, b = bounds if vertical else (y0, x0, y1, x1)
        overlap = min(end, b) - max(start, a)
        if overlap <= 0:
            continue
        if near - .5 <= far and outer + .5 >= pos:
            return False
        if overlap >= .6*(b-a):
            sides.add(outer < pos)
    return len(sides) == 2


def panel_labels(items):
    """Require distinct standalone capital letters at comparable type sizes."""
    marks = [(s, x, y, h) for s, x, y, h in items
             if len(s) == 1 and 'A' <= s <= 'Z' and h > 0]
    height = max((h for _, _, _, h in marks), default=0)
    peers = [(s, x, y, h) for s, x, y, h in marks if h >= .75*height]
    if len({s for s, *_ in peers}) < 2:
        return []
    return [(x, y, h) for _, x, y, h in peers]


def _rules(fig):
    """Figure decorations and unclipped out-of-axes rules, not plot strokes."""
    from matplotlib.collections import LineCollection
    from matplotlib.colors import to_rgba
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle

    for part in fig.subfigs:
        if part.get_visible():
            yield from _rules(part)
    for owner in (fig, *fig.axes):
        if not owner.get_visible():
            continue
        for obj in (*owner.lines, *owner.artists, *owner.patches):
            if not obj.get_visible():
                continue
            if owner is not fig and obj.get_clip_on():
                continue
            if isinstance(obj, Line2D):
                if (obj.get_linestyle() == "None" or obj.get_linewidth() <= 0
                        or not to_rgba(obj.get_color(), obj.get_alpha())[3]):
                    continue
                rect = obj.get_window_extent()
            elif isinstance(obj, Rectangle):
                if not (obj.get_facecolor()[3] or
                        (obj.get_linewidth() and obj.get_edgecolor()[3])):
                    continue
                rect = obj.get_window_extent()
            elif isinstance(obj, LineCollection) and owner is fig:
                if any(c[3] for c in obj.get_colors()):
                    for segment in obj.get_segments():
                        if len(segment) == 2:
                            a, b = obj.get_transform().transform(segment)
                            yield (*a, *b)
                continue
            else:
                continue
            if owner is fig or not rect.overlaps(owner.bbox):
                yield rect.extents


def review(fig, labels, renderer):
    """Report candidates in figure coordinates without touching the layout."""
    import math
    unit = renderer.points_to_pixels(1)
    top = fig.bbox.y1

    def points(extents):
        a, b, c, d = extents
        return (min(a, c)/unit, (top-max(b, d))/unit,
                max(a, c)/unit, (top-min(b, d))/unit)

    marks = [t for t in labels if t.role == "panel"]
    letters = panel_labels((t.text.get_text().strip(), t.box.x0/unit,
                            (top-t.box.y1)/unit, t.box.height/unit)
                           for t in (marks or labels))
    axes = [points(a.bbox.extents) for a in fig.axes
            if a.get_visible() and not hasattr(a, "_colorbar")]
    seen = set()
    for raw in _rules(fig):
        if not all(map(math.isfinite, raw)):
            continue
        box = points(raw)
        if box not in seen and candidate(box, letters, axes):
            seen.add(box)
            x, y, right, bottom = box
            where = (f"vertical at x={x:.1f} pt" if bottom-y > right-x
                     else f"horizontal at y={y:.1f} pt")
            yield dict(kind="panel-divider", axis=-1, text=where,
                       bounds_pt=[round(float(v), 2) for v in box],
                       detail="Use whitespace for decoration. Preserve functional lines.")
