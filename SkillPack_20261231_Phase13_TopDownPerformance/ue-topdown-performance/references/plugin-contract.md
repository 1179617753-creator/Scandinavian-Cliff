# 插件数据契约与可回滚提案

本包提供测试夹具、可复用数据契约和离线审计工具。没有安装 UE 插件，也没有把网格、数据资产或 Console Variables 写入任何工程。推荐在工具里设置“检查”“试算”“预览差异”“应用所选”“撤销”五个独立操作。

## 1　从报告到动作

| 入口 | 输入 | 输出 | 解释 |
|---|---|---|---|
| 夹具采集 | `assets/config.json` | `budget.json`、`views.csv`、`raw/` | 实测、推算与未知项的汇总 |
| 预算筛选 | `scripts/policy.py` | proposal 系列 JSON | 只从实测且逐像素一致的方法选择 |
| 放置与事务 | `scripts/pcg_export.py` | `pcg/points.csv`、`groups.csv`、`replace.json` | 厘米坐标、归属与局部改动记录 |
| UE 实机比较 | `scripts/ue_compare.py` | 两组人工规整的采样对比 JSON | 保留可追溯字段，不自动宣告实机验收 |
| 独立复核 | `scripts/verify.py` | 验证结果 | 在临时副本重算。无项目写入 |

结构化参考为 [budget.json](../../evidence/budget.json)，约束文件为 [budget.schema.json](../assets/budget.schema.json)，按 JSON Schema Draft 2020-12。这个 schema 专用于 WebGL 数据。`hardwareStatus` 中 UE、RTX4060 和 Nanite 为 pending，GPUms 与 residentVRAMBytes 为 null。它有意拒绝把软件帧时填入硬件字段。UE 的实机对比使用另一种记录类型，在确认采集链后再汇合到项目报表。

### 字段语义

- `cameraChecks[镜头]` 含逐绘基准、12 m 整块、逐物剔除并重排，完成追加实验后另有 `byMeshGroup`。`conservative` 是保守视口候选数，`visible` 是深度测试后至少有一像素的 ID 数。`submitted` 为提交实例，不含地面。`calls` 与 `triangles` 包含地面，不含校验通道。
- `mainBudget` 只按主景的调用、三角形与图像筛查。`alerts` 针对配置中的当前整块方案，`CALL_CAP` 和 `TRIANGLE_CAP` 仍然触发是有意保留的基准结果。`controls.current` 描述各试验轴的单独参考值，没有测过的组合不能把单轴收益相加。全局实例和分块都共享几何。
- `timing` 为第一阶段。`detailStudy` 为空表示尚未运行追加实验。它的时长只在独立的后续样本内对照。`memory` 按单一方案分列载荷。`overlay` 的三通道统计代表在不透明深度下的卡片覆盖。`isolation` 为真实缓冲读回与对象掩码检查。`selector` 仅为选档演算。
- `views.csv` 每行对应一个镜头和方案，使用 UTF-8 BOM。变化像素以原始颜色或 ID 图为基准。`visible_ids.csv` 列出每个镜头基准的 ID 及其最终像素面积，便于按重要对象追查。单个对象消失可能被另一个对象显露抵消。
- 不同口径写入不同列。保持空值为空，不默认为 0。插件 UI 可给未采集项加“待实机”标签，给假设字节加“格式估算”标签。

## 2　预算选择器

在技能目录以交付证据演练。输出路径请使用未存在的文件。

```sh
python -B scripts/policy.py ../evidence --out ../main-preview.json
python -B scripts/policy.py ../evidence --stream-bytes 16384 --out ../dynamic-preview.json
python -B scripts/policy.py ../evidence --views main near far seam bank --out ../wide-preview.json
python -B scripts/policy.py ../evidence --calls 180 --triangles 180000 --priority calls --out ../draw-preview.json
```

默认演示上限为主景 130 次调用、112,000 个三角形、每帧重传 0 B。`--stream-bytes` 限制每帧动态更新量，不限制初始分配或首次读盘。脚本先禁止损失图像的候选，再对选中镜头的各项独立取最大值。只比较可接受的候选。`--priority triangles` 默认优先少提交三角形，`--priority calls` 优先少调用。并列时比较另一项和上传量。最坏值可能来自不同镜头，禁止据此宣称存在一个同时出现所有极值的真实帧。

| 示例 | 结果 | 设计师提示 |
|---|---|---|
| 主景且不重传 | group12 | 原有分块内分网格检查包围盒，需复查 CPU 测试量 |
| 同一门槛，允许 16 KiB/帧 | compact | 主景可用 11,584 B/帧换取较少提交，检查更新成本 |
| 同一门槛覆盖五个镜头 | no_candidate | 保留旧值。按远景与河岸另设性能实验，不能静默放宽预算 |

`projectMutation=false`。提案保存证据哈希、当前 `state`、`patch` 及 `rollback`。每次更新先 test 旧值，再 replace。若 `selection` 为空或候选和原值相同，两个操作序列都为空。仅供审查，不直接送入全局配置。`Report.html` 下载的是 `fixture_preview`，供设计师比较，正式留档请用带证据哈希的 CLI 输出。选择器只对独立不透明主通道有效，叠加、阴影和材质变更需要重新测量。

## 3　稳定点表和局部事务

```sh
python -B scripts/pcg_export.py ../evidence --out ../pcg-preview
```

`points.csv` 为插件中间数据。`stable_key` 是持久定位键，`id` 是本实验短整数，`mesh_key`、`material_key` 和 `lod0_key` 是符号。没有外部资产路径。不能把这个表当作原生 UE 的现成资源包。可由项目适配器将符号映射到经过核验的本地资源，并把世界变换与自定义数据写入 PCG 点。

| 源字段 | 输出 | 判定 |
|---|---|---|
| 原点与轴 | (X,Y,Z) m → (X,Z,Y) cm | 本夹具以 Y 为高度。落地前用原点、正 X 和正 Z 三个基准点核对轴向 |
| 水平变换 | yaw_deg = atan2(sinθ × s, cosθ × s) 的角度，uniform_scale = s | 正向从目标坐标 +X 指向 +Y，缩放单独保存。实际资产导入轴向另验 |
| 分块 | cell_x、cell_y = floor(平面坐标 / 12 m) | 负数必须向下取整。采用左闭右开区间，原点落 (0,0) |
| 变化数据 | tint、warmth | 本例通过两个浮点变体改变着色。实际项目需明确每实例自定义数据布局与材质读取 |
| 成员摘要 | groups.csv 的 members_sha256 | 对排序后的稳定键求摘要。只表示成员关系，完整变换另查缓冲摘要 |

`groups.csv` 合并键为网格、材质标签与分块。项目还要检查材质覆盖、渲染通道、阴影、碰撞、数据层、Mobility、导航与持久化。一个场景对象可以对应多个 pass 和多个 section，CSV 的非空组数不能替代 RHI 调用量。组合权重采样可保存在资源规则中，种子使用稳定点键和图版本确定。不要以当前数组下标、加载顺序或替换后的网格名生成持久键。

**实测回放。** 运行导出器会反转输入顺序并比较稳定映射，注入重复键并要求拒绝，接着对 `delta/v1/32/28` 执行预期旧行与新行的比对。桤木切换为针叶树只影响分块 (0,0) 的两个组，再次提交同一旧值会被拒绝。反向操作恢复完整原表。`replace.json` 保存变化键、前值与后值、源文件指纹以及逆操作。若外部点表已把浮点数截短，应基于项目统一序列化和版本号校验，避免比较两个不同精度的文本。

**真正的编辑器应用流程。**

1. 在可回滚的测试副本中检查目标键、资源版本、依赖及世界状态，生成只读差异预览。记录旧变换、组件归属、材质与交互标记，计算旧新包围盒并集及邻接影响域。
2. 明确接受后开启一次编辑事务，先验证旧值。只更新受影响的生成单元、渲染组和与之关联的代理。若实例数组重排，重建稳定键到运行时句柄的映射。不要只保存旧下标。
3. 若需要更新碰撞、导航、PCG、HLOD 或流送数据，记录待完成范围和异步完成标记。检查其他单元的成员摘要、可见 ID、影响域外画面与实机性能。GI、阴影、反射和风可能扩大影响域。
4. 若旧值过期、关键对象丢失、未标记单元变化、生成失败或目标机回归，停止新改动。验证当前值仍为本次后值后执行逆操作，恢复资源、单元和旧开关，重建受影响缓存后复测。遇到并发修改时保留冲突信息，不覆盖他人编辑。

## 4　真实 UE 数据接入

提供 [采集元数据模板](../assets/ue_capture_template.json)、[逐帧列模板](../assets/frames_template.csv) 和 `scripts/ue_compare.py`。仅从已有且获准使用的工程证据人工规整。工具不解析 .utrace 二进制，也不自动猜测不同语言的日志列。原始证据留在授权位置，副本不要带用户名、绝对路径或项目机密。

```sh
python -B scripts/ue_compare.py A.json A.csv B.json B.csv --out comparison.json
```

**元数据。** 为 A、B 分别填满 runId、variant、targetHz 和 conditions。宽高为正整数，专用显存以 MiB 的非负整数登记，seed 为整数。图形配置、地图输入版本、路径哈希、缓存与采集条件保持相同。将唯一实验因素放进 `experiment.factor`，两套不同具体值写 `experiment.setting`。若要研究的正是 PCG 模式，conditions.pcgMode 写两组共同的控制说明，如“按 experiment 指定，其他生成项固定”，并在 factor/setting 明列变化。不同 RHI、硬件或渲染分辨率请分层比较，禁止冒充单变量 A/B。只有共享内存的设备在确认无独立显存后填 0，并在设备字段标注共享内存架构。未知时先核查，不能以 0 代替未知。

**证据。** `artifacts.traceLabel` 为可追溯且不同的两段采集引用，可在同一个原始追踪内加不重叠的时间区间。其余 statLogLabel、resourceSnapshotLabel、imageReviewLabel 缺失时留 null 并形成提示。标签无法证明来源内容，脚本输出固定为 `sourceVerified=false` 和 `requires_human_evidence_review`。不要把合成单元测试当实机数据。

**CSV。** 每行一个观测帧，按 segment、repeat、frame 唯一。A/B 对齐的是同名片段和重复轮次，允许帧数不同。`frame_ms` 是必填的实际整帧时间。`game_ms`、`draw_ms`、`rhit_ms`、`gpu_ms` 为现场各自的毫秒列。`rhi_draw_calls`、`rhi_triangles` 只填同一帧同范围的非负整数。`required_pool_mib` 为转换成 MiB 的纹理需求，`wanted_mips_pct` 以 0–100 记录，`resource_snapshot_mib` 只填能对应的快照帧。原字段单位不确定先空着。一次快照不得铺满整段，单个 ProfileGPU 日志不得复制成逐帧计时。

**输出。** 每段给出有效数、缺样数、p50、p95、p99、最大值和超帧占比。差值为 B 的 p95 减 A 的 p95。任一组缺值时该列差值为 null，避免伪造零耗时。小于 100 帧时 p99 只作描述，补采后再判断极端尾部。快照的意义在原始采集时点，稀疏快照不支持推断持续驻留。脚本拒绝列顺序、版本条件、负数、重复帧、无穷值及对照条件失配等问题。

## 5　给设计师的输出模板

> 镜头与触发条件 → 超出哪一项、超出多少 → 保持哪些画面与交互 → 试哪一个开关 → 新增成本与未知项 → 如何还原 → 复测通过条件。

示例。主景 12 m 整块的 147 次调用和 112,690 个三角形，分别超过示例上限 17 次和 690 个。保持原几何，改测块内网格组边界后为 115 次和 96,450 个。多检查 606 个包围盒，五组固定镜头的无损对照通过。远景软件耗时没有稳定改善，保留原开关，先在目标 UE 构建沿同一路径比较。
