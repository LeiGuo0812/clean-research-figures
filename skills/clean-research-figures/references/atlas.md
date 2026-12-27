# 神经影像分类色

## 五套入选分类色

用于可自行配色的脑网络、模块与区域类别。先保留已有项目的颜色与透明度。新图按类别数和相邻区域的可辨性选择，表格按编号排列。所有色位沿用[原始 HEX、透明度记录和出处](../scripts/neuro_category_palettes.json)。这些论文提供了配色，七网络对应关系由试色图定义。引用脑图时另行注明实际图谱和版本。

| 编号 | 配色 | 原色数 | 七网络对应原色位（从 1 计） | 取色来源 |
|---|---|---:|---|---|
| K01 | 雾靛、湖绿与珊瑚 | 7 | 1 · 2 · 3 · 4 · 5 · 6 · 7 | [Chen X 等（2025）](https://www.nature.com/articles/s41392-025-02446-x) · [图源](https://pmc-oa-opendata.s3.amazonaws.com/PMC12536040.1/PMC12536040.1.pdf#page=6) Fig. 3 · PDF p. 6 |
| K17 | 钴蓝、青绿与柠黄 | 8 | 1 · 2 · 3 · 5 · 6 · 7 · 8 | [Yang H 等（2026）](https://www.nature.com/articles/s41586-026-10271-7) · [图源](https://pmc-oa-opendata.s3.amazonaws.com/PMC13600939.1/PMC13600939.1.pdf#page=4) Fig. 2 · PDF p. 4 |
| K19 | 翠绿、草莓与明黄 | 8 | 1 · 2 · 3 · 4 · 5 · 6 · 8 | [Wang ZA 等（2026）](https://www.nature.com/articles/s41593-025-02114-x) · [图源](https://pmc-oa-opendata.s3.amazonaws.com/PMC12779545.1/PMC12779545.1.pdf#page=3) Fig. 1 · PDF p. 3 |
| K20 | 海松青、琥珀与覆盆子 | 6 | 1 · 2 · 3 · 4 · 缺 · 5 · 6 | [Cox 等（2024）](https://pubmed.ncbi.nlm.nih.gov/39146701/) · [图源](https://arxiv.org/pdf/2406.10395v3#page=5) Fig. 2 · PDF p.5 |
| K44 | 群青、赤陶与葡萄紫 | 12 | 1 · 2 · 3 · 4 · 6 · 7 · 10 | [Zu S 等（2023）](https://www.nature.com/articles/s41586-023-06824-9) · [图源](https://media.springernature.com/full/springer-static/image/art%3A10.1038%2Fs41586-023-06824-9/MediaObjects/41586_2023_6824_Fig1_HTML.png) Fig. 1f |

七个位置固定为视觉、躯体运动、背侧注意、显著性／腹侧注意、边缘、控制、默认网络。K17、K19 和 K44 的七网络示例只使用部分原色。K20 只有六色，试色图以遮罩标记未分配的边缘网络。完整七网络从另外四套选择。不要删除真实类别来迁就色板。K01、K17、K19、K20 源自矢量图，原始 alpha 为 1。K44 记录图中可见 RGB，原图层透明度未知，保留 `null`，不推断、不叠加透明效果。

```python
import cleanfig as cf

library = cf.neuro_category_palettes()
all_swatches = library["K44"]["colors"]  # 全部 12 色
yeo = cf.neuro_categories("Yeo7", palette="K17")
subset = cf.neuro_categories("Yeo7", ["Default", "Visual"], palette="K17")
assert subset["Default"] == yeo["Default"]
modules = cf.neuro_group_colors("K20", ["M1", "M2", "M3", "M4", "M5", "M6"])
```

自定义分类按研究预先定义的完整 ID 顺序依次分配原色，一次建表后跨图复用。子图直接从同一映射取子集。七网络复现必须使用上表固定色位。禁止插值、循环、按明暗重排或自动修改色值。类别超出容量时改选容量足够的色板、采用合适的图谱原色或分面。试色时为预览全部原色而循环展示的分区图不能作为正式的解剖标签映射。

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
