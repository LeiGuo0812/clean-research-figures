# Clean Research Figures

[中文说明](../README.md) · [Skill](../skills/clean-research-figures/SKILL.md) · [Python helper](../skills/clean-research-figures/scripts/cleanfig.py)

Create multi-panel research figures with stable group colors, informative in-plot annotations and a separate figure caption. Use the skill with Codex or run the Python examples directly. The example measurements are simulated. Brain maps use published templates, atlas labels and color tables. Keep in-plot keys with the data. Write the figure caption separately, using inline panel references without subheadings.

![Weekly changes, individual distributions, an evoked potential and a forest plot of mean differences](study_D.png)

[Source](../examples/study.py) · [PDF](study_D.pdf) · [Caption](study_D.md)

## Install in Codex

Ask Codex to install the skill with this prompt.

```text
Use $skill-installer to install https://github.com/LeiGuo0812/clean-research-figures/tree/main/skills/clean-research-figures.
```

For manual installation, copy the entire `skills/clean-research-figures` directory into `.agents/skills/` in a project or `~/.agents/skills/` for your account. See [Codex skill discovery](https://developers.openai.com/codex/skills/). The skill instructions are in Chinese. You can request figures and captions in English.

```text
Use $clean-research-figures to draw changes from baseline in my visits table.
A is the control and B is the intervention. Plot week 12 minus week 0 for each participant. Use palette H and show group sizes.
Preserve the original time windows and units. Write a separate English caption,
export PNG, PDF and SVG, and include the plotting code.
```

## Reproduce the examples

Use Python 3.10 or later in an activated environment. The four scripts below need only Matplotlib and NumPy. They run headlessly and generate their own inputs.

```bash
git clone https://github.com/LeiGuo0812/clean-research-figures.git
cd clean-research-figures
python -m pip install -r requirements.txt
python examples/study.py --palette D
python examples/palettes.py
python examples/connectivity.py
python examples/continuous.py
python -m unittest discover -s tests -v
```

Each script writes a 450 dpi PNG, a PDF, an editable-text SVG and a Markdown caption to `outputs/`. Use `--out` to set the destination. The study illustrates pointwise normal-approximation intervals. For real data, use the estimands and interval methods specified for your design.

## Keep the same group mapping across panels

![Six palettes applied to identical observations](palettes.png)

The defaults are **D → H → B2 → B5 → B7 → B11**. Keep a study-wide mapping for each grouping variable. When comparing palettes, keep the same data, labels, layout and axis ranges across versions. The intervention or focus uses the warmer of the two original swatches with squares and a solid line. The control or reference uses the cooler swatch with circles and a dashed line. Define roles from the study design, independently of the estimated effects. When the design identifies both roles, pass both explicitly. For peer categories or anonymous A/B codes without supporting information, use `focus=[]`. The theme alone cannot identify groups. Automatic matching recognizes only specific pairs. For example, `Intervention` and `Sham` would both return `other` without an explicit mapping.

```python
import cleanfig as cf

theme = cf.style("D")
styles = cf.group_styles(theme, ["A", "B"], reference="A", focus="B")
trial = cf.group_styles(theme, ["Intervention", "Sham"],
                        reference="Sham", focus="Intervention")
assert trial["Intervention"].role == "focus"
assert trial["Sham"].role == "reference"
```

[Role assignments across 21 palettes](role_assignments.csv) · [Comparison code](../examples/palettes.py) · [PDF](palettes.pdf) · [Caption](palettes.md) · [Palette sources and usage](../skills/clean-research-figures/references/implementation.md)

Roles only assign existing colors. Preserve hue, lightness, saturation and existing opacity unless the user explicitly authorizes a change. For every authorized change, report the before and after HEX and alpha values and identify the affected groups, panels, layers and files outside the figure. All six preferred palettes use the first swatch for the control and the second for the intervention. If only one role is supplied, the other member of a pair uses the remaining swatch with a dash-dot line and retains the role `other`. For multiple focus groups, normalized group names determine which gets the main color, independently of the order of the `focus` list.

`color_map` binds a distinct theme swatch to every group. For repeated colors or colors outside the theme, reuse the project's own mapping. Restore each layer's opacity, label colors, fills and strokes separately. Only for the original EEG comparison (task 00), `cf.blind_eeg_colors("D")` and `cf.blind_eeg_colors("H")` expose band opacity as `alpha` (0.23 and 0.61 respectively). The waveform lines remain opaque.

## Separate categories from numeric scales

For ordinary continuous data, 25 of 46 palettes have lighter shadows, including S03, S06, S08, S13, C05, X04 and X06 in the preferred set. Their original anchors remain in the provenance metadata.


Ordinary plots use S01 for intensities (alternatives S03, S06, S08, S13), V01 for contrasts and ratios (V08, V12) and C01 for cycles (C05). The bivariate helper matches the supplied bin edges to X04 (3×3), X06 (4×4) or X05 (5×5). The categorical theme remains independent. To reproduce the theme’s original gradients, use `cf.style("H", theme_scales=True)`.

![Sequential, diverging, cyclic and bivariate maps using synthetic data](continuous.png)

[Example](../examples/continuous.py) · [PDF](continuous.pdf) · [Caption](continuous.md) · [Selected palettes](continuous_palettes.png) · [Comparison atlas with paper links](continuous_atlas.pdf)

`cf.style()` sets S01 for ordinary scalar artists. Choose a transformation explicitly for contrasts, raw ratios and periodic variables. For example, `cf.continuous_scale("ratio", limits=(0.25, 4))` places 0.5 and 2 at equal distances from 1. Pass the resulting dictionary to the plotting function with `**scale`.

Use `cf.continuous_palettes(preferred_only=True)` for the 13 preferred maps. The [full catalogue](../skills/clean-research-figures/scripts/continuous_palettes.json) includes 17 sequential, 14 diverging, 9 cyclic and 6 bivariate palettes. Of these, 34 are approximations sampled from published images. Append `_r` to reverse the colors while keeping the data and reference fixed. See the [usage examples](../skills/clean-research-figures/references/continuous.md).

![Six simulated traces and their Pearson correlations](connectivity.png)

The example preserves theme A. Each region ID maps to a module with a fixed color. The matrix uses a separate common correlation scale from −1 to 1, with near-white at zero. The simulated traces illustrate the display and carry no anatomical inference.

[Source](../examples/connectivity.py) · [PDF](connectivity.pdf) · [Caption](connectivity.md)

## Categorical brain maps

For new maps with a free choice of colors, select K01, K17, K19, K20 or K44 according to the number of categories and how well neighboring regions can be distinguished. Preserve existing study mappings. The five palettes are listed by ID. The numbered strips show the reviewed Yeo 7 assignments. The lower strips show all 41 source swatches.

![Five palettes on the same left hemisphere, with original swatches](neuro_categories.png)

Use `cf.neuro_categories("Yeo7", palette="K44")` for the seven fixed assignments, or `cf.neuro_group_colors("K20", ["M1", "M2", "M3"])` to bind custom categories in a stable study-wide order. K20 has six colors. The gray mask at Limbic (5*) indicates an unassigned network. A full K20 lookup raises an error by default. To reproduce the preview, query the other six networks and mask Limbic separately. For seven distinct colors, choose one of the other four palettes. With K20 and `cycle=True`, Limbic reuses the first color and the other six assignments stay fixed. K44 retains 12 sampled RGB values with unknown original layer opacity.

[Source values and provenance](../skills/clean-research-figures/scripts/neuro_category_palettes.json) · [Example](../examples/neuro_categories.py) · [PDF](neuro_categories.pdf) · [SVG](neuro_categories.svg) · [Caption](neuro_categories.md)

To reproduce the comparison, install `nilearn` and `numba`, then supply the left hemisphere annotation from the [Yeo 2011 FreeSurfer release](https://www.freesurfer.net/fswiki/CorticalParcellation_Yeo2011). Run from the repository root with the path to your local file.

```bash
python examples/neuro_categories.py --annot fsaverage5/label/lh.Yeo2011_7Networks_N1000.annot --out outputs
```

### Reuse swatches for large parcellations

Use `cf.neuro_categories("Schaefer100_7", palette="K44", cycle=True)` for a built-in atlas or `cf.neuro_group_colors("K44", full_ids, cycle=True)` for an external ordered list of valid parcel IDs. Bind the full list once before selecting views or hemispheres. DK34 retains the reviewed parcel order. For built-in atlases other than Yeo7, choosing a K palette requires `cycle=True` even if there are enough colors. Repetition starts only when the palette runs out. Omit both arguments for original atlas colors. Draw boundaries from parcel IDs and provide a label key because repeated colors can span different networks.

![Five palettes on the left lateral surface for three atlas resolutions](neuro_parcels.png)

[Label table](neuro_parcels.csv) · [PDF](neuro_parcels.pdf) · [SVG](neuro_parcels.svg) · [Caption](neuro_parcels.md) · [Example](../examples/neuro_parcels.py)

Place fsaverage5 `lh.aparc.annot` and both hemispheres of the [Schaefer 100 and 400 annotations in 7-network order](https://github.com/ThomasYeoLab/CBIG/tree/10858c07f8c7de85343be5d8b5ab3fac05efaf61/stable_projects/brain_parcellation/Schaefer2018_LocalGlobal/Parcellations/FreeSurfer5.3/fsaverage5/label) in one directory. Run `python examples/neuro_parcels.py --labels path/to/labels --out outputs` with the dependencies above. The Schaefer counts include both hemispheres. The 400-parcel example reads external labels.

### Original atlas colors

Use `cf.neuro_categories("Yeo7", ["Visual", "Control", "Default"])` for an exact atlas label lookup. The [nine reference tables](../skills/clean-research-figures/references/atlas.md) include 349 labels. [Color key](atlas_colors.svg) · [Source table](atlas_colors.csv) · [Example](../examples/atlas_colors.py)

## Continuous brain maps

The default preview uses G03. For one-direction neural intensity choose G04 via `cf.style(neural_maps=True).seq`. Following the A layout alone leaves the chosen theme intact. Selecting the A or neuro color theme also selects its group colors and Blues_light. With `t = cf.style(neural_maps=True)`, specify `t.div` and a shared `cf.signed_norm` for signed neural fields. Standalone `cf.continuous_scale` calls for sequential and diverging data still default to S01 and V01 unless passed `theme=t`. Mask invalid inputs before lookup and keep missing values distinct from zero and background.

Use `cf.neuro_cmap("SBP")` for the [pySimpleBrainPlot default](https://github.com/LeiGuo0812/pySimpleBrainPlot/blob/15861f485be1ada76a7b2d79eb5cde6817ade7aa/pySimpleBrainPlot/plotBrain.py#L338-L349). The [source algorithm](https://github.com/LeiGuo0812/pySimpleBrainPlot/blob/15861f485be1ada76a7b2d79eb5cde6817ade7aa/pySimpleBrainPlot/plotBrain.py#L166-L194) samples 256 colors from 0.15 to 0.85 of `RdYlGn`, from red to pale yellow to green. SBP preserves those samples without further lightening. Use `SBP_r` to reverse the palette. If you pass the resulting map back to pySimpleBrainPlot, set `cmap_range=(0.0, 1.0)` to avoid a second crop. For the upstream constant-field convention, explicitly map equal valid values to 0.5 only when no fixed limits are supplied.

![Simulated left DK parcel measurements with the SBP scale](simplebrainplot.png)

[Example](../examples/simplebrainplot.py) · [PDF](simplebrainplot.pdf) · [SVG](simplebrainplot.svg) · [Values and fills](simplebrainplot.csv) · [Caption](simplebrainplot.md)

For the cortical surface example, install `nilearn` and `numba` and run `python examples/simplebrainplot.py --annot fsaverage5/label/lh.aparc.annot --out outputs`. The colormap itself only requires NumPy and Matplotlib.

The seven [N/G brain palette families](../skills/clean-research-figures/scripts/neuro_palettes.json) are N03, G01, G02, G03, G04, G07 and G08. Use `cf.neuro_cmap("G03_r")` or `cf.neuro_cmap("G03", reverse=True)` to reverse the gradient. Add `discrete=True` for discrete swatches. N10 is grouped with G03. Its original two colors remain available through `cf.neuro_cmap("N10")` and `cf.neuro_palettes(include_variants=True)["N10"]`. Reversing a signed G08 contrast swaps yellow and purple while keeping zero white with `cf.signed_norm`.

N/G continuous neural maps lighten dark tones below CIELAB L* 52 before surface shading. G03, N10, the white reference on G08 and the discrete swatches retain their colors. To reproduce a continuous N/G map in another language, export its 4096 display samples with `cf.neuro_cmap`. The JSON anchors document the original swatches.

![Seven gradients on the same simulated left cortical surface](brain_maps.png)

The optional [surface example](../examples/brain_maps.py) uses Nilearn’s fsaverage5 surface, with all seven panels scaled from 0 to 1. White on G08 corresponds to 0.5 in this illustration. Install Nilearn with `python -m pip install nilearn` and run `python examples/brain_maps.py` for a 225 dpi PNG, a [PDF](brain_maps.pdf), an [SVG](brain_maps.svg) and a [caption](brain_maps.md). Add `--reverse` for a separate set of previews with reversed colors.

## Check the exported figure

- Retain all in-plot labels and keys, including units, electrodes, time windows and statistics. Ordinary axes titles and a visible figure title block export. First place any data-bearing text verbatim beside its marks with `text` or `annotate`, then clear the redundant headings. Axis labels and colorbar titles remain in place.
- Use bold uppercase panel letters. Use opaque black for black labels on white in new figures. Check regular and bold Arial and Microsoft YaHei, and disclose font substitutions. Apply the 1.1 size factor to key labels once from the unscaled baseline. Check table headers, manual labels and all 3D axes separately.
- Duplicate detection covers identifiers marked by `cf.panel`. Review axis labels, ticks, colorbar units and panel letters separately from the partial list returned by `cf.export`. Check embedded fonts in PDF and editable text nodes in SVG. The viewing machine needs matching fonts. Dense images and surface layers may be embedded rasters. Supply reproducible code alongside the exported files.
- See the [paired, forest and correlation examples](../skills/clean-research-figures/references/neuro.md#配对图与森林图及相关图) and [in-plot labels for survival and other figures](../skills/clean-research-figures/references/legend.md#图内图例与读图标注).

See the [source acknowledgments](../README.md#来源与致谢) for design references and third-party palette information.
