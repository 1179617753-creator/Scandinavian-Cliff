# UE 5.9 实机采集与决策手册

范围为未来俯视场景开发插件的性能审计。纯 WebGL 夹具未启动 Unreal，也没有采到任何用户项目数据。下列命令是待执行的采集处方。条目标识可在 [Sources.csv](Sources.csv) 查到原页、发布方、版本和局限。建议先读第 1–3 节，随后按瓶颈跳转到第 4–8 节。

## 1　建立可比记录

Epic 于 2026-12-10 发布 5.9。核对英文原页标题和版本选择器，不要只看 URL 参数。把完整引擎版本、CL、自定义分支、构建配置、命令行、Device Profile、RHI、Feature Level、驱动和实际图形设置附在采集目录。5.9 发布说明中的 PerfToolset 和 MRG 资源快照按各自的插件、授权工作流和构建条件判断，基础采集不依赖它们。参见 [发布公告](https://www.unrealengine.com/news/unreal-engine-5-9-is-now-available) 和 [发布说明](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes?application_version=5.9)。

| 条件 | 采集方式 | 不能省略的原因 |
|---|---|---|
| 目标硬件 | 显卡具体型号、桌面或笔记本、专用显存、CPU、RAM、存储、功耗与温度状态 | 同名显卡和不同功耗档会给出不同表现 |
| 构建 | 优先打包 Development。保留一轮编辑器或 PIE 只用于定位。正式发布另测用户配置 | 调试 UI、编辑器额外视图、未 Cook 内容与采集开销不同 |
| 画面 | 输出与内部像素、屏幕百分比、动态分辨率、AA/上采样、帧生成、VSync、帧帽、曝光、阴影、GI、反射和后处理 | GPU 渲染时间与显示吞吐、颜色与覆盖需能对齐 |
| 世界 | 地图和数据层状态、WP 流送源、种子、生成图版本、日照和风、材质实例与碰撞配置 | 同名场景可能加载完全不同的单元 |
| 镜头 | 投影类型、视宽或 FOV、位置、旋转、裁面、路径哈希、关键帧和帧标记 | 俯视相机的落地区域常偏离角色中心，视口上沿还可能看到高树冠 |
| 采样 | 分开记录首次启动、热身后及长期遍历。交换 AB/BA 顺序。记录有效帧数、丢样、计时通道、p50/p95/p99 与最大值 | 缓存状态、热降频和后台负载会伪造差异 |

**一条建议的短路线。** 固定录制轨迹，分别放置静止主景、最小视宽的近景、最大视宽的远景、斜向跨格、屏幕角落高物、透明密集区、快速跳切和回返。以关卡实际事件为界，给每段设相同标记。每套构建至少做足以看清分布的重复采样。示例可从 3 对、每稳态段 30 秒开始，按波动补样。冷启动计入初次加载和 PSO 现象，不能掺入预热后的均值。无需清空用户缓存或修改工程设置来伪造“冷”。

## 2　从整帧走到可解释证据

先用低扰动采集定位，再单独加重型追踪或抓帧。以下控制台命令按需逐条执行，先确认可用性。许多命令为开关，用后恢复原值。如果构建禁用控制台、Stats、Trace 或相应 RHI 计时，记录为不可用，回到有这些能力的授权测试构建。

| 入口 | 记录 | 判读与下一个动作 |
|---|---|---|
| `stat unit`、`stat unitgraph` | Frame、Game、Draw、RHIT、GPU、DynRes 等现场字段 | 大致定位线程或限帧等待。不能把这些时间相加。降低内部像素进行小范围对照，确认 CPU/GPU 假设 |
| `stat SceneRendering`、`stat InitViews` | 可见静态网格元素、剔除阶段、可见 section 等构建实际可见字段 | 比较生成、可见性测试和提交。对象数、section 数和 RHI draws 分开 |
| `stat RHI`、`stat RHICMDLIST` | RHI 绘制、图元、命令和内存字段 | 记下原字段名、RHI 和采集范围。整帧可包含阴影、深度、反射和其他视图 |
| `stat GPU`、`ProfileGPU` | 通道耗时、绘制和 dispatch 日志、帧号及视图 | 单帧快照与时间序列配套，比较 BasePass、Translucency、Shadow、Nanite、Post 等实际事件名 |
| `stat streaming` | Required、Wanted、Visible、Hidden、Forced、Cached 与非流送占用 | 连续观察请求和回落，避免把 Wanted 达成率当作画质完全达标 |
| `stat startfile`、`stat stopfile` | 在支持统计文件的构建里开始和结束捕获 | 与 Insights 的 .utrace 分开归档。离开场景前显式停止，避免一直写文件 |

依据 [Stat Commands](https://dev.epicgames.com/documentation/unreal-engine/stat-commands-in-unreal-engine)、[目标机渲染指南](https://dev.epicgames.com/documentation/unreal-engine/guidelines-for-optimizing-rendering-for-realtime-in-unreal-engine)、PROF、VIS。运行命令时保留原控制台回显，统计画面和不带 UI 的画质截图分开。

### 版本、日志与平台差异

- [5.6 发布说明](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-6-release-notes?application_version=5.6) 的 GPU Profiler 2.0 开始统一 Stats、ProfileGPU 与 Insights 的数据流。[5.9 图形编程概览](https://dev.epicgames.com/documentation/unreal-engine/graphics-programming-overview-for-unreal-engine?application_version=5.9) 提及弹窗或日志。不要把弹窗有无写成通用成功条件。
- [Luke Thatcher 的开发者社区回复](https://forums.unrealengine.com/t/frhidrawstatscategory-stopped-providing-stats-in-ue-5-6/2684677) 指出，5.6 可从输出日志表按 RHI 标记及 GPU 管线读取绘制与分派，旧 UI 可能缺相应列。关于 DrawCount 的补回时间是当时回复中的计划。目标 5.9 分支若未暴露相同的统计组，保存版本与回显，回到日志和实测计数。不要硬编码固定列号或保证某个弹窗存在。
- 优先查看 Output Log 和测试构建生成的日志文件，标注平台、语言、单位、毫秒或微秒、事件层级及是否有异步计算。若日志只给某一帧、某一视图或某条管线，把 scope 保存为该范围。父事件 inclusive 时间已包含后代，不能再次相加。多个队列可能并行，在时间线上找实际阻塞点。
- RHI 与构建会影响可用计时器、事件名及开销。某个 GPU 字段缺失时导出空值及原因。没有测到某项与它恰好为零是两类结果。UE Web 目标、原生运行和浏览器独立 WebGL 夹具之间不能传递性能比例。

## 3　Insights 与可追溯样本

在可写的测试输出目录运行目标程序。下面的 `SceneBench.exe` 为示意名称。选择当前构建支持的通道，测试结束后核实文件大小、实际开始与结束时间、丢事件以及轨迹可见性。资源标签和路径可能敏感，原始追踪应留在项目授权范围内。

```text
SceneBench.exe -trace=cpu,gpu,frame,bookmark,log -tracefile=Profile_A.utrace
SceneBench.exe -trace=default,memory,metadata,assetmetadata -tracefile=Memory_A.utrace
```

1. 第一轮只抓时间，使用 `Trace.Status` 确认通道并标记镜头段，结束时 `Trace.Stop` 或正常退出。打开 Timing Insights，选择同一段可靠帧。由 Frame 轨迹定位 GameThread、RenderThread、RHI、任务线程及 GPU 事件。识别 Wait、Present、IO、GC、PSO 和帧间流水。区分“这次消耗最多”和“阻塞下一帧”的事件。
2. 第二轮从进程启动即打开内存通道。打包项目使用 Development，保留匹配符号。晚连无法补回更早的分配历史。选启动后、进入高密度区、离开后稳定、再次返回四个时点，查新分配、长寿命及未释放对象。Memory Insights 的主存分配轨迹无法单独证明 GPU 物理驻留。
3. 给每个导出片段加上 runId、segment、repeat、事件范围和统一单位。在控制条件一致时比较 A/B 分布。目标 60 Hz 的名义整帧时间为 16.667 ms，30 Hz 为 33.333 ms，120 Hz 为 8.333 ms。先根据项目的 CPU、GPU、IO、系统余量和画质目标分配，不从 WebGL 数字推导子系统阈值。

依据 [Trace 参数](https://dev.epicgames.com/documentation/unreal-engine/unreal-insights-reference-in-unreal-engine-5)、[Timing Insights](https://dev.epicgames.com/documentation/unreal-engine/timing-insights-in-unreal-engine)、[Memory Insights](https://dev.epicgames.com/documentation/unreal-engine/memory-insights-in-unreal-engine)、INS。

## 4　提交、实例化和包围盒

先按资产和渲染状态聚合。候选键至少检查网格、LOD、section、材质覆盖及其绑定、Mobility、阴影、碰撞、可见层、网格与持久化策略。区分渲染兼容性和编辑/交互隔离。每种独特属性都拆一批会增加提交，强行合组也会扩大边界和联动范围。

| 输入 | 首轮候选 | 拒绝或另测 |
|---|---|---|
| 同网格同材质，多色调 | 共用材质并用 Per Instance Custom Data，按分区做 ISM | 自定义数据布局或渲染绑定不同，先检查 shader 与 draw 合并条件 |
| 数千个基本不动的低模 | HISM 与当前 ISM 对照 | 频繁更新层级、组内 LOD 跳变、部分非静态对象造成错误 |
| 仅走 Nanite 的重复网格 | 从 ISM 起步，让 Nanite 执行自身的裁剪和细节选择 | 有传统回退平台时另测 HISM 与 fallback |
| 少量可独立交互或特殊碰撞 | 单独组件或可替换组 | 不要为了省一批改变碰撞、选中与生命周期 |
| 远处大块静态建筑或岩群 | 评估 HLOD 代理和流送 | 合并后过大、材质烘焙损失、额外常驻或近远双载 |

5.9 的 ISM 可以逐实例切 LOD。HISM 利用静态层级加速，分组切换可能偏离单个静态网格行为。传统渲染器还可能动态合并兼容的 mesh draw command。可在适用构建临时查询 `r.MeshDrawCommands.LogDynamicInstancingStats 1` 的日志，配合同帧实际 RHI 数据，恢复旧值。一个组件可能跨多个 section、阴影、深度和其他 pass。Epic 关于 672 B 与 64 B 的示例仅说明资源结构有别，不可乘实例数作为本项目实测值。

俯视裁剪使用变换后真实包围盒，考虑挺出的树冠、高差、世界位置偏移和镜头旋转。输入相邻角度、镜头边沿、建筑屋顶和细枝等回归工况。必要时扩大可见边界并记录新增提交。过小会漏绘，过大也会牵连阴影和可见性。依据 [ISM/HISM](https://dev.epicgames.com/documentation/unreal-engine/instanced-static-mesh-component-in-unreal-engine)、MESH、VIS、LOD。

## 5　Nanite、传统 LOD 和阴影

**先确认路径。** 在目标日志核对具体 GPU、驱动、RHI、SM6、Cook 和实际启用状态。官方的桌面特性表列出 DX12 的 SM6.6 原子能力或 Vulkan 的 `VK_KHR_shader_atomic_int64` 等要求，仍需相应平台支持。不要从显卡名称、版本标记或软件 Vulkan 字符串直接推断。每个目标平台独立测试。

- 传统静态网格按 Screen Size 判断。检查自动与手动阈值、平台偏置、交界附近来回变焦、关键轮廓以及逐物或分组选择行为。夹具投影跨度的 px 值不能直接填进 UE 的归一化 Screen Size。
- Nanite 在自己的渲染路径中按簇选择细节。观察 Overview、Triangles、Clusters、Overdraw、Material 或 Streaming 相关视图，以当前构建可见项为准。先用 `NaniteStats List` 查实际视图，再按名称检查主视图和阴影数据。关注候选与可见簇、实例、流送压力和相关通道时长，传统 RHI 调用数不能完整表征这条路径。
- 独立取证 fallback 网格的几何、碰撞、烘焙、目标光追和不支持的设备路径。记录最低驻留、代理误差、流送以及磁盘占用。若在测试副本里切换 `r.Nanite`，先保存原值，检查 ProxyRenderMode 和实际替代物。单次开关无法重现另一平台的驱动与 Cook。
- 5.9 概览列出 Opaque 与 Masked 支持。材质不受支持时查 Output Log 和实际材质，不把半透明花片直接当作同级 Nanite 比较。群叶、孔隙、接近重合的表面及高 WPO 范围可能增加负担。对照保面积、实际叶片几何、卡片与边界。通用内容页谈到的传统 Nanite 植被工作流有 Beta 提示，独立 **Nanite Foliage** 专页仍列 Experimental，需单独核验 Assemblies、Voxels 和 Skinning。
- VSM 比较静态、只有风、只有太阳移动和同时变化四种情况。看缓存页与失效区域，测投影和绘制。主镜头不动时仍可能因 WPO、PDO 或渲染状态更新触发失效。视觉等价前提下测试位移上限和阴影距离，留下恢复值。

依据 [平台能力](https://dev.epicgames.com/documentation/unreal-engine/hardware-and-software-specifications-for-unreal-engine)、[Nanite 细节](https://dev.epicgames.com/documentation/unreal-engine/nanite-technical-details)、[专项植被](https://dev.epicgames.com/documentation/unreal-engine/nanite-foliage)、N0、NAN2、VSM。

## 6　World Partition 与 HLOD

将三组坐标叠在调试图上。第一组是镜头视锥与屏幕足迹，第二组是 WP Streaming Source、单元及 HLOD 代理状态，第三组是 PCG 生成与清理域。渲染器的 12 m 分块没有引擎默认含义。若镜头能自由平移，记录角色和相机位置差，测试边界刚好越过加载范围、短途回摆和远距离跳转。若需相机流送源，先对照它对峰值、加载请求和卸载尾部的代价。

1. 确认世界是否启用流送、运行时哈希类型、Data Layers、Is Spatially Loaded、跨单元引用与始终加载对象。激活源不保证某个数据层已装入。新世界默认 Runtime Hash Set，旧项目可能仍用 Runtime Spatial Hash。
2. 在新哈希中查看 World Settings → World Partition Setup 的运行时分区和各 HLOD Setup。旧哈希的 HLOD Layer 上可见的 Cell Size、Loading Range 等设置不应机械平移。记录实际层级和加载范围。
3. Instancing 层通常复用资源并使用传统网格最低 LOD，其 Nanite 路径按文档另看。Merged Mesh 评估保留与烘焙材料，Simplified Mesh 评估额外几何简化及材质烘焙。检查代理用到的源资产、磁盘体积、切换缝隙、纹理清晰度和峰值双载。实例化代理若始终加载，还可能把许多源资源留在内存。
4. 在可回滚的测试副本构建必要代理。可用 `wp.Runtime.ToggleDrawRuntimeHash2D` 与当前哈希的调试设置确认状态，临时对照 `wp.Runtime.HLOD 0` 和原有开关值。排查“远处对象消失”时要同时看到源单元、代理状态和渲染器可见性。不能以减少 draw 为理由接受缺块。

依据 [World Partition](https://dev.epicgames.com/documentation/unreal-engine/world-partition-in-unreal-engine)、[HLOD](https://dev.epicgames.com/documentation/unreal-engine/world-partition-hierarchical-level-of-detail-in-unreal-engine)。

## 7　材质、纹理和透明度

先列唯一资源，再列引用次数。渲染通道的耗时、磁盘包大小、资源分配及物理驻留分栏记录。不要从编辑器 Size Map 或 DDS 文件长度猜 VRAM。

- 统计父材质、静态参数组合、实际着色器变体、槽位与材质覆盖，观察动态实例化是否被打断。没有重新编译不保证绑定兼容。可改色调时先检验共享材质与每实例数据。
- 对普通纹理，记录目标 Cook 后格式、尺寸、mip、array/cube 面、纹理组、压缩选项、NeverStream、强制驻留与期望距离。对虚拟纹理另列物理池、页表、缺页、请求与反馈延迟。Nanite 几何、VSM 页面与纹理流送池分开取证。
- `stat streaming` 中 Required 可超过预算，Wanted 描述计划加载部分，Wanted Mips 达 100% 也可能已有降级。对照 Visible、Hidden、Forced、Cached、NonStreaming、Safety 和 Temporary。`r.Streaming.PoolSize` 可能覆盖 UI、非流送资源甚至部分平台的其他资源。先看波动和请求来源，再考虑纹理组、目标平台 mip、边界及重复资源。勿直接调大池掩盖硬件超额。
- Render Resource Viewer 在打开时生成快照，需要刷新。保存时点、筛选器、所有者、资源类型、大小与临时标记。按同一帧和资源去重，共享或瞬时别名不直接累加。配合目标构建的 `memreport -full`、平台分配和驻留工具，按各自口径报告。
- 透明按面积、重叠层、非零 α、遮罩阈值、排序、双面、折射和阴影路径排查。先看 Shader Complexity 及目标构建支持的过绘视图，同时查 GPU 通道。Nanite Overdraw 包括被遮罩的求值像素，不能直接和本文 RGB 计数通道互换。比较保持原图的裁边、降低占屏、再到改变混合模式。后者必须有人审查视觉与时序。

依据 [纹理流送计数](https://dev.epicgames.com/documentation/unreal-engine/texture-streaming-metrics-in-unreal-engine)、[资源快照](https://dev.epicgames.com/documentation/unreal-engine/render-resource-viewer-in-unreal-engine)、MAT、BLEND、VM、TEX2、NAN、RTM、D3D、MSB。

## 8　PCG 资产组合与回滚

| 层 | 建议候选 | 每次记录 |
|---|---|---|
| 岩块、碰撞、导航或需要持久化的物件 | CPU 生成或可持久化的实例组 | 输入点数、去重数、建组与注册时长、导航与 HLOD 资格 |
| 主要重复树木 | 先按网格、状态及单元确定稳定组，再比较 ISM 与 HISM | 每组数量、层级重建、编辑时重分配、剔除与阴影 |
| 短生命周期的远处小装饰 | 仅在能力匹配时单测 GPU Static Mesh Spawner | 可见点、分配上限、种子覆盖、清理和不持久化影响 |

大尺度规则先确定占地，再向小格传递已裁剪的数据。按需求在采样前放 Grid Size，检查上层点复制到多个小格造成的重复，使用边界裁点和稳定归属。Runtime Generation 记录生成源、Generation Radii、Cleanup Radius Multiplier 和回返迟滞。把生成、资源加载、组件注册、渲染首帧与卸载残留分开。

5.9 文档把 GPU Static Mesh Spawner 列作实验性路径。纯 GPU 实例不持久化，文档列出静态烘焙、HLOD、碰撞/物理、导航、光追、距离场等限制。核对 Weighted 和 By Attribute 选择器以及按属性打包。权重选择若所有点使用同一种子，可能集中到一个模型并超过预分配，出现漏生成。不要假定 CPU 的分类权重选择器原样适配 GPU。抽查点键到生成实例的对应关系，失配就回到可持久化路径。

最终提交前，用不同单元加载顺序和重新生成顺序重放稳定键。检查被编辑的旧值、受影响单元和相邻代理。撤销后复核数量、归属、碰撞、画面和时间。依据 [PCG 生成模式](https://dev.epicgames.com/documentation/unreal-engine/using-pcg-generation-modes-in-unreal-engine)、[PCG GPU](https://dev.epicgames.com/documentation/unreal-engine/using-pcg-with-gpu-processing-in-unreal-engine)、PCG。
