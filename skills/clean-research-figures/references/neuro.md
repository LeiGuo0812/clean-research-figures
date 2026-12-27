# 神经科学制图

A 的组织规范只指导面板安排。读图顺序通常从时间或空间主效应到条件与个体差异，最后到效应量或行为关联。只选任务实际需要的面板，不补无关图。仅在明确选用 A 配色主题时调用 `cf.style("A")`（同 `cf.style("neuro")`），它会同时选择 A 的分类色和 Blues_light 强度色。

分类标签先看[五套入选分类色与九套图谱原色](atlas.md)。自由配色的脑网络与模块先在五套 K 色板中选择。脑区多时允许按完整图谱顺序循环复用原色，按分区 ID 绘制边界，跨面板复用同一映射。固定图谱沿用原始标签及色表。脑沟阴影只影响显示，色键使用原值。

## 脑图色阶

已有确认的色阶和方向优先。混合图逐层指定 `cmap` 和 `norm`，色条复用对应图层的映射。新图可用 `t = cf.style(neural_maps=True)` 保留普通分组默认色板 D，并按下列用途选色。

- 脑表面预览优先色板 G03，用 `cf.neuro_cmap()`。定量单向强度优先色板 G04，用 `t.seq`。
- 神经差值默认用 `t.div`（负蓝、零近白、正红），配合 `cf.signed_norm(field1, field2)` 让可比图层共用零中心对称色限。仅指定色阶无法固定零点。
- `cf.continuous_scale` 不会自动继承当前主题。未指定 `theme` 和 `palette` 时，顺序与发散分别用普通色阶 S01 和 V01。需要沿用上述神经色阶时传 `theme=t`。

每个系列只展示一次，表中为从低到高的默认方向。原始锚点 HEX、原图类型、取色方式、论文及图号见 [neuro_palettes.json](../scripts/neuro_palettes.json)。N03 源于分类色，G04、G07 源于有序色，连续形式来自试色图。原文中的组别、单位、数据范围和阈值只适用于原研究。

| 编号 | 低值 → 高值 | 选择依据 |
|---|---|---|
| G03 | 冰川蓝 → 藕紫 | 高值端明度略有回升。首选脑表面预览，精细比较强度优先用 G04 |
| G04 | 淡金 → 陶红 → 桑葚 | 首选单向强度，也可取原六色画六个有序等级 |
| N03 | 琥珀 → 玫红 → 深梅 | 单向强度，暖色，亮度跨度大 |
| G01 | 奶白 → 玫红 → 深紫红 | 非负强度、功率或概率，低值近白 |
| G02 | 粉雾 → 雾蓝 → 深海 | 单向强度、概率和热图，冷色 |
| G07 | 金黄 → 浅金 → 淡紫 → 紫罗兰 | 原十阶适合分位组。明度先升后降，中部没有白色零点 |
| G08 | 金黄 → 白 → 深紫 | 有明确定义的中点。用于差值时负黄、零白、正紫，标明对比方向 |
| SBP | 红 → 浅黄 → 绿 | 按脑区展示连续数值，复现 pySimpleBrainPlot 默认配色。反向用 `SBP_r` |

**N/G 系列的暗端处理。** 对 N03、G01、G02、G04、G07、G08 使用柔和的暗部提亮。G03 和旧编号 N10 全程较浅，保持原样。G08 保留金黄色和白色中点。用同一色阶对象绘制数值图层与色条，保持色限、数据符号、阈值与透明度。保留脑沟和脑回的明暗层次，避免再对整张图片加亮。

| 连续色阶 | 深色端 |
|---|---|
| N03 | #63396E |
| G01 | #712F93 |
| G02 | #40597A |
| G04 | #984E67 |
| G07 | #8B339D |
| G08 | #8B329D |

用 `cf.neuro_cmap("N03")` 获取连续渐变。神经主题 `cf.style(neural_maps=True)` 的顺序色和蓝红发散色也统一提亮暗端。仅绘制离散等级时使用 `discrete=True` 读取分级色块。分组色和普通统计图的连续色阶独立设置。

**反向按需调用。** `cf.neuro_cmap("G03")` 从冰川蓝到藕紫，`cf.neuro_cmap("G03_r")` 或 `cf.neuro_cmap("G03", reverse=True)` 从藕紫到冰川蓝。所有编号均支持，两种写法同时使用只反转一次。配合 `discrete=True` 可反转离散色。根据项目约定和高低值应对应的颜色选方向。可比面板共用方向，色条刻度仍按低到高排列，保持数据、归一化和分箱边界不变。

**编号说明。** N10 归入 G03 系列。其原始双色为兰花色 #C777B0 和冰青色 #6FCBDC，与 G03 五色反向的色值略有不同。只有明确指定 N10 或复现旧图时用 `cf.neuro_cmap("N10")`。可从 `cf.neuro_palettes(include_variants=True)["N10"]["colors"]` 读取原色。

N/G 连续色阶先按原始 sRGB 锚点等距线性插值至 4096 个样点，再按 D65 白点计算 CIELAB 明度 L*。令 `d = max(52 − L*, 0)`，对明度增加 `0.52 × d² / (d + 5)`，保持 a*、b*，转回 sRGB 后量化至 8 位，按需倒序。

**跨语言复用。** N/G 的 JSON `colors` 保存原始锚点，用于离散分级和溯源。例如色板 G04 的原分级末色是 `#884059`，连续高端是 `#984E67`。在 R 或 MATLAB 绘制连续脑图时，直接导出 `cf.neuro_cmap("G04")(np.arange(4096), bytes=True)[:, :3]` 的显示色表，保持原顺序，不再提亮。SBP 单独保留原生 256 色。普通统计图见[普通色表的暗端与来源](continuous.md#暗端与来源)。

- 指定 G08 绘制差值时，用 `cf.neuro_cmap("G08")` 配合上述对称色限。G08 反向后负紫、零白、正黄，图注同步说明。用于有实际中点的其他指标时，显式设置该中点。
- 缺失、背景与真实零值分开处理。直接给顶点、脑区或数组取色时，先用 `np.ma.masked_invalid(field)` 遮罩 NaN 和正负无穷，再归一化、取色。若新图约定缺失为灰色，每个相关色阶分别用 `.with_extremes(bad="#BFBFBF")`。已有图层沿用原缺失色和透明度。
- 需要原始分级时用 `cf.neuro_cmap("G07", discrete=True)`，配合实际分箱边界和 `BoundaryNorm`。按编号要求渐变时保持默认连续形式。无序标签用离散类别键。

### SimpleBrainPlot 脑区连续色

`SBP`、`SimpleBrainPlot` 和 `pySimpleBrainPlot` 指向同一色阶。按 [pySimpleBrainPlot 默认设置](https://github.com/LeiGuo0812/pySimpleBrainPlot/blob/15861f485be1ada76a7b2d79eb5cde6817ade7aa/pySimpleBrainPlot/plotBrain.py#L338-L349)和[采样代码](https://github.com/LeiGuo0812/pySimpleBrainPlot/blob/15861f485be1ada76a7b2d79eb5cde6817ade7aa/pySimpleBrainPlot/plotBrain.py#L166-L194)，在 Matplotlib `RdYlGn` 的 0.15 至 0.85 之间等距取样，含端点，保留 256 个色位。低端 `#E54E35`，归一化 0.5 处 `#FEFFBE`，高端 `#3FAA59`。完整 HEX 表见 [SBP 记录](../scripts/neuro_palettes.json)。保持原始 RGBA，不应用 N/G 的暗端提亮，也不要把截取比例当成数据的分位数阈值。

`cf.neuro_cmap("SBP")` 只提供色阶。已指定色限或多个子图共用范围时，优先使用共同的 `norm`。仅在复现[上游色限规则](https://github.com/LeiGuo0812/pySimpleBrainPlot/blob/15861f485be1ada76a7b2d79eb5cde6817ade7aa/pySimpleBrainPlot/plotBrain.py#L385-L400)且未指定范围时，用有效值的最小值和最大值。若有效值完全相同，显式映射到 0.5，避免 `Normalize()` 将它们映射到低端。全缺失时保留遮罩。

```python
import numpy as np
import cleanfig as cf
from matplotlib.colors import Normalize, to_hex

def sbp_positions(values, norm=None):
    x = np.ma.masked_invalid(np.ma.asarray(values, dtype=float))
    if not x.count():
        return x
    if norm is None and x.min() == x.max():
        return np.ma.array(np.full(x.shape, 0.5), mask=np.ma.getmaskarray(x))
    return (Normalize(clip=True) if norm is None else norm)(x)

cmap = cf.neuro_cmap("SBP")
norm = Normalize(vmin=-1, vmax=1, clip=True)
fills = cmap(sbp_positions([-1, -0.5, 0, 0.5, 1], norm))
assert to_hex(cmap(sbp_positions([3, 3]))[0]).upper() == "#FEFFBE"
```

- 按图谱标签匹配每个脑区的数值。用同一个 `norm` 和 `cmap` 绘制脑区与色条。每区一个数值，按值映射，禁止按区域顺序循环。独立排除内侧壁、背景与缺失区。
- 需要零点对应浅黄色时使用对称范围。`SBP_r` 反转全部 256 个原色位，两个中间色位互换，0.5 处为 `#FFFEBE`。保留该差异。红绿不代表临床好坏或实验角色。
- 直接调用 pySimpleBrainPlot 时，使用其默认 `cm` 和 `cmap_range` 即可。若传入已截取的 `cm=cf.neuro_cmap("SBP")`，须同时传 `cmap_range=(0.0, 1.0)`，避免重复截取。色值对照以 `matplotlib.colors.to_hex` 转换的 SVG 填色为准。

## EEG、ERP 与时频

- 新图中，标准和参照条件用相对冷色虚线，目标和靶刺激用相对暖色实线。波形和离散组别遵循[首选顺序与角色映射](implementation.md)，默认 D，已确认的项目配色优先。A 的神经影像组织和连续场色阶独立保留，指定 A 的类别色时用 neuro 的蓝、橙、绿。波形与时频共用事件零点和时间刻度，同列时对齐绘图区的左右边界。图内以细虚线标事件，淡色带标事先定义的分析窗。保留事件名、基线、窗名和峰值标注，图注交代精确定义。
- 保留采集和分析约定的极性、参考及基线。图注说明电极或 ROI、时间与振幅单位、朝上方向、差值顺序、被试数、试次汇总方式和区间定义。避免把跨试次变异写成跨被试区间，避免把逐点区间写成显著时段。
- 头皮图使用实际电极位置和真实参考。保证头型等比例，标鼻尖或方向，电极以小点显示。用小圈和引线在图内突出目标电极并标明电极名，图注写插值方法。配对比较共享对称色限和单位。头皮插值仅表示电极场，不表示源定位。
- 时频变化图按实际数据区分功率、dB 变化、比值或统计量。差值和 dB 变化可围绕零，原始功率用顺序色。对比图不可混用不同基线或互换单位。若叠加轮廓，在图注区分普通等值线与统计掩膜。

## 成像、网络与统计

- 脑切片和表面图确认模板空间、仿射、坐标、视角与左右方向，保留必要的 L/R 和位置标记。底图和统计图核对配准，不把缺失、掩膜外和零值混在一起。连续统计场、概率与离散标签分别处理。图注交代阈值、校正、掩膜及切片选择依据，仅陈述已有信息。
- 先按脑区 ID 查模块，再按模块查已确认的颜色。连接矩阵和网络图使用相同模块顺序，调换行序时颜色跟随模块。仓库连接示例固定使用 A 主题，自由配色的新模块按 K 色板规则选择。脑网络的模块颜色键、边符号与宽度、节点大小说明均随图保留。
- 矩阵数值独立映射。相关系数可用共同的 [−1,1] 色限，其他统计量按可比数据选共同界限。默认负值蓝、正值红，零近白。缺测用灰或掩膜。边符号另用实线和虚线。图注写明排序、边筛选、方向、宽度和节点大小含义。

## 配对图与森林图及相关图

- 同一批参与者的配对结果显示个体和连线，可加半小提琴或箱线及条件均值。
- 效应量森林图画点与区间，按差值 0 或比值 1 画参照线。保留逐行查值的估计值和区间列，用空列或嵌套网格对齐。
- 相关图保留 r、拟合斜率或已有的显著性标注。
