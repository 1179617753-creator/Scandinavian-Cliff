# UE 5.9 PCG 交接与复验

**验证边界**　本包实际执行了 Blender 4.3.2、Python 点表回读、float32 条件重算与合成的组件回读测试。指定云端没有可用的 Unreal Editor。下列步骤按 Epic 的 UE 5.9 PCG 文档设计。未导入 UDataTable，未编译 UHT，未运行 PCG 图、碰撞或 GPU 性能测试。包中没有声称已生成的 .uasset。

## 先用固定点集对齐

在空白测试关卡启用 PCG。第一轮用一个未分区的 CPU 图和一个组件，使用世界原点、零旋转、单位缩放。确保可视范围覆盖整个测试区域。只生成一次，清理上次测试生成的输出后再切换模式。检查的目标是逐点对应，避免额外的地表重采样、随机偏移和生成后重新选模。

1. 用 [P8ScatterRow.h](../assets/P8ScatterRow.h) 的字段和类型在测试工程准备行结构。有 UHT 构建环境时可把该头文件加入临时模块，保持文件名。也可在编辑器建立同名字段的用户定义结构。先用导出表头确认编辑器实际识别的字段名。CSV 首列 `Name` 是行名，不再添加同名结构成员。
2. 导入 [P8_Points.csv](../results/P8_Points.csv) 为 Data Table。出现字段不匹配、向量全零或旋转未解析时，先修正行结构与重导入设置。表中应有 221 个候选，包含最终被删除的行。
3. 准备三个同枢轴、同体量、朝向校准过的测试网格。可从随包 .blend 的 `03 • Originals (hidden)` 取原型。关掉导入时的自动居中与重复轴转换，使用实际导入尺寸检查比例。校准通过前，任意代用网格只能验证落点和选模。
4. 在 PCG Graph 中连接 `Load Data Table`，读成 Attribute Set，再接 `Attribute Set To Point`。每行对应一个点，字段应仍可见。若直接选 Point Data 输出，省略第二个节点。不要误用只取单行的 `Data Table Row to Attribute Set`。
5. 用 `Make Transform Attribute` 读 `GnPosition`、`GnRotation`、`GnScale`，写入中间属性 `GnTransform`。用 `Copy Attribute` 将其写入静态点属性 `$Transform`。核对编辑器选择器的实际类型，若旋转引脚要求 Quaternion，先将 Rotator 转为 Quaternion。保持 `PointKey` 为独立的动态 int32 属性。需要固定后续随机流时，可另外复制到 `$Seed`，禁用会重算种子的变换，使用已冻结的 `VariantId` 选模。
6. 在调试对象的 Attributes 面板检查实际位置、旋转、缩放和键。下面的数值规则在点域逐行执行。选择 Attribute Filter 的通过输出，把失败输出留给调试。通过的点按 `VariantId == 0/1/2` 分三支，各接单个条目的 Static Mesh Spawner。模型名称依次为 `P8_00_Pine`、`P8_01_Shale`、`P8_02_Bamboo`。
7. 先保留自定义键，再检查变换，最后检查生成组件。点域 ID 与 ISM 的内部行号、PCG 的重算种子各有不同用途。跨分区合并时，键中还要带上地块与采样版本。

[节点条目](https://dev.epicgames.com/documentation/unreal-engine/procedural-content-generation-framework-node-reference-in-unreal-engine) 覆盖了加载表、属性处理、筛选与生成器。[PCG 属性域与选择器](https://dev.epicgames.com/documentation/en-us/unreal-engine/procedural-content-generation-overview-for-unreal-engine) 说明以 `$` 开头的静态属性与动态元数据的区别。[FPCGPoint](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PCG/FPCGPoint?lang=en-US) 提供 Seed 与 Transform 的类型依据。

## 点表约定

| CSV 列 | UE 类型 | 使用方式 |
|---|---|---|
| Name | 行名 | 将 int32 按无符号位模式格式化成 8 位十六进制，前缀 P8_。避免表格软件把负数或长编号变成浮点。 |
| PointKey、VariantId | int32 | 前者完整保留 GN 的有符号键，后者是 0 至 2 的固定网格槽位。 |
| GnPosition | FVector | 世界厘米。此处明确约定 Blender +X 向前、+Y 向左、+Z 向上。UE 位置为 (100x, −100y, 100z)。 |
| GnRotation、GnScale | FRotator、FVector | Pitch 和 Roll 为 0，Yaw = −degrees(yaw)。三个缩放通道相同，不乘 100。 |
| RadiusCm | float | 原型最大平面半径乘实例缩放，已换算厘米。 |
| RoadCm、EditedRoadCm、CutCm | float | 点到原路线、改后路线、局部圆心的 XY 距离。三者均未扣半径。 |
| SlopeDeg | float | 地形三角面的倾角，单位度，不能直接替换为 PCG 点的 Steepness。 |
| BaseKeep、CutKeep、RouteKeep | int32 | 三个独立基准的预期保留标志，1 为保留。可用于排查筛选差异。 |
| SpacingLock | int32 | 额外的俯视间距约束。默认关闭。它在坡度检查之后、局部掩码之前按键排序生成。 |

原型三者的最大投影半径应约为 86.772、71.912、81.395 cm。坐标转换选择是本用例的约定，不能在资产导入和 CSV 变换中重复翻转。优先检查 `P8_7D0FA7F0`，它是基准道路包络余量最小的竹簇。键为 2098178032，变体为 2，位置约 (−638.339, 216.860, 26.874) cm，Yaw 约 86.454°，统一缩放 1.105590。道路余量约为 228.674507 − 89.989913 − 138 = 0.684594 cm，三个模式与可选的间距筛选均应保留。用局部非轴对称标记点检查镜像，朝向对称的石头难以暴露错误。

[UE 坐标与空间](https://dev.epicgames.com/documentation/unreal-engine/coordinate-system-and-spaces-in-unreal-engine?application_version=5.9)、[默认单位](https://dev.epicgames.com/documentation/unreal-engine/units-of-measurement-in-unreal-engine?lang=en-US) 和 [Data Table 行结构](https://dev.epicgames.com/documentation/unreal-engine/data-driven-gameplay-elements-in-unreal-engine) 分别给出引擎端依据。

## 三个模式与两条排错路径

用 `Subtract` 将下面的距离先减去 `RadiusCm`，写到新的动态属性，避免覆盖原始测量值。使用 `Attribute Filter` 依次判断数值，保留等号。若节点需要两个输入，使用同一份点数据分别指定两个属性，检查配对后条目数保持 221。先看过滤前样本，再看通过的 ID 集合。

| 模式 | 通过条件，三组都要求 SlopeDeg ≤ 26 | 折算后预期总数 | 松 / 石 / 竹 | 另加 SpacingLock = 1 |
|---|---|---:|---:|---:|
| base | RoadCm − RadiusCm ≥ 138 | 136 | 37 / 53 / 46 | 128 |
| cut | base 条件且 CutCm − RadiusCm ≥ 300 | 129 | 35 / 53 / 41 | 121 |
| route | EditedRoadCm − RadiusCm ≥ 138，关闭 cut | 134 | 36 / 54 / 44 | 125 |

- **定位数值误差**　另开调试支路按对应的 Keep 标志直接筛选。两条支路按 `PointKey` 做集合差，逐条查看在阈值附近的输入、单位、类型和比较方向。核对完成后只允许一条支路进入生成器。
- **定位空间误差**　若点数相同，先核对样例行和每一类网格数量。整体镜像通常要回看坐标和导入轴。高度不符时排查是否叠加了组件局部偏移、二次投射或重算地形法线。始终验证导入后的真实投影半径。

固定表的距离是三套预先计算的属性。移动 UE 中的 Spline 不会自动更新这些列。若要实时改线，可在自定义 PCG 元素中把点和线段投影到统一的 XY 空间，再对每一段执行带端点钳制的最近点计算。对多段路线先用包围盒索引裁掉远段。Spline Sampler 加 Distance 得到的是离散点近似，稀疏弯道会漏判。若相邻采样的弧长上界为 h，只查询采样点时，可额外预留 h/2 的保守距离，并用最紧弯道复验。点距离节点要使用中心到中心语义，避免把半径扣两次。

## 引擎回读

可选 [编辑器回读脚本](../scripts/ue_selected_ism.py) 只枚举当前所选 Actor 的 ISM/HISM 及其世界变换，写一个不存在的新 CSV。只选择拥有本次测试组件的 Actor，避免混入其他模型。脚本依据 Epic 公开的 Unreal Python 5.6 至 5.8 实验接口写成。先核对目标 5.9 构建中的 `get_instance_transform` 和 `Transform` 属性。若模型改名，调整脚本副本中的 `MODELS`。使用 Unreal 的 Python 控制台将脚本目录加入当前会话的搜索路径后执行，路径改为实际测试目录。

```python
import sys, unreal
sys.path.insert(0, r"D:/P8/native-gn-scatter/scripts")
import ue_selected_ism as reader
reader.export(r"D:/P8/observed-base.csv", reader.capture(unreal))
```

回到技能目录，在普通 Python 运行下列命令。第一行只测 CSV 与离线过滤，第二行才读取外部组件结果。启用了额外的平面约束时给第二行追加 `--lock-xy`。切换局部修改后用相应的 `--case cut` 或 `--case route`。

```bash
python3 -B scripts/pcg_bridge.py
python3 -B scripts/pcg_bridge.py --case base --observed D:/P8/observed-base.csv
```

回读脚本按世界位置做一一匹配，拒绝多行、缺行、重复位置、未知网格和非有限数。允许位置误差 0.20 cm、旋转误差 0.05°、单轴缩放误差 0.001。考虑了 q 与 −q 的等价性。这些是合成场景的测试容差。组件回读无法证明自定义 PointKey 仍保存在组件里，点域键必须在生成前的属性面板或单独导出的点表上检查。

## 放大到分区地图

原生 Surface Sampler 按网格生成，Self Pruning 依据点包围体和优先顺序删点。更换采样器时独立验收最短距离、密度与控制项，不承诺能复原这批点。若引入分区，先划清每个点的唯一归属，再按最大影响半径查询邻格。对于贪心消冲突，影响可以沿冲突链传播。要保持无关地块稳定，可为固定全局候选预计算一次锁定位，再做局部裁切，或显式保存边界点与跨格优先级。跨格检查重复键、边界冲突、冷启动与流入流出的一致性。参见 [Epic 分层生成说明](https://dev.epicgames.com/documentation/unreal-engine/hierarchical-generation?lang=en-US)。

全部来源、版本和用途集中在 [Sources.csv](../Sources.csv) 的 U01–U08、P01–P04。
