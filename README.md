# Clean Research Figures · 科研绘图

用 Codex 制作论文组图，或在 Python 里直接调用 Matplotlib 绘图工具。按研究设计固定组别颜色，保留图内数值、统计标注和色标，把解释文字放进独立图注。

[安装 Skill](#安装-skill) · [运行示例](#运行示例) · [六套配色](#六套配色) · [普通连续变量](#普通连续变量) · [神经影像与脑电](#神经影像与脑电) · [English](docs/README.en.md)

![模拟纵向研究，包含随访曲线、个体变化分布、Pz 事件相关电位和组间差值森林图](docs/study_D.png)

**一张图看四个问题。** 两组评分怎样随时间变化，个体差异有多大，刺激后的波形有何区别，各次随访的组间差值是多少？图中的 96 名参与者均为模拟数据。图 A 的末次数值分别四舍五入到一位小数，图 D 的组间差值由未取整的组均值计算。

[示例源码](examples/study.py) · [矢量 PDF](docs/study_D.pdf) · [英文图注](docs/study_D.md)

## 安装 Skill

把下方指令发给 Codex，使用 `$skill-installer` 安装仓库里的单个技能。

```text
请用 $skill-installer 从 https://github.com/LeiGuo0812/clean-research-figures/tree/main/skills/clean-research-figures 安装 clean-research-figures。
```

也可以手动复制 [skills/clean-research-figures](skills/clean-research-figures) 整个目录到项目的 `.agents/skills/` 或个人的 `~/.agents/skills/`，确保 `SKILL.md` 位于 `clean-research-figures` 目录下。已有同名安装时只保留一个生效位置。参阅 [Codex 的技能发现和调用说明](https://developers.openai.com/codex/skills/)。安装后若未出现，重启 Codex。

### 交给 Codex 的任务示例

```text
请用 $clean-research-figures 绘制随访结果。数据在 visits.csv，列为 id、arm、week、score。
week 0 是基线，arm 中 A 是对照，B 是干预。使用 D 配色。
A 面板画相对个人基线的变化，B 面板画末次随访的个体分布。
请先检查重复记录和缺失基线，注明各时点样本量和区间算法。
输出可复现代码、PNG、PDF 和单独的英文图注。
```

```text
请用 $clean-research-figures 重排现有的 ERP 组图，采用 H 配色。
保留电极名、事件零点、原有 P3 时间窗、振幅单位和极性。
同一条件在所有面板使用相同颜色。把子图小标题移入连续图注。
```

这两条指令供替换为自己的数据和分析约定。下方示例可以直接运行，无需准备 CSV 或脑电文件。

## 运行示例

建议使用 Python 3.10 或更高版本。在已激活的 Python 环境中运行以下命令。四个脚本只依赖 NumPy 和 Matplotlib，使用固定随机种子，无需网络、GPU 或 Codex。

```bash
git clone https://github.com/LeiGuo0812/clean-research-figures.git
cd clean-research-figures
python -m pip install -r requirements.txt
python examples/study.py
python examples/study.py --palette H
python examples/palettes.py
python examples/connectivity.py
python examples/continuous.py
```

默认输出到 `outputs/`。用 `--out 路径` 更改目录。每个示例生成同名的 450 dpi PNG、矢量 PDF 和 UTF-8 Markdown 图注。

| 脚本 | 示例输出 | 可修改的位置 |
|---|---|---|
| [study.py](examples/study.py) | `study_D` 或 `study_H` | `simulate()` 生成两组个体数据，`contrasts()` 计算逐时点差值 |
| [palettes.py](examples/palettes.py) | `palettes` | 从同目录导入 `study.py`，复用同一批观测和坐标范围 |
| [continuous.py](examples/continuous.py) | `continuous` | 用四种数值映射比较强度、相对参照的变化、周期和双变量 |
| [connectivity.py](examples/connectivity.py) | `connectivity` | `simulate()` 生成六条时间序列，`render()` 计算相关并共用色阶 |

示例中的置信区间使用逐时点正态近似。换成真实数据时，应根据抽样单位、配对关系、缺失机制及预先确定的模型选择估计量和区间方法。

## 六套配色

默认顺序为 **D → H → B2 → B5 → B7 → B11**。指定配色或已有项目约定优先。每个研究只建立一次组别映射，跨面板复用。图中亮色代表关注对象，深色代表参照。组别排列、均值高低和显著性都不会改变角色。

![相同随访数据按 D、H、B2、B5、B7、B11 六套配色展示，干预组为实线方形，对照组为虚线圆形](docs/palettes.png)

| 方案 | 参照组 | 重点组 | 适用示例 |
|---|---|---|---|
| D · 默认 | 深蓝 `#2E4E79` | 红 `#D73027` | 临床随访、统计图 |
| H | 靛蓝 `#404465` | 玫红 `#B83C72` | 多面板组图 |
| B2 | 深青绿 `#006656` | 朱红 `#E64B35` | 干预研究 |
| B5 | 钴蓝 `#0073C2` | 金黄 `#EFC000` | 强调两组差异 |
| B7 | 洋红 `#B10DA1` | 亮青 `#00B0F0` | 分类散点图 |
| B11 | 午夜蓝 `#191970` | 亮粉 `#FF69B4` | 突出目标条件 |

表中为白底双组比较的实际颜色。D、H 和 B2 的参照色经过加深，原始类别色可从 `theme.c` 读取。浅色线条和数据点可配深色细边。打印前请核查灰度可辨性。[矢量对照图](docs/palettes.pdf) · [图注](docs/palettes.md) · [色板及来源](skills/clean-research-figures/references/implementation.md)

### 在自己的 Python 脚本中复用

在仓库根目录运行以下片段。用稳定的组别 ID 取色，即使绘图次序改变，颜色仍跟随组别。

```python
from pathlib import Path
import sys
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path("skills/clean-research-figures/scripts").resolve()))
import cleanfig as cf

theme = cf.style()  # D
keys = cf.group_styles(theme, ["A", "B"], reference="A", focus="B")
fig, ax = plt.subplots(figsize=(4, 3), layout="constrained")
for group, y in [("B", [0, 1, 3]), ("A", [0, 2, 5])]:
    s = keys[group]
    ax.plot([0, 2, 4], y, color=s.color, ls=s.linestyle, lw=s.linewidth,
            marker=s.marker, mec=s.edge, path_effects=s.stroke(), label=group)
ax.set(xlabel="Week", ylabel="Change (points)")
ax.legend(title="Group")
cf.export(fig, "outputs/quickstart", "Simulated means. A is the reference and B is the focus.")
plt.close(fig)
```

只有 A/B 代码时显式指定角色。存在多个重点组时可传 `focus=["B", "C"]`。平级类别用 `focus=[]`。每个颜色键支持一至六个组，更多组别可按研究问题分面。

## 普通连续变量

分类主题与连续色阶独立。调用 `cf.style()` 后，单向强度默认使用 S01。差值、原始比值和相位需按变量含义设置参照点或周期。

| 数值含义 | 默认 | 备选 |
|---|---|---|
| 单向强度、概率、对数浓度 | S01 | S03、S06、S08、S13 |
| 差值、相关系数、原始比值 | V01 | V08、V12 |
| 相位、时刻、朝向 | C01 | C05 |
| 双变量 | X04（3×3） | X05（5×5）、X06（4×4），按分箱数自动匹配 |

![连续变量四种典型用法，全部使用模拟数据](docs/continuous.png)

[示例源码](examples/continuous.py) · [PDF](docs/continuous.pdf) · [图注](docs/continuous.md) · [13 套首选色总览](docs/continuous_palettes.png) · [同图对照及文献来源](docs/continuous_atlas.pdf)

下例让 0.5 和 2 到参照值 1 的距离相等。

```python
scale = cf.continuous_scale("ratio", limits=(0.25, 4))
im = ax.imshow(risk_ratio, **scale)
bar = fig.colorbar(im, ax=ax, ticks=[0.25, 0.5, 1, 2, 4], format="%g")
bar.set_label("Risk ratio")
```

用 `cf.continuous_palettes(preferred_only=True)` 查看 13 套首选色。完整目录仍保留 46 套色阶，反向加 `_r`。其中 34 套为原图近似取样。旧图需要主题自带的色阶时用 `cf.style('H', theme_scales=True)`。详见[适用范围与调用示例](skills/clean-research-figures/references/continuous.md)和[色值与出处](skills/clean-research-figures/scripts/continuous_palettes.json)。

## 神经影像与脑电

![左侧为六条模拟信号，右侧展示按相同脑区顺序排列的 Pearson 相关矩阵](docs/connectivity.png)

脑区标签与矩阵顺序一致。信号颜色区分区域类别，矩阵颜色表示相关系数。示例固定色限为 [−1, 1]，负蓝、零白、正红。模拟信号仅供演示，不能据此推断真实脑区连接。

[示例源码](examples/connectivity.py) · [矢量 PDF](docs/connectivity.pdf) · [图注](docs/connectivity.md) · [神经科学制图规范](skills/clean-research-figures/references/neuro.md)

**七个脑图配色系列**为 N03、G01、G02、G03、G04、G07、G08。每个系列只列一次。用 `cf.neuro_cmap("G03")` 从冰川蓝过渡到藕紫，换成 `cf.neuro_cmap("G03_r")` 或添加 `reverse=True` 即可反向。传入 `discrete=True` 可取原始离散色，同样支持反向。

神经影像连续色阶默认提亮暗端，脑沟阴影和色限保持一致。N03 的深梅色从 `#381043` 调到 `#63396E`，G01 的深紫色从 `#47006A` 调到 `#712F93`。G03、N10、G08 的白色中点以及离散色块保持原样。可查阅[六组调整前后对照](docs/brain_tones.png)。

复现旧图时，编号色阶用 `cf.neuro_cmap("N03", original=True)`，默认神经主题用 `cf.style(neural_maps=True, theme_scales=True)`。

N10 归入 G03 系列，原双色与 G03 的五色反向存在差别。复现旧图可继续使用 `cf.neuro_cmap("N10")`，查原始色值用 `cf.neuro_palettes(include_variants=True)["N10"]`。差值图默认负蓝正红。G08 为负黄正紫，G08_r 为负紫正黄，两者的零点均为白色。参见[色阶用途](skills/clean-research-figures/references/neuro.md#脑图色阶)和[色值与出处](skills/clean-research-figures/scripts/neuro_palettes.json)。

![同一左半球外侧面的模拟数值场分别使用七个脑图配色系列](docs/brain_maps.png)

七幅图均使用 Nilearn 的 fsaverage5 左半球表面，数值统一归一到 0–1。G08 的白色在这里对应 0.5。N03、G04 和 G07 由原始离散色插值得到。脑面阴影表现脑沟与脑回，色条显示未叠加表面阴影的连续色阶。

仅复现这个脑表面示例需要额外安装 Nilearn。脚本输出 225 dpi PNG、含嵌入字体的 PDF 和独立图注。需要反向预览时在命令末尾加 `--reverse`，文件名会加上 `_r`。加 `--original` 可输出提亮前的版本，也可以和 `--reverse` 同时使用。

```bash
python -m pip install nilearn
python examples/brain_maps.py
```

[脑图示例源码](examples/brain_maps.py) · [PDF](docs/brain_maps.pdf) · [图注](docs/brain_maps.md)

## 版式与验证

- 默认使用 Arial 和微软雅黑。字体需要在本机安装，仓库不分发字体。缺少首选字体时可使用 Liberation Sans 和 Noto Sans CJK SC 等替代，导出后检查缺字和换行。
- 面板用大写字母。常规轴线和刻度文字使用纯黑，关键标签加粗并放大到原字号的 1.1 倍。保留数值、检验标记、样本量、单位和色标。详见[图内标注与图注分工](skills/clean-research-figures/references/legend.md)。
- `cf.export` 会检查重复面板编号和多余标题。需要逐项复核的图内文字会返回给调用方。统计模型、标注依据和最终排版仍需人工核对。
- 在仓库根目录运行 `python -m unittest discover -s tests -v`，检验角色映射、顺序不变性、色阶和渲染行为。

## 来源与致谢

D、H 和神经科学版式分别参考了 [tvhahn/matplotlib-skill](https://github.com/tvhahn/matplotlib-skill)、[nature-figure](https://github.com/Yuan1z0825/nature-skills/tree/f8896bc3cd762aedb1cd5297174574ea9e36da18/skills/nature-figure) 和 [cogsci-visualization](https://github.com/NeuroAIHub/awesome_cognitive_and_neuroscience_skills/tree/7034c3549c9a9b2efd22839ed60f27986a8842f2/skills/cogsci-visualization)。本仓库提供独立绘图实现。

[论文风格色板](skills/clean-research-figures/scripts/palettes.json) 和 [生物信息学色板](skills/clean-research-figures/scripts/bio_palettes.json) 记录了来源及调整方式。P6 使用 [ColorBrewer Dark2](https://colorbrewer2.org/?n=6&scheme=Dark2&type=qualitative) 的六个分类色，其[上游许可](skills/clean-research-figures/references/ColorBrewer-LICENCE.txt)仅针对该第三方材料。
