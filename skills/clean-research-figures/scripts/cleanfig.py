"""Minimal data figures with separate legends. Matplotlib >=3.7, NumPy.
Use inside mpl.rc_context() to isolate typography and color changes.
"""
from pathlib import Path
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

PREFERRED_PALETTES = ("D", "H", "B2", "B5", "B7", "B11")
_PALETTE_ALIASES = {"D": "contrast", "H": "soft"}

def palettes():
    """Return the optional paper-inspired families, indexed by P1–P6."""
    return json.loads(Path(__file__).with_name("palettes.json").read_text(encoding="utf-8"))

def bio_palettes():
    """The B1–B12 categorical families and their corresponding continuous scales."""
    return json.loads(Path(__file__).with_name("bio_palettes.json").read_text(encoding="utf-8"))

def neuro_palettes(*, include_variants=False):
    """One entry per recommended family. Include original variants for replication."""
    catalog = json.loads(Path(__file__).with_name("neuro_palettes.json").read_text(encoding="utf-8"))
    if include_variants:
        for record in list(catalog.values()):
            catalog.update(record.get("variants", {}))
    return catalog

def neuro_cmap(code, *, discrete=False, reverse=False):
    """Return a gradient or its discrete anchors, optionally in reverse order.

    Either reverse=True or a trailing _r selects the reverse direction.
    N10 retains its historical two colors. G03_r reverses the five-stop G03.
    Use signed_norm for signed contrasts with G08. Limits and roles stay fixed.
    """
    catalog = neuro_palettes(include_variants=True)
    key = str(code).strip().upper()
    if key.endswith("_R"):
        key, reverse = key[:-2], True
    if key not in catalog:
        raise ValueError("Choose a brain palette from " + ", ".join(catalog))
    colors = catalog[key]["colors"]
    if discrete:
        cmap = ListedColormap(colors, name=key + "_discrete")
    else:
        # Round once before reversing so all 4096 entries mirror exactly.
        rgb = mpl.colors.to_rgba_array(colors)[:, :3] * 255
        stops = np.arange(len(colors))
        x = np.linspace(0, len(colors) - 1, 4096)
        lut = np.column_stack([np.interp(x, stops, channel) for channel in rgb.T])
        cmap = ListedColormap(np.rint(lut) / 255, name=key)
    return cmap.reversed() if reverse else cmap

def label_ink(color, minimum=4.5):
    """Use a darker shade for small category text on white, retaining the mark's hue."""
    rgb = np.array(mpl.colors.to_rgb(color))
    for scale in np.linspace(1,0,201):
        v = np.round(scale*rgb*255)/255
        linear = np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
        if 1.05/(.05+linear @ [.2126,.7152,.0722]) >= minimum:
            return mpl.colors.to_hex(v)
    return "#000000"

def group_text(fig, theme):
    """Darken only small, color-coded text. Keep original category colors on data marks."""
    shades = {c.lower(): label_ink(c) for c in theme.c}
    for text in fig.findobj(Text):
        if not text.get_text() or not mpl.colors.is_color_like(text.get_color()):
            continue
        key = mpl.colors.to_hex(text.get_color())
        if key in shades and text.get_fontsize()<14:
            text.set_color(shades[key])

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

def style(name=PREFERRED_PALETTES[0], *, neural_maps=False):
    """Select a raw palette. Bind comparisons with group_styles, never by plot order."""
    name = _PALETTE_ALIASES.get(str(name).upper(), name)
    colors = {
        "contrast": ("#4575b4","#d73027","#555555","#1b9587","#b07812","#8856a7"),
        "soft": ("#606798","#b83c72","#318980","#9165ab","#ac702b","#495673"),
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
            raise ValueError("Choose D (contrast), H (soft), neuro, P1–P6 or B1–B12. "
                             "For N/G brain gradients use neuro_cmap(code).")
    div = mpl.colormaps["RdBu_r"]
    if not neural_maps and name != "neuro":
        stops = (["#484878","#b4c0e4","#fafafa","#f0c0cc","#a13d69"] if name=="soft"
                 else ["#235896","#abc6e2","#fafafa","#f4b9a4","#bc2523"])
        div = LinearSegmentedColormap.from_list(name+"_signed", option["div"] if option else stops, 257)
    ramp = option["seq"] if option else ("BuPu" if name=="soft" else "Blues")
    seq = (LinearSegmentedColormap.from_list(name+"_intensity",ramp,257)
           if isinstance(ramp,list) else mpl.colormaps[ramp])
    t = Theme(name, colors[name], div, seq)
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
        """Thin darker rim for bright lines on white, including legend handles."""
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

def _role_colors(theme):
    # Preserve the source categorical table. Only the reference teal in B2
    # needs darkening to retain its blue-green / vermilion pairing.
    c = theme.c
    ref, main, other = {
        "B2": ("#006656",c[1],c[2]),
        "B5": (c[0],c[1],c[2]),
        "B7": (c[1],c[0],c[3]),
        "B11": (c[0],c[1],c[3]),
    }.get(theme.name,(c[0],c[1],c[2]))
    return ref, main, [other]+[v for v in c[2:] if v!=other]

def group_styles(theme, groups, *, reference=None, focus=None):
    """Resolve group names once for a study, then look up by original label.

    Pass one explicit reference and/or a focus label or sequence. Omitted
    roles stay unassigned when either keyword is supplied. Use focus=[] to
    suppress inference for peer categories. No outcomes or row order are used.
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
    def add(name,role,color,marker,ls,lw):
        result[name]=GroupStyle(role,color,label_ink(color,3.2),label_ink(color),
                                marker,ls,lw)
    if reference is None and not active:
        for i,s in enumerate(ordered):
            add(s,"other",theme.c[i],theme.markers[i],("-","--","-.",":")[i%4],theme.lw)
        return {n:result[n] for n in names}
    if len(active)==len(names):
        raise ValueError("Select a subset to emphasize, or use focus=[] for peers")
    base,main,pool=_role_colors(theme)
    bright=[main]
    for _ in active[1:]:
        extra=max(pool,key=lightness)
        bright.append(extra)
        pool.remove(extra)
    if reference is not None:
        # With several focus groups or a custom theme, dim only the
        # reference when necessary. A 15 L* spacing is a design preference.
        if active:
            ceiling=min(lightness(c) for c in bright)-15
            rgb=np.asarray(mpl.colors.to_rgb(base))
            for scale in np.linspace(1,0,201):
                if lightness(base)<=ceiling:
                    break
                base=mpl.colors.to_hex(rgb*scale)
        add(reference,"reference",base,"o","--",theme.lw)
    for i,s in enumerate(active):
        add(s,"focus",bright[i],("s","^","D","v","P","o")[i],"-",theme.lw*1.22)
    if not active:
        pool.insert(0,main)
    if reference is None:
        pool.append(base)
    used={v.marker for v in result.values()}
    marks=[v for v in theme.markers if v not in used]
    for i,s in enumerate(rest):
        add(s,"other",pool[i],marks[i],("-.",":")[i%2],theme.lw*.9)
    return {n:result[n] for n in names}

def signed_norm(*fields, limit=None):
    """Share a zero-centred symmetric range only between comparable fields."""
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
    return TwoSlopeNorm(vmin=-float(limit),vcenter=0,vmax=float(limit))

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
    text.set_fontsize(text._cleanfig_base_pt * 1.1)
    text.set_fontweight("bold")
    return text

def typography(fig):
    """Finalize axis, tick, legend and color-scale type after custom labels are set."""
    black = "#000000"
    for ax in _axes(fig):
        if not ax.axison or not ax.get_visible():
            continue
        for spine in ax.spines.values():
            spine.set_edgecolor(black)
        ax.tick_params(which="both", color=black)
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
    # Neutral text uses solid black. Preserve colored data keys, white reverse
    # type and the intentionally lighter non-text marks (CI bands, grids).
    for text in fig.findobj(Text):
        color = text.get_color()
        if not mpl.colors.is_color_like(color):
            continue
        r, g, b, alpha = mpl.colors.to_rgba(color)
        neutral = (max(r,g,b)-min(r,g,b) < .035 or
                   mpl.colors.to_hex(color) in ("#596570", "#222936", "#142332"))
        if alpha and max(r,g,b) < .99 and neutral:
            text.set_color(black)
            if text.get_alpha() is not None:
                text.set_alpha(1)
    return fig

def check(fig):
    """Check structural titles. Preserve annotations, including data tables, scales and keys."""
    typography(fig)
    fig.canvas.draw()
    panels=[a.get_text() for a in fig.texts if (a.get_gid() or "").startswith("clean-panel-")]
    if len(set(panels))!=len(panels):
        raise ValueError("Duplicated panel identifier")
    title=getattr(fig,"_suptitle",None)
    if title is not None and title.get_visible() and title.get_text().strip():
        raise ValueError("Move the figure title outside the data canvas")
    review=[a.get_text() for a in fig.texts if a.get_visible() and a.get_text().strip()
            and not (a.get_gid() or "").startswith("clean-panel-")]
    for key in fig.legends:
        review.extend(a.get_text() for a in [key.get_title(), *key.get_texts()] if a.get_visible() and a.get_text().strip())
    for ax in _axes(fig):
        titles=[ax.get_title(loc=loc).strip() for loc in ("left","center","right")]
        if any(titles):
            if getattr(ax,"_colorbar",None) is None:
                raise ValueError("Place panel names in the external legend, not the axes title")
            review.extend(s for s in titles if s)
        review.extend(a.get_text() for a in ax.texts if a.get_visible() and a.get_text().strip())
        key=ax.get_legend()
        if key is not None:
            review.extend(a.get_text() for a in [key.get_title(), *key.get_texts()] if a.get_visible() and a.get_text().strip())
    # Artist annotations can be essential data (e.g. a confusion matrix).
    # Return them explicitly for content review instead of deleting by regex.
    return review

def export(fig, base, caption, *, dpi=450, svg=False):
    """Write a fixed-size PNG, PDF, optional SVG and a separate UTF-8 caption."""
    base=Path(base)
    if not isinstance(caption,str) or not caption.strip():
        raise ValueError("Supply a separate caption")
    if base.suffix.lower() in {".png",".pdf",".svg",".md"}:
        base=base.with_suffix("")
    review=check(fig)
    base.parent.mkdir(parents=True,exist_ok=True)
    for ext in ("png","pdf")+(("svg",) if svg else ()):
        fig.savefig(str(base)+"."+ext, format=ext, dpi=dpi, facecolor="white",transparent=False)
    Path(str(base)+".md").write_text(caption.strip()+"\n",encoding="utf-8")
    return review
