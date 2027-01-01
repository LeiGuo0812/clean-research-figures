# 示例图册 · Gallery

[中文首页](../README.md) · [22 个内置模板 / Installed templates](templates.md) · [English](README.en.md) · [Python 脚本 / Scripts](../examples/)

点击预览看原图。每幅图通过「独立图注」链接打开说明文件。统计观测和脑图数值为模拟数据，脑表面与分区来自公开模板和图谱。

Select a preview for the full image or open the separate caption file. Measurements are simulated. Brain surfaces and labels come from published templates and atlases.

## 配色总览 · Palette guides

[八类入选清单 / Selection rules](../skills/clean-research-figures/references/selection.md) · [全部数值色阶 / All numerical scales](scale_catalog.svg) · [生成脚本 / Script](../examples/scale_catalog.py)

普通图可用 23 套顺序色、24 套发散色、4 套周期色与 3 套双变量矩阵。脑图可用 17 套顺序色与 14 套发散色。下方的 13 套首选色阶和七套脑表面渐变展示其中一部分。

For custom categorical maps, coloristr takes priority in both the [23 ordinary palettes](selected_palettes.svg) and the [13 brain palettes](neuro_categories.png). The numerical guide covers 54 ordinary and 31 brain scales, with shared colors listed under each applicable use.

## 基础示例 · Base examples

在仓库根目录运行，文件默认写入 `outputs/`。可用 `--out` 指定目录。

Run from the repository root. Outputs go to `outputs/` unless you specify `--out`.

```bash
python -m pip install -r requirements.txt
python examples/study.py
python examples/palettes.py
python examples/continuous.py
python examples/scale_catalog.py
python examples/connectivity.py
python examples/atlas_colors.py
```

| 预览 · Preview | 图件与源码 · Files |
| --- | --- |
| <a href="study_D.png"><img src="study_D.png" width="320" alt="随访与脑电"></a> | **随访与脑电 · Longitudinal study and ERP**<br>[study.py](../skills/clean-research-figures/templates/study.py) · [PDF](study_D.pdf) · [SVG](study_D.svg) · [85 mm SVG](study_D_85mm.svg) · [独立图注 / Caption](study_D.md)<br>图 A 的末次均值保留一位小数，图 D 用未取整的均值计算差值。 |
| <a href="palettes.png"><img src="palettes.png" width="320" alt="六套双组首选配色"></a> | **双组首选配色 · Two-group comparisons**<br>[palettes.py](../examples/palettes.py) · [PDF](palettes.pdf) · [SVG](palettes.svg) · [独立图注 / Caption](palettes.md)<br>[23 套多分类原色 / Multiclass swatches · SVG](selected_palettes.svg) · [26 套双组映射 / Role assignments · CSV](role_assignments.csv) |
| <a href="continuous.png"><img src="continuous.png" width="320" alt="强度、差值、周期和双变量"></a> | **连续变量 · Continuous scales**<br>[continuous.py](../skills/clean-research-figures/templates/continuous.py) · [PDF](continuous.pdf) · [SVG](continuous.svg) · [独立图注 / Caption](continuous.md)<br>13 套首选 / Preferred scales · [PNG](continuous_palettes.png) · [SVG](continuous_palettes.svg)<br>[同图比较与文献 / Comparisons and sources · PDF](continuous_atlas.pdf) |
| <a href="connectivity.png"><img src="connectivity.png" width="320" alt="信号与相关矩阵"></a> | **脑信号与相关矩阵 · Signals and correlations**<br>[connectivity.py](../skills/clean-research-figures/templates/connectivity.py) · [PDF](connectivity.pdf) · [SVG](connectivity.svg) · [独立图注 / Caption](connectivity.md) |
| <a href="atlas_colors.png"><img src="atlas_colors.png" width="320" alt="九套标准图谱色表"></a> | **九套图谱原色 · Original atlas colors**<br>[atlas_colors.py](../examples/atlas_colors.py) · [PDF](atlas_colors.pdf) · [SVG](atlas_colors.svg) · [独立图注 / Caption](atlas_colors.md)<br>[349 个标签 / Atlas labels · CSV](atlas_colors.csv) |

双组默认 D，首选顺序为 D → H → B2 → B5 → B7 → B11，另有 20 套 coloristr 备选。D、H、B2 仅用于普通双组。多分类色表保留原始顺序，CSV 按组列出干预与对照所用的原色位，编号从 1 开始。

The six preferred pairs start with D, followed by 20 coloristr alternatives after B11. D, H and B2 are for two groups only. The multiclass sheet keeps all 23 palettes in their original order. The CSV gives the one-based swatch index for each group.

```bash
python examples/study.py --palette D
python examples/study.py --palette CR01
```

## 脑电地形图 (EEG scalp maps)

[![64 导联 P3 头皮地形图，标准刺激、目标刺激及配对差值共用色标](eeg_topomap.png)](eeg_topomap.png)

[eeg_topomap.py](../skills/clean-research-figures/templates/eeg_topomap.py) · [PNG](eeg_topomap.png) · [PDF](eeg_topomap.pdf) · [SVG](eeg_topomap.svg) · [独立图注 / Caption](eeg_topomap.md) · [各电极均值 / Channel means · CSV](eeg_topomap.csv)

安装基础依赖后，另装 MNE 即可运行。无需下载脑电记录。<br>
Install MNE alongside the base dependencies. No EEG recording is required.

```bash
python -m pip install mne
python examples/eeg_topomap.py
python examples/eeg_topomap.py --highlight Pz Fz Cz --out outputs/eeg_multiple
```

默认用深红实心点（`#8B0000`）和 1.1 pt 白圈（`#FFFFFF`）标记 Pz。电极名在点的正上方，标注密集时三幅头皮图一起放大并换行。`--highlight Pz Fz Cz` 会标出三个电极，每幅图右下角仍显示首个电极 Pz 的均值。项目已指定重点色时，可用 `--highlight-color` 传入该色，头皮色阶保持不变。

如果只下载了技能安装包，在解压后的 `clean-research-figures` 目录中运行 `python templates/eeg_topomap.py --highlight Pz Fz Cz --out outputs/eeg_multiple`。

By default a dark red dot with a 1.1 pt white rim marks Pz. Names stay directly above their sensors. Crowded maps grow together and wrap to a second row. With `--highlight Pz Fz Cz`, each panel shows the first sensor’s mean in the lower right. Use `--highlight-color` for an agreed marker color without changing the scalp scale. For a standalone installation, run the command above from the skill directory.

## 脑表面示例 · Cortical surfaces

| 预览 · Preview | 图件与源码 · Files |
| --- | --- |
| <a href="brain_maps.png"><img src="brain_maps.png" width="320" alt="七套脑表面渐变"></a> | **七套连续色阶 · Brain gradients**<br>[brain_maps.py](../skills/clean-research-figures/templates/brain_maps.py) · [PDF](brain_maps.pdf) · [SVG](brain_maps.svg) · [独立图注 / Caption](brain_maps.md) |
| <a href="simplebrainplot.png"><img src="simplebrainplot.png" width="320" alt="SimpleBrainPlot 连续值"></a> | **脑区连续值 · SimpleBrainPlot**<br>[simplebrainplot.py](../examples/simplebrainplot.py) · [PDF](simplebrainplot.pdf) · [SVG](simplebrainplot.svg) · [独立图注 / Caption](simplebrainplot.md)<br>[数值与填色 / Values and fills · CSV](simplebrainplot.csv) · [原始色阶 / Source](https://github.com/LeiGuo0812/pySimpleBrainPlot/blob/15861f485be1ada76a7b2d79eb5cde6817ade7aa/pySimpleBrainPlot/plotBrain.py#L338-L349) |
| <a href="neuro_categories.png"><img src="neuro_categories.png" width="320" alt="十三套 Yeo 7 网络分类色"></a> | **七网络分类 · Yeo 7 networks**<br>[neuro_categories.py](../examples/neuro_categories.py) · [PDF](neuro_categories.pdf) · [SVG](neuro_categories.svg) · [独立图注 / Caption](neuro_categories.md)<br>[网络与色位 / Network assignments · CSV](neuro_categories.csv) · [固定映射 / Reviewed mappings](../skills/clean-research-figures/references/atlas.md#十三套入选分类色) |
| <a href="neuro_parcels.png"><img src="neuro_parcels.png" width="320" alt="多脑区循环补色"></a> | **多脑区循环补色 · Repeated parcel colors**<br>[neuro_parcels.py](../examples/neuro_parcels.py) · [PDF](neuro_parcels.pdf) · [SVG](neuro_parcels.svg) · [独立图注 / Caption](neuro_parcels.md)<br>[脑区与色位 / Parcel assignments · CSV](neuro_parcels.csv) |

**连续色阶 / Brain gradients**　无需准备标注文件。加 `--reverse` 可反向预览。<br>
No annotation files are needed. Add `--reverse` to preview the reversed gradients.

```bash
python -m pip install nilearn
python examples/brain_maps.py
```

**其余三图 / Other surfaces**　另需 Numba 和对应的 fsaverage5 标注文件。将命令中的 `fsaverage5/label` 换成本地路径。<br>
Install Numba and point the commands to your local fsaverage5 label directory.

- **SimpleBrainPlot**　`lh.aparc.annot`
- **Yeo 7**　[FreeSurfer Yeo 2011](https://www.freesurfer.net/fswiki/CorticalParcellation_Yeo2011) 左半球标注 / left hemisphere
- **DK + Schaefer**　`lh.aparc.annot` 与 [Schaefer 100 / 400, 7 networks](https://github.com/ThomasYeoLab/CBIG/tree/10858c07f8c7de85343be5d8b5ab3fac05efaf61/stable_projects/brain_parcellation/Schaefer2018_LocalGlobal/Parcellations/FreeSurfer5.3/fsaverage5/label) 的左右半球标注 / both hemispheres

```bash
python -m pip install nilearn numba
python examples/simplebrainplot.py --annot fsaverage5/label/lh.aparc.annot
python examples/neuro_categories.py --annot fsaverage5/label/lh.Yeo2011_7Networks_N1000.annot
python examples/neuro_parcels.py --labels fsaverage5/label
```

[色板与图谱来源 / Credits](../README.md#来源与致谢) · [绘图工具 / Python helper](../skills/clean-research-figures/scripts/cleanfig.py) · 测试 / Tests `python -m unittest discover -s tests -v`
