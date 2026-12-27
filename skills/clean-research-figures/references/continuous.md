# 普通统计图的连续变量配色

依据变量的定义和研究问题选色。可比面板共用单位、变换、上下限、参照值与颜色方向。脑表面、头皮场、神经影像和脑连接见[神经科学制图](neuro.md)。

## 暗端与来源

正式绘图使用已校正的色阶，两端、周期内部和二维分箱都检查。46 套中原始最低明度 L* 低于 36 的 25 套已处理。对这些色板，L* 59 及以上的锚点保留，暗部连续映射至最低约 36。S03、S05、S12 在接近黑色处沿原色轨迹插值，色相和饱和度也可能随之变化。其余 21 套保持原色。这是本技能的显示选择。

13 套首选中调整了 S03、S06、S08、S13、C05、X04、X06。S03 的来源名称沿用盲选记录，高值现为 #744475。X06 双高值格现为 #5F515B。其余 6 套首选未改。

跨语言复用普通色阶时，读取[普通色表](../scripts/continuous_palettes.json)的正式 `colors`，不再提亮，`source_colors` 仅供溯源。[N/G 连续脑图](neuro.md#脑图色阶)另用 4096 色显示表，SBP 保留 256 色。不要覆盖分类色、脑图颜色、文字、坐标或已有图的色值。只有明确复现早期主题时才调用 `theme_scales=True`，该兼容入口保留旧图原配色阶。

## 按变量选色

| 变量 | 调用方式 | 色号和检查项 |
| --- | --- | --- |
| 概率、响应率、单向强度 | `continuous_scale("seq", ...)` | **S01**，备选 S03、S06、S08、S13。默认高值更深，概率常用 0–1 |
| 正值且跨数量级的浓度或计数 | `continuous_scale("log", ...)` | 同上。0.1、1、10 等距，原值标注单位 |
| 差值、相关系数、已取对数的比值 | `continuous_scale("div", ...)` | **V01**，备选 V08、V12。负蓝正红，中心 0。相关系数通常用 −1 至 1 |
| 原始风险比、优势比、风险率比 | `continuous_scale("ratio", ...)` | 同上。默认参照 1。0.5 与 2 围绕 1 等距 |
| 时间相位、方向、无向朝向 | `continuous_scale("cyc", period=...)` | **C01**，备选 C05。周期分别可为 24 h、360°、180°，注明原点和单位 |
| 两项指标共同编码 | `bivariate_colors(...)` | **X04**（3×3）、X05（5×5）、X06（4×4）。两轴分别标明指标、单位和边界 |

上述 13 套为首选库。默认使用正向。分组主题 D → H → B2 → B5 → B7 → B11 与数值色阶独立。已确认的项目映射和用户明确指定的色号、方向优先。普通图用 `cf.style("H")` 时，H 控制分组，未另指定色图的标量图层使用 S01。数值类型依据研究定义选择，不根据样本的正负猜测。

`cf.continuous_scale` 省略 `palette` 和 `theme` 时，`seq` 与 `log` 使用 S01，`div` 与 `ratio` 使用 V01，`cyc` 使用 C01。即使此前已调用 `cf.style(neural_maps=True)`，这组默认值也保持不变。混合图逐层指定 `cmap` 和 `norm`，按需为神经图层传入相应主题。

双变量推荐从 X04 开始。已有分析分箱时，`cf.bivariate_colors` 按两轴边界数量自动匹配上述矩阵。显式指定色号时仍需与两轴的分箱数一致。保留原分析阈值，不能为迁就色板改变分箱。周期色有明度变化，避免将明度同时解释为幅度。

- `cf.PREFERRED_CONTINUOUS` 给出四类首选编号，`cf.continuous_palettes(preferred_only=True)` 返回 13 套色值及出处。其余 33 套可按原编号调用，用于复现和明确指定的任务。
- 复刻原主题的连续色阶时使用 `old = cf.style("H", theme_scales=True)`，并把 `theme=old` 传给 `continuous_scale`。指定 `palette` 时优先使用该编号。需要隔离不同图件的全局设置时用 `with mpl.rc_context():`。
- `cf.continuous_palettes()` 返回[色值、论文、图号、方法和来源](../scripts/continuous_palettes.json)。35 篇论文中，9 套取自作者代码，3 套读自矢量图，34 套取自已发表图像。图像取样是近似值。图中的连续色阶按锚点插值，复现原论文时另核对作者的变换和色限。
- `palette="S06_r"` 与 `palette="S06", reverse=True` 等效。反向只更换颜色顺序，数据、符号、参照点、坐标与色限不变。图与色条始终使用同一个映射。跨图不要交换同一含义的颜色方向。
- 将可比数据一并传给函数以计算共享范围，或指定固定 `limits`。差值默认围绕参照值对称，原始比值用对数对称范围。若中心为 1，比值上下限乘积必须为 1。两侧不对称的差值色限需有明确依据。常数数据请提供有意义的固定范围，避免制造差异。
- 对数和原始比值只接受正值。在调用前核对零值、负值和缺失机制，禁止为取对数任意加常数。掩码、NaN 和无穷不参与范围估计，缺失色默认 `#BFBFBF`，不能与零值混淆。检查超出色限的值，用色条延伸端或图注明确处理方式。散点图若需保留颜色缺失的点，设置 `plotnonfinite=True` 并说明缺失标记。
- 用大写面板编号，保留单位、色条刻度和图内数值，说明放入独立图注。检查亮度、灰度、红绿色觉差异和浅色点在白底上的可见性。颜色接近时辅以轮廓、点形或数值。

## Python 示例

下面演示同一组模拟数据在两幅图中共用一条色标。调用 `continuous_scale` 后将返回的 `cmap` 和 `norm` 同时传给图层，不再传入第二套色限。

```python
import numpy as np
import matplotlib.pyplot as plt
import cleanfig as cf

theme = cf.style("H")
a = np.array([[0.12, 0.4], [0.55, 0.8]])
b = np.array([[0.31, 0.7], [0.79, 0.92]])
scale = cf.continuous_scale("seq", a, b, limits=(0, 1), theme=theme)
fig, axes = plt.subplots(1, 2, figsize=(6, 2.8), layout="constrained")
for ax, field, panel in zip(axes, [a, b], "AB"):
    im = ax.imshow(field, **scale)
    ax.set(xticks=[0, 1], yticks=[0, 1], xlabel="Time (h)", ylabel="Dose (mg)")
    cf.key_label(ax.text(-0.2, 1.04, panel, transform=ax.transAxes))
cb = fig.colorbar(im, ax=axes, ticks=[0, 0.5, 1])
cb.set_label("Probability")
cf.check(fig)

change = cf.continuous_scale("div", palette="V12", limits=(-3, 3))
ratio = cf.continuous_scale("ratio", limits=(0.25, 4))
conc = cf.continuous_scale("log", palette="S06_r", limits=(0.1, 10))
phase = cf.continuous_scale("cyc", origin=0, period=24)
```

原始比值色条用 `[0.25, 0.5, 1, 2, 4]` 并显示原始比值。对数浓度的填色等值线可用 `levels=np.geomspace(0.1, 10, 16)`。周期色标保留两端对应的等价时刻。需要改变周期起点时设置 `origin`。

## 双变量图例

色表的列从左到右表示第一项指标递增，行从下到上表示第二项指标递增。分箱左闭右开，最后一箱含右端点。超界和缺失的组合使用缺失色，核对两者各自的数量。以下示例两项指标均在 0–1 之间，实际作图按研究定义选定分箱界限。

```python
code = "X04"
ny, nx = np.shape(cf.continuous_palettes()[code]["colors"])
xe, ye = np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)
opts = dict(palette=code, x_edges=xe, y_edges=ye)
colors = cf.bivariate_colors(a, b, **opts)
u, v = np.meshgrid((xe[:-1]+xe[1:])/2, (ye[:-1]+ye[1:])/2)
key = cf.bivariate_colors(u, v, **opts)
fig, (ax, legend) = plt.subplots(1, 2, figsize=(6, 3), layout="constrained")
ax.imshow(colors, origin="lower", interpolation="nearest")
ax.set(xlabel="Time (h)", ylabel="Dose (mg)", xticks=[0, 1], yticks=[0, 1])
legend.pcolormesh(xe, ye, key, edgecolors="white", linewidth=0.8)
legend.set(xlabel="Marker 1", ylabel="Marker 2", xticks=xe, yticks=ye, aspect="equal")
cf.check(fig)
```

`reverse_x=True` 或 `reverse_y=True` 可独立切换两个轴的颜色方向，`palette="X04_r"` 同时反转两轴。图层与图例复用同一组参数。
