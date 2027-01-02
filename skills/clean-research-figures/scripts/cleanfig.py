"""Minimal data figures with separate legends. Matplotlib >=3.7, NumPy.
Use inside mpl.rc_context() to isolate typography and color changes.
"""
from pathlib import Path
import colorsys
import json
from dataclasses import dataclass, replace
from copy import deepcopy
from functools import lru_cache
import re
import unicodedata
import numpy as np
import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.legend import Legend
from matplotlib.text import Text
from matplotlib import patheffects
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, TwoSlopeNorm
from cycler import cycler
import cleanfig_layout as _layout
from cleanfig_layout import LayoutError, movable
from cleanfig_text import (_caption, _containers, _note, _separate,
                           mark_label, panel_note, text_inventory, text_issues, write_captions)
from cleanfig_book import check_book

# User-approved binary swatches in reference/focus order (pre-coloristr, 5ab7b1c).
# Keep the first three out of multiclass catalogs and all scalar/atlas lookups.
_PAIR_ONLY = {
    "D": ("contrast", "#4575B4", "#D73027"),
    "H": ("soft", "#606798", "#B83C72"),
    "B2": ("nrc-jade", "#00A087", "#E64B35"),
}
PREFERRED_PALETTES = (*_PAIR_ONLY, "B5", "B7", "B11")
PREFERRED_NEURO = ("G03", "G04")
# Review lists are independent: membership in one scene grants no other use.
_SCENES = json.loads(Path(__file__).with_name("palette_selection.json").read_text(encoding="utf-8"))


def palette_codes(scene):
    """Return ordered IDs: s/v (ordinary), ns/nv (brain), c/x (cycle/grid), g/n (groups/parcels)."""
    if scene not in _SCENES:
        raise ValueError("Choose a scene from " + ", ".join(_SCENES))
    return tuple(_SCENES[scene])


SELECTED_NEURO_CATEGORIES = palette_codes("n")
PREFERRED_CONTINUOUS = {
    "seq": ("S01", "S03", "S06", "S08", "S13"),
    "div": ("V01", "V08", "V12"),
    "cyc": ("C01", "C05"),
    "bi": ("X04", "X05", "X06"),
}


def coloristr_palettes():
    """Only the reviewed discrete palettes, in their original coloristr ID order."""
    return json.loads(Path(__file__).with_name("palettes.json").read_text(encoding="utf-8"))


def bio_palettes():
    """B5, B7 and B11 with their optional legacy continuous scales."""
    return json.loads(Path(__file__).with_name("bio_palettes.json").read_text(encoding="utf-8"))


def palettes():
    """The unchanged ordinary multiclass catalog. For pairs see binary_palettes()."""
    table = {**coloristr_palettes(), **bio_palettes()}
    return {code: table[code] for code in palette_codes("g")}


CATEGORICAL_PALETTES = palette_codes("g")
BINARY_PALETTES = PREFERRED_PALETTES + tuple(
    code for code in CATEGORICAL_PALETTES if code.startswith("CR")
)


def binary_palettes():
    """Two-group choices in review order. Preserve full swatches for shared themes."""
    table = palettes()
    for code, (name, ref, focus) in _PAIR_ONLY.items():
        table[code] = {"name": name, "colors": [ref, focus]}
    return {code: table[code] for code in BINARY_PALETTES}


def select_categorical(n, *, neural=False):
    """First eligible complete palette. Only brain labels may cycle beyond capacity."""
    if isinstance(n, (bool, np.bool_)) or not isinstance(n, (int, np.integer)) or n < 1:
        raise ValueError("Supply a positive integer category count.")
    if not neural and n == 1:
        return "B5"
    if not neural and n == 2:
        return BINARY_PALETTES[0]
    table = neuro_category_palettes() if neural else palettes()
    for code, row in table.items():
        if len(row["colors"]) >= n:
            return code
    if neural:
        return SELECTED_NEURO_CATEGORIES[0]
    raise ValueError("Too many ordinary categories. Use facets or a fixed project mapping.")


def _identify(code, catalog):
    key = str(code).strip().casefold()
    for name, record in catalog.items():
        if key in (name.casefold(), record["name"].casefold()):
            return name, record
    raise ValueError(f"Unknown palette {code!r}. Choose from " + ", ".join(catalog))


def _sample_swatches(colors, n):
    if n is None:
        return colors
    if (isinstance(n, (bool, np.bool_)) or not isinstance(n, (int, np.integer))
            or not 0 <= n <= len(colors)):
        raise ValueError(f"Choose an integer from 0 to {len(colors)} or a larger palette.")
    # R rounds one-based positions to even on ties, before converting to Python indices.
    positions = np.rint(np.linspace(1, len(colors), int(n))).astype(int) - 1
    return tuple(colors[i] for i in positions)


def coloristr_colors(code, n=None, *, reverse=False):
    """Return original discrete colors, with optional R-compatible even sampling."""
    if not isinstance(reverse, (bool, np.bool_)):
        raise ValueError("reverse must be a boolean")
    _, entry = _identify(code, coloristr_palettes())
    colors = _sample_swatches(tuple(entry["colors"]), n)
    return colors[::-1] if reverse else colors


@lru_cache(maxsize=1)
def _scale_registry():
    """Build the common source table once. Public queries return independent copies."""
    def read(name):
        return json.loads(Path(__file__).with_name(name).read_text(encoding="utf-8"))

    rows = read("continuous_palettes.json")
    for code, row in read("coloristr_scales.json").items():
        # Lock the reviewed R colorRampPalette(n=257) samples, not a new interpolation.
        lut = row.pop("lut")
        row.update(renderer="coloristr", display_colors=[
            "#" + lut[i:i+6] for i in range(0, len(lut), 6)])
        rows[code] = row
    for code, rec in bio_palettes().items():
        for suffix, family in (("S", "seq"), ("V", "div")):
            rows[code + suffix] = dict(name=code + (" 配套顺序色" if suffix == "S" else " 配套发散色"),
                                       kind=family, colors=rec[family], renderer="theme", theme=code)
    neural = read("neuro_palettes.json")
    for record in list(neural.values()):
        neural.update(record.get("variants", {}))
    for code, rec in neural.items():
        rows[code] = dict(rec, kind="div" if code in ("G08", "SBP") else "seq", renderer="brain")
    rd = _neural_display_map(mpl.colormaps["RdBu_r"])
    rows["RDBU"] = dict(name="RdBu_r_light", kind="div", renderer="rd",
                        colors=[mpl.colors.to_hex(c) for c in rd(np.arange(rd.N))])
    return rows


def neuro_palettes(*, include_variants=False):
    """Only the approved brain scales. Include N10 explicitly to list the legacy variant."""
    rows = _scale_registry()
    return {code: deepcopy(rows[code]) for code in palette_codes("ns") + palette_codes("nv")
            if include_variants or code != "N10"}


def _lift_neuro_shadows(rgb):
    """Raise only L* below 52 in D65 CIELAB, preserving a* and b* in gamut."""
    rgb = np.asarray(rgb, dtype=float)
    linear = np.where(rgb <= .04045, rgb / 12.92, ((rgb+.055)/1.055)**2.4)
    xyz = np.array([[.4124564, .3575761, .1804375],
                    [.2126729, .7151522, .0721750],
                    [.0193339, .1191920, .9503041]])
    xyz /= xyz.sum(axis=1, keepdims=True)
    d = 6/29
    tristim = linear @ xyz.T
    lab_f = np.where(tristim > d**3, np.cbrt(tristim), tristim/(3*d*d)+4/29)
    gap = np.maximum(52 - (116*lab_f[:, 1] - 16), 0)
    # The knee has zero slope at 52 and the mapping stays strictly increasing.
    lift = .52 * gap**2 / (gap + 5)
    # A common offset leaves f(X)-f(Y) and f(Y)-f(Z) unchanged.
    q = lab_f + (lift / 116)[:, None]
    adjusted = np.where(q > d, q**3, 3*d*d*(q-4/29)) @ np.linalg.inv(xyz).T
    adjusted = np.clip(adjusted, 0, 1)
    srgb = np.where(adjusted <= .0031308, 12.92*adjusted, 1.055*adjusted**(1/2.4)-.055)
    return np.where((gap > 0)[:, None], srgb, rgb)


def _neural_display_map(cmap):
    """Retain native samples and alpha while lifting the dark ends of a neural theme."""
    values = cmap(np.arange(cmap.N))
    values[:, :3] = _lift_neuro_shadows(values[:, :3])
    return ListedColormap(values, name=cmap.name + "_light").with_extremes(bad=cmap.get_bad())


def neuro_cmap(code=PREFERRED_NEURO[0], *, discrete=False, reverse=False):
    """Return a gradient or its discrete anchors, optionally in reverse order.

    Either reverse=True or a trailing _r selects the reverse direction.
    N/G gradients lift the darkest tones. SBP preserves pySimpleBrainPlot exactly.
    Discrete keys keep their source colors. G03_r reverses the five-stop G03.
    Use signed_norm for signed contrasts with G08. Limits and roles stay fixed.
    """
    key = str(code).strip().upper()
    if key.endswith("_R"):
        key, reverse = key[:-2], True
    if key in ("SIMPLEBRAINPLOT", "PYSIMPLEBRAINPLOT"):
        key = "SBP"
    allowed = palette_codes("ns") + palette_codes("nv")
    if key not in allowed:
        raise ValueError("Choose a brain palette from " + ", ".join(allowed))
    return _render_scale(key, discrete=discrete, reverse=reverse)


def _render_scale(key, *, discrete=False, reverse=False):
    spec = _scale_registry()[key]
    colors = spec["colors"]
    renderer = spec.get("renderer", "ordinary")
    if discrete:
        cmap = ListedColormap(list(colors), name=key + "_discrete")
    elif renderer == "coloristr":
        cmap = ListedColormap(list(spec["display_colors"]), name=key)
    elif renderer == "rd":
        cmap = _neural_display_map(mpl.colormaps["RdBu_r"])
    elif renderer == "theme":
        suffix = "_intensity" if spec["kind"] == "seq" else "_signed"
        cmap = LinearSegmentedColormap.from_list(spec["theme"] + suffix, colors, 257)
    elif renderer == "ordinary":
        cmap = LinearSegmentedColormap.from_list(key, colors, 1 + 256 * (len(colors) - 1))
    elif key == "SBP":
        # Keep the original floating-point RGBA values as in pySimpleBrainPlot.
        base = mpl.colormaps[spec["source_cmap"]]
        count = spec["samples"]
        rgba = base(np.linspace(*spec["cmap_range"], count))
        source = LinearSegmentedColormap.from_list(key, rgba, N=count)
        cmap = ListedColormap(source(np.arange(count)), name=key)
    else:
        # Round once before reversing so all 4096 entries mirror exactly.
        rgb = mpl.colors.to_rgba_array(colors)[:, :3] * 255
        stops = np.arange(len(colors))
        x = np.linspace(0, len(colors) - 1, 4096)
        lut = np.column_stack([np.interp(x, stops, channel) for channel in rgb.T])
        lut = _lift_neuro_shadows(lut / 255) * 255
        cmap = ListedColormap(np.rint(lut) / 255, name=key)
    return _reverse_scale(cmap) if reverse else cmap


def _reverse_scale(cmap):
    # Reverse the displayed samples. Reinterpolating a linear map can shift a byte.
    if isinstance(cmap, LinearSegmentedColormap):
        return ListedColormap(cmap(np.arange(cmap.N))[::-1], name=cmap.name + "_r").with_extremes(
            bad=cmap.get_bad(), under=cmap.get_over(), over=cmap.get_under())
    return cmap.reversed()


def neuro_atlases():
    """Label-specific lookup tables with source, version and scope notes."""
    path = Path(__file__).with_name("neuro_atlases.json")
    return json.loads(path.read_text(encoding="utf-8"))


def neuro_category_palettes():
    """Reviewed brain palettes and their fixed one-based Yeo7 assignments."""
    path = Path(__file__).with_name("neuro_category_palettes.json")
    entries = json.loads(path.read_text(encoding="utf-8"))
    return {code: entries[code] for code in SELECTED_NEURO_CATEGORIES}


def _neuro_category_palette(code):
    palettes = neuro_category_palettes()
    key = str(code).strip().upper()
    if key not in palettes:
        raise ValueError("Choose a categorical brain palette from " + ", ".join(palettes))
    return palettes[key]


# Fixed parcel order from the reviewed DK34 maps. Never sort a cropped view again.
_DK34_REVIEW_ORDER = (
    "superiorfrontal", "rostralmiddlefrontal", "precuneus", "superiortemporal", "postcentral",
    "precentral", "middletemporal", "lateraloccipital", "inferiorparietal", "supramarginal",
    "medialorbitofrontal", "paracentral", "inferiortemporal", "superiorparietal", "lingual",
    "caudalmiddlefrontal", "fusiform", "posteriorcingulate", "lateralorbitofrontal", "cuneus",
    "isthmuscingulate", "parsopercularis", "rostralanteriorcingulate", "insula",
    "parahippocampal", "parstriangularis", "caudalanteriorcingulate", "entorhinal",
    "pericalcarine", "bankssts", "parsorbitalis", "temporalpole", "frontalpole",
    "transversetemporal",
)


def neuro_group_colors(palette, labels, *, cycle=False):
    """Bind the full ordered ID list once. With cycle=True, reuse the original swatches."""
    if isinstance(labels, (str, bytes, set, frozenset)):
        raise ValueError("Supply an ordered sequence of group IDs")
    names = list(labels)
    if (not names or any(label is None or not str(label).strip() for label in names)
            or len(set(names)) != len(names)):
        raise ValueError("Supply nonempty, unique group IDs")
    if str(palette).strip().lower() == "auto":
        palette = select_categorical(len(names), neural=True)
    colors = _neuro_category_palette(palette)["colors"]
    if len(names) > len(colors) and not cycle:
        raise ValueError(f"{palette} has {len(colors)} colors for {len(names)} groups. "
                         "Use cycle=True to reuse colors or choose a larger palette.")
    return {name: colors[i % len(colors)] for i, name in enumerate(names)}


def neuro_categories(atlas, labels=None, *, palette=None, cycle=False):
    """Use native atlas colors or one of the reviewed brain palettes.

    Yeo7 always keeps its reviewed network assignments. For other atlases,
    opt in with cycle=True. Assign the full atlas before selecting a subset.
    DK34 uses its reviewed order. Set palette="auto" to prioritize coloristr.
    """
    tables = neuro_atlases()
    if atlas not in tables:
        raise ValueError("Choose the matching atlas version from " + ", ".join(tables))
    colors = tables[atlas]["colors"]
    if str(palette).strip().lower() == "auto":
        palette = select_categorical(len(colors), neural=True)
    if cycle and palette is None:
        raise ValueError("Choose a brain category palette to cycle. Omit cycle for atlas colors.")
    if palette is not None and atlas == "Yeo7":
        rec = _neuro_category_palette(palette)
        colors = {label: rec["colors"][index-1]
                  for label, index in zip(colors, rec["yeo7_indices"], strict=True)}
    elif palette is not None:
        if not cycle:
            raise ValueError("Use cycle=True to apply a brain category palette to this atlas.")
        order = _DK34_REVIEW_ORDER if atlas == "DK34" else list(colors)
        assigned = neuro_group_colors(palette, order, cycle=True)
        colors = {name: assigned[name] for name in colors}
    if labels is None:
        labels = list(colors)
    if isinstance(labels, str):
        labels = [labels]
    result = {}
    for label in labels:
        if label not in colors:
            raise ValueError(f"{label!r} is absent from {atlas}. Verify label names and version.")
        result[label] = colors[label]
    return result


def continuous_palettes(*, preferred_only=False):
    """Selected ordinary scales. The preferred subset retains the task defaults."""
    codes = (tuple(k for group in PREFERRED_CONTINUOUS.values() for k in group)
             if preferred_only else tuple(k for scene in ("s","v","c","x") for k in palette_codes(scene)))
    rows = _scale_registry()
    return {k: deepcopy(rows[k]) for k in codes}


class _FiniteNorm(mpl.colors.Normalize):
    """Keep original masks and nonfinite values missing even on direct mapping."""
    @staticmethod
    def process_value(value):
        data, scalar = mpl.colors.Normalize.process_value(value)
        return np.ma.masked_invalid(data, copy=False), scalar


class _FiniteDivergingNorm(TwoSlopeNorm, _FiniteNorm):
    """Apply the same missing-value handling before interpolating each side."""


class _PeriodicNorm(_FiniteNorm):
    """Wrap a periodic variable, keeping both endpoints available to a colorbar."""
    def __call__(self, value, clip=None):
        t = super().__call__(value, clip=False)
        with np.errstate(invalid="ignore"):
            wrapped = np.ma.where(t == 1, 1., t % 1.)
        return wrapped[()] if wrapped.ndim == 0 else wrapped


def _record(code, kind, *, neural=False):
    key = str(code).strip().upper()
    reverse = key.endswith("_R")
    key = key.removesuffix("_R")
    if key in ("SIMPLEBRAINPLOT", "PYSIMPLEBRAINPLOT"):
        key = "SBP"
    scenes = {"seq": "ns" if neural else "s", "div": "nv" if neural else "v",
              "cyc": "c", "bi": "x"}
    choices = palette_codes(scenes[kind])
    if key not in choices:
        raise ValueError(f"{code} is incompatible with {kind}. Choose " + ", ".join(choices))
    return key, _scale_registry()[key]["colors"], reverse


def _gradient(palette, family, reverse=False, *, neural=False):
    code, _, suffix = _record(palette, family, neural=neural)
    return _render_scale(code, reverse=suffix or reverse)


def continuous_scale(kind, *fields, theme=None, palette=None, limits=None,
                     center=None, period=None, origin=0., reverse=False, bad="#BFBFBF", neural=None):
    """Return cmap and norm for ** expansion in Matplotlib plotting calls.

    Choose the scale from the variable definition. Supply all comparable fields
    together or pass fixed limits. For cyc, supply a period in the same units.
    Use neural=True for the brain allowlist. A neural Theme also selects this
    context, unless neural=False explicitly selects the ordinary scene.
    """
    families = {"seq":"seq", "log":"seq", "div":"div", "ratio":"div", "cyc":"cyc"}
    if kind not in families:
        raise ValueError("Choose seq, log, div, ratio or cyc. Use bivariate_colors for two variables.")
    family = families[kind]
    if family != "div" and center is not None:
        raise ValueError("Only div and ratio have a reference center")
    if kind != "cyc" and (period is not None or origin != 0):
        raise ValueError("Only cyc uses period or origin")
    if neural is None:
        neural = isinstance(theme, Theme) and theme.neural_maps
    if neural and family == "cyc":
        raise ValueError("Cyclic palettes are a separate scene. Use neural=False for phase.")
    if palette is None and (theme is None or family == "cyc"
                            or (isinstance(theme, Theme) and theme.neural_maps != neural)):
        palette = ({"seq": "G04", "div": "RDBU"}[family] if neural
                   else PREFERRED_CONTINUOUS[family][0])
    if palette is not None:
        cmap = _gradient(palette, family, reverse, neural=neural)
    else:
        if not isinstance(theme, Theme):
            with mpl.rc_context():
                theme = style(theme, neural_maps=neural)
        cmap = getattr(theme, family)
        if reverse:
            cmap = _reverse_scale(cmap)
    cmap = cmap.with_extremes(bad=bad)
    log = kind in ("log","ratio")
    if kind == "cyc":
        if limits is not None or period is None or not np.isfinite([period, origin]).all() or period <= 0:
            raise ValueError("Set a finite origin and positive period for one cycle, omitting limits")
        norm = _PeriodicNorm(vmin=origin, vmax=origin + period)
        return dict(cmap=cmap, norm=norm)

    lo, hi = np.inf, -np.inf
    for field in fields:
        data = np.ma.masked_invalid(np.ma.asarray(field, dtype=float)).compressed()
        if data.size:
            lo, hi = min(lo, data.min()), max(hi, data.max())
    if log and lo <= 0:
        raise ValueError("Logarithms and raw ratios require positive data")
    if kind == "div":
        center = 0. if center is None else float(center)
    if kind == "ratio":
        center = 1. if center is None else float(center)
        if center <= 0:
            raise ValueError("The reference ratio must be positive")
    if center is not None and not np.isfinite(center):
        raise ValueError("The reference must be finite")
    if limits is not None:
        lo, hi = map(float, limits)
    elif not np.isfinite([lo,hi]).all():
        raise ValueError("Supply a finite field or limits")
    elif kind == "div":
        span = max(abs(lo-center), abs(hi-center))
        lo, hi = center-span, center+span
    elif kind == "ratio":
        span = max(center/lo, hi/center)
        lo, hi = center/span, center*span
    if not np.isfinite([lo,hi]).all() or hi <= lo or (log and lo <= 0):
        raise ValueError("Choose finite increasing limits, positive for log scales. Constant data need fixed limits.")
    if kind == "ratio" and not np.isclose(np.log(center)-np.log(lo), np.log(hi)-np.log(center)):
        raise ValueError("Ratio limits must be reciprocal about the reference, e.g. (0.25, 4)")
    if kind == "div":
        if not lo < center < hi:
            raise ValueError("Diverging limits must straddle the reference")
        norm = _FiniteDivergingNorm(vmin=lo, vcenter=center, vmax=hi)
    elif log:
        norm = mpl.colors.LogNorm(vmin=lo, vmax=hi)
    else:
        norm = _FiniteNorm(vmin=lo, vmax=hi)
    return dict(cmap=cmap, norm=norm)


def bivariate_colors(x, y, *, palette=None, x_edges, y_edges, reverse_x=False,
                     reverse_y=False, bad="#BFBFBF"):
    """Return RGBA values from the published matrix, rows y and columns x.

    Bins include the left edge and exclude the right, except for the last bin.
    Missing, masked or out-of-range pairs get the bad color.
    With no explicit palette, use the first selected matrix fitting both axes.
    """
    if palette is None:
        table = continuous_palettes(preferred_only=True)
        for code in PREFERRED_CONTINUOUS["bi"]:
            rows, cols = np.shape(table[code]["colors"])
            if np.shape(x_edges) == (cols+1,) and np.shape(y_edges) == (rows+1,):
                palette = code
                break
        else:
            raise ValueError("Choose 3x3, 4x4 or 5x5 bins, with one more edge than bins on each axis.")
    _, colors, both = _record(palette, "bi")
    grid = np.asarray([mpl.colors.to_rgba_array(row) for row in colors])
    if reverse_x or both:
        grid = grid[:, ::-1]
    if reverse_y or both:
        grid = grid[::-1]

    def bins(vals, edges, size):
        v = np.ma.asarray(vals, dtype=float).filled(np.nan)
        b = np.asarray(edges, dtype=float)
        if b.shape != (size+1,) or not np.isfinite(b).all() or np.any(np.diff(b) <= 0):
            raise ValueError(f"Expected {size+1} finite, strictly increasing bin edges")
        valid = np.isfinite(v) & (v >= b[0]) & (v <= b[-1])
        return np.searchsorted(b[1:-1], v, side="right"), valid
    ix, vx = bins(x, x_edges, grid.shape[1])
    iy, vy = bins(y, y_edges, grid.shape[0])
    return np.where((vx & vy)[...,None], grid[iy,ix], mpl.colors.to_rgba(bad))


def label_ink(color, minimum=4.5):
    """Use the original swatch on white, or pure black for legibility."""
    return color if 1.05 / (.05 + luminance(color)) >= minimum else "#000000"

def group_text(fig, theme):
    """Return (artist, suggested ink) pairs without changing colors or opacity."""
    shades = {mpl.colors.to_hex(c): label_ink(c) for c in theme.c}
    suggestions = []
    for text in fig.findobj(Text):
        if not text.get_text() or not mpl.colors.is_color_like(text.get_color()):
            continue
        key = mpl.colors.to_hex(text.get_color())
        if key in shades and text.get_fontsize() < 14 and mpl.colors.to_hex(shades[key]) != key:
            suggestions.append((text, shades[key]))
    return suggestions

@dataclass(frozen=True)
class Theme:
    name: str
    c: tuple
    div: mpl.colors.Colormap
    seq: mpl.colors.Colormap
    ink: str = "#000000"
    muted: str = "#596570"
    line: str = "#dce2e6"
    bg: str = "#ffffff"
    markers: tuple = ("o","s","^","D","v","P")
    lw: float = 1.38
    auto_groups: bool = False
    neural_maps: bool = False

_MARKERS = ("o", "s", "^", "D", "v", "P", "X", "<", ">", "h", "*", "p", "d", "H", "8", "x")


def style(name=None, *, neural_maps=False, theme_scales=False, n_groups=None):
    """Declare n_groups=2 for the binary cycle, or bind IDs with group_styles.

    Without a declared count, preserve the base cycle for single-series plots.
    Scalar maps and atlas categories are independent of group priority.
    """
    auto_groups = name is None and n_groups is None and not theme_scales
    if name is None:
        name = select_categorical(n_groups) if n_groups is not None else "B5"
    name, option = _identify(name, binary_palettes())
    if n_groups is not None and (isinstance(n_groups, (bool, np.bool_))
            or not isinstance(n_groups, (int, np.integer)) or not 1 <= n_groups <= len(option["colors"])
            or (name in _PAIR_ONLY and n_groups != 2)):
        raise ValueError("Choose an integer group count within this palette's capacity.")
    colors = tuple(option["colors"])
    if neural_maps:
        seq = neuro_cmap(PREFERRED_NEURO[1])
        div = _neural_display_map(mpl.colormaps["RdBu_r"])
    elif theme_scales:
        if "seq" not in option or "div" not in option:
            raise ValueError("Only B5, B7 and B11 have legacy ramps. Omit theme_scales=True.")
        seq = LinearSegmentedColormap.from_list(name+"_intensity", option["seq"], 257)
        div = LinearSegmentedColormap.from_list(name+"_signed", option["div"], 257)
    else:
        seq = _gradient(PREFERRED_CONTINUOUS["seq"][0], "seq").with_extremes(bad="#BFBFBF")
        div = _gradient(PREFERRED_CONTINUOUS["div"][0], "div").with_extremes(bad="#BFBFBF")
    t = Theme(name, colors, div, seq, markers=_MARKERS[:len(colors)],
              auto_groups=auto_groups, neural_maps=neural_maps)
    # A bare Matplotlib axes should match the peer-category swatches for a declared count.
    cycle = t.c
    if n_groups is not None and n_groups >= 3:
        cycle = _sample_swatches(t.c, n_groups) if name.startswith("CR") else t.c[:n_groups]
    # Keep implicit scalar layers in sync when switching back to a neural map.
    default_map = "cleanfig_" + seq.name
    if default_map not in mpl.colormaps:
        mpl.colormaps.register(seq, name=default_map)
    mpl.rcParams["image.cmap"] = default_map
    installed = {f.name for f in font_manager.fontManager.ttflist}
    fonts = [s for s in ("Arial","Microsoft YaHei","Liberation Sans","Noto Sans CJK SC",
                         "Source Han Sans SC","PingFang SC","DejaVu Sans") if s in installed]
    if "Arial" not in installed:
        import warnings
        warnings.warn("Arial is unavailable. Check the fallback font before publication.", stacklevel=2)
    mpl.rcParams.update({
        "font.family": fonts or ["sans-serif"], "font.size":8, "axes.labelweight":"bold",
        "text.hinting":"none",
        "legend.title_fontsize":8,
        "text.color":t.ink, "axes.labelcolor":t.ink, "axes.edgecolor":t.ink,
        "xtick.color":t.ink,"ytick.color":t.ink, "axes.labelsize":8.25,
        "axes.labelpad":3, "xtick.labelsize":7.35, "ytick.labelsize":7.35,
        "xtick.major.size":2.65, "ytick.major.size":2.65,
        "xtick.major.pad":2.6, "ytick.major.pad":2.6,
        "xtick.major.width":.62, "ytick.major.width":.62,
        "axes.linewidth":.65,"axes.spines.top":False,"axes.spines.right":False,
        "axes.spines.left":True,"axes.spines.bottom":True,"axes.grid":False,
        "axes.axisbelow":True,"axes.prop_cycle":cycler(color=cycle),
        "figure.facecolor":t.bg,"axes.facecolor":t.bg,"savefig.facecolor":t.bg,
        "lines.linewidth":t.lw,"lines.solid_capstyle":"round","legend.frameon":False,
        "legend.fontsize":7.35,"legend.handlelength":2.2,"legend.handletextpad":.55,
        "legend.borderaxespad":.45,"figure.constrained_layout.use":False,
        "figure.autolayout":False,"savefig.bbox":None,
        "pdf.fonttype":42,"ps.fonttype":42,"svg.fonttype":"none",
    })
    return t

@dataclass(frozen=True)
class GroupStyle:
    """One named group. Use the same record for marks, intervals and keys."""
    role: str
    color: str
    edge: str
    label_color: str
    marker: str
    linestyle: str
    linewidth: float

    def stroke(self):
        """Thin black rim for very pale marks on white, including legend handles."""
        if self.edge.lower() == self.color.lower():
            return []
        return [patheffects.withStroke(linewidth=self.linewidth+.62,
                                       foreground=self.edge)]

def luminance(color):
    """Linear-light relative luminance of an opaque sRGB color."""
    v = np.asarray(mpl.colors.to_rgb(color))
    return float(np.where(v<=.04045, v/12.92, ((v+.055)/1.055)**2.4)
                 @ [.2126,.7152,.0722])

def lightness(color):
    y = luminance(color)
    return 116*y**(1/3)-16 if y > (6/29)**3 else (29/3)**3*y

# Match complete labels only. Infer a comparison only within one design.
_PAIRS = (
    ("control|controls|control group|placebo|usual care|waitlist|对照|对照组|安慰剂|安慰剂组|常规治疗组|等待组",
     "intervention|intervention group|treated|treatment|treatment group|experimental|active|干预|干预组|治疗|治疗组|实验组|试验组|刺激组"),
    ("healthy|healthy control|healthy controls|hc|hcs|control|controls|control group|健康人|健康组|健康对照|健康对照组|对照|对照组",
     "patient|patients|patient group|case|cases|患者|患者组|病例|病例组"),
    ("sham|sham group|sham stimulation|placebo|假刺激|假刺激组|伪刺激|伪刺激组",
     "active|active group|active stimulation|real stimulation|stimulation|真刺激|真刺激组|真实刺激|真实刺激组|刺激组"),
    ("standard|standard stimulus|standard stimuli|标准|标准刺激|标准条件",
     "target|target stimulus|target stimuli|deviant|靶刺激|目标|目标刺激|靶条件|目标条件"),
    ("reference|reference group|baseline|参照|参照组|参考组|基线",
     "target|focus|highlight|post|post treatment|重点|重点组|目标组|干预后"),
)

def _key(label):
    return re.sub(r"[\s_-]+", " ", unicodedata.normalize("NFKC",label).strip().casefold())

def _role_match(label,aliases):
    # Only strip terminal sample sizes. Treatment doses, arm IDs, exclusions
    # and other qualifications must survive rather than become false matches.
    text=_key(label)
    text=re.sub(r"(?:\s*[\[(]\s*n\s*=\s*\d[\d,]*\s*[\])]|(?:\s+|,\s*)n\s*=\s*\d[\d,]*)$","",text).strip()
    known=aliases.split("|")
    if text in known:
        return True
    parts=[part.strip() for part in re.split(r"[/|()]|(?<=[\u3400-\u9fff])\s+(?=[a-z])|(?<=[a-z])\s+(?=[\u3400-\u9fff])",text) if part.strip()]
    return (len(parts)==2 and all(part in known for part in parts)
            and parts[0].isascii()!=parts[1].isascii())

def _infer_roles(labels):
    if len(labels)!=2:
        return None, set()
    for base, active in _PAIRS:
        for a,b in (labels,labels[::-1]):
            if _role_match(a,base) and _role_match(b,active):
                return a, {b}
    return None, set()

def _relative_warmth(color):
    """Project convention for comparing two existing swatches, independent of L*.

    Use angular distance from orange (30 degrees) on the HSV hue circle.
    Blue (210 degrees) is opposite. Treat achromatic swatches as neutral.
    """
    hue, saturation, _ = colorsys.rgb_to_hsv(*mpl.colors.to_rgb(color))
    if saturation == 0:
        return 0.0
    distance = abs((hue * 360 - 30 + 180) % 360 - 180)
    return 90 - distance


def _role_colors(theme):
    # Only assign the existing pair. Stable ties keep the original order.
    c = theme.c
    ref, main = sorted(c[:2], key=_relative_warmth)
    if len(c) == 2:
        return ref, main, []
    other = c[3] if theme.name in ("B7", "B11") else c[2]
    return ref, main, [other]+[v for v in c[2:] if v!=other]

def group_styles(theme, groups, *, reference=None, focus=None, color_map=None):
    """Resolve group names once for a study, then look up by original label.

    Pass one explicit reference and/or a focus label or sequence. Omitted
    roles stay unassigned when either keyword is supplied. Use focus=[] to
    suppress inference for peer categories. By default a pair uses D and three
    or more groups use a fitting CR palette. Pass an explicit palette or complete
    project key to retain a fixed scheme. CR peers sample the entire palette
    evenly as in coloristr. No outcomes or row order are used.
    For new comparisons, use the cooler swatch for the reference and the
    warmer one for the focus. A complete project color_map has priority.
    Map every group to a distinct, exact theme swatch. Restore opacity and
    individual layer styles separately. For known designs pass both roles.
    Unrecognized pairs become peers, so check the returned roles before plotting.
    """
    if isinstance(groups,str):
        raise ValueError("Supply a sequence of unique group labels")
    names=list(groups)
    if theme.auto_groups and len(names) >= 2 and color_map is None:
        # Rebind locally without changing global style, continuous layers, or an explicit project key.
        code = select_categorical(len(names))
        colors = tuple(binary_palettes()[code]["colors"])
        theme = replace(theme, name=code, c=colors, markers=_MARKERS[:len(colors)], auto_groups=False)
    if theme.name in _PAIR_ONLY and len(names) != 2:
        raise ValueError(f"{theme.name} is only available for two groups.")
    if not 1<=len(names)<=len(theme.c):
        raise ValueError(f"{theme.name} supports 1 to {len(theme.c)} groups. "
                         "Choose a larger palette or facet larger sets.")
    if not all(isinstance(s,str) and s.strip() for s in names) or len(set(names))!=len(names):
        raise ValueError("Group labels must be unique nonempty strings")
    if reference is None and focus is None:
        reference, targets=_infer_roles(names)
    else:
        requested=[] if focus is None else ([focus] if isinstance(focus,str) else list(focus))
        if len(set(requested))!=len(requested):
            raise ValueError("Repeated focus group")
        targets=set(requested)
    if (reference is not None and reference not in names) or not targets.issubset(names):
        raise ValueError("Unknown reference or focus group")
    if reference in targets:
        raise ValueError("The same group cannot fill both roles")
    ordered=sorted(names,key=lambda s:(_key(s),s))
    active=[s for s in ordered if s in targets]
    rest=[s for s in ordered if s!=reference and s not in targets]
    result={}
    fixed = {}
    if color_map is not None:
        if set(color_map) != set(names):
            raise ValueError("Provide one fixed color for every group ID")
        swatches = {c.lower(): c for c in theme.c}
        for group, value in color_map.items():
            if not isinstance(value, str) or value.lower() not in swatches:
                raise ValueError("Use exact swatches from theme.c")
            fixed[group] = swatches[value.lower()]
        if len(set(fixed.values())) != len(names):
            raise ValueError("Use distinct colors for the fixed groups")
    def add(name,role,color,marker,ls,lw):
        color = fixed.get(name, color)
        result[name]=GroupStyle(role,color,label_ink(color,1.5),label_ink(color),
                                marker,ls,lw)
    if reference is None and not active:
        swatches = (_sample_swatches(theme.c, len(ordered))
                    if theme.name.startswith("CR") else theme.c)
        for i,s in enumerate(ordered):
            add(s,"other",swatches[i],theme.markers[i],("-","--","-.",":")[i%4],theme.lw)
        return {n:result[n] for n in names}
    if len(active)==len(names):
        raise ValueError("Select a subset to emphasize, or use focus=[] for peers")
    base,main,pool=_role_colors(theme)
    focus_colors=[main]
    for _ in active[1:]:
        extra=max(pool,key=_relative_warmth)
        focus_colors.append(extra)
        pool.remove(extra)
    if reference is not None:
        add(reference,"reference",base,"o","--",theme.lw)
    focus_marks = theme.markers[1:] + theme.markers[:1]
    for i,s in enumerate(active):
        add(s,"focus",focus_colors[i],focus_marks[i],"-",theme.lw*1.22)
    if not active:
        pool.insert(0,main)
    if reference is None:
        if len(names) == 2:
            # An explicit focus alone should not force a third color into a pair.
            pool.insert(0, base)
        else:
            pool.append(base)
    used={v.marker for v in result.values()}
    marks=[v for v in theme.markers if v not in used]
    for i,s in enumerate(rest):
        add(s,"other",pool[i],marks[i],("-.",":")[i%2],theme.lw*.9)
    return {n:result[n] for n in names}

def signed_norm(*fields, limit=None):
    """Share a symmetric zero-centred range and mask nonfinite inputs on lookup."""
    if limit is None:
        values=[]
        for field in fields:
            a=np.ma.asarray(field,dtype=float).compressed()
            finite=a[np.isfinite(a)]
            if finite.size:
                values.append(np.max(np.abs(finite)))
        limit=max(values,default=0)
    if not np.isfinite(limit) or limit<=0:
        raise ValueError("Need a finite positive limit or nonzero finite data")
    return _FiniteDivergingNorm(vmin=-float(limit), vcenter=0, vmax=float(limit))

def distribution_box(ax, x, values, *, color, width=.20, points_shown=False,
                     flanked=False, group_step=1.):
    """Tukey box for observations. Set flanked when marks occupy both sides.

    Width and the distance between group centers are in x-axis units.
    """
    if flanked:
        if not np.isfinite(group_step) or group_step <= 0:
            raise ValueError("group_step must be positive and finite.")
        width = min(width, .09 * group_step)
    v = np.ma.asarray(values, dtype=float).filled(np.nan)
    if v.ndim != 1 or not v.size or not np.isfinite(v).all():
        raise ValueError("Supply a complete, finite observation vector for each box.")
    # Suppress the second copy of outliers only when *every* observation is plotted.
    line = dict(color="black", linewidth=.85)
    return ax.boxplot([v], positions=[x], widths=width, manage_ticks=False,
                      whis=1.5, autorange=False, showfliers=not points_shown,
                      patch_artist=True, notch=False, showmeans=False,
                      boxprops=dict(facecolor=color, edgecolor="black", linewidth=.9),
                      whiskerprops=line, capprops=line, medianprops=dict(color="black", lw=1.5))


BOX_CAPTION = ("Boxes span the 25th to 75th percentiles, with a line at the median. "
               "Whiskers reach the most extreme observations within 1.5 interquartile "
               "ranges of the quartiles. All observations, including outliers, are plotted.")


def forest_columns(ax, rows, row_header, columns, *, right=None, fit_left=False,
                   header_size=None, value_size=None):
    """Add (heading, strings) columns to the right of a forest data axis.

    Set right to the figure fraction reserved for the outermost text edge.
    Without it the supplied axes keeps its original bounds.
    """
    rows = list(rows)
    columns = [(heading, list(values)) for heading, values in columns]
    if not columns or any(len(values) != len(rows) for _, values in columns):
        raise ValueError("Supply one string per forest row in every column.")
    heading_transform = ax.transAxes + mpl.transforms.ScaledTranslation(
        0, 5/72, ax.figure.dpi_scale_trans)
    def header(title, align):
        text = ax.text(0, 1, title, transform=heading_transform, va="bottom",
                       ha=align, fontsize=header_size)
        mark_label(key_label(text), "header")
        return text
    left = header(row_header, "right")
    groups = []
    for title, strings in columns:
        group = [header(title, "center")]
        group.extend(ax.text(1, y, value, transform=ax.get_yaxis_transform(),
                             ha="center", va="center", fontsize=value_size)
                     for y, value in zip(rows, strings))
        groups.append(group)
    ax._cleanfig_columns = left, groups
    for tick in ax.get_yticklabels():
        key_label(tick)
    _layout._fit_columns(ax, right, fit_left)


def panel(fig, letter, x, y, *, size=10.5, uppercase=True):
    """Add a bold panel letter at figure coordinates, uppercase by default."""
    if not (letter.isascii() and letter.isalpha() and len(letter)==1):
        raise ValueError("Use a single ASCII letter")
    if uppercase:
        letter=letter.upper()
    mark=fig.text(x,y,letter,ha="left",va="top",fontsize=size,weight="bold")
    mark.set_gid("clean-panel-"+letter)
    return key_label(mark)

def _axes(fig):
    todo=list(fig.axes)
    while todo:
        ax=todo.pop()
        todo.extend(ax.child_axes)
        yield ax

def key_label(text):
    """Mark a manually placed key label. Apply the 10% increase only once."""
    if not hasattr(text, "_cleanfig_base_pt"):
        text._cleanfig_base_pt = text.get_fontsize()
    text.set_fontsize(max(text._cleanfig_base_pt * 1.1, getattr(text, "_cleanfig_floor", 0)))
    text.set_fontweight("bold")
    return text

def typography(fig):
    """Apply type size and weight only. style() supplies black defaults for new figures."""
    for ax in _axes(fig):
        if not ax.axison or not ax.get_visible():
            continue
        for axis in (ax.xaxis, ax.yaxis):
            for text in (axis.label, axis.get_offset_text(), *axis.get_ticklabels(which="both")):
                key_label(text)
        if getattr(ax, "_colorbar", None) is not None:
            for title in (ax.title, ax._left_title, ax._right_title):
                if title.get_text():
                    key_label(title)
    for key in fig.findobj(Legend):
        for text in [key.get_title(), *key.get_texts()]:
            key_label(text)
    return fig

def _review(fig, *, exporting=False):
    """Check tagged panel IDs and structural titles. Return a partial review list.

    Axis names, ticks, colorbar labels and panel letters require a separate check.
    Title errors leave the original text in place for manual relocation.
    """
    typography(fig)
    fig.canvas.draw()
    parts=list(_containers(fig))
    panels=[a.get_text() for part in parts for a in part.texts if (a.get_gid() or "").startswith("clean-panel-")]
    if len(set(panels))!=len(panels):
        raise ValueError("Duplicated panel identifier")
    titles=[getattr(part,"_suptitle",None) for part in parts]
    if not exporting and any(t is not None and t.get_visible() and t.get_text().strip() for t in titles):
        raise ValueError(
            "Keep all data and decoding text from the figure title verbatim near "
            "the relevant marks. Move the heading off the canvas "
            "before clearing the title."
        )
    review=[a.get_text() for part in parts for a in part.texts if a.get_visible() and a.get_text().strip()
            and not (a.get_gid() or "").startswith("clean-panel-")]
    for key in (legend for part in parts for legend in part.legends):
        review.extend(a.get_text() for a in [key.get_title(), *key.get_texts()] if a.get_visible() and a.get_text().strip())
    for ax in _axes(fig):
        titles=[ax.get_title(loc=loc).strip() for loc in ("left","center","right")]
        if any(titles):
            if not exporting and getattr(ax,"_colorbar",None) is None:
                raise ValueError(
                    "Preserve conditions, variables, times, electrodes, units and statistics "
                    "from axes titles verbatim on the plot with text() or annotate(). "
                    "Keep panel names off the canvas after relocating their reading aids."
                )
            review.extend(s for s in titles if s)
        review.extend(a.get_text() for a in ax.texts if a.get_visible() and a.get_text().strip())
        for table in ax.tables:
            if table.get_visible():
                review.extend(cell.get_text().get_text() for cell in table.get_celld().values()
                              if cell.get_visible() and cell.get_text().get_visible()
                              and cell.get_text().get_text().strip())
        key=ax.get_legend()
        if key is not None:
            review.extend(a.get_text() for a in [key.get_title(), *key.get_texts()] if a.get_visible() and a.get_text().strip())
    # Artist annotations can be essential data (e.g. a confusion matrix).
    # Return them explicitly for content review instead of deleting by regex.
    return review

def layout_report(fig, *, width_mm=None, min_pt=None):
    """Check drawn artists and estimate type size at a final print width."""
    _review(fig)
    return _layout._measure(fig, width_mm=width_mm, min_pt=min_pt)[0]


def auto_layout(fig, *, width_mm=None, min_pt=None, grow=False, strict=True,
                row_ratios=None, reflow=False):
    """Fit a static figure. Use reflow to repack an already valid canvas at its current size.

    Explicit row_ratios set relative data widths per row and imply reflow.
    """
    _review(fig)
    return _layout.arrange(fig, width_mm=width_mm, min_pt=min_pt, grow=grow,
                           strict=strict, row_ratios=row_ratios, reflow=reflow)


def check(fig, *, strict=False, width_mm=None, min_pt=None):
    """Retain the legacy label list and also check the rendered geometry."""
    review = _review(fig)
    report, _, renderer = _layout._measure(fig, width_mm=width_mm, min_pt=min_pt)
    _layout.notify(report, strict)
    _note(text_issues(fig, _renderer=renderer))
    return review


def export(fig, base, caption, *, dpi=450, svg=True, layout="auto",
           width_mm=None, min_pt=None, grow=False, row_ratios=None, reflow=False):
    """Write PNG, PDF, editable-text SVG and a UTF-8 caption. See auto_layout for reflow."""
    base=Path(base)
    caption = _caption(caption)
    if base.suffix.lower() in {".png",".pdf",".svg",".md"}:
        base=base.with_suffix("")
    with _separate(fig, caption) as separate:
        return _write_figure(fig, base, separate, dpi, svg, layout, width_mm, min_pt,
                             grow, row_ratios, reflow)


def _write_figure(fig, base, caption, dpi, svg, layout, width_mm, min_pt, grow, row_ratios, reflow):
    review = _review(fig, exporting=True)
    if layout == "auto":
        report = _layout.arrange(fig, width_mm=width_mm, min_pt=min_pt, grow=grow,
                                 strict=True, row_ratios=row_ratios, reflow=reflow)
        review = _review(fig, exporting=True)
    elif layout == "check":
        if width_mm is not None or grow or row_ratios is not None or reflow:
            raise ValueError("Use automatic layout to reflow panels or change dimensions.")
        report = _layout._measure(fig, min_pt=min_pt)[0]
    else:
        raise ValueError("Choose layout='auto' or 'check'.")
    _layout.notify(report, True)
    base.parent.mkdir(parents=True,exist_ok=True)
    with mpl.rc_context({"svg.fonttype":"none", "svg.image_inline":True}):
        for ext in ("png","pdf")+(("svg",) if svg else ()):
            fig.savefig(str(base)+"."+ext, format=ext, dpi=dpi, facecolor="auto", edgecolor="auto", transparent=False)
    Path(str(base)+".md").write_text(caption.strip()+"\n",encoding="utf-8")
    return review
