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
    artist._cleanfig_panel_note = None
    artist._cleanfig_readout = (artist.get_text(), role)
    return artist


def panel_note(artist, panel):
    """Route an existing free-text note to one panel's external caption on export."""
    owner = (artist.axes or artist.get_figure()) if isinstance(artist, Text) else None
    if (owner is None or isinstance(artist, Annotation)
            or (artist.get_gid() or "").startswith("clean-panel-")
            or artist not in owner.texts or _shared_label(owner, artist)):
        raise ValueError("Pass free figure or axes text, not a data annotation, title or panel letter.")
    if not isinstance(panel, str) or not re.fullmatch("[A-Za-z]", panel):
        raise ValueError("Use a single panel letter.")
    artist._cleanfig_readout = (None, None)
    artist._cleanfig_panel_note = (artist.get_text(), panel.upper())
    return artist


def _target(artist):
    tag = getattr(artist, "_cleanfig_panel_note", None)
    return tag[1] if tag and tag[0] == artist.get_text() else None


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


def _shared_label(owner, text):
    return any(text is getattr(owner, name, None) for name in ("_suptitle", "_supxlabel", "_supylabel"))


def _free_text(fig, renderer):
    for part in _containers(fig):
        for t in part.texts:
            if not _shared_label(part, t) and _visible(t, renderer):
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


def _summary(s):
    """Strong cues for standalone prose. Counts and statistical symbols alone are not cues."""
    # Mixed rows need semantic splitting. Do not sweep a separate measurement,
    # time window, caption key or electrode into a neighboring summary.
    if re.search(r"[\n|｜•■●◆]|(?:^|\s)\d+(?:[.−–-]\d+)?\s*(?:ms|s|Hz|µV|μV|mm)\b", s, re.I):
        return False
    return bool(
        re.fullmatch(r"(?:训练集.*\d.*(?:测试|验证)集.*\d.*|training\b.*\d.*\b(?:test|validation)\b.*\d.*)", s, re.I)
        or re.fullmatch(r"(?:(?:[^\d=|]+组减[^\d=|]+组)\s*[·，,]\s*)?"
                        r"(?:[\u3400-\u9fff]{0,8}(?:整体检验|总体检验|交互(?:作用|检验)?)|omnibus test|interaction)"
                        r".{0,32}?(?<![a-z])[pq]\s*[=<>≤≥]\s*[\d.]+(?:[。.]?|\s+.+[=<>≤≥]\s*[\d.]+)", s, re.I)
        or re.fullmatch(r"(?:虚线|参[照考]线|基准线)(?:为|表示|代表)\s*(?:[A-Za-z]+\s*=\s*)?[-+.\d%]+[。.]?"
                        r"|(?:OR|HR|RR)\s*=\s*1(?:\.0+)?\s*(?:为|表示|代表)无(?:关联|效应|差异)[。.]?"
                        r"|(?:the )?(?:dashed|reference) line (?:marks|denotes|represents|is) .*\d[.%]?", s, re.I)
        or re.fullmatch(r".*(?:距|间隔|随访时间).*中位数(?:为|是|[:：])?\s*[\d.]+\s*个?(?:年|月|周|天|日)[。.]?", s)
        or re.fullmatch(r"(?:[\w.-]+\s+)?每翻倍|(?:对数值)?每增加\s*1\s*个标准差(?:\s*[·，,]\s*.+)?", s)
    )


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


def text_inventory(fig):
    """Inventory every visible free text and title, including short and numeric labels.

    Returns (artist, status) pairs. Inspect 'review' and 'title' in context.
    Native axes, legend, colorbar and table labels keep their own structure.
    """
    renderer = _render(fig)
    titles = [t for t in _titles(fig) if t is not None and _visible(t, renderer)]
    results = []
    for t in [*titles, *_free_text(fig, renderer)]:
        value, role = getattr(t, "_cleanfig_readout", (None, None))
        if (t.get_gid() or "").startswith("clean-panel-"):
            status = "panel"
        elif _target(t):
            status = "caption:" + _target(t)
        elif value == t.get_text():
            status = "label:" + role
        else:
            status = "title" if t in titles else "review"
        results.append((t, status))
    return results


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
        if _target(t):
            flagged.append((t, "explicit panel note"))
            continue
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
        row_aligned = any(a.y0 <= center <= a.y1 for a in axes)
        if not row_aligned and _summary(s):
            flagged.append((t, "panel summary"))
        elif (re.match(r"^(?:[（(][A-Z][)）]|(?:Fig(?:ure)?\.?|图)\s*S?\d+[.、:：\s]|"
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
    if _target(text):
        return True
    if isinstance(text, Annotation) or _readout(raw):
        return False
    # A prompt within the plot can itself be data (e.g. a task stimulus).
    if reason != "structural title":
        box = text.get_window_extent(renderer)
        center = ((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2)
        if any(ax.get_visible() and ax.bbox.contains(*center) for ax in text.get_figure().axes):
            return False
    if reason == "structural title" and _summary(raw):
        return True
    if reason == "panel summary":
        return text.axes is None or text.get_transform() is text.axes.transAxes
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


def _panel_at(text, letters, renderer):
    """Use a panel's heading band, never its nearest letter in another row."""
    if len(letters) == 1:
        return letters[0][0]
    b = text.get_window_extent(renderer)
    row = [(box.x0, letter) for letter, box in letters
           if -box.height <= box.y1 - b.y1 <= 3 * box.height]
    left = [(x, label) for x, label in row if x <= b.x0]
    if not left or any(b.x0 < x < b.x1 for x, _ in row):
        return None
    return max(left)[1]


def _append_note(caption, raw, panel, *, single):
    """Deduplicate only within the target panel and preserve distinct numerical tokens."""
    start, end = 0, len(caption)
    prefix = ""
    if panel:
        markers = list(re.finditer(r"[（(]([A-Z])[)）]", caption))
        for i, mark in enumerate(markers):
            if mark[1] == panel:
                start = mark.end()
                if i + 1 < len(markers):
                    end = markers[i + 1].start()
                break
        else:
            if markers or not single:
                start = end
            prefix = f"（{panel}）" if re.search(r"[\u3400-\u9fff（]", caption) else f"({panel}) "
    # Keeping whitespace at word boundaries distinguishes "n = 42" from "Mean = 42".
    needle = r"\s*".join(re.escape(c) for c in _compact(raw))
    if re.search(r"(?<![A-Za-z\d.+−-])" + needle + r"(?![A-Za-z\d%‰]|\.\d)", caption[start:end]):
        return caption
    tail = caption[end:]
    return caption[:end].rstrip() + " " + prefix + raw + (" " + tail if tail else "")


@contextmanager
def _separate(fig, caption):
    """Route known prose to the external file and restore artists even on errors."""
    routed, retained = [], []
    renderer = _render(fig)
    letters = [(t.get_text().upper(), t.get_window_extent(renderer))
               for t in _free_text(fig, renderer) if (t.get_gid() or "").startswith("clean-panel-")]
    for text, reason in text_issues(fig, caption=caption, _renderer=renderer):
        if not _narrative(text, reason, caption, renderer):
            retained.append((text, reason))
            continue
        panel = _target(text)
        raw = text.get_text().strip()
        if letters and (reason == "panel summary" or reason == "structural title" and _summary(raw)):
            panel = _panel_at(text, letters, renderer)
            if panel is None:
                retained.append((text, reason))
                continue
        routed.append(text)
        caption = _append_note(caption, raw, panel, single=len(letters) == 1)
    _note(retained)
    try:
        for text in routed:
            text.set_visible(False)
        yield caption
    finally:
        for text in routed:
            text.set_visible(True)
