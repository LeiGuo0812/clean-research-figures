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

优先级从高到低为 **D → H → B2 → B5 → B7 → B11**。新项目默认 D。cf.style() 与 cf.style("D") 均使用 contrast，cf.style("H") 使用 soft。多套对照按 cf.PREFERRED_PALETTES 的顺序选取。项目已有配色或用户指定时沿用指定方案。下表针对白底和有明确对照关系的图。

D 适合经典统计图和临床研究，H 适合柔和的多面板组图，B2 适合生物医学与干预研究，B5 适合强调组间对比，B7 适合多组分类与散点图，B11 适合突出重点条件。

| 首选 | 对照或参照 · 偏冷 | 干预或重点 · 偏暖 | 第三组示例 | 处理方式 |
|---|---|---|---|---|
| D | #4575B4 蓝 | #D73027 红 | #555555 | 两色明度接近，用线型和点形强调 |
| H | #606798 靛蓝 | #B83C72 玫红 | #318980 | 两色明度接近，保留原顺序 |
| B2 | #00A087 青绿 | #E64B35 朱红 | #3C5488 | 朱红用于重点，青绿用于参照 |
| B5 | #0073C2 钴蓝 | #EFC000 金黄 | #CD534C | 为黄线与点添加深色细边 |
| B7 | #00B0F0 亮青 | #B10DA1 洋红 | #00B050 | 洋红相对更暖，明度较低也保留分配 |
| B11 | #191970 午夜蓝 | #FF69B4 亮粉 | #1E90FF | 保留原配色前两色 |

先定位比较问题，再从设计说明或数据字典中确认组别。患者与健康人对比时患者为重点，患者内的干预试验则根据治疗分组区分。单独强调某组以显式指定为准。确保图例条目、点、线、区间、文字和外置图注对应同一分组。即使患者均值较低或效应不显著，角色也不改变。

在每个独立分组变量上只调用一次 cf.group_styles(theme, groups, reference=参照ID, focus=重点ID)。多重点可传名称列表。将完整映射用于所有面板，按原始 ID 取色，显示名称可另做翻译。遇到面板只显示其中一组时也复用这张表。缺少角色信息时，只对明确的双组名组合自动分配，例如 Sham 与 Active、健康对照与患者组、标准刺激与靶刺激。A/B 代码、同级细胞亚群或关系不明时均作平级类别。focus=[] 可关闭自动识别。只显式提供一个角色时，剩余组按普通组处理。若只有两组，另一组仍使用原配对的另一色。建议同时明确两个角色，以固定线型和点形。

优先用稳定的原始 ID 绑定配色。若只有显示标签，自动识别支持末尾的样本量和含义一致的中英双语组名，如“患者组 Patients (n = 36)”与“健康对照 (HC) [N=41]”。组名存在冲突或带有剂量等额外限定时，先核对分组，再显式指定。

**相对冷暖与原色锁定。** 先遵循用户明确指定和项目已确认的映射。新图只在 `theme.c` 前两种原色间比较相对冷暖。干预或重点取偏暖的一色，对照或参照取偏冷的一色。当前六套首选均为第一色对照、第二色干预。D、B2、B7 的重点色明度反而较低，仍按上表分配。禁止按明度再次交换组色或改变原有透明度。

Python 的比较约定为取 HSV 色相环上距橙色 30° 的最短角距离。距离越近越偏暖，越靠近对侧的蓝色 210° 越偏冷。无彩色按中性处理，距离相同保持原序。这是复现本项目偏好的约定。两色都偏冷、都偏暖或很难分辨时，保留原色并用点形、虚实线和直接标注补充。对比明确的多臂图先固定参照和首个重点，其余重点从剩余原色中按相对冷暖依次选取，不挤占参照色。其余同级类别、连续色阶、标准图谱色和已确认的 EEG 映射各自独立。

逐组检查图例、曲线、标记、置信带和末端数值。标注原本使用纯黑时继续用黑色，随组着色的标注跟随对应组。新建且未指定样式的浅色小字可用纯黑，极浅线条可加纯黑细边，不改变线和点的主色。图谱色另按[固定标签](atlas.md)匹配。

**复现旧图。** 已有映射优先。按原组名固定颜色，角色仅影响点形和线型。`color_map` 只固定主题内的色值，各图元的 alpha 仍按原值传入。已有颜色若不在主题内，沿用原项目映射，无需套用主题。未传映射时，平级类别按标准化组名稳定排序。

```python
t = cf.style("D")
groups = ["Control", "Intervention"]
styles = cf.group_styles(t, groups, color_map=dict(zip(groups, t.c)))
cells = ["B", "CD4 T", "CD8 T", "NK", "Mono", "DC"]
t = cf.style("B2")
cell_styles = cf.group_styles(t, cells, focus=[], color_map=dict(zip(cells, t.c)))
```

第 01–12 题 D 的六色为 #4575B4、#D73027、#555555、#1B9587、#C47E0B、#8856A7，H 为 #606798、#B83C72、#318980、#9165AB、#C38346、#495673。第 00 题 H 波形使用 #7884B4 和 #A13D69，置信带为 #B4C0E4 和 #F0C0CC，alpha 为 0.61。第 00 题 D 线色与各自置信带同色，alpha 为 0.23。`cf.blind_eeg_colors("H")` 或 `cf.blind_eeg_colors("D")` 返回该题的线色、带色和 alpha。

## 兼容旧图的配色

普通图的分组主题与[连续色阶](continuous.md)独立。默认采用 S01 和 V01。需要复现本节及下文 P、B 系列原配的顺序色和发散色时，使用 `cf.style(编号, theme_scales=True)` 并复用返回对象的 `.seq`、`.div`。普通分类主题启用 neural_maps=True 时首选 G04 强度色及零中心蓝红发散色。点名 A 或 neuro 时保留 A 的 Blues_light。`theme_scales` 仅影响普通统计图。

| 方案 | 类别 1 | 类别 2 | 类别 3 | 有符号连续场 | 非负强度 |
|---|---|---|---|---|---|
| contrast | #4575B4 | #D73027 | #555555 | #235896 → #FAFAFA → #BC2523 | Blues |
| soft | #606798 | #B83C72 | #318980 | #484878 → #FAFAFA → #A13D69 | BuPu |
| neuro | #0072B2 | #D55E00 | #009E73 | RdBu_r_light，负蓝正红 | Blues_light |

常规文字、数字与坐标轴使用纯黑 #000000。辅助线和次要图元可以使用 #596570 或 #DCE2E6。超过三类先考虑分面、不同标记与分组顺序。神经场优先使用 neuro 的发散色，与同页类别色分开。

## 可选配色

下表给出前三个类别色。完整六色、发散色节点、顺序色与命名见 [palettes.json](../scripts/palettes.json)。P1–P5 参考论文中的色彩关系，色值针对白底重新设定，没有逐像素取色。P6 使用原类别色，发散色单独设计。

| 编号 | 第一组 | 第二组 | 第三组 | 适合的对照 | 配色依据 |
|---|---|---|---|---|---|
| P1 | #28648C | #C64E43 | #626B80 | 雨云图、ERP | [Pinotsis 等，图 5](https://www.frontiersin.org/journals/psychiatry/articles/10.3389/fpsyt.2022.938694/full#F5) 的蓝红两组 |
| P2 | #107A78 | #AE386F | #60659B | 两种条件、纵向随访 | [Bailes 等，图 2](https://elifesciences.org/articles/86453#fig2) 的青绿与洋红 |
| P3 | #694D99 | #BA5A18 | #5B6974 | 模型轨迹和参照 | [Nicholas 等，图 1B](https://elifesciences.org/articles/81679#fig1) 的紫、橙与灰 |
| P4 | #145D65 | #A37109 | #C64F60 | 三组网络和状态 | [Liu 等，图 4](https://elifesciences.org/articles/99997#fig4) 的青绿、金黄与鲑红 |
| P5 | #293F71 | #1983A1 | #A67212 | 双蓝时间序列、第三组对照 | [Delamare 等，图 3](https://elifesciences.org/articles/88053#fig3) 的深蓝、浅蓝与黄 |
| P6 | #1B9E77 | #D95F02 | #7570B3 | 模块和分类填色 | [ColorBrewer Dark2](https://colorbrewer2.org/?n=6&scheme=Dark2&type=qualitative) 的六个类别色 |

P5 的双蓝用虚实线或点形加强区分，正负连续场另用蓝白金。P6 的第五、第六色较亮，避免以亮色书写小字。图中优先用形状、位置和线型补充色彩编码，必要时检查灰度打印。

P6 的六个分类色取自 [ColorBrewer Dark2](https://colorbrewer2.org/?n=6&scheme=Dark2&type=qualitative)，保留原始色值。ColorBrewer 由 Cynthia A. Brewer 和 Mark Harrower 设计，见 [ColorBrewer 上游许可](ColorBrewer-LICENCE.txt)。本项目另配 P6 的发散色阶。

## 生物信息学配色

按编号直接调用 cf.style("B1") 至 cf.style("B12")。六个类别色均从公开代码中选取并重排。映射到当前数据时按研究问题确定类别顺序，不继承原论文中的细胞类型含义。顺序色和发散色分别用于单向强度、正负对照。单细胞数据的多个面板固定用同一类别色，表达分数和标准化分数用各自独立的色条。

| 方案 | 六个类别原色 | 出处 |
|---|---|---|
| B1 | #43B9F9 · #FF7D7D · #1FBF82 · #A983F2 · #FFB55C · #262C6B | [Granja 等，ArchR](https://www.nature.com/articles/s41588-021-00790-6) 的 [palHeme](https://github.com/GreenleafLab/ArchR_2020/blob/master/Code/ArchR_PostAnalysis_Large_Heme_Analysis.R#L100-L140) |
| B2 | #00A087 · #E64B35 · #3C5488 · #4DBBD5 · #F39B7F · #8491B4 | [ggsci 的 Nature Reviews Cancer 风格色板](https://nanx.me/ggsci/reference/pal_npg.html) 的[前六色](https://github.com/nanxstats/ggsci/blob/master/R/palettes.R#L8-L15) |
| B3 | #75659D · #DF9DB8 · #97C9D3 · #E3964E · #3F8DC1 · #4FA65B | [Liao 等，单细胞免疫图谱](https://www.nature.com/articles/s41591-020-0901-9) 的 [T 细胞色板](https://github.com/zhangzlab/covid_balf/blob/master/tcr_fig.R#L270-L298) |
| B4 | #54B0E4 · #F781BF · #8DD3C7 · #BC9DCC · #FB9A99 · #B2DF8A | [CellChat · Nature Protocols](https://www.nature.com/articles/s41596-024-01045-4) · [色值](https://github.com/jinworks/CellChat/blob/main/R/visualization.R#L30-L48) |
| B5 | #0073C2 · #EFC000 · #CD534C · #7AA6DC · #003C67 · #868686 | [ggsci · Journal of Clinical Oncology 风格色板](https://nanx.me/ggsci/reference/pal_jco.html) · [色值](https://github.com/nanxstats/ggsci/blob/master/R/palettes.R#L59-L66) |
| B6 | #00BF7D · #C680FC · #00B0F6 · #F8766D · #E3964E · #75659D | [Liao et al. · Nature Medicine · 免疫细胞分群](https://www.nature.com/articles/s41591-020-0901-9) · [色值](https://github.com/zhangzlab/covid_balf/blob/master/macrophage_fig.R#L173-L184) |
| B7 | #00B0F0 · #B10DA1 · #FFC000 · #00B050 · #F8A19F · #C00000 | [Kumar et al. · Nature · 人乳腺细胞图谱](https://www.nature.com/articles/s41586-023-06252-9) · [色值](https://github.com/navinlabcode/HumanBreastCellAtlas/blob/main/R/figures/figure1.R#L100-L140) |
| B8 | #AEC7E8 · #FFBB78 · #98DF8A · #C5B0D5 · #FF9896 · #9EDAE5 | [Tabula Muris Consortium · Nature · 小鼠多组织图谱](https://www.nature.com/articles/s41586-018-0590-4) · [色值](https://github.com/czbiohub-sf/tabula-muris/blob/master/00_data_ingest/15_color_palette/tissue_colors.csv) |
| B9 | #565DFD · #FE664D · #10686F · #4FA9FF · #FB34CD · #66C102 | [Janesick et al. · Nature Communications · 乳腺癌空间图谱](https://www.nature.com/articles/s41467-023-43458-x) · [色值](https://github.com/10XGenomics/janesick_nature_comms_2023_companion/blob/main/companion_functions.py#L93-L181) |
| B10 | #54278F · #FE9929 · #7BCCC4 · #E7298A · #B8E186 · #B3CDE3 | [Ressler et al. · Nature Cancer · 基底细胞癌图谱](https://www.nature.com/articles/s43018-024-00879-x#Fig3) · [色值](https://github.com/cancerbits/ressler2024_neobcc/blob/main/notebook_template/Figure3.Rmd#L70-L114) |
| B11 | #191970 · #FF69B4 · #FFD700 · #1E90FF · #9ACD32 · #FF8C00 | [Combes et al. · Cell · 泛癌免疫分型](https://www.sciencedirect.com/science/article/pii/S0092867421014264) · [色值](https://github.com/UCSF-DSCOLAB/pan_cancer_immune_archetypes/blob/main/scripts/10_feature_UMAP_IPI.py#L89-L108) |
| B12 | #455A99 · #5CCCCC · #CCB05C · #3DCC7C · #2E8599 · #179968 | [Yao et al. · Nature · Allen 全小鼠脑图谱](https://www.nature.com/articles/s41586-023-06812-z) · [色值](https://alleninstitute.github.io/abc_atlas_access/notebooks/10x_snRNASeq_tutorial_part_1.html) |

完整色阶在 [bio_palettes.json](../scripts/bio_palettes.json)。B3 的蓝白红锚点取自[同一研究的热图代码](https://github.com/zhangzlab/covid_balf/blob/master/macrophage_fig.R#L449-L457)，其余连续色阶为配套设计。B6 的前四个类别色来自巨噬细胞图，补充色与 B3 同源。B11 将代码中的具名色换算为 HEX。B12 使用 Allen 官方脑区元数据中的六色，类别对应关系按当前任务确定。按当前数据确定范围。新建且未指定颜色的小字可用 `cf.label_ink(color)` 选色。`cf.group_text(fig, theme)` 只返回可读性建议，不直接改动文字。EEG 和有正负方向的神经场沿用 neural_maps=True。

## Python

依赖 Matplotlib 3.7+ 和 NumPy。把本 skill 的 scripts 加到绘图项目导入路径，或随复现代码附上同一目录内的 cleanfig.py、palettes.json、bio_palettes.json、neuro_palettes.json、neuro_atlases.json、neuro_category_palettes.json 和 continuous_palettes.json。非分类变量按[连续色阶规则](continuous.md)选色。下例假定已提供名为 df 的表格及核对后的 caption。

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

多面板用 cf.panel(fig, "A", 0.015, 0.98) 添加大写编号，坐标为画布相对坐标，左下原点。为编号预留空间，不要用标题接口放字母。神经场可用 cf.style("soft", neural_maps=True)，用 cf.signed_norm(field1, field2) 在同单位场之间计算共享色限，或传入有依据的 limit。将 norm 和 theme.div 传给绘图函数。色条单位使用 cb.set_label("µV") 或色条本身的单位标签。非负强度选 theme.seq。保存前后检查返回的人工标注清单、图内刻度和图例。原图若用标题接口承载统计量或变量名，把读数转为 ax.text、ax.annotate 或语义明确的列标，再移除标题。不要直接清空文字列表。

### 按编号调用脑图色阶

参见[脑图色阶、方向与适用范围](neuro.md#脑图色阶)。`cf.style` 处理分组和排版，`cf.neuro_cmap` 为指定图层提供连续暗部提亮后的颜色。需要反向时传 `reverse=True`，例如 `cf.neuro_cmap("G07", discrete=True, reverse=True)`。下例使用已经核对过的概率图和两幅同单位差值图。

```python
theme = cf.style("D", neural_maps=True)
ax_prob.imshow(probability, cmap=cf.neuro_cmap("G02"), vmin=0, vmax=1)
norm = cf.signed_norm(delta_a, delta_b)
signed = cf.neuro_cmap("G08").with_extremes(bad="#BFBFBF")
for ax, field in zip((ax_a, ax_b), (delta_a, delta_b)):
    ax.imshow(field, cmap=signed, norm=norm)
```

此例中灰色表示缺失，白色表示零。G07 若按十分位分组，用同一参考总体的有限、未遮罩数值计算 11 个分位点 `edges`，并在所有可比面板共用。若有重复边界，先根据分析方案减少分箱数或使用预设阈值。边界严格递增时可用 `mpl.colors.BoundaryNorm(edges, 10, clip=True)` 搭配 `cf.neuro_cmap("G07", discrete=True)`。最大值归入末箱，超出参考范围的值归入首尾箱，须核实是否符合分析设定。

## 字体与字号

Arial 优先处理英文与数字，中文优先用 Microsoft YaHei。检查两种字体的粗体和常规体，缺字再使用支持该字符的后备字体。默认导出 PNG、嵌字 PDF、保留文字节点的 SVG 和独立 Markdown 图注。SVG 在其他电脑上需要相应字体，表面或热图可内嵌位图。新图默认以不透明的 #000000 绘制常规文字和轴线。已有图元的颜色、背景和透明度按原值保留。

以原始字号创建图元。cf.check 和 cf.export 会调用 cf.typography(fig)，加粗坐标标签、刻度、色条标签和图例文字，字号按每个对象的起始值乘 1.1。独立调用 savefig 前先运行 cf.typography(fig)。手工绘制的列名或颜色键用 cf.key_label(text_object) 标记。上述函数对同一对象反复调用时不会累乘字号。手工设置的新基准字号要在第一次调用前指定。默认轴标题从 8.25 pt 调到 9.075 pt，默认刻度与图例条目从 7.35 pt 调到 8.085 pt，默认图例标题从 8 pt 调到 8.8 pt，编号从 10.5 pt 调到 11.55 pt。

## 其他工作流

沿用项目的 R、MATLAB、矢量编辑或脑图工具。R 用手动颜色、形状和线型映射，theme_classic 配合无框图例，用 plot.tag 或 patchwork 的 plot_annotation(tag_levels="A") 标大写字母，导出 cairo_pdf、svglite 和 ragg 位图。对 axis.text、axis.title、legend.title、legend.text 设纯黑、bold 和各自原字号的 1.1 倍。MATLAB 用固定 ColorOrder、手动标记、box off 和 tiledlayout，指定 XColor 与 YColor 为 [0 0 0]。按原值设置 FontWeight 和 FontSize，避免解释器自动倍率叠加。MATLAB 同时导出 SVG。两种环境都按字符使用 Arial 和微软雅黑，并单独写图注。

## 配色来源

早期三套配色取自同题对照稿 D（tvhahn / matplotlib）、H（nature-figure）、A（cogsci-visualization）。本实现重新组织了配色及图注分工，独立运行，无需安装原技能。
