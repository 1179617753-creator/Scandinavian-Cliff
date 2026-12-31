---
name: sd-procedural-materials
description: 在 Substance Designer 14.1.2 规划和验收结构化程序材质，重点用于木板、瓷砖、岩板的分层、高度与常规节点组合。
---
# SD 程序材质结构
本 Skill 为现有 sd-readable-layers 的材质配方补充，不取代其主线和 Frame 标准；若两者冲突，以当前项目约束和用户最新要求为准。公开 Adobe 14.1 文档已查，本机 14.1.2 API/具体节点/兼容性仍需验证。
- 从参考年代、用途、尺度、光向与磨损原因拆解，而非直接从照片暗部推 Height。先宏观有效结构，后中层边缘损伤，再微表面。
- 常规节点；不使用自定义 Pixel Processor/自定义计算函数。若项目要求递归零 PP，需要检查 factory graph 内部依赖（例如 Flood Fill 等），不得凭顶层名称假定。优先复用共享散布、随机种子、方向和局部遮罩。
- Height 主线各阶段 Blend 归一，按功能 Frame，独立旁路；从 Height 派生 Normal/AO/Curvature 给 BC 和 Roughness 共用结构 mask，避免把几何阴影直接烧进 BaseColor。
- 先做单材质平面/同光照对照与实际 4×4 平铺，检查规律重复和主次层级，再调色。木材避免等距塑料条纹，岩板保持大面，釉面与裸胎分开。
- 本地原生 cook/render、可编辑 SBS、2K输出与版本隔离；不能把工具文档或图库图作为实测结果。参考 [材质配方与QA](references/procedural-recipes.md)。
