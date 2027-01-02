# 本地绘图示例

只需要安装整个技能目录。脚本从本机读取[模板清单](../manifest.json)，按编号导入相应模块。每张 `assets/编号.png` 均为模拟示例或图谱预览。查看匹配的预览，再打开清单中的 `source` 与 `function`。在技能根目录运行以下命令。

```bash
python scripts/render_template.py
python scripts/render_template.py study --info
python scripts/render_template.py study --out output
python scripts/render_template.py mixed --out output
python scripts/render_template.py asymmetric --out output
python templates/eeg_topomap.py --highlight Pz Fz Cz --out output/eeg
python scripts/render_template.py yeo --annot lh.Yeo2011_7Networks_N1000.annot --out output
```

无参数和 `--info` 只读索引，无需绘图库。导出演示需要 Python 3.10+、NumPy 和 Matplotlib。可选依赖见各条 `requires`。Yeo 例子还需本地左半球 fsaverage5 原始七网络标注。调用 `plot_yeo(geometry(annot))` 默认保留图谱原色。需要自选展示色时再显式指定 `palette`。不得将其他网格或错误标签顺序直接套入。示例输出用同名文件组，`study` 对应 `study_D`。输出目录指向工作副本。

## 真实数据

按场景选择函数和真实输入。检查源脚本的形状、数据处理、默认范围与统计假设。`DEMOS` 和 `simulate` 只服务于模拟示例。`render` 负责生成演示。处理真实数据时，使用清单给出的函数。例如 `brain_maps` 先用 `project_field` 投影已经对齐的左半球 fsaverage5 顶点数据，再用 `plot_field` 作图。`connectivity` 的 `plot_signals` 需要逐脑区的标准化信号、脑区顺序、模块归属、颜色映射和采样间隔。模板封装的是 Python 接口。其他软件可以借鉴预览版式，遵从同一套样式和核对要求。

```python
from pathlib import Path
import sys

skill = Path("path/to/clean-research-figures").resolve()
sys.path[:0] = [str(skill / "scripts"), str(skill)]
import cleanfig as cf
from templates.statistics_plots import forest

# labels、estimate、lower、upper 与 caption 来自当前项目。
fig = forest(labels, estimate, lower, upper, xlabel="Difference (points)")
cf.export(fig, "output/effects", caption)
```

只按实际图元重写图注。统计量、时间、样本、处理和模型解释必须能回到本次数据或分析代码。模板中的图幅、网格、图例位置可按任务适配。用户确认的视觉规则始终优先。
