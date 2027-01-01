# 神经科学制图

读图顺序通常从时间或空间主效应到条件与个体差异，最后到效应量或行为关联。只选任务实际需要的面板，不补无关图。面板安排独立于组别配色、脑区分类与连续色阶。

标准图谱沿用[九套图谱原色](atlas.md#九套图谱原色)。需要自选脑区、网络或模块颜色时，按[十三套入选分类色](atlas.md#十三套入选分类色)选择，优先使用 coloristr 的 CR 系列。脑区较多时可按完整图谱顺序循环使用原色。按分区 ID 绘制边界，跨面板复用同一映射。脑沟阴影只影响显示，色键使用原值。普通分组、脑区类别和连续数值分别选色。

## 脑图色阶

已有项目保留已确认的色阶、方向和透明度。新图按数值含义选择。混合图逐层指定 `cmap` 和 `norm`，每条色条复用对应图层的映射。完整编号见[八类配色规则](selection.md)。入选清单的首项不改变下列默认用途。

| 用途 | 默认编号 | 调用方式 |
|---|---|---|
| 脑表面预览 | G03 | `cf.neuro_cmap()` |
| 单向强度、概率或功率 | G04 | `cf.continuous_scale("seq", field, neural=True)` |
| 带方向的差值 | RDBU | `cf.continuous_scale("div", field, neural=True)`，负蓝、零近白、正红 |

- `cf.palette_codes("ns")` 列出 17 套脑图顺序色，`cf.palette_codes("nv")` 列出 14 套脑图发散色。要查全部 31 套的色表记录，用 `cf.neuro_palettes(include_variants=True)`，以便同时列出 N10。
- 选用其他入选色阶时，传 `neural=True` 和 `palette`，例如 `cf.continuous_scale("seq", field, neural=True, palette="CS10")`。按数据有无参照点明确选用顺序或发散模式，即使两个编号的色样相同也要按用途调用。相位按实际周期调用 `cf.continuous_scale("cyc", field, neural=False, period=period)`。
- 用 `t = cf.style(neural_maps=True)` 时，`t.seq` 为 G04，`t.div` 为 RDBU。普通分组按 `cf.group_styles` 的完整组数选色，两组默认 D，普通多组按类别数优先选 CR。调用 `cf.continuous_scale` 时传入该主题对象 `theme=t` 也可选中脑图场景。若省略 `theme`、`neural` 和 `palette`，顺序和发散分别使用普通色阶 S01 和 V01。
- 可比差值图层共用零中心对称色限。可直接传入多个数据场，或将 `t.div` 与 `cf.signed_norm(field1, field2)` 配合使用。仅指定色阶无法固定零点。

```python
import cleanfig as cf

field1, field2 = [-2, 0, 1], [-1, 0, 3]
scale = cf.continuous_scale("div", field1, field2, neural=True, palette="CD04")
norm = scale["norm"]
assert norm(0) == 0.5
assert (norm.vmin, norm.vmax) == (-3, 3)
```

### 色表来源与显示

- CS09、CS10、CS11、CS12 与 CD04、CD06、CD07、CD08、CD09 直接使用 [coloristr 试色记录](../scripts/coloristr_scales.json)中的 257 个色位。S01、S06、S02、S05、S12 与 V01、V12、V09 沿用[普通色表](../scripts/continuous_palettes.json)。B5S、B5V、B7V、B11V 取自[配套色阶](../scripts/bio_palettes.json)。这些色阶按入选显示值使用，不叠加脑图暗端处理。
- RDBU 沿用经暗端提亮的 `RdBu_r`。N/G 系列与 SBP 的原始锚点、图源和取色方法见 [neuro_palettes.json](../scripts/neuro_palettes.json)。下表列出这一文件内各色阶从低到高的方向。N03 源于分类色，G04、G07 源于有序色，连续形式来自试色图。原文中的组别、单位、数据范围和阈值只适用于原研究。

| 编号 | 低值 → 高值 | 选择依据 |
|---|---|---|
| G03 | 冰川蓝 → 藕紫 | 高值端明度略有回升。首选脑表面预览，精细比较强度优先用 G04 |
| G04 | 淡金 → 陶红 → 桑葚 | 首选单向强度，也可取原六色画六个有序等级 |
| N03 | 琥珀 → 玫红 → 深梅 | 单向强度，暖色，亮度跨度大 |
| G01 | 奶白 → 玫红 → 深紫红 | 非负强度、功率或概率，低值近白 |
| G02 | 粉雾 → 雾蓝 → 深海 | 单向强度、概率和热图，冷色 |
| G07 | 金黄 → 浅金 → 淡紫 → 紫罗兰 | 原十阶适合分位组。明度先升后降，中部没有白色零点 |
| N10 | 兰花 → 冰青 | G03 系列的双色版本，按编号单独调用 |
| G08 | 金黄 → 白 → 深紫 | 有明确定义的中点。用于差值时负黄、零白、正紫，标明对比方向 |
| SBP | 红 → 浅黄 → 绿 | 按脑区展示连续数值，复现 pySimpleBrainPlot 默认配色。反向用 `SBP_r` |

**N/G 系列的暗端处理。** 对 N03、G01、G02、G04、G07、G08 使用柔和的暗部提亮。G03 和 N10 全程较浅，保持原样。G08 保留金黄色和白色中点。用同一色阶对象绘制数值图层与色条，保持色限、数据符号、阈值与透明度。保留脑沟和脑回的明暗层次，避免再对整张图片加亮。

| 连续色阶 | 深色端 |
|---|---|
| N03 | #63396E |
| G01 | #712F93 |
| G02 | #40597A |
| G04 | #984E67 |
| G07 | #8B339D |
| G08 | #8B329D |

用 `cf.neuro_cmap("N03")` 获取连续渐变。仅绘制离散等级时使用 `discrete=True` 读取分级色块。分组色和普通统计图的连续色阶独立设置。

**反向按需调用。** `cf.neuro_cmap("G03")` 从冰川蓝到藕紫，`cf.neuro_cmap("G03_r")` 或 `cf.neuro_cmap("G03", reverse=True)` 从藕紫到冰川蓝。所有编号均支持，两种写法同时使用只反转一次。配合 `discrete=True` 可反转离散色。根据项目约定和高低值应对应的颜色选方向。可比面板共用方向，色条刻度仍按低到高排列，保持数据、归一化和分箱边界不变。

**编号说明。** N10 归入 G03 系列。其原始双色为兰花色 #C777B0 和冰青色 #6FCBDC，与 G03 五色反向的色值略有不同。选定 N10 或复现该色阶时用 `cf.neuro_cmap("N10")`。可从 `cf.neuro_palettes(include_variants=True)["N10"]["colors"]` 读取原色。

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

- 新图中，标准和参照条件用相对冷色虚线，目标和靶刺激用相对暖色实线。波形和离散组别遵循[首选顺序与角色映射](implementation.md)。已有项目沿用已确认的配色，新图两组默认 D，三组及以上优先选容量足够的 CR 色板。波形与时频共用事件零点和时间刻度，同列时对齐绘图区的左右边界。图内以细虚线标事件，淡色带标事先定义的分析窗。保留事件名、基线、窗名和峰值标注，图注交代精确定义。
- 保留采集和分析约定的极性、参考及基线。图注说明电极或 ROI、时间与振幅单位、朝上方向、差值顺序、被试数、试次汇总方式和区间定义。避免把跨试次变异写成跨被试区间，避免把逐点区间写成显著时段。
- 头皮图使用实际电极位置和真实参考。头型等比例，标鼻尖或方向。配对比较共享对称色限和单位，独立图注写明插值方法。头皮插值仅表示电极场，不表示源定位。
- **重点电极**按通道名匹配原投影坐标，直接将该点设为深红实心（`#8B0000`），加纯白外圈（`#FFFFFF`），两者默认不透明。模板使用直径 5.6 pt 的圆形标记和 1.1 pt 白色描边。每个导联只画一个点，普通电极不变。标记颜色独立于头皮数值和分组配色，不改变电位、插值、等值线、色标或现有项目映射。
- **电极名在点的正上方居中**，以点和白圈的外缘为基准留空，黑色粗体字可用细白描边。基于同一电极坐标向上偏移，横坐标保持一致。禁止连到图外、加引线或移到相邻电极。检查电极名、白圈与头皮轮廓、邻近电极及其他标签之间的距离。空间不足时统一放大各头图或重排，不能删标注、移动电极或压缩头型。保留原有振幅及单位。
- [头皮图模板](../templates/eeg_topomap.py)的 `draw(names, xy, values, highlight=("Pz", "Fz", "Cz"))` 可标多个电极。默认标 Pz，示例各图右下角读数取第一个指定的电极，并在独立图注中说明。`highlight_color` 可复用明确指定的重点色。
- 时频变化图按实际数据区分功率、dB 变化、比值或统计量。差值和 dB 变化可围绕零，原始功率用顺序色。对比图不可混用不同基线或互换单位。若叠加轮廓，在图注区分普通等值线与统计掩膜。

## 成像、网络与统计

- 脑切片和表面图确认模板空间、仿射、坐标、视角与左右方向，保留必要的 L/R 和位置标记。底图和统计图核对配准，不把缺失、掩膜外和零值混在一起。连续统计场、概率与离散标签分别处理。图注交代阈值、校正、掩膜及切片选择依据，仅陈述已有信息。
- 先按脑区 ID 查模块，再按模块查已确认的颜色。连接矩阵和网络图使用相同模块顺序，调换行序时颜色跟随模块。仓库连接示例中的三个模拟模块使用 CR01 的第 6、2、4 色，分别表示视觉（蓝 `#007aff`）、感觉运动（橙 `#ff9500`）、默认网络（绿 `#4cd964`）。这组对应关系仅用于三个模拟模块。完整 Yeo7 或其子集按[七网络固定色位](atlas.md#十三套入选分类色)取色。脑网络的模块颜色键、边符号与宽度、节点大小说明均随图保留。
- 矩阵数值独立映射。相关系数可用共同的 [−1,1] 色限，其他统计量按可比数据选共同界限。默认负值蓝、正值红，零近白。缺测用灰或掩膜。边符号另用实线和虚线。图注写明排序、边筛选、方向、宽度和节点大小含义。

## 配对图与森林图及相关图

- 同一批参与者的配对结果显示个体和连线，可加半小提琴或箱线及条件均值。
- 效应量森林图画点与区间，按差值 0 或比值 1 画参照线。保留逐行查值的估计值和区间列，用空列或嵌套网格对齐。
- 相关图保留 r、拟合斜率或已有的显著性标注。
