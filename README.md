# Clean Research Figures

[English](docs/README.en.md) · [快速上手](#在-codex-中使用) · [下载安装包](https://github.com/LeiGuo0812/clean-research-figures/releases/latest) · [自动排版](#按成稿宽度排版) · [23 个模板](docs/templates.md) · [高清图册](docs/examples.md) · [绘图规则](skills/clean-research-figures/SKILL.md)

用 Codex 或 Python 绘制统计、心理、脑电和神经影像论文图。安装包内含 **23 个可运行示例及预览**，按任务选用。保留项目配色、逐项读数和大写编号，图注单独保存。

<img src="docs/study_D.png" width="650" alt="模拟随访研究的四个面板，依次为随访曲线、个体变化分布、Pz 事件相关电位和组间差值森林图">

[模拟数据与源码](skills/clean-research-figures/templates/study.py) · [PDF](docs/study_D.pdf) · [双栏 SVG](docs/study_D.svg) · [单栏 SVG](docs/study_D_85mm.svg) · [图注](docs/study_D.md)

<details>
<summary>脑电地形图 · 模拟 P3（300–500 ms）</summary>

![模拟 P3 头皮地形图，深红实心点与白圈标记 Pz，电极名置于点的正上方，三图共用色标](docs/eeg_topomap.png)

默认用带白圈的深红实心点标记 Pz。要同时强调多个电极，可用 `--highlight Pz Fz Cz`。名称在各电极正上方，右下角读数对应第一个电极 Pz。

[复现步骤](docs/examples.md#脑电地形图-eeg-scalp-maps) · [源码](skills/clean-research-figures/templates/eeg_topomap.py) · [PDF](docs/eeg_topomap.pdf) · [SVG](docs/eeg_topomap.svg) · [图注](docs/eeg_topomap.md)

</details>

## 在 Codex 中使用

**安装**　把这条指令发给 Codex。

```text
请用 $skill-installer 安装以下技能。
https://github.com/LeiGuo0812/clean-research-figures/tree/main/skills/clean-research-figures
```

也可将 [技能目录](skills/clean-research-figures) 整体复制到项目的 `.agents/skills/` 或个人的 `~/.agents/skills/`。在另一台电脑更新时，替换整个技能目录，并检查项目目录是否还有旧副本。安装后若未识别，重启 Codex。

**绘图**　把文件名、分组和时间点换成自己的研究设置。

```text
请用 $clean-research-figures 绘制随访图。
文件 visits.csv 包含 id、arm、week、score 四列。
A 组为对照，B 组为干预。以第 0 周为个人基线，使用默认的 D 配色。
左图画各周平均变化曲线。
右图画第 12 周相对基线的个体变化分布。
按 180 mm 宽排版，检查字号、图例遮挡和文字越界。
核对缺失基线和缺访，标明各时点人数。保留图内图例，英文图注单独存文件，附可复现代码。
```

## 选择模板

| [四面板随访](skills/clean-research-figures/templates/study.py) | [八面板混合图](skills/clean-research-figures/templates/mixed.py) | [生存曲线与在险表](skills/clean-research-figures/templates/clinical.py) |
|---|---|---|
| [![随访](skills/clean-research-figures/assets/study.png)](docs/study_D.pdf) | <a href="skills/clean-research-figures/assets/mixed.png"><img src="skills/clean-research-figures/assets/mixed.png" height="155" alt="八面板组图"></a> | [![生存](skills/clean-research-figures/assets/survival.png)](skills/clean-research-figures/assets/survival.png) |

[浏览全部模板与输入要求](docs/templates.md) · [构图与适配](skills/clean-research-figures/references/composition.md) · [模板清单](skills/clean-research-figures/manifest.json)

已有图优先沿用原布局。新图先选相近模板，核对数据结构、测量单位和分析方法后复用。示例中的模拟数据、区间算法和结论不自动套用到实际研究。

**子图之间靠留白、对齐和大写编号分隔。** 新图与拼版默认不画面板间横竖线或外框。保留坐标轴、误差线、阈值线、表头线和必要的图像拼接边界。[排版示例与间距建议](skills/clean-research-figures/references/composition.md#面板间留白) · [检查分隔线](skills/clean-research-figures/references/layout.md#面板分隔线复核)

**个体分布**默认用原组色实填箱体，保留全部观测点和已有半小提琴。两侧都有元素时，[箱宽](skills/clean-research-figures/references/statistics.md#箱线图)最多取相邻组中心距的 9%。只有汇总量时保留原估计值和区间。

**自定义组图**与内置模板遵循同一套规则，适用于 Python、R、MATLAB 和手工拼版。按[每行指定比例](skills/clean-research-figures/references/layout.md#分行设置宽度比例)分配实际绘图区，色条和文字单独留位。[三行八面板示例](skills/clean-research-figures/assets/asymmetric.png)使用 `row_ratios=((1, 1, 1, 1), (1, 1), (3, 1))`。可以换用其他行数和比例。指定比例无法满足时保留原布局并报告冲突。可参考[自定义三面板代码](examples/custom_layout.py)，上排分布图和森林图按 3∶2 排列，下排散点图通栏。

## 图内标注与图注

| 保留在图内 | 写入独立图注 |
|---|---|
| A、B、C 编号，坐标轴与单位，必要的分组、条件和时间窗 | 图号、整图题名、研究背景和方法 |
| 颜色与线型键、各组人数、逐行估计值和置信区间、括号旁的 P 值 | 整体样本概况、训练与测试规模、整体或交互检验摘要 |
| 参考线、轴上刻度、各列的单位 | 参考线含义、单独列出的模型尺度与比较方向 |

试着遮住这行字。若读者会认错组别、读不出某个点的数值或弄不清一列的单位，保留它。若它只概括整幅面板，即使只有一个统计量，也写进对应图注。新图不加独立标题。重绘时，助手自行核对并保留存疑的原标注，继续导出。单图默认另存同名 `.md`。多页图册只排图，按图号将全部说明性图注汇总到一个独立文件。合并后逐页核对。见[图册交付与检查](skills/clean-research-figures/references/legend.md#图册交付)。

## 用 Python 复现首页示例

使用 Python 3.10 或更高版本。脚本自带模拟数据，无需安装 Codex。

```bash
git clone https://github.com/LeiGuo0812/clean-research-figures.git
cd clean-research-figures
python -m pip install -r requirements.txt
python examples/study.py
```

在 `outputs/` 查看 `study_D` 的 **450 dpi PNG、嵌字 PDF、可编辑文字的 SVG 和 Markdown 图注**。换用 B7 配色可运行 `python examples/study.py --palette B7`。

在仓库根目录列出模板、查看输入和运行示例。仅安装了技能时，可在技能目录直接用 `python scripts/render_template.py`。

```bash
python skills/clean-research-figures/scripts/render_template.py
python skills/clean-research-figures/scripts/render_template.py mixed --info
python skills/clean-research-figures/scripts/render_template.py mixed --out outputs
python skills/clean-research-figures/scripts/render_template.py asymmetric --out outputs
```

## 按成稿宽度排版

把首页的 [183 mm 双栏图](docs/study_D.svg) 等比缩到 85 mm，最小字号会从 7 pt 降到约 3.25 pt。用下面的命令可将四个面板[重排为单列](docs/study_D_85mm.svg)，保留随访数值、P3 时间窗和森林图右侧的置信区间。

```bash
python examples/study.py --width-mm 85 --min-pt 7 --grow --out outputs/85mm
```

自动重排时，同列编号对齐，空间允许时让字母中心落在绘图区上沿。横纵净留白随成稿宽度调整，85、120、183 mm 分别预留约 1.06、1.39、2.12 mm。森林图按行名、估计值和区间的实际宽度留位，其余宽度用于绘制数据。详见[重排间距](skills/clean-research-figures/references/layout.md#重排间距)。

这里的 7 pt 是示例下限。`--grow` 允许增加高度，示例成图约高 239 mm，投稿前请核对版心高度。

- **先检查**　`cf.layout_report(fig, width_mm=85)` 估算等比缩放后的最小字号，按当前画布检查遮挡和越界。
- **按需重排**　原尺寸下已通过检查的手工布局默认保持原位。要按当前宽度重新分配留白，调用 `cf.auto_layout(fig, reflow=True, grow=True)`。仅当允许增加高度时设 `grow=True`。
- **再导出**　`cf.export` 默认在原画布内尝试避让。遇到无法解决的文字重叠或越界会在写文件前抛出 `cf.LayoutError`。文字与曲线、散点相交的提示需看图确认。
- **成品检查**　安装可选的 `pymupdf>=1.24.3` 后，运行 `python skills/clean-research-figures/scripts/audit_output.py outputs/study_D.pdf`。查看页面尺寸、字体嵌入、文字碰撞、越界和 `panel-divider` 候选位置。`--min-pt` 只用于已指定的字号下限。仍需逐面板查看实际成图。

自用和跨电脑迁移时保留同一版本的[完整技能目录](skills/clean-research-figures/)。[排版和成品核对说明](skills/clean-research-figures/references/layout.md)

## 配色速查

[八类入选清单与调用方法](skills/clean-research-figures/references/selection.md) · [全部数值色阶](docs/scale_catalog.svg) · [全部普通分类](docs/selected_palettes.svg)

| 绘图任务 | 默认选择 | 看图 |
| --- | --- | --- |
| [双组比较](skills/clean-research-figures/references/implementation.md#首选色板与研究角色) | D → H → B2 → B5 → B7 → B11，再选 20 套 coloristr 备选 | [六套对照](docs/palettes.png) |
| [普通多分类](skills/clean-research-figures/references/implementation.md#可选配色) | 优先用 coloristr。3–7 类 CR01，8–10 类 CR12，11–15 类 CR28 | [全部 23 套](docs/selected_palettes.svg) |
| [普通连续变量](skills/clean-research-figures/references/continuous.md) | 强度 S01，差值与比值 V01，周期 C01，双变量 X04（3×3） | [13 套首选](docs/continuous_palettes.png) |
| [连续脑图](skills/clean-research-figures/references/neuro.md#脑图色阶) | 预览 G03，单向强度 G04，差值用零中心 RDBU | [脑表面对照](docs/brain_maps.png) |
| [脑区与网络分类](skills/clean-research-figures/references/atlas.md) | 标准图谱沿用原色。自选 13 套，优先 11 套 CR，其后为 K17、B5 | [七网络](docs/neuro_categories.png) · [多脑区](docs/neuro_parcels.png) |

- **新图**　按研究设计指定参照和重点，干预偏暖、对照偏冷。
- **重绘**　保留全部读图标注和已确认的组色映射。未经授权不改色值或透明度。调整时[记录前后色值、透明度和影响范围](skills/clean-research-figures/references/implementation.md#配色变更记录)。

[图内标注与图注](skills/clean-research-figures/references/legend.md) · [字体与导出](skills/clean-research-figures/references/implementation.md#字体与字号) · [脑电与时频](skills/clean-research-figures/references/neuro.md#eegerp-与时频) · [Python 调用示例](skills/clean-research-figures/references/implementation.md#python)

## 来源与致谢

CR、CS、CD 系列来自 [coloristr](https://github.com/LeiGuo0812/coloristr/tree/7434e8839e6d9bdeef101425c502f6914961e6b9)（[MIT 许可](skills/clean-research-figures/references/coloristr-LICENSE.md)）。早期绘图设计参考 [tvhahn/matplotlib-skill](https://github.com/tvhahn/matplotlib-skill)、[nature-figure](https://github.com/Yuan1z0825/nature-skills/tree/f8896bc3cd762aedb1cd5297174574ea9e36da18/skills/nature-figure) 和 [cogsci-visualization](https://github.com/NeuroAIHub/awesome_cognitive_and_neuroscience_skills/tree/7034c3549c9a9b2efd22839ed60f27986a8842f2/skills/cogsci-visualization)。详见[色板来源](skills/clean-research-figures/references/implementation.md#可选配色)和[图谱署名](skills/clean-research-figures/references/atlas.md#来源与署名)。
