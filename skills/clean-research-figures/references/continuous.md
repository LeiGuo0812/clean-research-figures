# 普通统计图的连续变量配色

依据变量的定义和研究问题选色。可比面板共用单位、变换、上下限、参照值与颜色方向。普通数值色阶共 **54 套**，包括 23 套顺序色、24 套发散色、4 套周期色和 3 套双变量矩阵。按[八类配色清单](selection.md)核对用途和完整编号。脑表面、头皮场、神经影像和脑连接另见[神经科学制图](neuro.md)。

## 暗端与来源

沿用审阅通过的显示色，核对两端、周期内部和二维分箱。禁止二次提亮或改写已有透明度。普通图的 54 套色阶有以下来源。

- **31 套文献色阶**（S、V、C、X）见[原表](../scripts/continuous_palettes.json)。来自 24 篇论文，其中 8 套取自作者代码、1 套读自矢量图、22 套从图中近似取样。正式色值用 `colors`。其中 15 套已按确认方案处理暗部，`source_colors` 仅供溯源。原始最低明度 L* 低于 36 的色阶保留 L* 59 及以上的锚点，暗部连续映射至最低约 36。S03、S05、S12 在近黑处沿原色轨迹插值。13 套首选中已处理 S03、S06、S08、S13、C05、X04、X06。S03 的高值为 #744475，X06 双高值格为 #5F515B。
- **7 套 coloristr 色阶**（CS、CD）按[审阅用显示色表](../scripts/coloristr_scales.json)绘制。跨语言复现时用 `cf.continuous_palettes()[code]["display_colors"]` 的 257 个采样色，避免从原始锚点重新插值。
- **6 套 B 系列配套色阶**取自 [B 系列原表](../scripts/bio_palettes.json)。B5S、B7S、B11S 用于顺序色，B5V、B7V、B11V 用于发散色。
- **10 套源自脑图的色阶**沿用[脑图显示规则](neuro.md#脑图色阶)。N/G 连续色阶使用 4096 个显示色位，RDBU 与 SBP 各用 256 色。普通图与脑图可用编号分别核对。

跨语言复现一维色阶时，从实际绘图使用的 `cmap` 导出 `cmap(np.arange(cmap.N))`，同步记录方向、变换、色限、参照点和缺失色。复现原论文时另核对作者的变换和色限。保留分类色、文字、坐标和已有图层的原值。

## 按变量选色

| 变量 | 调用方式 | 色号和检查项 |
| --- | --- | --- |
| 概率、响应率、单向强度 | `continuous_scale("seq", ...)` | **S01**，备选 S03、S06、S08、S13。默认高值更深，概率常用 0–1 |
| 正值且跨数量级的浓度或计数 | `continuous_scale("log", ...)` | 同上。0.1、1、10 等距，原值标注单位 |
| 差值、相关系数、已取对数的比值 | `continuous_scale("div", ...)` | **V01**，备选 V08、V12。负蓝正红，中心 0。相关系数通常用 −1 至 1 |
| 原始风险比、优势比、风险率比 | `continuous_scale("ratio", ...)` | 同上。默认参照 1。0.5 与 2 围绕 1 等距 |
| 时间相位、方向、无向朝向 | `continuous_scale("cyc", period=...)` | **C01**，备选 C05。周期分别可为 24 h、360°、180°，注明原点和单位 |
| 两项指标共同编码 | `bivariate_colors(...)` | **X04**（3×3）、X05（5×5）、X06（4×4）。两轴分别标明指标、单位和边界 |

上述 13 套为首选库，默认正向。用户指定和项目已确认的色号、方向优先。普通分类的 23 套色板与数值色阶独立。例如 `cf.style("B7")` 中 B7 控制分组，普通顺序色仍默认 S01。依据研究定义选择数值类型，不根据样本的正负猜测。

`cf.continuous_scale` 默认使用普通图色阶。传入 `neural=True` 或 `theme=cf.style(neural_maps=True)` 会启用脑图的 17 套顺序色和 14 套发散色，默认分别为 G04 与 RDBU。单独调用过 `cf.style(neural_maps=True)` 不改变后续函数的默认场景。混合图逐层指定 `cmap` 和 `norm`。传入脑图主题后，如需普通图或周期色，显式传 `neural=False`。

双变量推荐从 X04 开始。已有分析分箱时，`cf.bivariate_colors` 按两轴边界数量自动匹配上述矩阵。显式指定色号时仍需与两轴的分箱数一致。保留原分析阈值，不能为迁就色板改变分箱。周期色有明度变化，避免将明度同时解释为幅度。

- `cf.PREFERRED_CONTINUOUS` 给出四类首选编号，`cf.continuous_palettes(preferred_only=True)` 返回这 13 套。省略参数可查全部 54 套。用 `cf.palette_codes("s")`、`"v"`、`"c"`、`"x"` 分别查顺序、发散、周期、双变量编号，清单的展示顺序不改变默认值。
- `palette` 在指定场景与变量类型内优先于主题。复现 B 系列整套旧图可用 `old = cf.style("B7", theme_scales=True)`，再把 `theme=old` 传给 `continuous_scale`。需要隔离不同图件的全局设置时用 `with mpl.rc_context():`。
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

theme = cf.style("B7")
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

change = cf.continuous_scale("div", palette="CD04", limits=(-3, 3))
ratio = cf.continuous_scale("ratio", limits=(0.25, 4))
conc = cf.continuous_scale("log", palette="S06_r", limits=(0.1, 10))
phase = cf.continuous_scale("cyc", palette="C03", origin=0, period=24)
preview = cf.continuous_scale("seq", palette="CS10", neural=True, limits=(0, 1))
```

原始比值色条用 `[0.25, 0.5, 1, 2, 4]` 并显示原始比值。对数浓度的填色等值线可用 `levels=np.geomspace(0.1, 10, 16)`。周期色标保留两端对应的等价时刻。需要改变周期起点时设置 `origin`。

CS10 仅入选脑图顺序色，示例用于脑表面预览。它的明度先升后降，定量比较单向强度时优先选明度单调的 G04。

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
