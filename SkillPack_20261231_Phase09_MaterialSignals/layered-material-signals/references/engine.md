# UE 5.9 与 Substance 实施清单

本页是从已验证的信号迁移到另一套工具的说明。Epic 5.9 文档核对了材质接口和绘制模式。UE、Substance 和目标平台的着色器编译、压缩、帧时没有在本次云端运行。

## 先选编辑范围，再选绘制入口

| 用户意图 | 建议入口 | 第一项检查 |
|---|---|---|
| 只给一个已放置的组件增加雨痕 | 独立遮罩纹理参数和独立实例引用，或符合条件时使用 Mesh Paint 的 Texture Color | 再放一个相同网格，确认没有同步改变 |
| 所有同型号铭牌都换掉烤漆 | 明确更新共享底材或共享参数 | 列出受影响引用并保留旧版本 |
| 仅预览整板淋雨 | 只切该实例的标量，保留原始 A | 关闭后必须恢复原来笔触 |
| 要直接在纹理资源上画 | Mesh Paint 的 Textures 模式 | 选中一个组件不代表被写入的纹理资源只有一个使用者 |
| 资产需要不同层顺序 | Material Layer、Layer Blend 与材质实例 | 检查每个覆盖层是否具有正确的混合资产和 Alpha |
| 只有少量组件标量差异 | 每实例参数或项目已支持的实例数据 | 一个标量不能替代具有空间分布的唯一纹理 |

根据 [Epic 的 Mesh Paint 模式说明](https://dev.epicgames.com/documentation/unreal-engine/activating-and-using-mesh-paint-mode-in-unreal-engine?application_version=5.9)，Texture Color 把绘制内容存到实例专用 Mesh Paint Texture，涉及虚拟纹理。Nanite 路径应现场确认支持与项目设置。不要为小样擅自改变项目全局渲染配置。普通 UV 遮罩也能通过材质实例完成可回退的隔离测试。通过 [Material Layers](https://dev.epicgames.com/documentation/unreal-engine/using-material-layers-in-unreal-engine?application_version=5.9) 重排图层前，先明确磨损与沉积的先后关系，任意换序会改变外观。

## 固定层序的节点草案

建议把效果拆成以下几段，名称仅为示例。输入原始通道调试和误用对照仅留在开发材质中。

| 建议函数 | 入口 | 出口与错误判定 |
|---|---|---|
| MF_ReadData | 唯一 UV、effects、limits、surface | 读出 12 个标量。A=0 的彩色哨兵点仍应有合法 RGB |
| MF_Coat | 釉漆意图、两个同尺度高度、边缘和接触 | 一个 coat 同时控制相关属性。R=0/1 要先查 cover，避免误把后续掉漆当端点泄漏 |
| MF_Stack | 底材属性、coat、B × 污斑区 | 先替换表面，再薄层沉积。氧化污斑限制在指定位置 |
| MF_Detail | 统一切线空间的基础面与细节 | 切换底材后用 RNM 或通过相同恒等测试的函数叠细节 |
| MF_Wet | 干表面、局部 A、强度、预览状态 | 只用 Set Material Attributes 回写 Roughness 和 Normal。A 不接 Opacity |
| MF_Inspect | 原值、最终权重、BC、R、M、N、相对 H | 调试显示与受光路径分开，避免曝光污染结论 |

- 选 Epic [HeightLerp](https://dev.epicgames.com/documentation/unreal-engine/texturing-material-functions-in-unreal-engine?application_version=5.9) 时，可以将其输出 Alpha 用于多属性混合。用统一的校准图测 Transition Phase、Height Texture 与 Contrast 的端点及中间带。要匹配本实验，直接用 [自定义公式](signals.md) 重建，再逐项对值。未验证两者等价。
- 生产时尽量复用平铺钢底、釉面和微细节，另用唯一 UV 存笔刷、套色标识和磨损范围。样本为跨端逐点比较，八张面板图都用同一 UV。这里的读取数量不等同于最终 UE 编译后的纹理采样代价。
- [遮罩导入](https://dev.epicgames.com/documentation/unreal-engine/using-texture-masks-in-unreal-engine?application_version=5.9)时关 sRGB，核对实际压缩格式、采样器类型和 Alpha 保留。底色以 sRGB 输入，ORM 和高度按数据读取。纹理编辑器和材质内分别看 A=0、1/255 的 RGB。若任一环节已清掉 RGB，回到原始 PNG 查，不用调曲线猜回数据。
- [纹理编辑器](https://dev.epicgames.com/documentation/unreal-engine/texture-asset-editor-in-unreal-engine?lang=en-US)支持翻转绿色通道。若目标路径采用 −Y，选择 DX 版或在 GL 版导入时翻转一次。不要同时做两次。再测试镜像 UV、网格切线重建和远级 mip 法线。
- 标准 PBR 输入按 [Material Inputs](https://dev.epicgames.com/documentation/unreal-engine/material-inputs-in-unreal-engine?application_version=5.9) 对齐。包中的 ORM.R 是常量 1，没有 AO 烘焙。带实际 AO 的项目需要另接有效 AO。相对高度图默认不接几何位移。
- 预算需在目标平台实测。固定网格、相机、环境、分辨率与目标设备，对比简版、完整分层和所需实例数。记录编译错误、纹理格式、采样、实例开销、mip 边界与 GPU 时间。不要用 Blender 节点数、CPU 渲染耗时或浏览器帧率推算 UE 性能。

## Substance 复现思路

1. 在 Designer 用相同单位与零位的两张高度图测试混合，保存遮罩输出驱动相关表面属性。参考 [Height Blend](https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/nodes-reference-for-substance-graphs/node-library/material-filters/effects-material/height-blend) 中偏移、对比度与优先模式。其参数值不能直接代入本例阈值。
2. Painter 先做钢底、釉漆，再从釉漆的局部遮罩中扣除磨损。给磨损和污斑分别加允许范围。若使用 [Metal Edge Wear](https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/effects/generators/metal-edge-wear)，准备位置、曲率、AO 和世界空间法线，先检查曲率与 UV 缝，再用接触历史与手绘遮罩打破整齐白边。
3. 雨痕图层只开启目标属性，检查文件导出模板是否把高度再转成了法线。若干表面细节已合成，要验证最终湿区是否真的趋平。单纯叠一张平法线并使用保持细节的混合，可能完全不会削弱下层细节。参考 [Painter 逐通道混合说明](https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/interface/layer-stack/blending-modes) 中 Normal Map Detail 和 Combine 的语义。
4. 输出前逐路预览效果图。用户要求四个独立效果时，材质 ID、ORM、透明度与效果图分开。若工具导出链对 A=0 清掉隐藏 RGB，用四张独立灰度图经过无损数据打包，最终核对解码后的字节。

## 公开案例有什么可以迁移

- [Tom Turner 的 The Suburbs](https://80.lv/articles/the-suburbs-ue4-environment-breakdown) 用多级掉漆木材与金属屋顶组织高度过渡。可迁移点是先按磨损历史定义状态，再用低频笔触控制细碎边界。此文为 UE4 作者流程，不能据此断言 5.9 的接口行为。
- [Mudra Roy 的 Rusty Stop](https://80.lv/articles/combining-workflows-to-create-weathered-rusty-building) 把平铺材料和独立位置遮罩分开。材质 ID 和本例可重叠的 G/B/A 效果各自采用独立语义。
- [Vanessa Celine 的环境变体着色器](https://vanessaceline.artstation.com/projects/ELLake) 展示投影、绘制、细节以及外观变体的函数拆分。本实验仅借鉴分工，没有复刻该资产、三平面投影或具体图表。

