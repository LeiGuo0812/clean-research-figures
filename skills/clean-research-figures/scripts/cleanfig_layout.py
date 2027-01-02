"""Physical layout checks for rendered Matplotlib artists. No palette writes."""
from collections import Counter
from dataclasses import dataclass
import warnings

import numpy as np
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.legend import Legend
from matplotlib.patches import Rectangle
from matplotlib.text import Text, Annotation
from matplotlib.ticker import FixedLocator
from matplotlib.transforms import Bbox, ScaledTranslation
from cleanfig_marks import check_marks, _ink
from cleanfig_panels import review as _panel_review

_PT = 72 / 25.4
_REFERENCE_GUTTER = 6.  # points at a 183 mm print width
_WRAP_GUTTER = 9.  # stable planning allowance, independent of visual spacing
_GEOMETRY = {"outside", "clipped", "overlap", "strip", "legend-outside",
             "legend-text", "missing", "foreign-axis", "table-overflow"}


class LayoutError(ValueError):
    """The current layout cannot safely satisfy the requested constraints."""
    def __init__(self, report):
        self.report = report
        super().__init__(_summary(report))


def _summary(report):
    problems = report["issues"]
    counts = Counter(q["kind"] for q in problems)
    samples = sorted(problems, key=lambda q: q["kind"] not in _GEOMETRY)
    hint = (" Use whitespace between panels. Preserve functional lines."
            if "panel-divider" in counts else "")
    return ("Figure layout " + ", ".join(f"{k}={v}" for k, v in counts.items())
            + ". Inspect " + ", ".join(repr(q["text"]) for q in samples[:4])
            + ". See cf.layout_report(fig). Preserve every label." + hint)


def notify(report, strict):
    if not report["issues"]:
        return
    if strict and not report["ok"]:
        raise LayoutError(report)
    warnings.warn(_summary(report), UserWarning, stacklevel=3)


def _render(fig):
    # Use the same metric space on GUI, inline and non-interactive backends.
    renderer = RendererAgg(*fig.bbox.size, fig.dpi)
    fig.draw(renderer)
    return renderer


@dataclass
class _Item:
    text: Text
    axis: object
    role: str
    box: Bbox
    tick: object = None


def _items(fig, renderer):
    """Use ticks selected for drawing. Discard stale, hidden and disabled axes."""
    labels = []
    seen = set()

    def add(t, owner, role, tick=None):
        if (t in seen or not t.get_visible() or not t.get_text().strip()
                or t.get_alpha() == 0):
            return
        seen.add(t)
        if isinstance(t, Annotation) and not t._check_xy(renderer):
            return
        # Annotation.get_window_extent includes the leader all the way to the point.
        b = Text.get_window_extent(t, renderer)
        if np.isfinite(b.extents).all() and b.width > 0 and b.height > 0:
            labels.append(_Item(t, owner, role, b, tick))

    def scan(owner):
        for t in owner.texts:
            add(t, owner, 'panel' if (t.get_gid() or '').startswith('clean-panel-') else 'text')
        for ax in owner.axes if owner is fig else owner.child_axes:
            if not ax.get_visible():
                continue
            scan(ax)
            if ax.axison:
                for side in ax._axis_map.values():
                    if not side.get_visible():
                        continue
                    add(side.label, ax, 'axis')
                    add(side.get_offset_text(), ax, 'offset')
                    for tick in side._update_ticks():
                        if tick.get_visible():
                            add(tick.label1, ax, 'tick', tick)
                            add(tick.label2, ax, 'tick', tick)
            for title in (ax.title, ax._left_title, ax._right_title):
                add(title, ax, 'title')
            for table in ax.tables:
                if table.get_visible():
                    for cell in table.get_celld().values():
                        if cell.get_visible():
                            add(cell.get_text(), ax, 'cell', cell)

    scan(fig)
    for key in fig.findobj(Legend):
        if key.get_visible() and (key.axes is None or key.axes.get_visible()):
            for t in (key.get_title(), *key.get_texts()):
                add(t, key.axes or fig, 'legend', key)
    return labels


def _overlap(a, b, fraction=.16):
    w = min(a.x1, b.x1) - max(a.x0, b.x0)
    h = min(a.y1, b.y1) - max(a.y0, b.y0)
    return w > 0 and h > 0 and w*h > fraction*min(a.width*a.height, b.width*b.height)


def _outside(b, bounds, tol):
    return (b.x0 < bounds.x0-tol or b.y0 < bounds.y0-tol or
            b.x1 > bounds.x1+tol or b.y1 > bounds.y1+tol)


def _strips(ax, r):
    # Only exterior, unclipped category swatches placed in axes coordinates.
    for patch in ax.patches:
        if (isinstance(patch, Rectangle) and patch.get_visible()
                and not patch.get_clip_on() and patch.get_alpha() != 0
                and patch.get_data_transform() == ax.transAxes):
            b = patch.get_window_extent(r)
            if not b.overlaps(ax.bbox):
                yield b


def _scan(fig, labels, renderer, move):
    unit = renderer.points_to_pixels(1)
    issues, actions = [], []
    axes = {a: i for i, a in enumerate(fig.axes)}
    strips = {a: list(_strips(a, renderer)) for a in fig.axes if a.get_visible()}
    pads = {}

    def note(kind, item, detail, other=''):
        issues.append(dict(kind=kind, text=item.text.get_text(), axis=axes.get(item.axis, -1),
                           detail=detail, other=other))

    active = []
    for item in sorted(labels, key=lambda i: i.box.x0):
        t, b, ax = item.text, item.box, item.axis
        if _outside(b, fig.bbox, .18*unit):
            note('outside', item, 'Extends past the canvas.')
        clip = t.get_clip_box() if t.get_clip_on() else None
        if clip is not None and _outside(b, clip, .4*unit):
            note('clipped', item, 'Extends past the artist clipping rectangle.')
        if item.role == 'cell' and b.width > item.tick.get_window_extent(renderer).width + unit:
            note('table-overflow', item, 'Cell is narrower than its text.')
        active = [z for z in active if z.box.x1 > b.x0]
        for z in active:
            if not _overlap(z.box, b):
                continue
            # Rotated text boxes include large, empty triangular corners.
            tilted = any(k.text.get_rotation() % 90 for k in (z, item))
            if tilted and not _overlap(z.box, b, .55):
                continue
            note('overlap', item, 'Rendered text boxes intersect.', z.text.get_text())
        active.append(item)
        if ax is fig or item.role not in ('tick', 'axis', 'offset'):
            continue
        for other in axes:
            if (other is not ax and other.get_visible() and not ax.bbox.overlaps(other.bbox)
                    and _overlap(b, other.bbox, .28)):
                note('foreign-axis', item, 'Label enters a neighbouring axes.')
        if item.role != 'tick':
            continue
        for bar in strips.get(ax, ()):
            if not _overlap(b, bar, .02):
                continue
            note('strip', item, 'Category swatch overlaps a tick label.')
            tick = item.tick
            side = ax.xaxis if tick in ax.xaxis.get_major_ticks() + ax.xaxis.get_minor_ticks() else ax.yaxis
            first = t is tick.label1
            if side is ax.yaxis:
                shift = b.x1-bar.x0 if first else bar.x1-b.x0
            else:
                shift = b.y1-bar.y0 if first else bar.y1-b.y0
            pads[side] = max(pads.get(side, 0), (shift/unit)+1.6)

    for key in fig.findobj(Legend):
        if not key.get_visible() or (key.axes is not None and not key.axes.get_visible()):
            continue
        box = key.get_window_extent(renderer)
        if _outside(box, fig.bbox, .35*unit):
            issues.append(dict(kind='legend-outside', text=' / '.join(t.get_text() for t in key.get_texts()),
                               axis=axes.get(key.axes, -1), detail='Legend outside canvas.'))
        for item in labels:
            if item.tick is not key and _overlap(box, item.box, .28):
                note('legend-text', item, 'Label touches the legend or its handles.')

    if move:
        for side, shift in pads.items():
            for tick in side.get_major_ticks()+side.get_minor_ticks():
                tick.set_pad(tick.get_pad()+shift)
            actions.append(dict(kind='tick-pad', axis=axes[side.axes], side=side.axis_name,
                                add_pt=round(float(shift), 3)))
    return issues, actions


def _length(v, label):
    if v is not None and (not np.isfinite(v) or v <= 0):
        raise ValueError(f"{label} must be a positive finite number")
    return v


def _measure(fig, *, width_mm=None, min_pt=None, move=False):
    size = fig.get_size_inches()*25.4
    ratio = (_length(width_mm, 'width_mm') or size[0])/size[0]
    _length(min_pt, 'min_pt')
    renderer = _render(fig)
    labels = _items(fig, renderer)
    issues, actions = _scan(fig, labels, renderer, move)
    extra, moves = check_marks(fig, renderer, move=move)
    actions.extend(moves)
    issues.extend(extra)
    issues.extend(_panel_review(fig, labels, renderer))
    sizes = [float(x.text.get_fontsize())*ratio for x in labels]
    if min_pt:
        for x, s in zip(labels, sizes):
            if s < min_pt-1e-5:
                issues.append(dict(kind='small', text=x.text.get_text(),
                                   axis=fig.axes.index(x.axis) if x.axis in fig.axes else -1,
                                   detail=f'{s:.2f} pt at the requested width.'))
    blockers = _GEOMETRY | {'small', 'low-contrast', 'legend-data'}
    rep = dict(size_mm=size.round(3).tolist(), width_mm=round(float(size[0]*ratio), 3),
               min_pt=round(float(min(sizes)), 3) if sizes else None, labels=len(labels),
               ok=not any(p['kind'] in blockers for p in issues), issues=issues, actions=actions)
    return rep, labels, renderer


def _signature(labels):
    return Counter((x.text.get_text(), str(x.text.get_color()), x.text.get_alpha()) for x in labels)


def _locate(fig):
    """Infer left-to-right rows only when each panel owns a complete main axes."""
    marks = [t for t in fig.texts if (t.get_gid() or '').startswith('clean-panel-')]
    members = [t for t in fig.texts if t not in marks and t.get_visible()]
    if (fig.artists or fig.patches or fig.lines or fig.images or fig.legends or fig.subfigs
            or any(t.get_transform() is not fig.transFigure for t in marks+members)
            or any(a.name not in ('rectilinear', 'polar') or a.child_axes or
                   (a.get_axes_locator() is not None and not hasattr(a, '_colorbar'))
                   for a in fig.axes) or fig.get_layout_engine() is not None):
        return []
    if not marks:
        if members or any(hasattr(a, '_colorbar') for a in fig.axes):
            return []
        # Plain subplot grid. Never split overlaid axes into separate panels.
        marks = [None]*len(fig.axes)
        pos = [tuple(a.get_position(original=True).get_points()[0]) for a in fig.axes]
        pos = [(x, a.get_position(original=True).y1) for (x, _), a in zip(pos, fig.axes)]
    else:
        pos = [t.get_position() for t in marks]
    rows = []
    for idx in sorted(range(len(pos)), key=lambda i: (-pos[i][1], pos[i][0])):
        if not rows or pos[rows[-1][0]][1]-pos[idx][1] > .012:
            rows.append([])
        rows[-1].append(idx)
    for row in rows:
        row.sort(key=lambda i: pos[i][0])
    groups = [dict(mark=t, axes=[], texts=[]) for t in marks]
    def group(x, y):
        above = [row for row in rows if pos[row[0]][1] >= y-.015]
        if not above:
            return None
        left = [i for i in above[-1] if pos[i][0] <= x+.008]
        return groups[left[-1]] if left else None
    for i, ax in enumerate(fig.axes):
        b = ax.get_position(original=True)
        g = group(b.x0, b.y1) if marks and marks[0] is not None else groups[i]
        if g is None:
            return []
        g['axes'].append(ax)
    for t in members:
        g = group(*t.get_position())
        if g is None:
            return []
        g['texts'].append(t)
    boxes = []
    for g in groups:
        main = [a for a in g['axes'] if not hasattr(a, '_colorbar')]
        if len(main) != 1:
            return []
        b = Bbox.union([a.get_position(original=True) for a in g['axes']])
        if any(_overlap(b, v, .01) for v in boxes):
            return []
        boxes.append(b)
        g.update(box=b, main=main[0])
    return [[groups[i] for i in row] for row in rows]


def _column_metrics(ax, renderer):
    """Reserve the measured sides in points, independently of plot width."""
    unit = ax.figure.dpi / 72
    def width(text):
        return text.get_window_extent(renderer).width / unit
    left, groups = ax._cleanfig_columns
    ticks = [t for t in ax.yaxis.get_major_ticks() if t.label1.get_visible()]
    pad = max((t.get_pad() for t in ticks), default=0.)
    labels = max((width(t.label1) for t in ticks), default=0.)
    inset = pad + min(0., (labels - width(left))/2)
    edge = max(pad + labels, inset + width(left))
    centers = []
    right = 0.
    for group in groups:
        span = max(map(width, group))
        centers.append(right + 6 + span/2)
        right += span + 6
    return edge, right, inset, centers, width(ax.xaxis.label)


def _place_columns(ax, metrics):
    edge, _, inset, centers, xlabel = metrics
    w = ax.bbox.width * 72 / ax.figure.dpi
    left, groups = ax._cleanfig_columns
    left.set_x(-inset/w)
    for group, center in zip(groups, centers):
        for text in group:
            text.set_x(1 + center/w)
    # Only offset a long axis name if centring would push it into the next panel.
    ax.xaxis.label.set_x(max(.5, (xlabel/2 - edge)/w))


def _stagger_ticks(ax, items, unit):
    """Stagger dense bottom ticks only when two rows can keep every value."""
    ticks = sorted((t for t in items if t.axis is ax and t.role == 'tick'
                    and t.tick in ax.xaxis.majorTicks and t.text is t.tick.label1),
                   key=lambda t: t.box.x0)
    if len(ticks) < 2 or any(t.text.get_rotation() for t in ticks):
        return False
    pads = [getattr(t.tick, '_cleanfig_row_pad', t.tick.get_pad()) for t in ticks]
    if max(pads) - min(pads) > .01:
        return False  # respect individually positioned labels
    # Two long group names may need just a few points of separation. Keep
    # both under their own group and try that before staggering whole labels.
    if (len(ticks) == 2 and all(t.text.get_ha() == 'center' for t in ticks)
            and all("\n" in t.text.get_text() for t in ticks)):
        first, second = ticks
        gap = (second.box.x0 - first.box.x1)/unit
        shift = max(0., getattr(second.text, '_cleanfig_dx', 0.) + (3 - gap)/2)
        shift = shift if shift <= 5 else 0.
        changed = False
        for item, pad, dx in zip(ticks, pads, (-shift, shift)):
            label = item.text
            if abs(getattr(label, '_cleanfig_dx', 0.) - dx) > .01:
                item.tick.set_pad(pad)  # restore the standard tick transform first
                label.set_transform(label.get_transform() + ScaledTranslation(
                    dx/72, 0, ax.figure.dpi_scale_trans))
                label._cleanfig_dx = dx
                changed = True
        if changed or shift:
            return changed
    def crowded(step):
        return any(a.box.x1 + unit > b.box.x0 for a, b in zip(ticks, ticks[step:]))
    if crowded(2):
        return False  # leave unresolved collisions to the ordinary rollback check
    pitch = max(t.box.height for t in ticks)/unit + 1.5 if crowded(1) else 0.
    changed = False
    for i, (item, pad) in enumerate(zip(ticks, pads)):
        wanted = pad + (i % 2) * pitch
        if abs(item.tick.get_pad() - wanted) > .01:
            item.tick._cleanfig_row_pad = pad
            item.tick.set_pad(wanted)
            changed = True
    return changed


def _fit_columns(ax, right, fit_left):
    fig = ax.figure
    metrics = _column_metrics(ax, RendererAgg(*fig.bbox.size, fig.dpi))
    if right is not None:
        fw = 72 * fig.get_figwidth()
        bounds = ax.get_position()
        x = (5 + metrics[0])/fw if fit_left else bounds.x0
        space = right - metrics[1]/fw - x
        if space > 0:
            ax.set_position([x, bounds.y0, space, bounds.height])
    _place_columns(ax, metrics)


def _gutter_pt(width_pt):
    """Use the final print width in both directions, independent of DPI and wrapping."""
    return min(9., max(3., _REFERENCE_GUTTER * width_pt / (183. * _PT)))


def _slots(rows, room, gap):
    """Rows with matching column starts share widths, including side columns."""
    grids = {}
    for row in rows:
        key = tuple(round(g['mark'].get_position()[0] if g['mark'] is not None
                          else g['box'].x0, 3) for g in row)
        grids.setdefault(key, []).append(row)
    for grid in grids.values():
        columns = list(zip(*grid))
        available = room - gap * (len(columns)-1)
        minimum = np.array([max(g['minimum'] for g in col) for col in columns], dtype=float)
        # If the widest contents are in different rows, their combined
        # estimates can overstate the space needed. Fit a common grid first,
        # then check it against the actual rendered artists before accepting.
        if minimum.sum() > available:
            minimum *= available / minimum.sum()
        widths = np.array([np.mean([g['width'] for g in col]) for col in columns])
        slots = available * widths / widths.sum()
        if np.any(slots < minimum):
            surplus = np.maximum(slots - minimum, 0)
            slots = minimum + surplus * max(0., available - minimum.sum()) / max(1e-9, surplus.sum())
        for col, slot in zip(columns, slots):
            for g in col:
                g['slot'] = slot


def _headroom(g, rect, boxes, renderer, unit):
    """Align the letter centre to the plot top where the left edge is clear."""
    if g['mark'] is None:
        return 0.
    tag = g['mark'].get_window_extent(renderer)
    clearance = 1.5 * unit
    if g['rail']:
        # Treat the heading as the first row of a tabular panel.
        heading = g['main']._cleanfig_columns[0].get_window_extent(renderer)
        return max(0., (heading.y0 + heading.y1 + tag.height - 2*rect.y1)/(2*unit))
    obstacles = [box.y1 for box in boxes if box.x0 < rect.x0 + tag.width + clearance]
    cover = max(obstacles, default=rect.y0) + clearance + tag.height
    target = g['main'].bbox.y1 + tag.height/2
    return max(0., (max(cover, target) - rect.y1)/unit)


def _row_plan(fig, ratios):
    """Validate an explicit row plan against the main panels, excluding colorbars."""
    try:
        rows = tuple(tuple(r) for r in ratios)
    except TypeError as exc:
        raise ValueError("row_ratios must be a sequence of rows of positive widths.") from exc
    if not rows or any(not row for row in rows) or any(
            isinstance(w, (bool, np.bool_)) or not isinstance(w, (float, int, np.floating, np.integer))
            or not np.isfinite(w) or w <= 0 for row in rows for w in row):
        raise ValueError("row_ratios needs nonempty rows of positive finite numbers.")
    count = sum(map(len, _locate(fig)))
    if sum(map(len, rows)) != count:
        raise ValueError(f"row_ratios needs one width per recognized panel ({count}).")
    return tuple(tuple(float(w)/float(max(row)) for w in row) for row in rows)


def _fit_row(row, weights, available, unit):
    """Distribute only the data width. Side text and linked axes keep their own space."""
    body = np.array([g['main'].bbox.width/unit for g in row])
    sides = np.array([g['outer'] for g in row]) - body
    desired = (available - sides.sum()) * np.asarray(weights) / sum(weights)
    if min(desired) < 24 or min(body) <= 0:
        return None
    same = np.max(np.abs(desired - body)) < .005
    top = max(g['above'] for g in row)
    for g, target, actual in zip(row, desired, body):
        g['slot'] = g['outer']
        if not same:
            g['w'] *= target / actual
        # Line up the data tops even if one panel needs a header or a taller tick.
        g['inset'] += top - g['above']
        g['height'] += top - g['above']
    return same


def _align_letters(rows, ratios, target, unit):
    """Snap nearby starts at the same proportional break, never across content."""
    columns = {}
    for row, weights in zip(rows, ratios):
        for index, g in enumerate(row):
            if g['mark'] is not None:
                key = round(sum(weights[:index])/sum(weights), 8)
                columns.setdefault(key, []).append(g)
    for column in columns.values():
        x = max(g['mark'].get_position()[0] for g in column)
        for g in column:
            mark = g['mark']
            left, top = mark.get_position()
            dx = (x-left)*target
            if g['rail'] or not 0 < dx <= .4*mark.get_fontsize():
                continue
            rect, tag, boxes = g['head']
            threshold = rect.y1 + (g['inset']-1.5)*unit - tag.height
            stop = min((b.x0 for b in boxes if b.y1 > threshold), default=rect.x1)
            if rect.x0 + tag.width + (dx+1.5)*unit <= stop:
                mark.set_position((x, top))


def _reflow(fig, labels, target, grow, gutter, own_row=(), ratios=None):
    """Pack measured panels by row. Return the reserved gap in points on success."""
    original = _locate(fig)
    if not original:
        return False
    margin = 5.
    room = target-2*margin
    if room < 48:
        return False
    unit = fig.dpi/72
    old_size = fig.get_size_inches()*72
    rows = []
    renderer = RendererAgg(*fig.bbox.size, fig.dpi)
    for row in original:
        chunk, used = [], 0
        for g in row:
            a = g['main']
            # Include fixed tick lengths and text flanking this data rectangle.
            ticks = [t for t in labels if t.axis is a and t.role=='tick'
                     and t.tick in a.xaxis.majorTicks and t.text is t.tick.label1]
            needs = sum(t.box.width/unit+3 for t in ticks)
            over = sum(max([0.]+[(a.bbox.x0-t.box.x0 if side==0 else t.box.x1-a.bbox.x1)/unit
                                 for t in labels if t.axis is a and t not in ticks
                                 and (t.role in ('axis','offset','tick') or t.box.x0 >= a.bbox.x1)])
                       for side in (0, 1))
            minimum = max(74 if not a.axison else 85, needs) + over
            g['rail'] = 0.
            if hasattr(a, '_cleanfig_columns'):
                if g['mark'] is not None:
                    g['rail'] = g['mark'].get_window_extent(renderer).width/unit + 4.5
                g['columns'] = _column_metrics(a, renderer)
                left, right, _, _, name = g['columns']
                over = left + right + g['rail']
                minimum = max(max(74, needs) + over, name + g['rail'])
            if a.axison and len(g['axes'])>1:
                minimum += 35
            g['minimum'] = min(room, minimum)
            g['width'] = min(room, max(minimum, g['box'].width*old_size[0]+over))
            # Decide row breaks with the original allowance: a smaller gap must
            # not squeeze another panel onto a narrow page.
            linked = len(g['axes']) > 1
            if chunk and (a in own_row or chunk[-1]['main'] in own_row or
                          used+minimum+_WRAP_GUTTER > room or
                          (linked and len(chunk[-1]['axes']) == 1 and room < 300)):
                rows.append(chunk)
                chunk, used = [], 0
            chunk.append(g)
            used += minimum
            if len(chunk) > 1:
                used += _WRAP_GUTTER
        if chunk:
            rows.append(chunk)

    groups = [g for row in rows for g in row]
    if ratios:
        # Repartition in reading order. An explicit row must never silently wrap.
        rows, start = [], 0
        for weights in ratios:
            rows.append(groups[start:start+len(weights)])
            start += len(weights)
    starts = {a:a.get_position(original=True).frozen() for a in fig.axes}
    coords = {t:t.get_position() for t in fig.texts}
    # Keep the original tick inventory when Axes dimensions change.
    for ax in fig.axes:
        if not ax.axison or hasattr(ax, '_colorbar') or ax.name != 'rectilinear':
            continue
        for side in (ax.xaxis, ax.yaxis):
            for minor in (False, True):
                locations = side.get_ticklocs(minor=minor)
                if len(locations):
                    setter = side.set_minor_locator if minor else side.set_major_locator
                    setter(FixedLocator(locations))
    if ratios:
        for row, weights in zip(rows, ratios):
            space = room - (len(row)-1)*gutter
            for g, weight in zip(row, weights):
                g['slot'] = space * weight / sum(weights)
    else:
        _slots(rows, room, gutter)
    for g in groups:
        b = g['box']
        sides = sum(g['columns'][:2]) if 'columns' in g else (32 if g['main'].axison else 4)
        g['w'] = max(24, g['slot'] - sides - g['rail'])
        # A compact timeline needs less height than a data chart.
        tall = g['main'].axison or len(g['axes'])>1
        g['h'] = max(80 if tall or len(g['main'].lines) >= 6 else 58, b.height*old_size[1])
        g['x'], g['y'] = margin, margin

    def place():
        fw, fh = fig.get_size_inches()*72
        for g in groups:
            b = g['box']
            def tr(x,y):
                return ((g['x']+(x-b.x0)*g['w']/b.width)/fw,
                        (g['y']+(y-b.y0)*g['h']/b.height)/fh)
            for a in g['axes']:
                r = starts[a]
                a.set_position([*tr(r.x0,r.y0),r.width*g['w']/b.width/fw,
                                r.height*g['h']/b.height/fh])
            if 'columns' in g:
                _place_columns(g['main'], g['columns'])
            for t in g['texts']:
                t.set_position(tr(*coords[t]))

    # Labels in points, axes in relative coordinates. Re-measure after a width
    # correction, including right-side forest columns and attached colorbars.
    if ratios:
        for row in rows:
            if all(g['main'].get_aspect() == 'auto' for g in row):
                tall = max(g['h'] for g in row)
                for g in row:
                    g['h'] = tall
    expansions = 0
    for pass_index in range(14 if ratios else 5):
        place()
        renderer = _render(fig)
        items = _items(fig, renderer)
        fits = True
        for g in groups:
            if (ratios or 'columns' in g) and _stagger_ticks(g['main'], items, unit):
                fits = False
                continue
            boxes = [a.bbox for a in g['axes']]
            boxes += [t.box for t in items if t.axis in g['axes'] or t.text in g['texts']]
            boxes += [a.get_legend().get_window_extent(renderer) for a in g['axes']
                      if a.get_legend() is not None and a.get_legend().get_visible()]
            boxes += [p.get_window_extent(renderer) for a in g['axes'] for p in a.patches
                      if p.get_visible() and not p.get_clip_on() and isinstance(p, Rectangle)]
            rect = Bbox.union(boxes)
            g['left'] = g['rail'] + g['x']-rect.x0/unit
            g['top'] = rect.y1/unit-g['y']
            g['inset'] = _headroom(g, rect, boxes, renderer, unit)
            g['height'] = rect.height/unit + g['inset']
            if ratios:
                if g['mark'] is not None:
                    g['head'] = rect, g['mark'].get_window_extent(renderer), boxes
                g['outer'] = rect.width/unit + g['rail']
                g['above'] = g['inset'] + (rect.y1 - g['main'].bbox.y1)/unit
                continue
            extra = g['slot'] - g['rail'] - rect.width/unit
            if extra < -.25 or (extra > .5 and (pass_index == 0 or 'columns' in g)):
                if g['w']+extra < 24:
                    return False
                g['w'] += extra
                fits = False
        if fits and ratios:
            for row, weights in zip(rows, ratios):
                fitted = _fit_row(row, weights, room - (len(row)-1)*gutter, unit)
                if fitted is None:
                    return False
                if not fitted:
                    fits = False
        if fits:
            heights = [max(g['height'] for g in row) for row in rows]
            height = sum(heights) + (len(rows)-1)*gutter + 2*margin
            if ((expansions if ratios else pass_index) < 3 and old_size[1]-height > 2
                    and all(g['main'].axison and g['main'].get_aspect() == 'auto'
                            for g in groups)):
                # Give spare height to the plots, keeping the same outside margins.
                expansions += 1
                for g in groups:
                    g['h'] += .95 * (old_size[1]-height)/len(rows)
                continue
            break
    if not fits:
        return False
    if not grow and height > old_size[1]+.1:
        return False
    height = max(height, old_size[1])
    fig.set_size_inches(target/72, height/72, forward=False)
    top = height-margin
    for row, row_h in zip(rows, heights):
        left = margin
        for g in row:
            g['x'] = left+g['left']
            g['y'] = top-g['inset']-g['top']
            if g['mark'] is not None:
                g['mark'].set_position((left/target, top/height))
            left += g['slot']+gutter
        top -= row_h+gutter
    if ratios:
        _align_letters(rows, ratios, target, unit)
    place()
    return float(gutter)


def movable(text, *, direction="xy", distance_pt=18):
    """Opt a free label into local displacement. 'theta' preserves polar radius."""
    if not isinstance(text, Text) or text.axes is None or direction not in ('x','y','xy','theta'):
        raise ValueError('Expected axes text and direction x, y, xy or theta')
    if direction == 'theta' and (text.axes.name != 'polar' or text.get_transform() != text.axes.transData):
        raise ValueError('Use theta for a polar label in data coordinates')
    text._cleanfig_move = (direction, _length(distance_pt, 'distance_pt'))
    return text


def _shift_labels(fig, labels, renderer, report):
    hit_names = {s for p in report['issues'] for s in [p['text'], p.get('other', '')]}
    targets = [x for x in labels if x.text.get_text() in hit_names and x.role == 'text'
               and x.axis in fig.axes and (hasattr(x.text, '_cleanfig_move') or
                    (isinstance(x.text, Annotation) and x.text.arrow_patch is not None))]
    if not targets:
        return []
    unit = renderer.points_to_pixels(1)
    hit = _ink(fig, fig.axes, renderer)
    keys = [k.get_window_extent(renderer) for k in fig.findobj(Legend) if k.get_visible()]
    actions = []
    for target in targets:
        ax, t, start = target.axis, target.text, target.box
        mode, dist = getattr(t, '_cleanfig_move', ('xy', 18))
        transform = t.get_transform()
        if not transform.has_inverse:
            continue
        original = t.get_position()
        origin = transform.transform(original)
        avoid = keys+[x.box for x in labels if x.text is not t]
        def free(b):
            return (not _outside(b, ax.bbox, 0)
                    and not any(b.overlaps(other) for other in avoid)
                    and not hit(b, t))
        if free(start):
            continue
        def candidates():
            if mode == 'theta':
                for step in range(1, 37):
                    for sign in [1,-1]:
                        pos = (original[0]+sign*step*np.pi/36, original[1])
                        if np.linalg.norm(transform.transform(pos)-origin) <= dist*unit:
                            yield pos
                return
            for radius in np.arange(1,dist+.001,1):
                for dx,dy in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(-1,1),(1,-1),(-1,-1)):
                    if (mode=='x' and dy) or (mode=='y' and dx):
                        continue
                    delta = np.array([dx,dy])*radius*unit/np.hypot(dx,dy)
                    yield transform.inverted().transform(origin+delta)
        for candidate in candidates():
            delta = transform.transform(candidate)-origin
            if np.isfinite(delta).all() and free(start.translated(*delta).padded((0 if mode == 'theta' else .6)*unit)):
                t.set_position(candidate)
                target.box = start.translated(*delta)
                actions.append(dict(kind='offset', axis=fig.axes.index(ax), text=t.get_text(),
                                    shift_pt=(delta/unit).round(2).tolist()))
                break
    return actions


def _snapshot(fig, labels):
    size = fig.get_size_inches().copy()
    axes = [(a, a.get_position(original=True).frozen(), a.get_in_layout()) for a in fig.axes]
    locs = [(s, s.get_major_locator(), s.get_minor_locator())
            for a in fig.axes for s in a._axis_map.values()]
    pads = [(t, t.get_pad()) for s, _, _ in locs for t in s.majorTicks+s.minorTicks]
    ticks = [(t.label1, t.label1.get_transform(), getattr(t.label1, '_cleanfig_dx', 0.))
             for a in fig.axes for t in a.xaxis.majorTicks]
    sizes = [(x.text, x.text.get_fontsize(), getattr(x.text, '_cleanfig_floor', 0)) for x in labels]
    positions = [(x.text, x.text.get_position()) for x in labels if x.role in ('text','panel','axis')]
    legends = [(k, k._loc, getattr(k, '_cleanfig_free_loc', None), k._bbox_to_anchor)
               for k in fig.findobj(Legend)]
    def undo():
        fig.set_size_inches(size, forward=False)
        for a, pos, in_layout in axes:
            if not np.allclose(a.get_position(original=True).bounds, pos.bounds):
                a.set_position(pos)
            a.set_in_layout(in_layout)
        for s, major, minor in locs:
            if s.get_major_locator() is not major:
                s.set_major_locator(major)
            if s.get_minor_locator() is not minor:
                s.set_minor_locator(minor)
        for t,pad in pads:
            t.set_pad(pad)
        for label, transform, dx in ticks:
            label.set_transform(transform)
            label._cleanfig_dx = dx
        for text, pts, floor in sizes:
            text.set_fontsize(pts)
            text._cleanfig_floor = floor
        for text, xy in positions:
            text.set_position(xy)
        for k, loc, managed, anchor in legends:
            k._bbox_to_anchor = anchor
            if k._loc != loc:
                k._set_loc(loc)
            k._cleanfig_free_loc = managed
        _render(fig)
    return undo


def _inset(fig, labels):
    """Recover small edge overflows without changing the canvas or figure text."""
    if fig.get_layout_engine() is not None or fig.subfigs:
        return False
    if not labels or not fig.axes:
        return False
    unit = fig.dpi/72
    for _ in range(3):
        boxes = [x.box for x in labels if x.axis in fig.axes]
        if not boxes:
            return False
        b = Bbox.union(boxes)
        width, height = fig.bbox.size
        delta = np.array([-b.x0, -b.y0, b.x1-width, b.y1-height])
        if max(delta) < .1*unit:
            return True
        left, bottom, right, top = np.where(delta>0, delta+2*unit, 0)/[width,height,width,height]
        if left+right > .12 or bottom+top > .12:
            return False
        for ax in fig.axes:
            x,y,w,h = ax.get_position(original=True).bounds
            sx,sy = 1-left-right,1-bottom-top
            ax.set_position([left+x*sx,bottom+y*sy,w*sx,h*sy])
        labels = _items(fig, _render(fig))
    return False


def arrange(fig, *, width_mm=None, min_pt=None, grow=False, strict=True,
            row_ratios=None, reflow=False):
    """Fix safe geometry only. A failed attempt restores the drawn layout."""
    report, labels, _ = _measure(fig, width_mm=width_mm, min_pt=min_pt)
    target = (width_mm*_PT if width_mm is not None else fig.get_figwidth()*72)
    resize = abs(target-fig.get_figwidth()*72) > .001
    requested = row_ratios is not None
    plan = row_ratios if requested else getattr(fig, '_cleanfig_rows', None)
    ratios = _row_plan(fig, plan) if plan is not None else None
    compact = reflow or requested or (getattr(fig, '_cleanfig_compact', False) and bool(_locate(fig)))
    if not resize and not compact and all(q['kind'] == 'panel-divider' for q in report['issues']):
        return report
    restore = _snapshot(fig, labels)
    original = _signature(labels)
    actions = []
    try:
        if min_pt is not None:
            count = 0
            for item in labels:
                t = item.text
                if t.get_fontsize() < min_pt:
                    t._cleanfig_floor = min_pt
                    t.set_fontsize(min_pt)
                    count += 1
            if count:
                actions.append(dict(kind='font-floor', count=count, min_pt=min_pt))
        def local():
            state, current, r = _measure(fig, min_pt=min_pt, move=True)
            if state['actions']:
                actions.extend(state['actions'])
                state, current, r = _measure(fig, min_pt=min_pt)
            offsets = _shift_labels(fig, current, r, state)
            if offsets:
                actions.extend(offsets)
                state, current, r = _measure(fig, min_pt=min_pt)
            return state, current
        state, current = local()
        hard = {i['kind'] for i in state['issues'] if i['kind'] in _GEOMETRY}
        if not resize and hard == {'outside'} and not grow:
            if _inset(fig, current):
                actions.append(dict(kind='margins'))
                state, current = local()
        if resize or compact or any(i['kind'] in _GEOMETRY for i in state['issues']):
            desired = _gutter_pt(target)
            before = current
            checkpoint = len(actions)
            retry = _snapshot(fig, before) if grow or desired > _REFERENCE_GUTTER else None
            gutter = _reflow(fig, before, target, grow, desired, ratios=ratios)
            if not gutter and not grow and retry:
                # Expanded row gaps may exceed a fixed height.
                retry()
                gutter = _reflow(fig, before, target, grow, _REFERENCE_GUTTER, ratios=ratios)
            if gutter:
                state, current = local()
                crowded = {fig.axes[i['axis']] for i in state['issues'] if i['kind'] == 'legend-data'}
                if grow and crowded:
                    # Fixed rows cannot wrap. Try a clear band directly above the plot.
                    retry()
                    del actions[checkpoint:]
                    if ratios:
                        for ax in crowded:
                            key = ax.get_legend()
                            if (key is not None and key._bbox_to_anchor is None
                                    and isinstance(key._loc, int) and not key.get_draggable()):
                                key.set_bbox_to_anchor((.5, 1.), transform=ax.transAxes)
                                key._set_loc(8)  # lower centre
                                actions.append(dict(kind='legend-above', axis=fig.axes.index(ax)))
                    gutter = _reflow(fig, before, target, grow, desired,
                                     own_row=crowded, ratios=ratios)
                    if gutter:
                        state, current = local()
            if gutter:
                actions.insert(checkpoint, dict(kind='reflow', gutter_pt=round(gutter, 3),
                                                from_mm=report['size_mm'],
                                                to_mm=(fig.get_size_inches()*25.4).round(3).tolist()))
            else:
                state['issues'].append(dict(kind='no-fit', text='canvas', axis=-1,
                                            detail='Cannot safely pack this figure within the requested size.'))
                state['ok'] = False
        if _signature(current) != original:
            state['issues'].append(dict(kind='missing', text='labels', axis=-1,
                                        detail='Visible label inventory or text ink changed.'))
            state['ok'] = False
    except Exception:
        restore()
        raise
    if not state['ok']:
        restore()
        report.update(ok=False, rolled_back=True, attempted=state['issues'])
        if not report['issues']:
            report['issues'] = state['issues']
        if strict:
            raise LayoutError(report)
        return report
    if requested:
        fig._cleanfig_rows = ratios
    if compact:
        fig._cleanfig_compact = False
    state['actions'] = actions
    return state
