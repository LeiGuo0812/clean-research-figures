# Clean Research Figures

[English](docs/README.en.md) · [快速上手](#在-codex-中使用) · [示例图册](docs/examples.md) · [完整绘图规则](skills/clean-research-figures/SKILL.md)

用 Codex 或 Python 绘制统计图、脑电图和神经影像组图。跨面板统一组色，保留图内标注，另附独立图注。

<img src="docs/study_D.png" width="650" alt="模拟随访研究的四个面板，依次为随访曲线、个体变化分布、Pz 事件相关电位和组间差值森林图">

模拟数据，每组 48 人。 [源码](examples/study.py) · [PDF](docs/study_D.pdf) · [SVG](docs/study_D.svg) · [图注](docs/study_D.md)

<details>
<summary>脑电地形图 · 模拟 P3（300–500 ms）</summary>

![模拟 P3 头皮地形图，圈出 Pz，三图共用色标](docs/eeg_topomap.png)

[复现步骤](docs/examples.md#脑电地形图-eeg-scalp-maps) · [源码](examples/eeg_topomap.py) · [PDF](docs/eeg_topomap.pdf) · [SVG](docs/eeg_topomap.svg) · [图注](docs/eeg_topomap.md)

</details>

## 在 Codex 中使用

**安装**　把这条指令发给 Codex。

```text
请用 $skill-installer 安装以下技能。
https://github.com/LeiGuo0812/clean-research-figures/tree/main/skills/clean-research-figures
```

也可将 [技能目录](skills/clean-research-figures) 整体复制到项目的 `.agents/skills/` 或个人的 `~/.agents/skills/`。安装后若未识别，重启 Codex。

**绘图**　把文件名、分组和时间点换成自己的研究设置。

```text
请用 $clean-research-figures 绘制随访图。
文件 visits.csv 包含 id、arm、week、score 四列。
A 组为对照，B 组为干预。以第 0 周为个人基线，使用 D 配色。
左图画各周平均变化曲线。
右图画第 12 周相对基线的个体变化分布。
核对缺失基线和缺访，标明各时点人数，附英文图注和可复现代码。
```

## 用 Python 复现首页示例

使用 Python 3.10 或更高版本。脚本自带模拟数据，无需安装 Codex。

```bash
git clone https://github.com/LeiGuo0812/clean-research-figures.git
cd clean-research-figures
python -m pip install -r requirements.txt
python examples/study.py
```

在 `outputs/` 查看 `study_D` 的 **450 dpi PNG、嵌字 PDF、可编辑文字的 SVG 和 Markdown 图注**。换用 H 配色可运行 `python examples/study.py --palette H`。

## 配色速查

| 绘图任务 | 默认选择 | 看图 |
| --- | --- | --- |
| [组别比较](skills/clean-research-figures/references/implementation.md#首选色板与研究角色) | D → H → B2 → B5 → B7 → B11 | [六套对照](docs/palettes.png) |
| [普通连续变量](skills/clean-research-figures/references/continuous.md) | 强度 S01，差值与比值 V01，周期 C01，双变量 X04（3×3） | [13 套首选](docs/continuous_palettes.png) |
| [连续脑图](skills/clean-research-figures/references/neuro.md#脑图色阶) | 预览 G03，单向强度 G04，差值用零中心蓝白红 | [脑表面对照](docs/brain_maps.png) |
| [脑区与网络分类](skills/clean-research-figures/references/atlas.md) | 标准图谱沿用原色，自选时按邻区辨识度选 K 色板 | [五套分类色](docs/neuro_categories.png) |

- **新图**　按研究设计指定参照和重点，干预偏暖、对照偏冷。
- **重绘**　保留全部图内标注和已确认的组色映射。未经授权不改色值或透明度。调整时[记录前后色值、透明度和影响范围](skills/clean-research-figures/references/implementation.md#配色变更记录)。

[图内标注与图注](skills/clean-research-figures/references/legend.md) · [字体与导出](skills/clean-research-figures/references/implementation.md#字体与字号) · [脑电与时频](skills/clean-research-figures/references/neuro.md#eegerp-与时频) · [Python 调用示例](skills/clean-research-figures/references/implementation.md#python)

## 来源与致谢

D、H 配色和神经科学版式分别参考 [tvhahn/matplotlib-skill](https://github.com/tvhahn/matplotlib-skill)、[nature-figure](https://github.com/Yuan1z0825/nature-skills/tree/f8896bc3cd762aedb1cd5297174574ea9e36da18/skills/nature-figure) 和 [cogsci-visualization](https://github.com/NeuroAIHub/awesome_cognitive_and_neuroscience_skills/tree/7034c3549c9a9b2efd22839ed60f27986a8842f2/skills/cogsci-visualization)。详见[色板来源](skills/clean-research-figures/references/implementation.md#可选配色)、[ColorBrewer 许可](skills/clean-research-figures/references/ColorBrewer-LICENCE.txt)和[图谱署名](skills/clean-research-figures/references/atlas.md#来源与署名)。
