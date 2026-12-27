# Clean Research Figures

[中文](../README.md) · [Quick start](#use-the-skill-in-codex) · [Example gallery](examples.md) · [Skill instructions in Chinese](../skills/clean-research-figures/SKILL.md)

Create multi-panel figures for statistics, EEG and neuroimaging with Codex or Python. Keep group colors consistent across panels, retain in-plot labels and write a separate figure caption.

<img src="study_D.png" width="650" alt="Four panels showing follow-up curves, individual changes, Pz event-related potentials and a forest plot of group differences">

Simulated follow-up study with 48 participants per group. [Code](../examples/study.py) · [PDF](study_D.pdf) · [SVG](study_D.svg) · [Caption](study_D.md)

<details>
<summary>EEG scalp maps · Simulated P3 (300–500 ms)</summary>

![Simulated P3 scalp maps with Pz circled and a shared color scale](eeg_topomap.png)

[Reproduce](examples.md#脑电地形图-eeg-scalp-maps) · [Code](../examples/eeg_topomap.py) · [PDF](eeg_topomap.pdf) · [SVG](eeg_topomap.svg) · [Caption](eeg_topomap.md)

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
A is the control and B is the intervention. Use palette D.
Use each person's week 0 score as their baseline.
Plot mean change by week on the left and individual week 12 changes on the right.
Check for missing baselines and visits. Show sample sizes by week.
Include an English caption and reproducible code.
```

## Reproduce the figure in Python

Use Python 3.10 or later. The script generates its own data and runs independently of Codex.

```bash
git clone https://github.com/LeiGuo0812/clean-research-figures.git
cd clean-research-figures
python -m pip install -r requirements.txt
python examples/study.py
```

The script writes four `study_D` files to `outputs/` (450 dpi PNG, PDF with embedded fonts, SVG with editable text and a Markdown caption). Run `python examples/study.py --palette H` to try palette H.

## Choose a palette

| Task | Default | Preview |
| --- | --- | --- |
| [Group comparisons](../skills/clean-research-figures/references/implementation.md#首选色板与研究角色) | D → H → B2 → B5 → B7 → B11 | [Six palettes](palettes.png) |
| [Continuous data](../skills/clean-research-figures/references/continuous.md) | S01 for magnitude, V01 for contrasts and ratios, C01 for cycles, X04 for 3×3 bins | [13 selections](continuous_palettes.png) |
| [Continuous brain maps](../skills/clean-research-figures/references/neuro.md#脑图色阶) | G03 for previews, G04 for intensity, zero-centered blue–white–red for differences | [Surface maps](brain_maps.png) |
| [Regions and networks](../skills/clean-research-figures/references/atlas.md) | Preserve atlas colors. For custom maps, choose a K palette that separates neighbors. | [Five palettes](neuro_categories.png) |

- **For new figures**, identify both roles from the study design. Use the warmer swatch for intervention and the cooler one for control.
- **For revisions**, preserve approved mappings, colors and opacity unless a change is authorized. [Document any approved changes](../skills/clean-research-figures/references/implementation.md#配色变更记录). Keep keys, numbers, statistical annotations and units on the figure.

[Annotations and captions](../skills/clean-research-figures/references/legend.md) · [Typography and export](../skills/clean-research-figures/references/implementation.md#字体与字号) · [EEG and time–frequency plots](../skills/clean-research-figures/references/neuro.md#eegerp-与时频) · [Python usage](../skills/clean-research-figures/references/implementation.md#python) · [Credits](../README.md#来源与致谢)
