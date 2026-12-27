"""Minimal data figures with separate legends. Matplotlib >=3.7, NumPy.
Use inside mpl.rc_context() to isolate typography and color changes.
"""
from pathlib import Path
import colorsys
import json
from dataclasses import dataclass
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

PREFERRED_PALETTES = ("D", "H", "B2", "B5", "B7", "B11")
PREFERRED_NEURO = ("G03", "G04")
# Review order only. Category count and project mappings determine applicability.
SELECTED_NEURO_CATEGORIES = ("K01", "K17", "K19", "K20", "K44")
PREFERRED_CONTINUOUS = {
    "seq": ("S01", "S03", "S06", "S08", "S13"),
    "div": ("V01", "V08", "V12"),
    "cyc": ("C01", "C05"),
    "bi": ("X04", "X05", "X06"),
}
_PALETTE_ALIASES = {"D": "contrast", "H": "soft", "A": "neuro"}

def palettes():
    """Return the optional paper-inspired families, indexed by P1–P6."""
    return json.loads(Path(__file__).with_name("palettes.json").read_text(encoding="utf-8"))

def bio_palettes():
    """The B1–B12 categorical families and their corresponding continuous scales."""
    return json.loads(Path(__file__).with_name("bio_palettes.json").read_text(encoding="utf-8"))

def neuro_palettes(*, include_variants=False):
    """Source anchors for N/G and the full 256-color display table for SBP."""
    catalog = json.loads(Path(__file__).with_name("neuro_palettes.json").read_text(encoding="utf-8"))
    catalog = {**{k: catalog[k] for k in PREFERRED_NEURO}, **catalog}
    if include_variants:
        for record in list(catalog.values()):
            catalog.update(record.get("variants", {}))
    return catalog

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
    catalog = neuro_palettes(include_variants=True)
    key = str(code).strip().upper()
    if key.endswith("_R"):
        key, reverse = key[:-2], True
    if key in ("SIMPLEBRAINPLOT", "PYSIMPLEBRAINPLOT"):
        key = "SBP"
    if key not in catalog:
        raise ValueError("Choose a brain palette from " + ", ".join(catalog))
    colors = catalog[key]["colors"]
    if discrete:
        cmap = ListedColormap(colors, name=key + "_discrete")
    elif key == "SBP":
        # Keep the source float RGBA samples. The HEX table records the SVG fills.
        spec = catalog[key]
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
    return cmap.reversed() if reverse else cmap


def neuro_atlases():
    """Label-specific lookup tables with source, version and scope notes."""
    path = Path(__file__).with_name("neuro_atlases.json")
    return json.loads(path.read_text(encoding="utf-8"))


def neuro_category_palettes():
    """Selected K swatches in original order. Unknown source opacity stays None."""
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
    """Bind the full ordered ID list once. With cycle=True, reuse exact K swatches."""
    colors = _neuro_category_palette(palette)["colors"]
    if isinstance(labels, (str, bytes, set, frozenset)):
        raise ValueError("Supply an ordered sequence of group IDs")
    names = list(labels)
    if (not names or any(label is None or not str(label).strip() for label in names)
            or len(set(names)) != len(names)):
        raise ValueError("Supply nonempty, unique group IDs")
    if len(names) > len(colors) and not cycle:
        raise ValueError(f"{palette} has {len(colors)} colors for {len(names)} groups. "
                         "Use cycle=True to reuse colors or choose a larger palette.")
    return {name: colors[i % len(colors)] for i, name in enumerate(names)}


def neuro_categories(atlas, labels=None, *, palette=None, cycle=False):
    """Resolve labels using atlas colors or a selected K palette.

    Opt in to cycling with a K palette. Build the full lookup before subsetting.
    DK34 uses its reviewed order. Yeo7 keeps all reviewed assignments, including
    the six assigned K20 colors. Only its unassigned slot can receive a repeat.
    """
    tables = neuro_atlases()
    if atlas not in tables:
        raise ValueError("Choose the matching atlas version from " + ", ".join(tables))
    colors = tables[atlas]["colors"]
    if cycle and palette is None:
        raise ValueError("Choose a K palette to cycle. Omit cycle for atlas colors.")
    if palette is not None and atlas == "Yeo7":
        rec = _neuro_category_palette(palette)
        colors = {label: None if index is None else rec["colors"][index-1]
                  for label, index in zip(colors, rec["yeo7_indices"], strict=True)}
        if cycle and colors["Limbic"] is None:
            colors["Limbic"] = rec["colors"][0]
    elif palette is not None:
        if not cycle:
            raise ValueError("Use cycle=True to apply a K palette to this atlas.")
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
        if colors[label] is None:
            raise ValueError(f"{palette} has no color for {label}. Use cycle=True to reuse "
                             "the first color or choose a complete palette.")
        result[label] = colors[label]
    return result


def continuous_palettes(*, preferred_only=False):
    """Display colors, with source_colors retained for provenance when adjusted."""
    table = json.loads(Path(__file__).with_name("continuous_palettes.json").read_text(encoding="utf-8"))
    if preferred_only:
        return {key: table[key] for keys in PREFERRED_CONTINUOUS.values() for key in keys}
    return table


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


def _record(code, kind):
    key = str(code).strip().upper()
    reverse = key.endswith("_R")
    key = key.removesuffix("_R")
    entries = continuous_palettes()
    if key not in entries or entries[key]["kind"] != kind:
        choices = [k for k, v in entries.items() if v["kind"] == kind]
        raise ValueError(f"{code} is incompatible with {kind}. Choose " + ", ".join(choices))
    return key, entries[key]["colors"], reverse


def _gradient(palette, family, reverse=False):
    code, colors, suffix = _record(palette, family)
    # Include every anchor exactly, including the central reference.
    cmap = LinearSegmentedColormap.from_list(code, colors, N=1+256*(len(colors)-1))
    return cmap.reversed() if suffix or reverse else cmap


def continuous_scale(kind, *fields, theme=None, palette=None, limits=None,
                     center=None, period=None, origin=0., reverse=False, bad="#BFBFBF"):
    """Return cmap and norm for ** expansion in Matplotlib plotting calls.

    Choose the scale from the variable definition. Supply all comparable fields
    together or pass fixed limits. For cyc, supply a period in the same units.
    """
    families = {"seq":"seq", "log":"seq", "div":"div", "ratio":"div", "cyc":"cyc"}
    if kind not in families:
        raise ValueError("Choose seq, log, div, ratio or cyc. Use bivariate_colors for two variables.")
    family = families[kind]
    if family != "div" and center is not None:
        raise ValueError("Only div and ratio have a reference center")
    if kind != "cyc" and (period is not None or origin != 0):
        raise ValueError("Only cyc uses period or origin")
    if palette is None and (theme is None or family == "cyc"):
        palette = PREFERRED_CONTINUOUS[family][0]
    if palette is not None:
        cmap = _gradient(palette, family, reverse)
    else:
        if not isinstance(theme, Theme):
            with mpl.rc_context():
                theme = style(theme)
        cmap = getattr(theme, family)
        if reverse:
            cmap = cmap.reversed()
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

def blind_eeg_colors(code="H"):
    """Task 00 colors in condition order. Apply alpha to bands only. Lines are opaque."""
    original = {
        "D": ("#4575B4", "#D73027", "#4575B4", "#D73027", .23),
        "H": ("#7884B4", "#A13D69", "#B4C0E4", "#F0C0CC", .61),
    }
    keys = ("standard", "target", "standard_band", "target_band", "alpha")
    return dict(zip(keys, original[code.upper()]))

def group_text(fig, theme):
    """Return (artist, suggested ink) pairs without changing colors or opacity."""
    shades = {c.lower(): label_ink(c) for c in theme.c}
    suggestions = []
    for text in fig.findobj(Text):
        if not text.get_text() or not mpl.colors.is_color_like(text.get_color()):
            continue
        key = mpl.colors.to_hex(text.get_color())
        if key in shades and text.get_fontsize() < 14 and shades[key].lower() != key:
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

def style(name=PREFERRED_PALETTES[0], *, neural_maps=False, theme_scales=False):
    """Select categories independently. theme_scales applies only to non-neural plots."""
    name = _PALETTE_ALIASES.get(str(name).upper(), name)
    colors = {
        "contrast": ("#4575b4","#d73027","#555555","#1b9587","#c47e0b","#8856a7"),
        "soft": ("#606798","#b83c72","#318980","#9165ab","#c38346","#495673"),
        "neuro": ("#0072b2","#d55e00","#009e73","#925b90","#8c6108","#568696"),
    }
    option = None
    if name not in colors:
        catalog = palettes()
        if Path(__file__).with_name("bio_palettes.json").is_file():
            catalog.update(bio_palettes())
        for code, item in catalog.items():
            if str(name).upper() == code or name == item["name"]:
                name, option = code, item
                colors[code] = tuple(item["colors"])
                break
        else:
            raise ValueError("Choose D (contrast), H (soft), A (neuro), P1–P6 or B1–B12. "
                             "For N/G brain gradients use neuro_cmap(code).")
    neural = neural_maps or name == "neuro"
    if neural:
        # G03 leads general surface previews. G04 is monotone for intensity.
        seq = (_neural_display_map(mpl.colormaps["Blues"]) if name == "neuro"
               else neuro_cmap(PREFERRED_NEURO[1]))
        div = _neural_display_map(mpl.colormaps["RdBu_r"])
        custom_seq = True
    elif theme_scales:
        ramp = option["seq"] if option else ("BuPu" if name=="soft" else "Blues")
        custom_seq = isinstance(ramp, list)
        seq = (LinearSegmentedColormap.from_list(name+"_intensity",ramp,257)
               if custom_seq else mpl.colormaps[ramp])
        stops = (["#484878","#b4c0e4","#fafafa","#f0c0cc","#a13d69"] if name=="soft"
                 else ["#235896","#abc6e2","#fafafa","#f4b9a4","#bc2523"])
        div = LinearSegmentedColormap.from_list(name+"_signed", option["div"] if option else stops, 257)
    else:
        custom_seq = True
        seq = _gradient(PREFERRED_CONTINUOUS["seq"][0], "seq").with_extremes(bad="#BFBFBF")
        div = _gradient(PREFERRED_CONTINUOUS["div"][0], "div").with_extremes(bad="#BFBFBF")
    t = Theme(name, colors[name], div, seq)
    # Keep implicit scalar layers in sync when switching back to a neural map.
    default_map = seq.name
    if custom_seq:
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
        "axes.axisbelow":True,"axes.prop_cycle":cycler(color=t.c),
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
    other = c[3] if theme.name in ("B7", "B11") else c[2]
    return ref, main, [other]+[v for v in c[2:] if v!=other]

def group_styles(theme, groups, *, reference=None, focus=None, color_map=None):
    """Resolve group names once for a study, then look up by original label.

    Pass one explicit reference and/or a focus label or sequence. Omitted
    roles stay unassigned when either keyword is supplied. Use focus=[] to
    suppress inference for peer categories. No outcomes or row order are used.
    For new comparisons, use the cooler swatch for the reference and the
    warmer one for the focus. A complete project color_map has priority.
    Map every group to a distinct, exact theme swatch. Restore opacity and
    individual layer styles separately. For known designs pass both roles.
    Unrecognized pairs become peers, so check the returned roles before plotting.
    """
    if isinstance(groups,str):
        raise ValueError("Supply a sequence of unique group labels")
    names=list(groups)
    if not 1<=len(names)<=len(theme.c):
        raise ValueError("Use one to six groups per key, or facet larger sets")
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
        for i,s in enumerate(ordered):
            add(s,"other",theme.c[i],theme.markers[i],("-","--","-.",":")[i%4],theme.lw)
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
    for i,s in enumerate(active):
        add(s,"focus",focus_colors[i],("s","^","D","v","P","o")[i],"-",theme.lw*1.22)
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

def _review(fig):
    """Check tagged panel IDs and structural titles. Return a partial review list.

    Axis names, ticks, colorbar labels and panel letters require a separate check.
    Title errors leave the original text in place for manual relocation.
    """
    typography(fig)
    fig.canvas.draw()
    panels=[a.get_text() for a in fig.texts if (a.get_gid() or "").startswith("clean-panel-")]
    if len(set(panels))!=len(panels):
        raise ValueError("Duplicated panel identifier")
    title=getattr(fig,"_suptitle",None)
    if title is not None and title.get_visible() and title.get_text().strip():
        raise ValueError(
            "Keep all data and decoding text from the figure title verbatim near "
            "the relevant marks. Move only a redundant heading off the canvas "
            "before clearing the title."
        )
    review=[a.get_text() for a in fig.texts if a.get_visible() and a.get_text().strip()
            and not (a.get_gid() or "").startswith("clean-panel-")]
    for key in fig.legends:
        review.extend(a.get_text() for a in [key.get_title(), *key.get_texts()] if a.get_visible() and a.get_text().strip())
    for ax in _axes(fig):
        titles=[ax.get_title(loc=loc).strip() for loc in ("left","center","right")]
        if any(titles):
            if getattr(ax,"_colorbar",None) is None:
                raise ValueError(
                    "Preserve conditions, variables, times, electrodes, units and statistics "
                    "from axes titles verbatim on the plot with text() or annotate(). "
                    "Remove only redundant panel names after checking the labels."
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


def auto_layout(fig, *, width_mm=None, min_pt=None, grow=False, strict=True):
    """Fit a final static figure, with an optional type floor and height growth."""
    _review(fig)
    return _layout.arrange(fig, width_mm=width_mm, min_pt=min_pt, grow=grow, strict=strict)


def check(fig, *, strict=False, width_mm=None, min_pt=None):
    """Retain the legacy label list and also check the rendered geometry."""
    review = _review(fig)
    report = _layout._measure(fig, width_mm=width_mm, min_pt=min_pt)[0]
    _layout.notify(report, strict)
    return review


def export(fig, base, caption, *, dpi=450, svg=True, layout="auto",
           width_mm=None, min_pt=None, grow=False):
    """Write PNG, PDF, editable-text SVG and a UTF-8 caption. Supply source code separately."""
    base=Path(base)
    if not isinstance(caption,str) or not caption.strip():
        raise ValueError("Supply a separate caption")
    if base.suffix.lower() in {".png",".pdf",".svg",".md"}:
        base=base.with_suffix("")
    if layout == "auto":
        report=auto_layout(fig, width_mm=width_mm, min_pt=min_pt, grow=grow)
        _layout.notify(report, True)
        review=_review(fig)
    elif layout == "check":
        if width_mm is not None or grow:
            raise ValueError("Use automatic layout to change the requested dimensions.")
        review=check(fig, strict=True, min_pt=min_pt)
    else:
        raise ValueError("Choose layout='auto' or 'check'.")
    base.parent.mkdir(parents=True,exist_ok=True)
    with mpl.rc_context({"svg.fonttype":"none", "svg.image_inline":True}):
        for ext in ("png","pdf")+(("svg",) if svg else ()):
            fig.savefig(str(base)+"."+ext, format=ext, dpi=dpi, facecolor="auto", edgecolor="auto", transparent=False)
    Path(str(base)+".md").write_text(caption.strip()+"\n",encoding="utf-8")
    return review
