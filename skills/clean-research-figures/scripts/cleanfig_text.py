"""Review figure prose without removing, rewriting or restyling annotations."""
from pathlib import Path
import re
from contextlib import contextmanager
import logging

import numpy as np
from matplotlib.text import Annotation, Text
from cleanfig_layout import _render


_ROLES = {"condition", "statistic", "location", "unit", "header", "key", "event", "measure"}


def mark_label(artist, role):
    """Describe a known reading aid, keeping the original text and styling."""
    if not isinstance(artist, Text) or role not in _ROLES:
        raise ValueError("Pass a Text artist and its role: " + ", ".join(sorted(_ROLES)))
    artist._cleanfig_readout = (artist.get_text(), role)
    return artist


def _containers(fig):
    yield fig
    for sub in getattr(fig, "subfigs", ()):
        yield from _containers(sub)


def _compact(value):
    return re.sub(r"\s+", "", value)


def _caption(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Supply a separate caption")
    value = value.strip()
    # Fold explicit section markup into prose, preserving every word and number.
    if not re.search(r"(?m)^[ \t]*(?:#{1,6}\s|(?:\*\*|__)(?:[（(]?[A-Z]|Panel )|[A-Z][.、:：]\s)", value):
        return value
    lines = []
    for line in value.splitlines():
        line = re.sub(r"^\s*#{1,6}\s+", "", line.strip())
        line = re.sub(r"^(\*\*|__)(.+?)\1", r"\2", line)
        line = re.sub(r"^(?:(?:Panel|子图)\s*)?([A-Z])(?:[.、:：]\s*|\s+)(?=\S)", r"(\1) ", line)
        if line:
            lines.append(line)
    if not lines:
        raise ValueError("Supply a separate caption")
    return " ".join(lines)



def write_captions(path, entries):
    """Write an ordered mapping or sequence of (figure ID, prose) pairs to one Markdown file."""
    path = Path(path)
    if path.suffix.lower() != ".md":
        raise ValueError("Use a separate .md file for the captions.")
    seen, parts = set(), []
    for label, caption in (entries.items() if hasattr(entries, "items") else entries):
        if not isinstance(label, str) or not label.strip() or len(label.splitlines()) != 1:
            raise ValueError("Supply a one-line figure identifier.")
        if _compact(label) in seen:
            raise ValueError("Duplicate figure identifier: " + label)
        seen.add(_compact(label))
        parts.append(f"## {label.strip()}\n\n{_caption(caption)}")
    if not parts:
        raise ValueError("Supply at least one caption.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    return path


def _visible(t, renderer):
    if not t.get_visible() or not t.get_text().strip() or t.get_alpha() == 0:
        return False
    if isinstance(t, Annotation) and not t._check_xy(renderer):
        return False
    return True


def _free_text(fig, renderer):
    for part in _containers(fig):
        for t in part.texts:
            if t not in (getattr(part, "_suptitle", None), getattr(part, "_supxlabel", None),
                         getattr(part, "_supylabel", None)) and _visible(t, renderer):
                yield t

    def children(ax):
        if ax.get_visible():
            yield from (t for t in ax.texts if _visible(t, renderer))
            for child in ax.child_axes:
                yield from children(child)

    for ax in fig.axes:
        yield from children(ax)


def _readout(s):
    # Only narrow, conventional forms. Free text can always be reviewed individually.
    return (re.fullmatch(r"[\d\s+.,%‰⁎*†‡−–\-:()\[\]<>≤≥±]+", s)
            or re.fullmatch(r"(?:[nprqtz]|df|auc|or|hr|rr|β|χ²)\s*[<>=≤≥≈]+\s*[-+−.\d,eE% ]+", s, re.I)
            or re.fullmatch(r"(?:\d+%\s*)?(?:CI|置信区间)", s, re.I)
            or re.fullmatch(r"[\w. +\-·]*\b(?:LH|RH|L/R|R/L)", s)
            or re.fullmatch(r"\w*\s*[·,]?\s*\d+(?:[.–−-]\d+)?\s*(?:ms|s|Hz|µV|μV|mm|cm|%)", s)
            or re.fullmatch(r"[A-Z][A-Z0-9_-]{1,10}", s))


def _titles(fig):
    for part in _containers(fig):
        yield getattr(part, "_suptitle", None)
    def axis_titles(ax):
        if ax.get_visible():
            if getattr(ax, "_colorbar", None) is None:
                yield from (ax.title, ax._left_title, ax._right_title)
            for child in ax.child_axes:
                yield from axis_titles(child)
    for ax in fig.axes:
        yield from axis_titles(ax)


def text_issues(fig, *, caption=None, _renderer=None):
    """Return (artist, reason) pairs to inspect. No label is modified or hidden."""
    renderer = _renderer if _renderer is not None else _render(fig)
    artists = list(_free_text(fig, renderer))
    boxes = {t: Text.get_window_extent(t, renderer) for t in artists}
    panels = [b for t, b in boxes.items() if (t.get_gid() or "").startswith("clean-panel-")
              or re.fullmatch(r"[A-Z]", t.get_text().strip())]
    axes = [a.bbox for a in fig.axes if a.get_visible() and getattr(a, "_colorbar", None) is None]
    body = _compact(caption or "")
    flagged = [(t, "structural title") for t in _titles(fig)
               if t is not None and _visible(t, renderer)
               and getattr(t, "_cleanfig_readout", (None,))[0] != t.get_text()]
    for t, b in boxes.items():
        s = t.get_text().strip()
        if not np.isfinite(b.extents).all() or re.fullmatch(r"[A-Z]", s):
            continue
        if getattr(t, "_cleanfig_readout", (None,))[0] == t.get_text():
            continue
        sample = _compact(s)
        if body and (body == sample or (len(body) >= 12 and body in sample)):
            flagged.append((t, "caption duplicated on canvas"))
            continue
        center = (b.y1 + b.y0) / 2
        height = max(b.height / (s.count("\n") + 1), 1)
        xmid = (b.x0 + b.x1) / 2
        near = any(abs(center - (p.y1 + p.y0) / 2) <= max(p.height, height) * .75
                   and -.25 * height <= b.x0 - p.x1 <= height * 5 for p in panels)
        above = any(a.x0 - height <= xmid <= a.x1 + height
                    and -.15 * height <= b.y0 - a.y1 <= height * 4 for a in axes)
        top = b.y1 >= fig.bbox.y1 - height * 2.5
        inside = any(a.contains(xmid, center) for a in axes)
        bold = t.get_fontweight() in ("bold", "semibold", "heavy", "black", 600, 700, 800, 900)
        edge = any(a.x0 <= xmid <= a.x1 and 0 <= a.y1 - b.y1 <= height
                   for a in axes)
        if (re.match(r"^(?:[（(][A-Z][)）]|(?:Fig(?:ure)?\.?|图)\s*S?\d+[.、:：\s]|"
                     r"(?:Notes?|Source|Caption|注|说明|图注|资料来源)\s*[:：])", s, re.I)
                or re.match(r"^[A-Z](?:[.、:：]\s*|\s+)\S", s) and (near or top or above or bold)):
            flagged.append((t, "panel heading or caption"))
        elif (re.search(r"[。！？?!]", s) or re.search(r"[a-zA-Z]{2,}\.(?:\s|$)", s)
              or ("\n" in s and not inside and len(sample) >= 16)):
            flagged.append((t, "sentence or explanatory note"))
        elif not _readout(s):
            if near or above or (not inside and top) or (edge and bold and len(sample) >= 5):
                flagged.append((t, "possible panel or figure heading"))
            elif not inside and (len(re.findall(r"[\u3400-\u9fff]", s)) >= 9 or len(s.split()) >= 6):
                flagged.append((t, "possible inter-panel or footer text"))
    return flagged


def _note(problems):
    if problems:
        sample = ", ".join(f"{reason}: {t.get_text()!r}" for t, reason in problems[:5])
        logging.getLogger(__name__).info("Retained possible headings or notes: %s", sample)


def _narrative(text, reason, caption, renderer):
    """Use explicit evidence of prose. Geometry alone never removes an artist."""
    raw = text.get_text().strip()
    if isinstance(text, Annotation) or _readout(raw):
        return False
    # A prompt within the plot can itself be data (e.g. a task stimulus).
    if reason != "structural title":
        box = text.get_window_extent(renderer)
        center = ((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2)
        if any(ax.get_visible() and ax.bbox.contains(*center) for ax in text.get_figure().axes):
            return False
    if _compact(raw) == _compact(caption):
        return bool(re.search(r"[。！？!?]|\.\s*$", raw)
                    or re.match(r"(?:[（(][A-Z][)）]|Fig(?:ure)?\.?\s+\d+|图\s*\d+)", raw))
    # A full sentence explaining *both* point and interval encodings is prose.
    # Keep the symbols, headers, numeric estimates and CI labels themselves.
    if (re.match(r"^(?:圆?点|方点|实心点|空心点|三角形)(?:为|表示|代表).+[，,。]", raw)
            and re.search(r"(?:线|区间|阴影)(?:为|表示|代表).+置信区间[。.]$", raw)
            and not re.search(r"[=<>]|\d+\s*(?:人|组|次|周|天|月)", raw)):
        return True
    # Preserve everything that might encode measurements, conditions or directions.
    if re.search(r"\d|[%=<>±μµΔ↑↓→]|组别|颜色|实线|虚线|圆点|方点|代表|表示|indicat|denot", raw, re.I):
        return False
    if text.axes is not None and text.get_transform() is not text.axes.transAxes and reason != "structural title":
        return False
    # An unambiguous stand-alone research question or an explicit prose footer.
    return bool(re.match(r"^(?:how|why|does|did|can|which|what|is|are)\b.+[?？]$", raw, re.I)
                or re.search(r"(?:是否|为何|如何|能否|为什么|有何).+[?？]$", raw)
                or re.match(r"^(?:结论|研究背景|研究方法|结果解读|conclusions?|methods?)[:：]\s*.+[。.]$", raw, re.I))


@contextmanager
def _separate(fig, caption):
    """Route known prose to the external file and restore artists even on errors."""
    routed, retained = [], []
    renderer = _render(fig)
    for text, reason in text_issues(fig, caption=caption, _renderer=renderer):
        if _narrative(text, reason, caption, renderer):
            routed.append(text)
            raw = text.get_text().strip()
            if _compact(raw) not in _compact(caption):
                caption += " " + raw
        else:
            retained.append((text, reason))
    _note(retained)
    try:
        for text in routed:
            text.set_visible(False)
        yield caption
    finally:
        for text in routed:
            text.set_visible(True)
