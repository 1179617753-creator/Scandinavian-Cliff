---
name: openusd-asset-assembly
description: 使用 OpenUSD 在 Blender、Houdini 与 UE5 的跨软件环境资产、组合、版本和非破坏场景编辑中组织引用、payload、变体、材质绑定、稳定实例标识、单位及交付验收；适用于模块建筑、生态组、道具植入、AI 场景补丁，不将 USD 当作 UE 专用材质或玩法的无损替代。
---

# OpenUSD 组合资产与场景协作

## 先选正确的交付层

- 原始工程（BLEND/HIP/SBS、UE 项目）仍保留可编辑源，不把 USD 覆盖回 DCC 源文件。
- USD 适合组合资产、协作层、共享变体、延迟载入、可追踪布局。网页审核可用 GLB + 稳定 ID 清单；独立静态网格可用 FBX + PBR maps；UE 原生资产仍负责碰撞、材质实例、蓝图、PCG、导航与打包。
- 对目标安装实测其 USD 支持、SDK 版本、插件选项、支持的材质/动画/实例类型。不要把某个 DCC 导入后的几何复制当作完整 USD 编辑能力。

## 结构：引用，不是拷贝

1. 每个可复用资产发布 asset.usda：defaultPrim、kind、版本、稳定资产 ID、单位、上轴、边界、可用变体。几何、材质与贴图来自版本固定相对路径；重几何使用 payload。不要用永远漂移的 latest 路径完成版本审核。
2. 组合场景 root.usda 仅持有层结构和全局元数据；子层分 Layout、Look、Review/Lighting 等真正有不同所有权的职责。最上层 review 是可撤销修改，不产生大量微小单对象 layer；作者可以按项目粒度划分。
3. 每个摆放实例使用独立 Xform wrapper 与稳定实例 ID，引用同一资产 defaultPrim。变体用于有限且预先定义的状态（门关闭/打开外观、材质干燥/湿润、尺寸候选）。实例路径不是永久标识，改名或移父节点必须生成映射，避免 AI 错改同名对象。
4. payload 卸载后仍可查看轻量接口/元数据。共享材质或内部层不允许因单个实例改色而被覆写；局部变体或实例覆盖写入 review。原生 instanceable 的子 prim 不能随意单独写；需要单独子物体编辑时先确认变体/实例化边界或仅解除目标实例。
5. USD 组合强度不是简单的 Photoshop 透明度：用实际 property stack、edit target 与 composed attribute 核对强弱。在同层有强局部意见时 variant 值可能不生效；避免盲目清除其他作者的意见。参阅 [实施与验收](references/implementation.md)。

## 尺度、材质、落地

- 统一单位及上轴，明确 USD stage metersPerUnit，Z/Y up；引用不同度量的资产不会自动保证正确缩放，明确 wrapper 修正。UE 用 cm、左手，Blender 通常 Z up，变换以完整矩阵/基向量转换；负行列式检查绕序、法线及镜像，谨慎处理非均匀缩放。
- 可移交的 PBR 数据（BC、Normal、Roughness、Metallic、AO、UV/UDIM）和实际着色器网络分离；USD Preview Surface 仅跨渲染器预览，不能声称还原 UE UberShader、Painter Smart Mask、SD 节点图。保留参数合同和独立原始贴图。
- UE USD Stage Actor 用来评审与读取 USD；把正式生产数据导入为原生 Assets/Actors 是另一条显式操作。导入后回读 SM/MI、材质槽、尺寸、实例与碰撞、导航；静态光照需要核对 lightmap。UE 5.9 文档将 USD 标为 Beta；本机实测前不承诺插件落地。多人编辑中的 prim 删除不能依赖 Undo，须先保存可恢复层。
- AI 修改采用 targetStableId + expectedRevision + 有限属性的补丁；先只读解析/依赖检查，拒绝未批准的路径/未知字段，备份 staged review layer。应用后与未编辑控制实例比较，撤回 review 恢复原状，再请 UE 读取。
- Flatten/export 是审阅快照，不是可编辑源；原版保留组合弧。依赖检查包括 payload 未加载的层和外部纹理，验证包移到新路径后仍解析；拒绝绝对本机路径、缺失文件、循环或越界依赖。

## 验收门槛

使用 scripts/verify_stage.py 在隔离环境创建自制几何与两条引用，检验真实 OpenUSD composition core。之后用目标 Blender/UE 版本做一套门框/墙板/灯等普通模块验证：基准尺寸、轴向标记、父子变换、不同材质槽、碰撞和重新导入。保存真正引擎截图、原生导入日志及未测试项；不把 core 测试当作 UE/Blender 导入或渲染测试。
