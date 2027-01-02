# Clean Research Figures

[中文](../README.md) · [Quick start](#use-the-skill-in-codex) · [Download the skill](https://github.com/LeiGuo0812/clean-research-figures/releases/latest) · [Layout](#fit-a-figure-to-print-width) · [23 templates](templates.md) · [Full gallery](examples.md) · [Skill instructions in Chinese](../skills/clean-research-figures/SKILL.md)

Create multi-panel figures for statistics, EEG and neuroimaging with Codex or Python. Fit panels to print width, check type size and catch overlaps and clipping. Keep group colors and annotations intact and supply a separate caption.

<img src="study_D.png" width="650" alt="Four panels showing follow-up curves, individual changes, Pz event-related potentials and a forest plot of group differences">

[Simulation code](../skills/clean-research-figures/templates/study.py) · [PDF](study_D.pdf) · [Two-column SVG](study_D.svg) · [Single-column SVG](study_D_85mm.svg) · [Caption](study_D.md)

<details>
<summary>EEG scalp maps · Simulated P3 (300–500 ms)</summary>

![Simulated P3 scalp maps with the Pz label directly above a dark red dot with a white rim and a shared color scale](eeg_topomap.png)

A dark red dot with a white rim marks Pz by default. Use `--highlight Pz Fz Cz` to label all three sensors directly above their locations. Each panel reports the first sensor’s value in the lower right.

[Reproduce](examples.md#脑电地形图-eeg-scalp-maps) · [Code](../skills/clean-research-figures/templates/eeg_topomap.py) · [PDF](eeg_topomap.pdf) · [SVG](eeg_topomap.svg) · [Caption](eeg_topomap.md)

</details>

## Use the skill in Codex

**Install** by sending this instruction to Codex.

```text
Use $skill-installer to install the following skill.
https://github.com/LeiGuo0812/clean-research-figures/tree/main/skills/clean-research-figures
```

For manual installation, copy the entire [skill directory](../skills/clean-research-figures) into a project's `.agents/skills/` or your personal `~/.agents/skills/`. Restart Codex if the skill does not appear.

**Draw a figure** by adapting the file name, groups and visits in this example.

```text
Use $clean-research-figures with visits.csv (id, arm, week, score).
A is the control and B is the intervention. Use the default palette D.
Use each person's week 0 score as their baseline.
Plot mean change by week on the left and individual week 12 changes on the right.
Fit the figure to 180 mm. Check type size, legend placement and clipping.
Check for missing baselines and visits. Show sample sizes by week.
Include an English caption and reproducible code.
```

## Built-in templates

The installed skill includes [23 previews and runnable examples](templates.md). Pick a layout by the study design and check units, group assignments, denominators and intervals before adapting it. Keep the established mapping for existing figures. From the repository root, run

```bash
python skills/clean-research-figures/scripts/render_template.py
python skills/clean-research-figures/scripts/render_template.py mixed --info
python skills/clean-research-figures/scripts/render_template.py mixed --out outputs
python skills/clean-research-figures/scripts/render_template.py asymmetric --out outputs
```

From the installed skill directory, omit `skills/clean-research-figures/`. The catalog and `--info` use the Python standard library. The gallery identifies optional dependencies. To inspect the exported PDF, install `pymupdf>=1.24.3` and run `python skills/clean-research-figures/scripts/audit_output.py outputs/mixed.pdf` from the repository root. Inspect the status and actual rendering, including labels, embedded images and caption references. Use `--min-pt` only when a size floor is specified.

Separate panels with whitespace, aligned edges and uppercase labels. Omit decorative rules and panel frames, including during page assembly. Retain axes, intervals, thresholds, table header rules and required image splice boundaries. Inspect any `panel-divider` flags in the [layout review](../skills/clean-research-figures/references/layout.md#面板分隔线复核) against the artwork before adjusting the source.

Apply the same layout rules to custom figures, including R, MATLAB and manually assembled panels. In Python, use `cf.auto_layout(fig, reflow=True)` to repack an existing figure at its current width. Add `grow=True` if the canvas may grow taller. A valid hand-built layout stays in place by default.

Distribution plots use solid group colors alongside all individual observations. Keep any existing half-violins. If only estimates and intervals are available, preserve those summaries. When marks flank both sides, the box spans at most 9% of the distance between group centres. The [eight-panel example](../skills/clean-research-figures/assets/asymmetric.png) uses `row_ratios=((1, 1, 1, 1), (1, 1), (3, 1))`. Choose the row lengths and ratios for your figure. Ratios refer to data axes after reserving space for text, side columns and color bars. If the requested plan cannot fit, the layout engine restores the original arrangement and reports the conflict. The [custom example](../examples/custom_layout.py) combines a distribution plot and a forest plot in a 3∶2 row above a full-width scatter plot.

## Labels and captions

Use standalone capital panel letters. Keep axes, units, conditions, color and line keys, group counts, estimates and individual test labels with the data. Move panel-wide notes to the matching caption, including sample totals, overall tests, interaction summaries, reference-line explanations and model scaling. Keep titles, methods and interpretation in that separate file as well. The assistant decides from context and retains uncertain labels without pausing export.

A single figure gets a matching `.md` file. For a multipage PDF, collect captions in one file in figure order. Compare each assembled page with its original before delivery. See the [booklet checks](../skills/clean-research-figures/references/legend.md#图册交付).

## Reproduce the figure in Python

Use Python 3.10 or later. The script generates its own data and runs independently of Codex.

```bash
git clone https://github.com/LeiGuo0812/clean-research-figures.git
cd clean-research-figures
python -m pip install -r requirements.txt
python examples/study.py
```

The script writes four `study_D` files to `outputs/` (450 dpi PNG, PDF with embedded fonts, SVG with editable text and a Markdown caption). Run `python examples/study.py --palette B7` to try palette B7.

## Fit a figure to print width

Scaling the [183 mm figure](study_D.svg) to 85 mm would shrink its smallest text from 7 pt to about 3.25 pt. This command [stacks the four panels in one column](study_D_85mm.svg) and retains the follow-up values, the P3 window and the confidence intervals beside the forest plot.

```bash
python examples/study.py --width-mm 85 --min-pt 7 --grow --out outputs/85mm
```

Reflow aligns panel letters by column and centres each letter on the top edge of its plot when clear. Horizontal and vertical gaps scale with print width, from 1.06 mm at 85 mm to 2.12 mm at 183 mm, bounded at 3–9 pt with a 5 pt outer margin. Forest plots measure the row labels and numerical columns and use the remaining width for the data axis.

The 7 pt minimum applies to this example. The `--grow` flag allows extra height. Check the available page height before submission, as this figure is about 239 mm tall.

- **Inspect** with `cf.layout_report(fig, width_mm=85)` to estimate the smallest text after scaling and check the current canvas for overlaps and clipping.
- **Export** with `cf.export`. By default it tries to resolve collisions within the original canvas. Unresolved text overlaps or overflow raise `cf.LayoutError` before any files are written. Inspect warnings about text touching lines or points visually.

For your own scripts, keep the full [`scripts/`](../skills/clean-research-figures/scripts/) directory from one revision. See [layout, label placement and error handling](../skills/clean-research-figures/references/layout.md) (in Chinese).

## Choose a palette

[All eight selections and Python usage](../skills/clean-research-figures/references/selection.md) · [All numerical scales](scale_catalog.svg) · [All ordinary category palettes](selected_palettes.svg)

| Task | Default | Preview |
| --- | --- | --- |
| [Two groups](../skills/clean-research-figures/references/implementation.md#首选色板与研究角色) | D → H → B2 → B5 → B7 → B11, then the 20 selected coloristr alternatives | [Six palettes](palettes.png) |
| [Three or more groups](../skills/clean-research-figures/references/implementation.md#可选配色) | Prefer coloristr. CR01 for 3–7, CR12 for 8–10, CR28 for 11–15 | [All 23 palettes](selected_palettes.svg) |
| [Continuous data](../skills/clean-research-figures/references/continuous.md) | S01 for magnitude, V01 for contrasts and ratios, C01 for cycles, X04 for 3×3 bins | [13 preferred scales](continuous_palettes.png) |
| [Continuous brain maps](../skills/clean-research-figures/references/neuro.md#脑图色阶) | G03 for previews, G04 for intensity, zero-centered RDBU for differences | [Surface maps](brain_maps.png) |
| [Regions and networks](../skills/clean-research-figures/references/atlas.md) | Keep native atlas colors. For custom maps, try the 11 CR palettes first, then K17 and B5. | [Yeo 7](neuro_categories.png) · [Parcels](neuro_parcels.png) |

- **For new figures**, identify both roles from the study design. Use the warmer swatch for intervention and the cooler one for control.
- **For revisions**, preserve approved mappings, colors and opacity unless a change is authorized. [Document any approved changes](../skills/clean-research-figures/references/implementation.md#配色变更记录). Keep keys, numbers, statistical annotations and units on the figure.

[Annotations and captions](../skills/clean-research-figures/references/legend.md) · [Typography and export](../skills/clean-research-figures/references/implementation.md#字体与字号) · [EEG and time–frequency plots](../skills/clean-research-figures/references/neuro.md#eegerp-与时频) · [Python usage](../skills/clean-research-figures/references/implementation.md#python) · [Credits](../README.md#来源与致谢)
