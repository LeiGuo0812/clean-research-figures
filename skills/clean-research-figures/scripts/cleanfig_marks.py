"""Non-destructive checks for content that text-vs-text geometry cannot see."""
from types import SimpleNamespace

import numpy as np
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.collections import LineCollection, PathCollection, QuadMesh
from matplotlib.colors import to_rgba
from matplotlib.legend import Legend
from matplotlib.text import Text


def _visible(item):
    alpha = item.get_alpha()
    return item.get_visible() and (alpha is None or np.any(np.asarray(alpha) > 0))


def _box(text, renderer):
    # An Annotation's normal extent also encloses the arrow to the target.
    if not _visible(text) or not text.get_text().strip():
        return None
    if hasattr(text, "_check_xy") and not text._check_xy(renderer):
        return None
    if to_rgba(text.get_color(), text.get_alpha())[3] == 0:
        return None
    b = Text.get_window_extent(text, renderer)
    return b if np.isfinite(b.extents).all() and b.width > 0 and b.height > 0 else None


def _ink(fig, axes, renderer):
    """Rasterize strokes and markers in isolation, including their clip paths.

    Working in display coordinates respects nonlinear axes, markevery,
    dashes, masked values and actual point sizes. Do not sample the already
    composited page: an opaque legend would hide the underlying data.
    """
    h = int(np.ceil(fig.bbox.height))
    w = int(np.ceil(fig.bbox.width))
    layer = None
    for a in axes:
        strokes = (c for c in a.collections if isinstance(c, (LineCollection, PathCollection)))
        for obj in (*a.lines, *strokes):
            if not _visible(obj):
                continue
            if layer is None:
                layer = RendererAgg(w, h, renderer.points_to_pixels(72.))
            obj.draw(layer)
    if layer is None:
        return lambda box, text=None: False
    rgba = np.asarray(layer.buffer_rgba())

    def hit(box, text=None):
        x0, y0, x1, y1 = box.extents
        # Ignore very faint edge pixels and isolated antialiasing noise.
        area = rgba[max(0, h-int(np.ceil(y1))):max(0, h-int(np.floor(y0))),
                    max(0, int(np.floor(x0))):max(0, int(np.ceil(x1)))]
        count = np.count_nonzero(area[:, :, 3] > 15)
        if count < 2:
            return False
        # A deliberate high-contrast ID inside a solid marker (e.g. fixation
        # number) is different from a curve crossing a label.
        if text is not None and np.all(area[:, :, 3] > 240):
            ink = to_rgba(text.get_color(), text.get_alpha())
            bg = area[:, :, :3].reshape(-1, 3)
            if (ink[3] == 1 and np.ptp(bg, axis=0).max() <= 10
                    and abs((bg.mean(0)/255 - ink[:3]) @ [.213, .715, .072]) > .40):
                return False
        return True

    return hit


def _same_cell_color(a, text, box):
    """Flag near-identical opaque text and image cells, not palette aesthetics."""
    if not a.images or text.get_bbox_patch() is not None or text.get_path_effects():
        return False
    x, y = box.get_points().mean(0)
    if not a.bbox.contains(x, y):
        return False
    ink = to_rgba(text.get_color(), text.get_alpha())
    for im in reversed(a.images):
        if not _visible(im) or not im.get_window_extent().contains(x, y):
            continue
        value = im.get_cursor_data(SimpleNamespace(x=x, y=y))
        if value is None or np.ma.is_masked(value):
            continue
        if np.ndim(value) == 0:
            cell = im.to_rgba(value)
        else:
            cell = im.to_rgba(np.asarray(value)[None, None, :])[0, 0]
        if cell[3] == 0:
            continue
        if im.get_alpha() is not None and np.any(np.asarray(im.get_alpha()) < 1):
            return False
        return cell[3] == 1 and np.max(np.abs(np.array(ink[:3]) - cell[:3])) < .02
    return False


def _other_ink(a, box):
    # Do not move onto a bar, confidence band or a raster layer.
    if any(_visible(im) and box.overlaps(im.get_window_extent()) for im in a.images):
        return True
    for patch in a.patches:
        if _visible(patch) and patch.get_transform().transform_path(
                patch.get_path()).intersects_bbox(box, filled=patch.get_fill()):
            return True
    for obj in a.collections:
        if not _visible(obj) or isinstance(obj, (LineCollection, PathCollection)):
            continue
        if isinstance(obj, QuadMesh):
            return True
        if any(obj.get_transform().transform_path(p).intersects_bbox(box, filled=True)
               for p in obj.get_paths()):
            return True
    return False


def _locations(a, box, container):
    """Prefer standard anchors, then nearby spaces between data and guides."""
    for code, anchor in [(1, "NE"), (2, "NW"), (3, "SW"), (4, "SE"),
                         (9, "N"), (8, "S"), (6, "W"), (7, "E"), (10, "C")]:
        yield code, box.anchored(anchor, container=container)

    # Fractional coordinates are relative to the unpadded axes, as required
    # for a tuple-valued Matplotlib loc. Never move a caller's own tuple.
    dx = np.linspace(container.x0, container.x1 - box.width, 21) - box.x0
    dy = np.linspace(container.y0, container.y1 - box.height, 13) - box.y0
    distance = dx[None, :]**2 + dy[:, None]**2
    for flat in np.argsort(distance, axis=None, kind="stable"):
        row, column = divmod(int(flat), len(dx))
        b = box.translated(dx[column], dy[row])
        yield (float((b.x0 - a.bbox.x0) / a.bbox.width),
               float((b.y0 - a.bbox.y0) / a.bbox.height)), b


def _relocate(a, legend, box, renderer, blocked):
    """Only relocate standard inside legends to an entirely clear anchor."""
    loc = legend._loc
    managed = isinstance(loc, int) or (
        isinstance(loc, tuple) and loc == getattr(legend, "_cleanfig_free_loc", None))
    if (a.name != "rectilinear" or not managed
            or legend._bbox_to_anchor is not None or legend.get_draggable()
            or not a.bbox.padded(.1).fully_contains(*box.p0)
            or not a.bbox.padded(.1).fully_contains(*box.p1)):
        return None
    pad = legend.borderaxespad * renderer.points_to_pixels(legend._fontsize)
    container = a.bbox.padded(-pad)
    if box.width > container.width or box.height > container.height:
        return None
    for code, candidate in _locations(a, box, container):
        if code == loc:
            continue
        target = candidate.padded(renderer.points_to_pixels(.8))
        if blocked(target) or _other_ink(a, target):
            continue
        # The public setter was introduced in Matplotlib 3.8.
        if hasattr(legend, "set_loc"):
            legend.set_loc(code)
        else:
            legend._set_loc(code)
        legend._cleanfig_free_loc = code if isinstance(code, tuple) else None
        return {"from": loc, "to": code}
    return None


def check_marks(fig, renderer, *, move=False):
    """Inspect a drawn figure. Return JSON-ready issues and any safe moves.

    Potential text/data intersections are advisory: point IDs, for instance,
    can deliberately overlay markers. No text, color or alpha is rewritten.
    Callers redraw after moving a legend before checking other geometry.
    """
    issues, actions = [], []
    axes = [a for a in fig.axes if a.get_visible() and a.name in ("rectilinear", "polar")
            and not hasattr(a, "_colorbar")]
    texts = {a: [(t, box) for t in a.texts if (box := _box(t, renderer)) is not None]
             for a in axes}
    if not any(texts.values()) and not any(a.get_legend() for a in axes):
        return issues, actions
    hit = _ink(fig, axes, renderer)
    obstacles = [box for t in fig.texts if (box := _box(t, renderer)) is not None]
    obstacles.extend(box for pairs in texts.values() for _, box in pairs)
    for a in axes:
        idx = fig.axes.index(a)
        for t, box in texts[a]:
            # Use the central text region so adjacent markers stay legal.
            if hit(box.expanded(.90, .66), t):
                issues.append(dict(kind="text-data", text=t.get_text(), axis=idx,
                                   detail="Line or marker intersects the text area."))
            if _same_cell_color(a, t, box):
                issues.append(dict(kind="low-contrast", text=t.get_text(), axis=idx,
                                   detail="Text nearly matches the underlying image cell."))
        key = a.get_legend()
        if key is None or not _visible(key):
            continue
        box = key.get_window_extent(renderer)
        if not np.isfinite(box.extents).all() or not box.overlaps(a.bbox):
            continue
        label = " / ".join(t.get_text() for t in key.get_texts())
        blockers = obstacles + [leg.get_window_extent(renderer) for leg in
                                 (*fig.legends, *a.artists) if isinstance(leg, Legend)
                                 and leg is not key and _visible(leg)]
        for sub in (*a.child_axes, *fig.axes):
            if sub is a or not sub.get_visible() or not sub.bbox.overlaps(a.bbox):
                continue
            if sub.bbox.contains(*a.bbox.p0) and sub.bbox.contains(*a.bbox.p1):
                # A twinned axis is not a solid obstacle. Its lines and text
                # were already included in hit() and obstacles above.
                other = sub.get_legend()
                if other is not None and _visible(other):
                    blockers.append(other.get_window_extent(renderer))
            else:
                blockers.append(sub.bbox)

        def blocked(b):
            return hit(b) or any(b.overlaps(r) for r in blockers)

        if not blocked(box):
            continue
        result = _relocate(a, key, box, renderer, blocked) if move else None
        if result is None:
            issues.append(dict(kind="legend-data", text=label, axis=idx,
                               detail="Legend intersects a stroke, marker, text or another axes."))
        else:
            actions.append(dict(kind="legend-data", text=label, axis=idx, **result))
    return issues, actions
