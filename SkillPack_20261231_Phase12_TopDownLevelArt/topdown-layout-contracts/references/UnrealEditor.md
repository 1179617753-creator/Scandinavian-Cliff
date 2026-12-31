# Unreal Editor 实施说明

本页是接口核对与工程方案。未启动、编译或连接 Unreal Engine。文档核读分别基于 Epic 页面标注的 5.5 与 5.9，项目开始时冻结目标引擎版本和插件依赖。公开接口标成 D，应用流程标成 H。编号链接对应 [来源清单](../../topdown-art-direction/references/Sources.csv)。

## 一、分离结果，按实际用途决定处置

**H**　不要把三个轴折算成互相抵扣的总分。状态写成 Pass、Fail、Unknown、NotApplicable，缺少数据时保留 Unknown。

| 轴 | 输入 | 结果和证据 | 一项失败时的动作 |
|---|---|---|---|
| R 可达 | 角色体型、起点、移动能力、门与任务状态、碰撞和分层导航 | 路径是否完整、最窄处净宽、最早断点、楼层与条件边 | 必达任务失败则停止提交该变更，选做挑战按关卡约定处理 |
| V 可见 | 特定玩家、帧、相机矩阵、遮挡网格、楼层组、HUD | 入框、无遮挡、背面、UI 覆盖、材质剖切、最差连续时段 | 优先处理关键交战与交互，允许经批准的剧情遮蔽 |
| G 美术引导 | 状态、目标优先级、局部色调、连续轮廓、地标与玩家选择 | 一组可比较的局部特征、标注图、无提示测试记录 | 触发人工评审，未经校准的颜色代理不能自动驳回美术 |
| 交互通道 | 屏幕点、指针捕获、候选对象、权限、距离与路线 | 可指向、可选中、可执行、失败文案 | 单独给出点击对象和失败原因，避免把“看得见”当作成功交互 |

**H**　对齐“看得见”的定义。渲染可见、相机射线无遮挡、角色互相感知和 AI 可射击各自保存。选择器先排除 UI 捕获，再按楼层、可选状态、投影范围、距离、稳定标识裁决。明确允许“可选中、需要走近”。同一物品被锁、已取、需钥匙时分别给出反馈。

**M**　[点选页](../../Results/Picking.html) 允许直接点击 18 个静态视图。K 版能看清角色时，若棚顶策略仍为拦截，点击无法选中人物。测试用代理盒和离线路网，实际引擎动作权限保留 Unknown。见[点选协议](PickProtocol.md)。

## 二、建议的数据资产和版本化快照

以下类型名都是本包建议。引擎不自带这些类。逻辑单位使用米，进入使用厘米的项目时只在导入边界换算一次。夹具 X 指东、Y 指北、Z 指上。若项目 X 指北、Y 指东，则位置为 (100N,100E,100U)。这一步交换水平轴，会改变坐标基手性。角度不要直接相加，用已变换的前向和上向重建旋转，核对法线、三角绕序、左右插口与北箭头。

| 建议类型与位置 | 最少字段 | 稳定性约束 |
|---|---|---|
| UTopDownScenario，Primary Data Asset | SchemaVersion、WorldId、Units、AxisBasis、AgentProfiles、PhaseIds、CameraPolicies、RequiredRoutes、MapPolicy、Owner | 保存可审查的意图，勿在资产里缓存瞬时指针和整张关卡副本 |
| UAnchorComponent | StableId、FloorId、ZoneId、SemanticRole、世界或局部挂点、正面轴、采样形状、可替代提示、状态表达式 | 复制对象生成新 ID，移动保留 ID。跨地图引用增加世界标识 |
| FRouteEdge | EdgeId、FromAnchor、ToAnchor、Direction、Kind、AgentMask、GateCondition、SplineRef、ClearanceEnvelope、连接动作 | 同一 XY 的不同层无隐含连接，单向落差不能自动补回程 |
| FModuleSocket | SocketId、LocalTransform、Width、HeightProfile、CompatibleKinds、FloorId、Handedness、KeepOut、Unit | 使用局部插口对齐。非均匀缩放和镜像需单独证明 |
| FOcclusionGroup | StableId、FloorId、成员及附属实例、CutPolicy、ClickPolicy、ShadowPolicy、不可隐藏语义 | 每视图求值。门锁、物理碰撞和 AI 视线不跟随表现开关 |
| FViewSample | Source、PlayerId、Eye、Frame、ViewportOrigin、约束矩形、未缩放矩形、视图投影与逆矩阵、裁剪约定、HUDRects | 快照携带采样时间、摄像机抖动策略、屏幕百分比和 UI 缩放。矩阵与截图必须来自同一视图 |
| FPlacementRecipe / FManualOverride | SlotId、局部位置、Bounds、组、VariantSet、Seed、生态、覆写动作、锁定、作者、原因、基线版本 | SlotId 稳定且远离数组序号。手工物和程序物分开管理 |
| FDiagnostic | Code、Severity、WorldId、StableIds、Floor、Route、Phase、ViewId、Seed、Expected、Actual、EvidenceRef、建议动作 | 诊断键取语义位置和规则，数值和帧号另存，支持相邻帧合并 |

[夹具契约](../assets/contract.json) 和 [JSON Schema](../assets/contract.schema.json) 只覆盖已运行的数据子集。它们不声称可直接导入引擎。完整项目还需对象生命周期、分区加载、材质和多人同步接口。

## 三、相机接入和遮挡

### 文档核对 D

- 透视摄像机的 FieldOfView 描述水平视场角，保持纵向视场的约束会做转换。正交相机由 Ortho Width 表达世界宽度，可自动处理裁剪面。[U1][U1] [U9][U9]
- 在玩家视图中，UGameplayStatics::ProjectWorldToScreen 接收玩家控制器，可选择是否返回相对子视口的坐标。[U2][U2]
- 编辑器视口 FEditorViewportClient::CalcSceneView 使用视图族和立体视图索引。FSceneViewProjectionData 提供视图投影矩阵、投影类型和约束矩形。FSceneView 区分原始矩形与成像矩形，提供 WorldToPixel 及静态 ProjectWorldToScreen。后者的签名和屏幕外策略要按项目版本核对。[U16][U16] [U13][U13] [U15][U15]
- FSceneView::DeprojectScreenToWorld 接收屏幕点、视口矩形及逆矩阵，输出三维射线。按通道做 Multi Line Trace 时，只能拿到首个阻挡及其之前的重叠命中。[U14][U14] [U3][U3]
- 官方 Top Down Template 的 Strategy 变体使用正交平移缩放，屋顶 M_Cutout 的遮罩依据屏幕位置和摄像机，实例可调整 Strength。该能力不涵盖本项目的全部相机组合。[U12][U12]

### 建议接线 H

1. 在关卡编辑器、指定相机预览、PIE 玩家视图和独立运行包中分别建立 ViewSource。不要把当前活动编辑器窗口当成玩家视口。相机跟随移动、震动、阻挡缩短和动态分屏后，以实际最终视图为准。
2. 同一次采样记录目标三维点、世界到视图的有符号深度、最终矩形与分辨率。输出前先验证一次画面中心及四角。对 UI 先从 Slate/DPI 尺度换回同一套物理像素，确认子视口原点只加一次。Unreal 文档注明的反向深度需要专门适配，不能套用 Blender 的相机深度判据。[U13][U13]
3. 按投影点反投影求射线，截在目标前。正交镜头的不同屏幕位置使用不同起点。透视镜头应共享眼点。禁用或记录像素抖动，保存每次投影和截图的帧号。近远裁面、屏外、背面和黑边分别标记，投影 API 返回真并不足以说明目标入框。
4. 为相机检查新增项目专用通道或离线代理。仅过滤目标本身的指定部件。若首个 Block 可剖切，在允许的隐藏组集合内继续查询、记录第二块遮挡，并设最大重试和重复命中退出条件。不能把单个 Multi Trace 的返回当成所有层。[U3][U3]
5. 对半透、植被卡片、空心窗格、随风顶点偏移、粒子、材质剔除和自定义深度描边，补一条目标独立遮罩与最终帧对照的采样链。记录渲染时间和异步回读帧号。没有图像证据时保留“碰撞代理结论”。描边恢复身份，不保证脚底或命中地形可读。
6. 屋顶的分组包含瓦、梁、附着灯笼、实例、落灰和贴花。优先由视图识别当前楼层，再按角色、危险边界、当前交互三者的屏幕包围范围驱动局部开孔。超过允许剪切面积时按状态切换到整层剖切、前景简化或备用标记。切换阈值属于项目参数。
7. 两位玩家看同一区域的不同楼层时，禁止直接全局隐藏一个 Actor 影响两边。优先验证视图感知的材质或分视图表现方案。按 ViewId × OccluderId 保存迟滞状态，读档、传送、镜头切换、会话重连时清除旧历史。动作反馈在切换期间仍须能解释“我点到了谁”。

### 伪代码，需适配本地版本

```text
snapshot = collect_current_view(view_source, player, eye, frame)
for target in active_targets(snapshot.floor, phase):
    for p in target.samples:
        pixel, depth = project_using_same_view(snapshot, p)
        if outside_final_rect_or_clip(pixel, depth):
            emit("CLIP", p)
            continue
        start, direction = deproject_using_same_view(snapshot, pixel)
        before = first_blocking_hit(start, p, camera_channel, skip_target_part)
        after = retrace_through_allowed_cuts(snapshot, before, pixel, p)
        record(before, after, ui_mask(pixel), target_facing(p))
    publish_separate_visibility_and_selection_results()
```

## 四、路径和可变生态

**D**　导航生成参数中包含代理半径、身高、最大坡角和最大单步高度。Nav Link Proxy 的两端需接到导航面，Point Links 可指定方向。PCG 点可携带变换、包围、密度、种子和自定义属性。[U4][U4] [U10][U10] [U5][U5]

**H　不可跳过的检查顺序**

1. 校验稳定标识、插口兼容、局部坐标和楼层。沿边累加标高，闭环残差超过作者配置的接缝容差时标出冲突链。对传送门、故事中的不可能空间另设明确例外。
2. 在所需子关卡、数据层和导航瓦片就绪后查指定代理的完整路径。保存未投影端点、投影后的落点及楼层。仅凭“投影到最近导航面”会把高架和桥下串在一起。区分未加载、正在重建、部分路径、近终点以及实际能交互的位置。
3. 横截面先扣墙、实体障碍和净空，再在可用区膨胀角色包络。横截面宽度与导航连通各算一次。梯级、简化斜坡、门槛、自动链接依次复测。单角色通过后，再回放队伍会车、跟随和推挤。
4. 关键锚点先放。其余候选根据可走区外扩、主视线、危险带、门扇扫掠、角色和造型包围过滤。再按生态、组配额和稳定种子选取。素材替换后以最终旋转缩放的 Bounds 重查。种植时应保留不变的地标角色和主路语义。
5. 实例转换成 PCG 点属性时保留 SlotId、Group、Biome、AssetKey、ManualMode、SourceRevision、RejectReason。Seed 只用于选择。保留显式的删除记录，避免重新生成把设计师删掉的道具恢复。
6. 变体效果以可达图、关键视图、交互路径和生态一致性分别评价。不同资产摘要不等于不同体验。候选数量不足时返回拒绝原因，限制重试次数并保留首个失败种子。

### 变更分类与受影响范围 H

BG3 的作者页分别展示可移动或换型的墙件、跨地点复用以及从单一场景延伸的套件。[B14][B14] [B15][B15] [B16][B16] 以下是本包为 Unreal 提议的处理方式。

| 变更例 | 先比较的内容 | 需要重新运行的检查 |
|---|---|---|
| 只换不透明材质或贴图 | 插口、形状、碰撞、阴影、位移、透明及深度语义都与基线一致 | 对该对象出现过的视图复查 G 和状态对比。若改动涉及材质遮罩或位移，同时复测 V |
| 同一插口换墙件或屋檐 | 局部包围、伸出部件、碰撞复杂度、遮蔽标签、通行孔和灯具 | 核对接缝、相邻视锥、门扇、角色净空与支路。比较旧包围与新包围的并集 |
| 挪墙、改门或换河道 | 区域、楼层、实体与条件边及地图端点 | 重新构图，检查所有受影响的起终点、路径和地图，再生成相关镜头 |
| 动态替换或旧存档重放 | 可逆状态、网络同步、离线加载和标识迁移规则 | 在过渡前、中、后及回滚时检查楼层显隐、错误点击、过期标记与玩家间差异 |

若对象影响范围未知，就扩大复测集合。不可用仅缓存“当前视图看不见”作为跳过重新检查的理由，物体搬入和灯光投影都可能使原本无交集的镜头发生变化。GPC 公开摘要将分屏、远景和淡出列入同一项目目标，实际渲染方案和缓冲实现仍须在目标工程验证。[B17][B17]

## 五、编辑器工具与事务边界

**D**　Editor Utility Widgets 可在编辑器生成可停靠标签页，文档标为 Beta。FScopedTransaction 划分事务作用域，UObject::Modify 在记录事务时可把对象状态保存到缓冲。Data Validation 支持自定义检查和命令行执行，默认走 C++ 规则。[U8][U8] [U6][U6] [U7][U7] [U11][U11]

**H　界面**

- 左栏选择世界、关卡片段、代理、探索或战斗状态、视图组和种子。中栏同镜头并排或拖动比较，叠加路宽、选取、楼层、影像探针、命中路径及主次锚点。右栏分别显示 R、V、G 和交互，不显示一个万能分数。
- 诊断行可跳到具体相机与时间、选择遮挡对象、查看被拒绝槽位、检查修复前后差异。手工固定、禁放、强制尝试和恢复自动四种操作必须显式。强制尝试也要报告硬冲突。
- 预览默认只画临时覆盖和差异清单。批准时核对场景修订、作者锁和写入范围。失败和过期计划保留原场景。

**H　提交序列**

```text
A. 在主线程提取只读值，异步线程只处理副本
B. 生成按稳定 ID 排序的 Add / Update / Remove 清单，显示受影响层与对象
C. 主线程重查修订、权限和前置条件。失败直接放弃申请
D. 创建一个 FScopedTransaction，在变更前对必要对象分别调用 Modify
E. 通过目标版本的编辑器创建、修改、删除接口应用有限差异
F. 通知属性与组件刷新，在提交后触发必要重建，重新检查关键视图
G. 对撤销、重做及中途失败回放同一组断言
```

事务作用域不能替代失败恢复策略。先完成可预检的部分，再以可恢复快照或逆操作处理部分失败。若本地接口只会取消记录，不能把取消当作恢复数据。异步 PCG 再生、外部文件和保存包另有生命周期。控制对象应可从可撤销的配方重建派生实例。不要承诺一次 Undo 恢复已经发布或写到外部的内容。

## 六、将验收拆成三条任务

| 运行位置 | 复测内容 | 输出 |
|---|---|---|
| 资产校验与命令行 | 缺失引用、标识重复、插口类型、字段范围、状态边、楼层泄漏、生态配额 | 结构错误和静态诊断 |
| 已加载地图的自动巡检 | 分层寻路、实际视图投影、碰撞代理、材质切层、读档重连、角色包络、帧序列 | 最坏视图、连续遮挡帧、原始射线与快照 |
| 真实输入和玩家测试 | 鼠标、手柄、触屏、队伍切换、误选、迷路、危险规避与地图辨识 | 原始事件、成功率分母、访谈记录和设计决定 |

## 七、资源与性能验证

按 视图数 × 站位数 × 活动目标数 × 采样点数 × 状态数 估算工作量。先做宽相筛选与非目标层剔除，再对边界、失败区、移动物体加密。长任务分批，支持取消和按修订丢弃旧结果。装饰变化只让相交视锥和相邻路线失效，导航大改才扩大范围。GPU 读回和命中查询分开计时。报告场景规模、硬件、分辨率、运行环境、峰值和分位数。夹具运行时间不可替代引擎性能预算。

[U1]: https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/Camera/UCameraComponent/FieldOfView?application_version=5.5
[U9]: https://dev.epicgames.com/documentation/en-us/unreal-engine/orthographic-camera-in-unreal-engine
[U2]: https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/Kismet/UGameplayStatics/ProjectWorldToScreen?application_version=5.5
[U16]: https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Editor/UnrealEd/FEditorViewportClient
[U13]: https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/FSceneViewProjectionData
[U15]: https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/FSceneView
[U14]: https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/FSceneView/DeprojectScreenToWorld
[U3]: https://dev.epicgames.com/documentation/unreal-engine/using-a-multi-line-trace-raycast-by-channel-in-unreal-engine
[U12]: https://dev.epicgames.com/documentation/unreal-engine/top-down-template-in-unreal-engine
[U4]: https://dev.epicgames.com/documentation/unreal-engine/navigation-mesh-settings-in-the-unreal-engine-project-settings?application_version=5.9
[U10]: https://dev.epicgames.com/documentation/en-us/unreal-engine/overview-of-how-to-modify-the-navigation-mesh-in-unreal-engine
[U5]: https://dev.epicgames.com/documentation/en-us/unreal-engine/procedural-content-generation-overview-for-unreal-engine
[U8]: https://dev.epicgames.com/documentation/unreal-engine/editor-utility-widgets-in-unreal-engine
[U6]: https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Editor/UnrealEd/FScopedTransaction
[U7]: https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/UObject/Modify
[U11]: https://dev.epicgames.com/documentation/en-us/unreal-engine/data-validation-in-unreal-engine
[B14]: https://timwilmsen.artstation.com/projects/Zaz5oR
[B15]: https://timwilmsen.artstation.com/projects/eJEkvD
[B16]: https://timwilmsen.artstation.com/projects/wJLRd9
[B17]: https://www.youtube.com/watch?v=zuDjcoabX7U
