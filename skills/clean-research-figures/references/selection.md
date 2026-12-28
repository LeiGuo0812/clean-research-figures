# 八类配色清单

先核对图层的用途，再在对应行选色。用户明确指定的方案和已有项目映射优先。分类行按自动选择的先后排列，数值色阶按审阅清单顺序列出，默认值按变量含义确定。同一编号用于不同场景时保留相同原色和透明度。

| 用途 | 查询键 | 套数 | 入选编号 |
|---|---|---:|---|
| 普通连续 | `s` | 23 | CS09 CS12 S01 S03 S06 S08 S13 S02 S05 S07 S09 S10 S12 B5S B7S B11S G03 G04 N03 G01 G02 G07 N10 |
| 普通发散 | `v` | 24 | CD01 CD04 CD06 CD07 CD10 V01 V08 V12 V02 V03 V04 V05 V06 V09 V10 V11 V13 V14 B5V B7V B11V RDBU G08 SBP |
| 脑图连续 | `ns` | 17 | CS09 CS10 CS11 CS12 G03 G04 N03 G01 G02 G07 N10 S01 S06 S02 S05 S12 B5S |
| 脑图发散 | `nv` | 14 | CD04 CD06 CD07 CD08 CD09 RDBU G08 SBP V01 V12 V09 B5V B7V B11V |
| 周期 | `c` | 4 | C01 C05 C03 C06 |
| 双变量 | `x` | 3 | X04 X05 X06 |
| 普通多分类 | `g` | 23 | CR01 CR02 CR03 CR04 CR05 CR06 CR07 CR08 CR10 CR12 CR14 CR16 CR22 CR24 CR27 CR28 CR29 CR30 CR34 CR35 B5 B7 B11 |
| 脑图分类 | `n` | 13 | CR01 CR03 CR04 CR07 CR09 CR12 CR23 CR27 CR28 CR31 CR35 K17 B5 |

## 分类的选择顺序

- **普通双组**默认 D，依次为 **D → H → B2 → B5 → B7 → B11**，其后按 `g` 行顺序使用 20 套 CR 备选。`cf.BINARY_PALETTES` 共 26 套，D、H、B2 仅在双组可选。干预或重点组用相对暖色，参照组用相对冷色。用 `cf.group_styles` 按全研究的稳定标签绑定角色。详见[组别与角色](implementation.md#首选色板与研究角色)。
- **三类及以上**优先用 coloristr。按完整类别数在对应分类行从左到右选第一套容量足够的色板。3–7 类用 CR01，8–10 类用 CR12，11–15 类用 CR28。允许明确指定其他入选色板。普通分类超过 15 类时分面或沿用已有项目映射，禁止循环。
- **脑区、网络或模块**保留标准图谱的原始定义。自选时 CR 优先，其后为 K17、B5。自动选择用 `palette="auto"`，超过 15 类时从 CR01 按原顺序循环。Yeo7 使用审阅通过的固定映射，CR03 和 B5 的 Visual 与 Default 共用第一色。其余内置图谱使用自选色板时需显式传 `cycle=True`。先分配全图谱，再截取子集。详见[脑区与网络](atlas.md)。

## 数值色阶

- [普通图](continuous.md)的单向强度与对数尺度首选 S01，差值和比值首选 V01。周期首选 C01。双变量按分箱选 X04（3×3）、X06（4×4）、X05（5×5）。
- [脑图](neuro.md#脑图色阶)的表面预览首选 G03，单向强度首选 G04，差值用 RDBU。N10 保留原双色。指定 SimpleBrainPlot 时使用 SBP。B5S 等是配套顺序色，B5V 等是配套发散色。
- CS、CD、CR 来自 [coloristr](https://github.com/LeiGuo0812/coloristr/tree/7434e8839e6d9bdeef101425c502f6914961e6b9)（[MIT 许可](coloristr-LICENSE.md)）。CS 和 CD 使用审阅时由 R 生成的 257 个显示色位。全部色阶保持已确认的暗端处理和透明度，禁止二次调色。反向只倒转色序，保留数据方向、参照点和色限。

## Python 示例

```python
import cleanfig as cf

pairs = cf.BINARY_PALETTES                 # 普通双组，六套首选在前
available = cf.palette_codes("ns")          # 脑图连续的全部 17 个编号
groups = ["A", "B", "C", "D"]
theme = cf.style(n_groups=len(groups))      # CR01
peers = cf.group_styles(theme, groups, focus=[])
network = cf.neuro_categories("Yeo7", palette="auto")
parcel = cf.neuro_categories("DK34", palette="auto", cycle=True)
scale = cf.continuous_scale("div", [-1, 0, 1], palette="CD08", neural=True)
```

程序按[分场景清单](../scripts/palette_selection.json)校验编号。`cf.continuous_palettes()` 返回 54 套普通数值配色，`cf.neuro_palettes(include_variants=True)` 返回含 N10 的 31 套脑图色阶。
