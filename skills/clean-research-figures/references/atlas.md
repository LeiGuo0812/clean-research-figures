# 神经影像分类色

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
