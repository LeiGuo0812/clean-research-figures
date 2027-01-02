# 23 个绘图模板 · Plot templates

[中文首页](../README.md) · [English](README.en.md) · [高清图册 / Full gallery](examples.md) · [输入与用法](../skills/clean-research-figures/references/templates.md)

点预览看大图，点函数名看源码。每张图的演示数据和独立图注可用下方命令复现。把 `paired` 换成对应编号。请在仓库根目录运行，或进入已安装的技能目录并省略前缀 `skills/clean-research-figures/`。

Click a preview to enlarge it and a function to read the source. Replace `paired` with a template ID. Run these commands from the repository root. Inside a stand-alone skill folder, drop the prefix `skills/clean-research-figures/`.

```bash
python skills/clean-research-figures/scripts/render_template.py paired --info
python skills/clean-research-figures/scripts/render_template.py paired --out outputs
```

Python 3.10+ · NumPy · Matplotlib. Additional packages are listed by template. For `yeo`, supply `--annot lh.Yeo2011_7Networks_N1000.annot` for the left fsaverage5 hemisphere. [Data preparation / 数据准备](examples.md#脑表面示例--cortical-surfaces).

## 统计与心理 · Statistics and psychology

| 预览 · Preview | 模板 · Template | 输入 · Inputs |
|---|---|---|
| <a href="../skills/clean-research-figures/assets/paired.png"><img src="../skills/clean-research-figures/assets/paired.png" width="290" alt="配对连线"></a> | **配对连线**<br>`paired` | 两份同 ID 的前后测映射<br>[`paired`](../skills/clean-research-figures/templates/statistics_plots.py) |
| <a href="../skills/clean-research-figures/assets/distribution.png"><img src="../skills/clean-research-figures/assets/distribution.png" width="290" alt="两组分布与箱线图"></a> | **两组分布与箱线图**<br>`distribution` | 两个独立组的观测向量<br>[`distribution`](../skills/clean-research-figures/templates/statistics_plots.py) |
| <a href="../skills/clean-research-figures/assets/association.png"><img src="../skills/clean-research-figures/assets/association.png" width="290" alt="相关与回归"></a> | **相关与回归**<br>`association` | 按同一观测单位对齐的 x 和 y<br>[`association`](../skills/clean-research-figures/templates/statistics_plots.py) |
| <a href="../skills/clean-research-figures/assets/forest.png"><img src="../skills/clean-research-figures/assets/forest.png" width="290" alt="森林图与数值列"></a> | **森林图与数值列**<br>`forest` | 标签、估计值、区间下限与上限<br>[`forest`](../skills/clean-research-figures/templates/statistics_plots.py) |
| <a href="../skills/clean-research-figures/assets/trajectory.png"><img src="../skills/clean-research-figures/assets/trajectory.png" width="290" alt="纵向变化与人数"></a> | **纵向变化与人数**<br>`trajectory` | 访次及两组参与者 × 访次矩阵<br>[`trajectory`](../skills/clean-research-figures/templates/statistics_plots.py) |
| <a href="../skills/clean-research-figures/assets/behavior.png"><img src="../skills/clean-research-figures/assets/behavior.png" width="290" alt="行为任务"></a> | **行为任务**<br>`behavior` | 条件、反应时和正确率矩阵<br>[`behavior`](../skills/clean-research-figures/templates/statistics_plots.py) |
| <a href="../skills/clean-research-figures/assets/interaction.png"><img src="../skills/clean-research-figures/assets/interaction.png" width="290" alt="组别与条件"></a> | **组别与条件**<br>`interaction` | 条件名及两组参与者 × 条件矩阵<br>[`interaction`](../skills/clean-research-figures/templates/statistics_plots.py) |

## 临床与连续量 · Clinical and continuous

| 预览 · Preview | 模板 · Template | 输入 · Inputs |
|---|---|---|
| <a href="../skills/clean-research-figures/assets/survival.png"><img src="../skills/clean-research-figures/assets/survival.png" width="290" alt="生存曲线与在险人数"></a> | **生存曲线与在险人数**<br>`survival` | 各组的随访时间、事件指示和时间刻度<br>[`survival`](../skills/clean-research-figures/templates/clinical.py) |
| <a href="../skills/clean-research-figures/assets/validation.png"><img src="../skills/clean-research-figures/assets/validation.png" width="290" alt="ROC 与校准"></a> | **ROC 与校准**<br>`validation` | 同一测试集的二分类结局与各模型预测概率<br>[`validation`](../skills/clean-research-figures/templates/clinical.py) |
| <a href="../skills/clean-research-figures/assets/continuous.png"><img src="../skills/clean-research-figures/assets/continuous.png" width="290" alt="连续、发散、周期、双变量"></a> | **连续、发散、周期、双变量**<br>`continuous` | 同一批位置上的两列测量值和周期变量<br>[`plot_fields`](../skills/clean-research-figures/templates/continuous.py) |

## 脑电和连接 · EEG and connectivity

| 预览 · Preview | 模板 · Template | 输入 · Inputs |
|---|---|---|
| <a href="../skills/clean-research-figures/assets/erp.png"><img src="../skills/clean-research-figures/assets/erp.png" width="290" alt="事件相关电位"></a> | **事件相关电位**<br>`erp` | 毫秒时间轴和配对的参与者 × 时间矩阵，单位 µV<br>[`plot_erp`](../skills/clean-research-figures/templates/neuroscience.py) |
| <a href="../skills/clean-research-figures/assets/time_frequency.png"><img src="../skills/clean-research-figures/assets/time_frequency.png" width="290" alt="时频图"></a> | **时频图**<br>`time_frequency` | 毫秒、Hz 与频率 × 时间的 dB 变化矩阵<br>[`plot_time_frequency`](../skills/clean-research-figures/templates/neuroscience.py) |
| <a href="../skills/clean-research-figures/assets/eeg_topomap.png"><img src="../skills/clean-research-figures/assets/eeg_topomap.png" width="290" alt="头皮地形图"></a> | **头皮地形图**<br>`eeg_topomap` | 电极名、投影坐标、条件均值及差值，可指定重点电极 `highlight`<br>[`draw`](../skills/clean-research-figures/templates/eeg_topomap.py)<br>+ mne |
| <a href="../skills/clean-research-figures/assets/network.png"><img src="../skills/clean-research-figures/assets/network.png" width="290" alt="连接矩阵与模块条"></a> | **连接矩阵与模块条**<br>`network` | 相关矩阵、有序标签、模块归属与颜色<br>[`plot_network`](../skills/clean-research-figures/templates/neuroscience.py) |
| <a href="../skills/clean-research-figures/assets/edges.png"><img src="../skills/clean-research-figures/assets/edges.png" width="290" alt="带符号网络"></a> | **带符号网络**<br>`edges` | 相关矩阵、模块归属、显示阈值<br>[`plot_edges`](../skills/clean-research-figures/templates/neuroscience.py) |
| <a href="../skills/clean-research-figures/assets/connectivity.png"><img src="../skills/clean-research-figures/assets/connectivity.png" width="290" alt="时序与连接"></a> | **时序与连接**<br>`connectivity` | 脑区 × 时间矩阵及稳定的模块 ID<br>[`plot_signals`](../skills/clean-research-figures/templates/connectivity.py) |

## 神经影像 · Imaging

| 预览 · Preview | 模板 · Template | 输入 · Inputs |
|---|---|---|
| <a href="../skills/clean-research-figures/assets/roi.png"><img src="../skills/clean-research-figures/assets/roi.png" width="290" alt="双侧 ROI"></a> | **双侧 ROI**<br>`roi` | 脑区名及左右两份参与者 × 脑区矩阵<br>[`plot_roi`](../skills/clean-research-figures/templates/neuroscience.py) |
| <a href="../skills/clean-research-figures/assets/slices.png"><img src="../skills/clean-research-figures/assets/slices.png" width="290" alt="轴向脑切片"></a> | **轴向脑切片**<br>`slices` | 同空间的背景和统计图、毫米坐标、统一色限<br>[`plot_slices`](../skills/clean-research-figures/templates/slices.py)<br>+ nilearn · nibabel |
| <a href="../skills/clean-research-figures/assets/brain_maps.png"><img src="../skills/clean-research-figures/assets/brain_maps.png" width="290" alt="连续脑表面"></a> | **连续脑表面**<br>`brain_maps` | 左侧 fsaverage5 顶点场，同一投影比较七种渐变<br>[`plot_field`](../skills/clean-research-figures/templates/brain_maps.py)<br>+ nilearn · nibabel · scipy |
| <a href="../skills/clean-research-figures/assets/yeo.png"><img src="../skills/clean-research-figures/assets/yeo.png" width="290" alt="Yeo 七网络表面"></a> | **Yeo 七网络表面**<br>`yeo` | 左侧 fsaverage5 原始七网络 .annot 文件<br>[`plot_yeo`](../skills/clean-research-figures/templates/yeo.py)<br>+ nilearn · nibabel · scipy · numba |

## 混合组图 · Composite figures

| 预览 · Preview | 模板 · Template | 输入 · Inputs |
|---|---|---|
| <a href="../skills/clean-research-figures/assets/study.png"><img src="../skills/clean-research-figures/assets/study.png" width="290" alt="四面板随访研究"></a> | **四面板随访研究**<br>`study` | 两个独立组的变化分数与 Pz 波形，组内纵向配对<br>[`study_figure`](../skills/clean-research-figures/templates/study.py) |
| <a href="../skills/clean-research-figures/assets/mixed.png"><img src="../skills/clean-research-figures/assets/mixed.png" width="290" alt="八面板混合图"></a> | **八面板混合图**<br>`mixed` | 两组纵向变化与 Pz 波形，另含频带变化图<br>[`plot_mixed`](../skills/clean-research-figures/templates/mixed.py) |
| <a href="../skills/clean-research-figures/assets/asymmetric.png"><img src="../skills/clean-research-figures/assets/asymmetric.png" width="290" alt="三行八面板变列宽组图"></a> | **三行八面板变列宽组图**<br>`asymmetric` | 两组纵向变化、Pz 波形及组间时频差值<br>[`plot_asymmetric`](../skills/clean-research-figures/templates/mixed.py) |
