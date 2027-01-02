# 实现与色值

## 配色变更记录

- 绘图前从项目源文件、配色表、绘图参数或用户已确认的版本读取原始颜色、组别映射和各图层透明度。不要把叠加在白底、阴影或其他图层上的像素当成原色。无法确定原值时说明缺失，不自行猜测或覆盖。
- 角色只决定原色分配。未经用户明确授权，不修改色相、明度、饱和度及已有透明度。用户授权某一张图、某一色位或某一属性的改动时，范围限于该项，不自动扩展到共享色板、其他文件或整个技能。
- 授权改色时在交付说明或独立附件中展示下表。保持图内标注完整，不把变更说明塞进论文图。alpha 为不透明度，0 全透明，1 完全不透明。保留原有数值精度。不同通道、图层或透明度分别记录。

| 色板与色位 | 修改前 HEX | 修改前 alpha | 修改后 HEX | 修改后 alpha | 影响范围（文件、图号、面板、组别、图元） |
|---|---|---:|---|---:|---|
| 按实际改动逐项填写 | 原值 | 原值 | 新值 | 新值 | 列出实际受影响对象 |

只调整分配顺序时，色板值保持不变。若用户指定更换已确认的组色对应关系，按组列出前后映射。连续色阶提供受影响的锚点或采样区间和数量，并附逐点表。检查实际图元、图例、色条与各格式输出，未授权部分的色值和透明度必须相同。

## 首选色板与研究角色

用户指定和已有映射优先。普通双组默认 D，按 `cf.PREFERRED_PALETTES` 的顺序 **D → H → B2 → B5 → B7 → B11** 展示，随后为原顺序的 20 套 CR。`cf.BINARY_PALETTES` 列出全部 26 套，`cf.binary_palettes()` 提供原色色表。三组及以上优先用 [coloristr 的 CR 色板](#可选配色)。下表用于白底双组对照，以及明确指定 B 系列的多组图。

| 首选 | 对照或参照 · 偏冷 | 干预或重点 · 偏暖 | 第三组示例色（一参照、一重点、一普通组） | 处理方式 |
|---|---|---|---|---|
| D | #4575B4 蓝 | #D73027 红 | — | 仅双组，contrast |
| H | #606798 靛蓝 | #B83C72 玫红 | — | 仅双组，soft |
| B2 | #00A087 青绿 | #E64B35 朱红 | — | 仅双组，nrc-jade |
| B5 | #0073C2 钴蓝 | #EFC000 金黄 | #CD534C | 新图可加深色细边，默认黄线与点无黑边 |
| B7 | #00B0F0 亮青 | #B10DA1 洋红 | #00B050 | 洋红相对更暖，明度较低也保留分配 |
| B11 | #191970 午夜蓝 | #FF69B4 亮粉 | #1E90FF | 保留原配色前两色 |

D、H 沿用最初盲选的蓝红与靛蓝玫红，B2 来自后续生信试色的 ggsci NPG 色板。三套只恢复[原双组色位](https://github.com/LeiGuo0812/clean-research-figures/blob/5ab7b1c/skills/clean-research-figures/references/implementation.md)，不扩展为多分类或数值色阶。

先定位比较问题，再从设计说明或数据字典中确认组别。患者与健康人对比时患者为重点，患者内的干预试验则根据治疗分组区分。单独强调某组以显式指定为准。确保图例条目、点、线、区间、文字和外置图注对应同一分组。即使患者均值较低或效应不显著，角色也不改变。

每个独立分组变量用全研究的稳定 ID 调用一次 `cf.group_styles`，所有面板和图例按 ID 取样式，子集也复用同一张表，显示名称可另行翻译。双组身份已知时同时指定 `reference` 与 `focus`，检查返回的 `role`。例如 `Intervention` 与 `Sham` 不在自动匹配的组合中。已知假刺激为参照时按如下方式绑定。

```python
import cleanfig as cf

theme = cf.style(n_groups=2)
groups = ["Intervention", "Sham"]
styles = cf.group_styles(theme, groups, reference="Sham", focus="Intervention")
assert styles["Sham"].role == "reference"
assert styles["Intervention"].role == "focus"
```

- 两个参数都省略时，脚本只识别内置的双组组合，如 Sham 与 Active、健康对照与患者组、标准刺激与靶刺激。支持末尾样本量和部分含义一致的双语标签，如“患者组 Patients (n = 36)”与“健康对照 (HC) [N=41]”。未匹配时两组均为 `other`。遇到未匹配、组名冲突或剂量等限定词，先核对分组依据。
- 只有 A/B 代码且无可靠依据、同级细胞亚群或关系不明时，用 `focus=[]` 关闭自动识别。未固定映射的平级类别按标准化组名排序，六套首选依次取前 n 色（D、H、B2 限两组），CR 系列等距选取 n 个色位。
- 只显式给出一个角色时，剩余组均为 `other`。双组图中，另一组仍取配对的另一色，使用点划线。要固定参照的虚线圆点和重点的实线方点，显式给出两个角色。

**相对冷暖与原色锁定。** 先遵循用户明确指定和项目已确认的映射。新图从实际选中色板的前两种原色中为干预或重点组取偏暖色，为对照或参照组取偏冷色。六套双组首选均为第一色对照、第二色干预。保持原有透明度。

Python 以 HSV 色相环上距橙色 30° 的最短角距离比较冷暖。距离越近越偏暖，越靠近对侧的蓝色 210° 越偏冷。无彩色按中性处理，距离相同保持原序。这是复现本项目偏好的约定。两色都偏冷、都偏暖或很难分辨时，保留原色并用点形、虚实线和直接标注补充。

多臂图先固定参照。多个重点按标准化组名排序，首位使用主重点色，其余重点从剩余原色中由暖到冷选取。例如 `reference="A", focus=["C", "B"]` 时 B 为首个重点，调换列表顺序不会改变分配。上表第三组仅示范一参照、一重点之外的普通组，平级或多重点时另按上述方式分配。连续色阶、标准图谱色和已确认的 EEG 映射各自独立。

逐组检查图例、曲线、标记、置信带和末端数值。标注原本使用纯黑时继续用黑色，随组着色的标注跟随对应组。新建且未指定样式的浅色小字可用纯黑，极浅线条可加纯黑细边，不改变线和点的主色。图谱色另按[固定标签](atlas.md)匹配。

**复现旧图。** 优先沿用已确认的项目映射。`color_map` 只固定组别主色，要求覆盖该表所有组别（D、H、B2 限两组，其余为 1 至 `len(theme.c)` 组），各色互异且为当前 `theme.c` 中的原色。遇到重复色或主题外颜色，直接复用原项目映射。逐层读取并传入线、点、填充、置信带、描边、文字、图例和背景各自的颜色与 alpha。`edge`、`label_color` 和 `stroke()` 属于新样式建议，不能覆盖已有图元。下例假定对应关系已核实。

```python
import cleanfig as cf

t = cf.style("B5")
groups = ["Control", "Intervention"]
fixed = {"Control": "#0073C2", "Intervention": "#EFC000"}
styles = cf.group_styles(t, groups, reference="Control", focus="Intervention", color_map=fixed)
cells = ["B", "CD4 T", "CD8 T", "NK", "Mono", "DC"]
t = cf.style("B7")
cell_styles = cf.group_styles(t, cells, focus=[], color_map=dict(zip(cells, t.c)))
```

## 可选配色

普通多分类共 **23 套、155 个原始色位**，含 20 套 CR 和 3 套 B。`cf.palette_codes("g")` 和 `cf.CATEGORICAL_PALETTES` 按选色顺序列出编号，`cf.palettes()` 给出全名与色值。脑区分类另有 13 套，见[八类配色清单](selection.md)。

- **先按全研究的类别数 n 选板。** `cf.select_categorical(n)` 返回编号，`cf.style(n_groups=n)` 设置相应主题。单组保持 B5，两组用 D，3–7 组用 CR01，8–10 组用 CR12，11–15 组用 CR28。超过 15 组时分面或沿用项目映射，普通分类不循环。
- **按组绑定颜色。** 直接使用 `t = cf.style()` 时，`cf.group_styles(t, ids)` 在未传 `color_map` 时按完整分组数选择，两组用 D，三组及以上按容量用 CR。请从返回表取色，原主题 `t.c` 和 Matplotlib 默认颜色循环仍是 B5。需要主题与分组用同一套原色时，预先指定 `n_groups`。
- **固定方案。** 显式传入编号或全名会锁定色板，例如 `cf.style("B5")` 在三组及以上仍使用 B5。传 `color_map` 时先指定与现有映射匹配的主题。

### coloristr 平级多分类

| 原色数 | 可用编号 |
| ---: | --- |
| 4 | CR14、CR22、CR29 |
| 5 | CR02、CR05、CR06、CR08、CR10、CR16、CR24 |
| 6 | CR03 |
| 7 | CR01、CR04、CR07 |
| 8 | CR30 |
| 9 | CR34 |
| 10 | CR12、CR27 |
| 11 | CR35 |
| 15 | CR28 |

`cf.coloristr_palettes()` 返回[普通分类 CR 原色表](../scripts/palettes.json)。`cf.coloristr_colors("CR01")` 取完整原序，传入数量时等距取色，`reverse=True` 仅反转选出的顺序。平级类别的 `focus=[]` 使用相同取法。以 1 为起点，在首尾色位间等距取 n 个序号，正好一半时取偶数。只取一色时取首色。明确设定参照或重点时，改用[角色规则](#首选色板与研究角色)，从前两色分配主对照。已有固定映射优先。禁止插值、校色或改变已有透明度。脑区的循环规则另见[神经影像分类](atlas.md)。

```python
import cleanfig as cf

ids = ["G01", "G02", "G03", "G04", "G05"]
theme = cf.style(n_groups=len(ids))
keys = cf.group_styles(theme, ids, focus=[])
assert theme.name == "CR01"
assert tuple(keys[k].color for k in ids) == cf.coloristr_colors("CR01", 5)
```

色值和全名来自 [coloristr 原色表](https://github.com/LeiGuo0812/coloristr/blob/7434e8839e6d9bdeef101425c502f6914961e6b9/R/palettes.R#L4-L40)，按其 [R 取色规则](https://github.com/LeiGuo0812/coloristr/blob/7434e8839e6d9bdeef101425c502f6914961e6b9/R/color_utils.R#L7-L23)取子集，保留 8 位 HEX 的透明度通道。见 [MIT 许可](coloristr-LICENSE.md)。

### B 系列

| 方案 | 六个类别原色 | 出处 |
|---|---|---|
| B5 | #0073C2 · #EFC000 · #CD534C · #7AA6DC · #003C67 · #868686 | [ggsci · Journal of Clinical Oncology 风格色板](https://nanx.me/ggsci/reference/pal_jco.html) · [色值](https://github.com/nanxstats/ggsci/blob/master/R/palettes.R#L59-L66) |
| B7 | #00B0F0 · #B10DA1 · #FFC000 · #00B050 · #F8A19F · #C00000 | [Kumar et al. · Nature · 人乳腺细胞图谱](https://www.nature.com/articles/s41586-023-06252-9) · [色值](https://github.com/navinlabcode/HumanBreastCellAtlas/blob/main/R/figures/figure1.R#L100-L140) |
| B11 | #191970 · #FF69B4 · #FFD700 · #1E90FF · #9ACD32 · #FF8C00 | [Combes et al. · Cell · 泛癌免疫分型](https://www.sciencedirect.com/science/article/pii/S0092867421014264) · [色值](https://github.com/UCSF-DSCOLAB/pan_cancer_immune_archetypes/blob/main/scripts/10_feature_UMAP_IPI.py#L89-L108) |

六个原色来自表中公开代码，按已确认顺序保留。B11 的具名色已换算为 HEX。按当前研究定义分配类别含义。完整数据见 [bio_palettes.json](../scripts/bio_palettes.json) 和 `cf.bio_palettes()`。新图未指定的小字可用 `cf.label_ink(color)`，`cf.group_text(fig, theme)` 只提供建议。需要黑色的文字、数字和坐标轴用纯黑 #000000。辅助线和次要图元可用 #596570 或 #DCE2E6。

### 分类与连续色阶

分组主题与[连续色阶](continuous.md)独立。普通顺序色默认 S01、发散色 V01。CR 用于分类，coloristr 的连续色用 CS 或 CD 编号。B 系列配套色阶可直接按 B5S、B5V 等编号调用，复现整套旧主题用 `cf.style("B5", theme_scales=True)`。

脑图有 17 套顺序色和 14 套发散色。向 `cf.continuous_scale` 传入 `neural=True` 或 `theme=cf.style(neural_maps=True)`，单向强度默认 G04，差值默认 RDBU。混合图逐层指定 `cmap` 与 `norm`。脑区分类用 `cf.neuro_categories`，省略色板时沿用图谱原色，`palette="auto"` 优先选 CR，Yeo7 以外的内置图谱使用自选色板时还需 `cycle=True`。

## Python

依赖 Matplotlib 3.7+ 和 NumPy。将本技能的 [`scripts/`](../scripts/) 加到 Python 导入路径。使用[本地示例](templates.md)时也将技能根目录加入导入路径。分发复现代码时附上同一版本的完整目录，包含 `scripts/` 下的所有 Python 模块和 JSON 色表。非分类变量按[连续色阶规则](continuous.md)选色。下例假定已提供名为 df 的表格及核对后的 caption。

```python
import matplotlib as mpl
import matplotlib.pyplot as plt
import cleanfig as cf

with mpl.rc_context():
    theme = cf.style(neural_maps=True)
    groups = ["Target", "Standard"]
    keys = cf.group_styles(theme, groups, reference="Standard", focus="Target")
    fig, ax = plt.subplots(figsize=(89/25.4, 69/25.4), layout="constrained")
    for name in groups:
        s = keys[name]
        part = df.loc[df["group"] == name].sort_values("ms")
        ax.plot(part.ms, part.uv, color=s.color, ls=s.linestyle, lw=s.linewidth,
                path_effects=s.stroke(), label=name)
    ax.set(xlabel="Time (ms)", ylabel="Amplitude (µV)")
    ax.legend(title="Condition")
    annotations = cf.export(fig, "output/wave", caption, dpi=450)
    plt.close(fig)
```

- 上例为连续波形。绘制有离散测量点的双组随访曲线时，在 `ax.plot` 中另传 `marker=s.marker, mec=s.edge`，保留重点组方点和参照组圆点。旧图沿用原有描边。
- 多面板用 `cf.panel(fig, "A", 0.015, 0.98)` 添加大写编号，使用以左下为原点的画布相对坐标。预留编号空间。重复检测只覆盖 `cf.panel` 标记的编号，手工编号需另行核对。
- 先用 `cf.text_inventory(fig)` 逐条盘点可见的自由文字和标题，包括很短的数字、缩写、分散成几块的文字。返回 `(文字对象, 状态)`，其中 `review` 和 `title` 需结合图元自行判断。`panel` 为编号，`label:角色` 为已绑定标注，`caption:字母` 为已指定去向的图注。轴名、刻度、原生图例和表格等结构化内容另行核对。
- 再用 `cf.text_issues(fig, caption=caption)` 查看候选文字，清单为空也要盘点。返回的每一项是文字对象及原因，包括子画布、编号旁的自由文字和可能的解释段落。绘图助手结合图元自行区分题名和读数，不把清单交给用户审批。用 `ax.text`、`ax.annotate`、轴名或列标承载有效信息，勿将整句题名原样换接口。对于已知表头、方位或条件，可在创建时用 `cf.mark_label(text, "header")` 描述用途，不改变字号、颜色或透明度。说明句不能作为 `key`。原文为实验刺激或调查题干时可标记为 `event`。可用角色有 `header`、`condition`、`measure`、`location`、`statistic`、`key`、`event` 和 `unit`。
- 判定以[文字指向的对象](legend.md#逐项标注与面板说明)为准。新图将总体说明直接写进 `caption`。重绘时，如果原图已有独立浮动说明，用 `cf.panel_note(text, panel="B")` 把它归入图注中的（B）段。同一条说明若拆成多个对象，先合读再逐个指定去向。只标记 `fig.text` 和 `ax.text` 这类独立文字。原生标题、箭头注释和轴名直接在绘图源代码中按用途归位。图内统计标签使用 `cf.mark_label(text, "statistic")`。不要把总体检验或整页样本说明标成逐项读数。
- 多图合并时读取 **导出后** 的同名 `.md`，核对面板字母并整合成自然段后再传入 `cf.write_captions`。直接使用原始 `caption` 变量会丢失新转入的内容。原图里的说明已经用改写后的句子纳入图注时，复核后只保留一份，保留所有原始数值和指向。
- `cf.check` 对原生轴标题、全图与子画布标题执行专门诊断，色条标题例外。`cf.export` 不因文字疑点等待确认。对整段图注副本去重，归入明确的提问、解释和可识别的面板汇总。文字对象的可见性在返回前恢复，保存成品要用 `cf.export`，避免用另一次 `savefig` 把外置说明画回去。无法确定用途的标注原样保留。脚本不具备研究语境，不能仅凭导出成功宣称题名已全部移出。图内图例与色条标题保留，色条单位可用 `cb.set_label("µV")`。多页按[图册交付](legend.md#图册交付)另存图注并核对拼版。
- 返回的文字清单仅供辅助。对照原图逐项检查编号、轴名、刻度、单位、图例、注释、颜色、透明度与布局。`cf.export` 默认写出 450 dpi PNG、PDF、SVG 和同名 Markdown 图注，需提供非空图注。另附复现代码及所需的配色文件。

### 按编号调用脑图色阶

参见[脑图色阶、方向与适用范围](neuro.md#脑图色阶)。脑表面预览首选色板 G03，单向强度首选 G04。神经差值默认使用上例的 `theme.div` 与 `cf.signed_norm(delta_a, delta_b)`，也可给出有依据的对称色限 `limit`。下例明确指定概率图为 G02、两幅同单位差值图为 G08。先区分背景、缺失与真实零值，保留既有遮罩，排除无效数值。

```python
import numpy as np
from matplotlib.colors import Normalize
import cleanfig as cf

prob = np.ma.masked_invalid(probability)
fields = [np.ma.masked_invalid(field) for field in (delta_a, delta_b)]
prob_cmap = cf.neuro_cmap("G02").with_extremes(bad="#BFBFBF")
ax_prob.imshow(prob, cmap=prob_cmap, norm=Normalize(vmin=0, vmax=1))
norm = cf.signed_norm(*fields)
signed = cf.neuro_cmap("G08").with_extremes(bad="#BFBFBF")
for ax, field in zip((ax_a, ax_b), fields):
    ax.imshow(field, cmap=signed, norm=norm)
```

此例三层的缺失值均用灰色表示，只有 G08 差值图以白色表示零。已有项目按原约定保留各层颜色与透明度。按需用 `reverse=True` 反向，例如 `cf.neuro_cmap("G07", discrete=True, reverse=True)`。

G07 若按十分位分组，用同一参考总体的有限、未遮罩数值计算 11 个分位点 `edges`，并在所有可比面板共用。若有重复边界，先根据分析方案减少分箱数或使用预设阈值。边界严格递增时可用 `mpl.colors.BoundaryNorm(edges, 10, clip=True)` 搭配 `cf.neuro_cmap("G07", discrete=True)`。最大值归入末箱，超出参考范围的值归入首尾箱，须核实是否符合分析设定。

## 字体与字号

成稿宽度、字号下限、遮挡检查和自动重排请参阅[自动排版与复核](layout.md)。

英文与数字默认 Arial，中文默认微软雅黑（Microsoft YaHei）。`cf.style` 仅对整体缺少 Arial 发出专门警告。核查中英文常规体、粗体、缺字和实际回退，使用替代字体时告知用户。PDF 检查字体嵌入，SVG 保留文字节点并说明目标机所需字体、可编辑部分与内嵌位图。新图在白底上需要黑色的常规文字和轴线使用不透明的 #000000。已有图元的颜色、背景和透明度按原值保留。

- `cf.check` 与 `cf.export` 会调用 `cf.typography(fig)`，加粗并放大可见且启用的二维轴标签与刻度、色条标签与刻度、图例标题与条目。优先用 `cf.export`。如需 `savefig`，先完成文字归位、`cf.typography(fig)` 和 `cf.check(fig, strict=True)`，另写图注文件并复核最终页面。三维图可能跳过全部轴，逐项检查 X、Y、Z 轴标题和刻度。表头、手工列名及颜色键也要检查，需处理的文字用 `cf.key_label(text_object)` 标记。
- Matplotlib 表格默认会统一单元格字号，可能在渲染时缩小表头。要单独放大表头时先调用 `table.auto_set_font_size(False)`，再对表头文字调用 `cf.key_label`。渲染后核查字号和裁切，必要时调整列宽和间距。
- 第一次调用前设置未放大的基准字号。对同一对象反复检查只乘 1.1 一次，重建对象时勿把成稿字号再次作为基准。默认轴标题 8.25 → 9.075 pt，刻度与图例条目 7.35 → 8.085 pt，图例标题 8 → 8.8 pt，编号 10.5 → 11.55 pt。

## 其他工作流

跨语言取色时，按[连续色阶来源](continuous.md#暗端与来源)导出实际使用的显示色表。N/G 连续脑图从 `cf.neuro_cmap` 导出 4096 个显示色位，原始分级用 `discrete=True`。SBP 沿用原生 256 色。显示色表无需额外提亮。

沿用项目的 R、MATLAB、矢量编辑或脑图工具。自定义绘图同样按[实际观测与箱体两侧元素](statistics.md#箱线图)选择分布图和箱宽，按[成稿尺寸](layout.md#重排间距)量净距、编号与森林图侧栏。手工拼版时对齐可见边界。指定[逐行比例](layout.md#分行设置宽度比例)时，扣除各图外侧文字与色条再测主轴，导出后核对实际宽比。不要仅按子图文件或容器的总宽度验收。

以下默认样式仅用于新图中未指定的属性。R 用手动颜色、形状和线型映射，theme_classic 配合无框图例，用 plot.tag 或 patchwork 的 plot_annotation(tag_levels="A") 标大写字母，导出 cairo_pdf、svglite 和 ragg 位图。对 axis.text、axis.title、legend.title、legend.text 设纯黑、bold 和各自原字号的 1.1 倍。MATLAB 用固定 ColorOrder、手动标记、box off 和 tiledlayout，指定 XColor 与 YColor 为 [0 0 0]。按原值设置 FontWeight 和 FontSize，避免解释器自动倍率叠加。MATLAB 同时导出 SVG。两种环境都按字符使用 Arial 和微软雅黑，并单独写图注。组合图用 R 的 `plot.margin` 或 MATLAB 的 `TileSpacing`、`Padding` 分配空白，按[面板间留白](composition.md#面板间留白)检查最终图和拼版边界。
