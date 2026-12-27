# 神经影像分类色

## 十三套入选分类色

已有项目沿用已确认的颜色、透明度和标签映射。标准图谱默认使用[原始标签色表](#九套图谱原色)。需要给脑区、网络或模块自选色时，用下表 13 套，优先使用 coloristr 的 11 套 CR，之后依次是 K17、B5。普通分组按[八类配色规则](selection.md)另选。`cf.style(neural_maps=True)` 只设置脑图连续色阶，不给脑区分配类别色。

用 `cf.palette_codes("n")` 查询下表顺序。指定编号时遵循该编号的映射。自动选色时，按完整类别数选择表中第一套容量足够的色板。1–7 类用 CR01，8–10 类用 CR12，11–15 类用 CR28。超过 15 类时自动选回 CR01，须显式允许循环。若相邻区域难以分辨，保留编号和边界，必要时在入选范围内另选整套配色。

| 编号 | 配色 | 原色数 | 七网络对应原色位（从 1 计） | 取色来源 |
|---|---|---:|---|---|
| CR01 | tidyplots.apple | 7 | 1 · 2 · 3 · 4 · 5 · 6 · 7 | coloristr |
| CR03 | tidyplots.friendly | 6 | 1 · 2 · 3 · 4 · 5 · 6 · 1 | coloristr |
| CR04 | tidyplots.friendly_long | 7 | 1 · 2 · 3 · 4 · 5 · 6 · 7 | coloristr |
| CR07 | tidyplots.okabeito | 7 | 1 · 2 · 3 · 4 · 5 · 6 · 7 | coloristr |
| CR09 | tidyplots.plasma | 7 | 1 · 2 · 3 · 4 · 5 · 6 · 7 | coloristr |
| CR12 | lovelyplots.colorsblind10 | 10 | 1 · 2 · 4 · 6 · 7 · 8 · 10 | coloristr |
| CR23 | cell.dopamine | 10 | 1 · 2 · 4 · 6 · 7 · 8 · 10 | coloristr |
| CR27 | akun.ukiyo | 10 | 1 · 2 · 4 · 6 · 7 · 8 · 10 | coloristr |
| CR28 | xhs.sunset | 15 | 1 · 3 · 6 · 8 · 10 · 13 · 15 | coloristr |
| CR31 | xhs.dawnbreaking | 10 | 1 · 2 · 4 · 6 · 7 · 8 · 10 | coloristr |
| CR35 | ggthemes.Zissou1Continuous | 11 | 1 · 3 · 4 · 6 · 8 · 9 · 11 | coloristr |
| K17 | 钴蓝、青绿与柠黄 | 8 | 1 · 2 · 3 · 5 · 6 · 7 · 8 | [Yang H 等（2026）](https://www.nature.com/articles/s41586-026-10271-7) · [图源](https://pmc-oa-opendata.s3.amazonaws.com/PMC13600939.1/PMC13600939.1.pdf#page=4) Fig. 2 · PDF p. 4 |
| B5 | 钴蓝与向日葵黄 | 6 | 1 · 2 · 3 · 4 · 5 · 6 · 1 | [ggsci · JCO](https://github.com/nanxstats/ggsci/blob/master/R/palettes.R#L59-L66) |

七个位置依次对应视觉、躯体运动、背侧注意、显著性／腹侧注意、边缘、控制、默认网络。CR03 和 B5 各有 6 色，默认网络（7）与视觉网络（1）共用第 1 色。保留两者的名称、编号和分界。要求七个网络各自有独立颜色时，选用其余 11 套之一。Yeo7 按[确认的色位](../scripts/neuro_category_palettes.json)查色，绘制子集或指定 `cycle=True` 时也保持此映射，不能直接取前七色或按子集数量重新分色。

CR 系列来自 [coloristr](https://github.com/LeiGuo0812/coloristr/blob/7434e8839e6d9bdeef101425c502f6914961e6b9/R/palettes.R#L4-L40)，保留原序、色值与透明度，包括 CR35 的八位 HEX（末两位 FF 表示完全不透明）。详见 [MIT 许可](coloristr-LICENSE.md)。K17 取自论文矢量图，原始 alpha 为 1。B5 来自 ggsci 的 Journal of Clinical Oncology 风格色板。引用脑图时同时注明实际使用的图谱和版本。

```python
import cleanfig as cf

library = cf.neuro_category_palettes()
assert cf.neuro_categories("Yeo7", palette="auto") == cf.neuro_categories("Yeo7", palette="CR01")
yeo = cf.neuro_categories("Yeo7", palette="CR28")
subset = cf.neuro_categories("Yeo7", ["Default", "Visual"], palette="CR28")
assert subset["Default"] == yeo["Default"] == library["CR28"]["colors"][14]
six = cf.neuro_categories("Yeo7", palette="CR03")
assert six["Default"] == six["Visual"] == library["CR03"]["colors"][0]
modules = cf.neuro_group_colors("auto", ["M1", "M2", "M3"])
```

## 多脑区循环补色

脑区或模块数量超过色板容量时，可循环使用全部原色。例如 CR28 有 15 色，第 16、31 个脑区复用第 1 色。只重复取用，不插值、不调色、不改变透明度。要求颜色唯一时，先核对完整类别数与可用原色数。

- 先核对图谱版本、标签 ID、侧别和背景。排除背景、内侧壁及缺失值。按全图谱稳定顺序建表并保存，左右半球、外侧和内侧、子图、筛选结果与图例均从同一表取色。已有项目保留原映射。
- 使用内置图谱原色时，调用 `cf.neuro_categories` 并省略 `palette` 和 `cycle`。自选时传 `palette="auto"` 或指定编号。Yeo7 始终保留上表固定色位。其余内置图谱即使颜色够用，也必须传 `cycle=True`，超出容量才实际重复。例如 MDTB10 自动选用 CR12，十区仍各用一色。DK34 复用盲选的固定分区顺序，其他图谱按该版本完整标签表顺序取色。
- 外部图谱使用 `cf.neuro_group_colors` 和研究确定的完整有序 ID 表。默认严格模式要求颜色足够，允许循环时传 `cycle=True`。不要按当前数据出现顺序、子图可见面积或半球分别重排。需要区分同名左右脑区时，用带侧别的唯一 ID。
- 保留脑区编号、标签和轮廓。按区域 ID 画边界，使相邻同色区仍可分辨。随图附标签与色位对照，注明颜色重复使用。同色本身不表示相同功能、网络或统计结果。若颜色编码网络身份，在网络层级建表，再按网络归属映射到脑区。

```python
import cleanfig as cf

dk = cf.neuro_categories("DK34", palette="auto", cycle=True)
atlas100 = cf.neuro_categories("Schaefer100_7", palette="CR28", cycle=True)
right = {label: color for label, color in atlas100.items() if "_RH_" in label}
# 这里的 400 个 ID 仅示范调用。实际使用时换成完整图谱的标签字典顺序。
ids = list(range(1, 401))
parcels = cf.neuro_group_colors("CR28", ids, cycle=True)
assert parcels[1] == parcels[16] == parcels[31] == "#4D6097"
```

## 九套图谱原色

先核对图谱名称、版本、分辨率、半球和标签字典。下表共 349 个标签，部分左右脑区共享同一颜色。色表只提供标签与原色的对应关系。它不执行脑区分割、配准或标签推断。

| 调用名 | 标签数 | 匹配要点 | 依据 |
|---|---:|---|---|
| `Yeo7` | 7 | 按作者 1 至 7 的网络编号配色。0 为内侧壁，单独遮罩。按网络名称绑定，勿按类别出现顺序分色。 | [论文](https://pubmed.ncbi.nlm.nih.gov/21653723/) · [色表](https://github.com/ThomasYeoLab/CBIG/blob/10858c07f8c7de85343be5d8b5ab3fac05efaf61/stable_projects/brain_parcellation/Yeo2011_fcMRI_clustering/1000subjects_reference/7NetworksColors.mat) |
| `Yeo17` | 17 | 按作者 1 至 17 的网络编号配色。0 为内侧壁，单独遮罩。11–13 对应 Control C、A、B，15–17 对应 Default C、A、B，切勿按字母重排。 | [论文](https://pubmed.ncbi.nlm.nih.gov/21653723/) · [色表](https://github.com/ThomasYeoLab/CBIG/blob/10858c07f8c7de85343be5d8b5ab3fac05efaf61/stable_projects/brain_parcellation/Yeo2011_fcMRI_clustering/1000subjects_reference/17NetworksColors.mat) |
| `DU15` | 15 | 个体皮层功能网络，按该版本的数字标签 1–15 排序。其他 DU15NET 变体请核对标签名称和编号。 | [论文](https://doi.org/10.1152/jn.00308.2023) · [色表](https://github.com/Buckner-Lab/PrecisionNetworkMapping/blob/988ec48cf5453c6009a6f82dbddf5d5b99eda3cd/MSHBM/ColorMap_15.txt) |
| `Schaefer100_7` | 100 | 100 个分区按 7 网络排列，每个分区均有单独色值。与 Yeo 7 网络色表不同。按完整分区名匹配，不能用于其他分区数量或名称版本。近色分区请配轮廓和标签。 | [论文](https://pubmed.ncbi.nlm.nih.gov/28981612/) · [色表](https://github.com/ThomasYeoLab/CBIG/blob/10858c07f8c7de85343be5d8b5ab3fac05efaf61/stable_projects/brain_parcellation/Schaefer2018_LocalGlobal/Parcellations/MNI/freeview_lut/Schaefer2018_100Parcels_7Networks_order.txt) |
| `Schaefer100_17` | 100 | 100 个分区按 17 网络排列，每个分区均有单独色值。与 Yeo 17 网络色表不同。按完整分区名匹配，不能用于其他分区数量或名称版本。近色分区请配轮廓和标签。 | [论文](https://pubmed.ncbi.nlm.nih.gov/28981612/) · [色表](https://github.com/ThomasYeoLab/CBIG/blob/10858c07f8c7de85343be5d8b5ab3fac05efaf61/stable_projects/brain_parcellation/Schaefer2018_LocalGlobal/Parcellations/MNI/freeview_lut/Schaefer2018_100Parcels_17Networks_order.txt) |
| `DK34` | 34 | 每侧 34 个皮层区。同名左右区同色，显示时保留左右标记。去掉 ctx-lh- 与 ctx-rh- 前缀匹配，排除 unknown 和 corpuscallosum，不能以连续下标代替实际标签号。 | [论文](https://pubmed.ncbi.nlm.nih.gov/16530430/) · [色表](https://github.com/freesurfer/freesurfer/blob/e2a4cbec7c647f5775030b377be6ad05308b4af4/distribution/FreeSurferColorLUT.txt#L600-L670) |
| `SUIT34` | 34 | 按原标签区分左、右和蚓部。保留深部核团的灰色与同名左右分区共享的颜色，不能凭颜色反推侧别。深部核团见 Diedrichsen 等 2011。 | [论文](https://pubmed.ncbi.nlm.nih.gov/19457380/) · [色表](https://github.com/DiedrichsenLab/cerebellar_atlases/blob/6857dfa732de6dd60c94da2f84d0b15ccf316618/Diedrichsen_2009/atl-Anatom.lut) |
| `MDTB10` | 10 | 小脑多任务功能分区，Region1 至 Region10 为该图谱的 10 个区，排除背景 0。 | [论文](https://www.nature.com/articles/s41593-019-0436-x) · [色表](https://github.com/DiedrichsenLab/cerebellar_atlases/blob/6857dfa732de6dd60c94da2f84d0b15ccf316618/King_2019/atl-MDTB10.lut) |
| `NETTE32` | 32 | 小脑对称 32 区，左右对应分区共用 16 色。保留后缀 L 与 R，排除背景 0。不能套用至非对称或其他分辨率图谱。 | [论文](https://www.nature.com/articles/s41467-024-52371-w) · [色表](https://github.com/DiedrichsenLab/cerebellar_atlases/blob/6857dfa732de6dd60c94da2f84d0b15ccf316618/Nettekoven_2024/atl-NettekovenSym32.lut) |

## 绘图与检查

```python
import cleanfig as cf
key = cf.neuro_categories("Yeo7", ["Visual", "Control", "Default"])
atlas = cf.neuro_atlases()["Yeo7"]
print(key, atlas["source"])
```

- [完整标签表](../scripts/neuro_atlases.json) 按源文件次序组织。按实际文件的 ID 字典转换到名称。严格按标签查色，未知名称会报错。即使只显示一个子集，也要保留原来的映射。图谱色不参与干预与对照角色规则。
- 使用最近邻或离散标签映射。分区边界不平滑混色，不用连续色条。保留图例、脑区或网络名、左右、视角、数值和编号。分区太密时使用编号与完整对照表。色键保留原色，表面明暗只表现解剖形态。
- 背景、内侧壁、未分配和缺测分别处理。DU15NET 本版本中 0 是背景，16 单列低置信度区域 #6E6E6E，不能计为第 16 个功能网络。换版本先核实原标签文件。
- 如果研究对象是患者组、治疗组等普通类别，按[分类角色](implementation.md)选色。统计量、概率和强度按[连续脑图](neuro.md)选色。

## 来源与署名

Yeo 和 Schaefer 的源表来自 Thomas Yeo Lab 的 CBIG，附 [MIT 许可](CBIG-LICENSE.txt)。DU15 使用 Buckner Lab 发布的 15 网络颜色及同版本标签。DK34 取自 FreeSurfer 分区表，转换为十六进制并合并同名左右条目，附 [FreeSurfer 许可](FreeSurfer-LICENSE.txt)。

小脑分区色表取自 [Diedrichsen Lab 的 cerebellar_atlases](https://github.com/DiedrichsenLab/cerebellar_atlases#readme)，按其署名条款引用对应作者。SUIT34 依据 Diedrichsen 等 2009 年的分区及 2011 年深部核团资料，MDTB10 依据 King 等 2019 年的分区，NETTE32 依据 Nettekoven 等 2024 年的对称分区。将 RGB 数值换算为 8 位 HEX，剔除背景，保留原标签。使用时请引用实际图谱和版本对应的原文。未随技能分发脑影像或分区文件。
