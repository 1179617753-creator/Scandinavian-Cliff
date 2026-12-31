---
name: gltf-native-roundtrip
description: 在 Blender 和 Unreal Engine 的资产生产及网页三维预览链路中验证 GLTF/GLB 往返、组与实例关系、稳定 ID、三角拓扑、UV、PBR/ORM 通道、局部材质所有权与 Khronos 格式校验，不使用 GLB 替代游戏引擎专有功能或可编辑源工程。
---

# GLB 资产互操作：必须实际往返

## 交付边界

- GLB 是轻量自包含运行时/评审资产，BLEND/SBS/UE 原生包维持源工程。单个 GLB 不是所有模型、材质、贴图、编辑历史、碰撞、LOD 和玩法的无损归档。
- 对独立资产和组合选择不同的导出范围，保留父子层级、原始变换、资产 ID 与实例 ID。标识写入节点 extras 或以外部清单明确映射；索引/名称可能变化，不作为永久 ID。
- 预览优先普通 node 引用共享 mesh，兼容范围更广；EXT_mesh_gpu_instancing 只在目标读取器支持、保留稳定实例映射并完成编辑/命中测试后启用。模型加载一次、多节点引用不代表渲染器必然只出一个 draw call。
- glTF 是米、右手、Y-up；不要再次旋转已有导出器已转好的 GLB。将不对称测试模型在父组旋转、非均匀缩放、非零平移后往返，比较世界矩阵/包围盒。镜像与 shear、动画、压缩和复杂层级应另外测试，不假设都能导入。

## PBR 与数据通道

- BaseColor 和 emissive 纹理使用 sRGB 解释，Normal/ORM 等数据纹理保持线性数值，法线为 OpenGL +Y 约定；与 UE 的 DirectX 纹理签名区分，不重复翻绿。
- 规范约定 occlusionTexture 采 R、metallicRoughnessTexture 采 G（roughness）与 B（metallic）；可引用同一张 ORM，也可分别引用。每个通道还受 factor 或 strength 作用。不能只检查 PNG 而忽略 glTF JSON 参数。
- Blender 4.3 经实测：Non-Color ORM 接 Separate Color，G→Principled Roughness、B→Metallic，R→名为 glTF Material Output 的 group 输入 Occlusion；BC 与 normal 分别连接。导出器能把简单材质变成规范槽，复杂程序材质先烘焙；采用独立文件并记录 UV、色彩空间、贴图方向、分辨率及材质槽。
- 相同 mesh 和 material 被 A、B 复用时，改共享材质会影响两者。需实例局部修改时先创建目标材质/网格链接的独立版本，或通过支持的每实例数据实现；保留对照 B 未变。仅实例的 Roughness 常数改动不等于 UV 画笔编辑。通过单 texel 数据夹具验证导出不串色后，真实画笔还要独立测试 raycast、UV 遮罩与背面/未选中像素。
- 真实回读时允许导出器重排/拆分顶点、重新打包 MR、调整 factor；验证有效信号和几何，不强制文件 hash 同一。源资产 hash 仍用于保护是否被意外改写。

## 制作与验收顺序

1. 在隔离工程中制作有两材质槽的不对称测试道具，具备 UV、正常法线、两个共享网格的实例、父组与独立 stableId。导出基础 GLB（避免未经验证的 Draco、WebP、量化和 GPU instancing）。
2. 用独立 GLB parser 检查头、JSON、bufferViews、node/mesh/material 引用及嵌入图片；运行 Khronos glTF-Validator，保留全部 warning/info。
3. 清空验证场景，实际导入基础 GLB，核对父子层次、世界矩阵、三角数、UV corner、ID。不能用源内存对象假装重新导入。修改 A 的材质链接并再导出，控制 B 维持原值。
4. 逐像素比较嵌入 BC、Normal、ORM 信号，尤其效果变化是否只影响指定参数；再由目标 UE/Three.js 读取进行视图、光照、贴图压缩与游戏功能验收。
5. UE Interchange：明确 Pipeline Stack 和 Factory 的导入约定，隔离 Content 目录；比对 SM、MI、材质槽、UV 精度、世界尺度、资产数量和重导行为，碰撞/Nanite/LOD/玩法另行构建。复杂 UE shader 需显式决定材质表达式匹配、Mesh Data 烘焙或 proxy，未支持项不得宣称已还原。

本批实际 Blender 4.3.2 导出+重导测试，Khronos validator 与 Pillow 解码见 [测试方法与结果](references/validation.md)。没有执行 UE 或浏览器真实渲染。
