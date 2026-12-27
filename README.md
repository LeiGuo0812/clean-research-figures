# Clean Research Figures · 科研绘图

用 Codex 制作论文组图，或在 Python 里直接调用 Matplotlib 绘图工具。按研究设计固定组别颜色。图内图例（legend/key）、数值、统计标注和色标随图保留。独立图注（figure caption/figure legend）用连续正文交代研究背景、方法和面板含义。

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
A 面板画相对个人基线的变化，B 面板画第 12 周评分减个人第 0 周评分的分布。
请先检查重复记录、缺失基线和第 12 周缺访，注明各时点可用人数和区间算法。
输出可复现代码、PNG、PDF、SVG 和单独的英文图注。
```

```text
请用 $clean-research-figures 重排现有的 ERP 组图，采用 H 配色。
保留电极名、事件零点、原有 P3 时间窗、振幅单位和极性。
同一条件在所有面板使用相同颜色。保留全部图内标注。独立图注省略小标题，图间不加赘文。
```

以上时间点和结局是示例。实际研究按分析方案核对访视窗、变化量和缺失处理。下方示例可以直接运行，无需准备 CSV 或脑电文件。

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

默认输出到 `outputs/`。用 `--out 路径` 更改目录。每个示例生成同名的 450 dpi PNG、嵌字 PDF、可编辑文字的 SVG 和 UTF-8 Markdown 图注。

| 脚本 | 示例输出 | 可修改的位置 |
|---|---|---|
| [study.py](examples/study.py) | `study_D` 或 `study_H` | `simulate()` 生成两组个体数据，`contrasts()` 计算逐时点差值 |
| [palettes.py](examples/palettes.py) | `palettes` | 从同目录导入 `study.py`，复用同一批观测和坐标范围 |
| [continuous.py](examples/continuous.py) | `continuous` | 用四种数值映射比较强度、相对参照的变化、周期和双变量 |
| [connectivity.py](examples/connectivity.py) | `connectivity` | `simulate()` 生成六条时间序列，`render()` 计算相关并共用色阶 |

示例中的置信区间使用逐时点正态近似。换成真实数据时，应根据抽样单位、配对关系、缺失机制及预先确定的模型选择估计量和区间方法。

[随访 SVG](docs/study_D.svg) · [普通统计图 SVG](docs/continuous.svg) · [首选色阶 SVG](docs/continuous_palettes.svg) · [连接矩阵 SVG](docs/connectivity.svg) · [脑表面 SVG](docs/brain_maps.svg)

SVG 保留文字节点，在其他电脑上打开需要对应字体。密集热图和三维表面可能含内嵌位图。输出时核对所有标注与原图一致。

## 配色保护

角色规则只决定颜色的分配，不改变颜色本身。未经用户明确授权，不修改色相、明度、饱和度及已有透明度。任何经授权的配色调整，都要在图外列出修改前后的 HEX、alpha 及影响范围。详见[配色变更记录](skills/clean-research-figures/references/implementation.md#配色变更记录)。

## 六套配色

默认顺序为 **D → H → B2 → B5 → B7 → B11**。指定配色或已有项目约定优先。每个研究的每项分组变量各建立一次映射，跨面板复用。比较多套配色时保持数据、标注、布局和坐标一致，若需调整范围，各版同步调整。新图中干预组用相对暖色、对照组用相对冷色。组别排列、均值高低和显著性都不会改变角色。

![相同随访数据按 D、H、B2、B5、B7、B11 六套配色展示，干预组为实线方形，对照组为虚线圆形](docs/palettes.png)

| 方案 | 对照组（偏冷） | 干预组（偏暖） | 适用示例 |
|---|---|---|---|
| D · 默认 | 蓝 `#4575B4` | 红 `#D73027` | 临床随访、统计图 |
| H | 靛蓝 `#606798` | 玫红 `#B83C72` | 多面板组图 |
| B2 | 青绿 `#00A087` | 朱红 `#E64B35` | 干预研究 |
| B5 | 钴蓝 `#0073C2` | 金黄 `#EFC000` | 强调两组差异 |
| B7 | 亮青 `#00B0F0` | 洋红 `#B10DA1` | 分类散点图 |
| B11 | 午夜蓝 `#191970` | 亮粉 `#FF69B4` | 突出目标条件 |

表中为新项目双组示例。**分类角色只分配原色。** 以上六套均用第 1 色表示对照（冷色虚线圆点），第 2 色表示干预（暖色实线方点）。重绘时按原组名复用已有映射。`color_map` 要求覆盖全部组别，颜色互异且属于当前主题，只固定主色。其他情况直接复用项目色表。线、点、置信带、文字、描边、背景各自的色值与透明度需另行保留。

复现盲选第 00 题 EEG 时，`cf.blind_eeg_colors("D")` 或 `cf.blind_eeg_colors("H")` 返回的 `alpha` 只用于置信带（D 为 0.23，H 为 0.61），主线均不透明。常规 D、H 和已有项目沿用各自映射。

[21 套色板的双组分配核对表](docs/role_assignments.csv) · [PDF 对照图](docs/palettes.pdf) · [SVG](docs/palettes.svg) · [图注](docs/palettes.md) · [原始色值和锁定映射](skills/clean-research-figures/references/implementation.md)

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

**先核对研究设计。** 上例已知 A 为对照、B 为干预。`cf.style()` 只设置主题，按绘图顺序取色无法判断角色。`group_styles` 仅自动匹配部分成对组名，例如 `Intervention` 和 `Sham` 直接传入时均会得到 `other`。若方案确认假刺激是参照，请同时指定两个角色，并在绘图前核对。

```python
roles = cf.group_styles(theme, ["Intervention", "Sham"],
                        reference="Sham", focus="Intervention")
assert roles["Sham"].role == "reference"
assert roles["Intervention"].role == "focus"
```

- 只有 A/B 代码且缺少依据，或类别平级时，用 `focus=[]`。只显式传一个角色时，双组中的另一组仍取配对色，但身份为 `other`，使用点划线。
- 多个重点可传 `focus=["B", "C"]`。首个重点由标准化组名排序决定，调整列表先后不会更换主重点色。每张映射表支持一至六组，更多组别可按研究问题分面。详见[研究角色与第三组示例](skills/clean-research-figures/references/implementation.md#首选色板与研究角色)。

## 普通连续变量

46 套普通连续色中，对 25 套的暗部做了提亮。首选中涉及 S03、S06、S08、S13、C05、X04、X06。S03 高值为 `#744475`，X06 双高值格为 `#5F515B`。详见[校正与来源](skills/clean-research-figures/references/continuous.md)。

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

## 神经影像分类色

### 五套入选色板

新建且可以自行配色的脑网络、分区和模块图，按类别数和相邻区域的可辨性选择。已有项目沿用已确认的映射。**K01、K17、K19、K20、K44** 分别保留 7、8、8、6、12 个原色，按编号展示。上条显示七网络实际用色，下方列出每套全部原色和 HEX。脑表面的阴影只用于显示解剖结构。

![五套配色在同一左半球的外侧面、内侧面与原始色值对照](docs/neuro_categories.png)

K20 的边缘网络（5*）未分配，灰色代表遮罩。直接请求完整七网络会报错。复现时按[六个有效网络的示例](skills/clean-research-figures/references/atlas.md#五套入选分类色)查询，再单独遮罩边缘网络。需要七个独立颜色时可以用其余四套。K20 开启循环时，边缘网络可复用第一个颜色，其余六个网络保留原映射。K44 保留图中采样的 12 个 RGB，原图层透明度未知。[固定色位和取色出处](skills/clean-research-figures/references/atlas.md) · [完整色值](skills/clean-research-figures/scripts/neuro_category_palettes.json) · [PDF](docs/neuro_categories.pdf) · [SVG](docs/neuro_categories.svg) · [图注](docs/neuro_categories.md)

```python
# 按入选图的固定色位复现七网络
network = cf.neuro_categories("Yeo7", palette="K44")
# 自定义模块按全研究预先定义的 ID 顺序分配，子图始终复用此表
modules = cf.neuro_group_colors("K20", ["M1", "M2", "M3", "M4", "M5", "M6"])
```

[复现示例](examples/neuro_categories.py)需要额外安装 `nilearn` 与 `numba`，并从 [FreeSurfer 的 Yeo 2011 发布包](https://www.freesurfer.net/fswiki/CorticalParcellation_Yeo2011) 提供 fsaverage5 左半球分区。文件路径按本地位置替换。导出 216 dpi PNG、PDF、SVG 和图注。

```bash
python -m pip install nilearn numba
python examples/neuro_categories.py --annot fsaverage5/label/lh.Yeo2011_7Networks_N1000.annot --out outputs
```

### 多脑区循环补色

几十或几百个脑区可按固定顺序重复使用整套 K 色板。除 Yeo7 外，内置图谱指定 K 色板时都要传 `cycle=True`，颜色足够时仍逐一使用不同原色。K44 的第 13 个、25 个色位复用第 1 个原色。先为全图谱建表，按需取半球或区域子集。与上图相同，A–E 对应五套入选色板。分区轮廓来自标签 ID，同色的分区可以属于不同网络。

![五套色板在 DK 34、Schaefer 100 与 Schaefer 400 上的循环示例](docs/neuro_parcels.png)

```python
# 内置分区表。DK34 沿用试色时的固定脑区顺序。
dk = cf.neuro_categories("DK34", palette="K01", cycle=True)
s100 = cf.neuro_categories("Schaefer100_7", palette="K44", cycle=True)
# 外部图谱。full_ids 为完整有序 ID 列表，包含左右半球，不含背景和缺失。
def assign_parcels(full_ids):
    return cf.neuro_group_colors("K44", full_ids, cycle=True)
```

[标签与色位对照表](docs/neuro_parcels.csv) · [PDF](docs/neuro_parcels.pdf) · [SVG](docs/neuro_parcels.svg) · [图注](docs/neuro_parcels.md) · [示例源码](examples/neuro_parcels.py)

示例展示左半球外侧面，Schaefer 的数量指双侧总数。在同一目录放入 fsaverage5 的 `lh.aparc.annot` 和 [Schaefer 100、400 的 7 网络版左右半球标注文件](https://github.com/ThomasYeoLab/CBIG/tree/10858c07f8c7de85343be5d8b5ab3fac05efaf61/stable_projects/brain_parcellation/Schaefer2018_LocalGlobal/Parcellations/FreeSurfer5.3/fsaverage5/label)，沿用上面的依赖，运行 `python examples/neuro_parcels.py --labels 路径 --out outputs`。400 分区示例读取外部标注，未新增内置标准色表。

### 九套图谱原色

省略 `palette` 时，`cf.neuro_categories` 保留图谱的标签和原色。

固定解剖与功能图谱用原始标签查色。九套色表共 349 个标签，覆盖 Yeo 7/17、DU15、Schaefer 100 两个版本、Desikan–Killiany、SUIT、MDTB 和 Nettekoven Sym32。部分左右分区同色，保留侧别标注。DU15 的 16 号低置信度区域需单列。

![九套神经影像分类色](docs/atlas_colors.png)

```python
colors = cf.neuro_categories("Yeo7", ["Visual", "Control", "Default"])
```

运行 `python examples/atlas_colors.py --out outputs` 可复现色卡。[图谱选择与文献](skills/clean-research-figures/references/atlas.md) · [CSV](docs/atlas_colors.csv) · [PDF](docs/atlas_colors.pdf) · [SVG](docs/atlas_colors.svg) · [图注](docs/atlas_colors.md)

## 神经影像与脑电

![左侧为六条模拟信号，右侧展示按相同脑区顺序排列的 Pearson 相关矩阵](docs/connectivity.png)

脑区标签与矩阵顺序一致。示例固定使用 A 主题的三种分类原色，按脑区 ID 查模块，再按模块查颜色。新建且可自由配色的网络图按 K 色板规则选择。矩阵颜色单独表示相关系数，色限为 [−1, 1]，负蓝、零近白、正红。模拟信号仅供演示，不能据此推断真实脑区连接。

[示例源码](examples/connectivity.py) · [矢量 PDF](docs/connectivity.pdf) · [图注](docs/connectivity.md) · [神经科学制图规范](skills/clean-research-figures/references/neuro.md)

**脑图预览优先 G03，单向强度优先 G04。** `cf.neuro_cmap()` 默认 G03，`cf.style(neural_maps=True).seq` 默认 G04。仅参考 A 的面板组织时保留原分组主题。明确选用 A 或 neuro 配色主题时，分类色和强度色一起切换，强度色为 Blues_light。原有图版保留编号和次序。其他色系有 N03、G01、G02、G07、G08。每个系列只列一次。用 `cf.neuro_cmap("G03")` 从冰川蓝过渡到藕紫，换成 `cf.neuro_cmap("G03_r")` 或添加 `reverse=True` 即可反向。传入 `discrete=True` 可取原始离散色，同样支持反向。

混合图逐层选择色阶和归一化。`t = cf.style(neural_maps=True)` 后，`cf.continuous_scale("seq", data)` 仍默认 S01，传入 `theme=t` 才使用 G04。神经差值用 `t.div` 与共享的 `cf.signed_norm`，单独调用普通 `continuous_scale("div", data)` 仍为 V01。取色前遮罩无效值，区分真实零、缺失与背景。

N/G 系列沿用原有暗端提亮规则。跨语言绘制连续场时使用 `cf.neuro_cmap` 导出的 4096 个显示色位，JSON 原始锚点用于溯源和离散分级。图层和色条使用同一映射，保留脑沟阴影和色限。G03 和 N10 的色阶较浅，保持原样。G08 的白色中点和离散色块保持不变。

N10 归入 G03 系列，原双色与 G03 的五色反向存在差别。复现旧图可继续使用 `cf.neuro_cmap("N10")`，查原始色值用 `cf.neuro_palettes(include_variants=True)["N10"]`。差值图默认负蓝正红。G08 为负黄正紫，G08_r 为负紫正黄，两者的零点均为白色。参见[色阶用途](skills/clean-research-figures/references/neuro.md#脑图色阶)和[色值与出处](skills/clean-research-figures/scripts/neuro_palettes.json)。

### SimpleBrainPlot 脑区连续色

`cf.neuro_cmap("SBP")` 复现 [pySimpleBrainPlot](https://github.com/LeiGuo0812/pySimpleBrainPlot/blob/15861f485be1ada76a7b2d79eb5cde6817ade7aa/pySimpleBrainPlot/plotBrain.py#L338-L349) 默认连续色阶。按[原方法](https://github.com/LeiGuo0812/pySimpleBrainPlot/blob/15861f485be1ada76a7b2d79eb5cde6817ade7aa/pySimpleBrainPlot/plotBrain.py#L166-L194)取 `RdYlGn` 的 15% 至 85% 区间，共 256 个色位，保留原始 RGBA。由低到高为红 `#E54E35`、浅黄 `#FEFFBE`、绿 `#3FAA59`。点名使用时可传 `"SimpleBrainPlot"`，反向用 `"SBP_r"`。不改变 G03 和 G04 的优先级。

![SBP 在左半球 34 个脑区的外侧面与内侧面示例](docs/simplebrainplot.png)

图中为模拟连续值，两个视角共用 −1 至 1 的色限。只有在复现上游规则、未设色限且有效值全相同时，才需显式映射至 0.5。脑区按数值着色。直接向 pySimpleBrainPlot 传入已截取的色阶时，设置 `cmap_range=(0.0, 1.0)`，以免截取两次。

[脚本](examples/simplebrainplot.py) · [PDF](docs/simplebrainplot.pdf) · [SVG](docs/simplebrainplot.svg) · [模拟值与填色](docs/simplebrainplot.csv) · [图注](docs/simplebrainplot.md) · [使用说明](skills/clean-research-figures/references/neuro.md#simplebrainplot-脑区连续色)

复现时使用上文的 fsaverage5 左半球 DK 标注，另需 `nilearn` 和 `numba`。使用色阶本身只需 Matplotlib 和 NumPy。

```bash
python examples/simplebrainplot.py --annot fsaverage5/label/lh.aparc.annot --out outputs
```

### N/G 系列脑表面对照

![同一左半球外侧面的模拟数值场分别使用七个脑图配色系列](docs/brain_maps.png)

七幅图均使用 Nilearn 的 fsaverage5 左半球表面，数值统一归一到 0–1。G08 的白色在这里对应 0.5。N03、G04 和 G07 由原始离散色插值得到。脑面阴影表现脑沟与脑回，色条显示未叠加表面阴影的连续色阶。

仅复现这个脑表面示例需要额外安装 Nilearn。脚本输出 225 dpi PNG、嵌字 PDF、带内嵌脑表面图层的 SVG 和独立图注。需要反向预览时在命令末尾加 `--reverse`，文件名会加上 `_r`。

```bash
python -m pip install nilearn
python examples/brain_maps.py
```

[脑图示例源码](examples/brain_maps.py) · [PDF](docs/brain_maps.pdf) · [图注](docs/brain_maps.md)

## 版式与验证

- 默认使用 Arial 和微软雅黑。字体需要在本机安装，仓库不分发字体。缺少首选字体时可使用 Liberation Sans 和 Noto Sans CJK SC 等替代，导出后检查缺字和换行。
- 面板用大写字母。常规轴线和刻度文字使用纯黑，关键标签加粗并放大到原字号的 1.1 倍。保留全部图内标注，包括数值、检验标记、样本量、单位和色标。详见[图内标注与图注分工](skills/clean-research-figures/references/legend.md)。
- 按未放大的基准字号建图，避免已达标的字号再乘 1.1。表头、手工标签、三维图各轴与刻度须单独核实。核查 Arial 与微软雅黑的常规、粗体及实际回退。PDF 查嵌字，SVG 查文字节点及可编辑范围。
- `cf.check` 和 `cf.export` 会拦截普通子图标题和可见的总标题。将其中的条件、时间、读数等原文先放到对应图元旁，再清除冗余标题。坐标轴名称和色条标题保留。图内图例与标注不得移入独立图注代替。
- 脚本只查 `cf.panel` 标记的重复编号，返回部分待核文字。另核对坐标、刻度、色条单位、面板编号、图层颜色与统计依据。`cf.export` 默认只写出三种图和图注，复现代码另附。
- [配对图、森林图与相关图](skills/clean-research-figures/references/neuro.md#配对图与森林图及相关图)和[生存图等标注实例](skills/clean-research-figures/references/legend.md#图内图例与读图标注)同样适用于普通统计任务。引用时区分规则编号、色板编号及面板字母。
- 在仓库根目录运行 `python -m unittest discover -s tests -v`，检验角色映射、顺序不变性、色阶和渲染行为。

## 来源与致谢

D、H 和神经科学版式分别参考了 [tvhahn/matplotlib-skill](https://github.com/tvhahn/matplotlib-skill)、[nature-figure](https://github.com/Yuan1z0825/nature-skills/tree/f8896bc3cd762aedb1cd5297174574ea9e36da18/skills/nature-figure) 和 [cogsci-visualization](https://github.com/NeuroAIHub/awesome_cognitive_and_neuroscience_skills/tree/7034c3549c9a9b2efd22839ed60f27986a8842f2/skills/cogsci-visualization)。本仓库提供独立绘图实现。

[论文风格色板](skills/clean-research-figures/scripts/palettes.json) 和 [生物信息学色板](skills/clean-research-figures/scripts/bio_palettes.json) 记录了来源及调整方式。P6 使用 [ColorBrewer Dark2](https://colorbrewer2.org/?n=6&scheme=Dark2&type=qualitative) 的六个分类色，其[上游许可](skills/clean-research-figures/references/ColorBrewer-LICENCE.txt)仅针对该第三方材料。
