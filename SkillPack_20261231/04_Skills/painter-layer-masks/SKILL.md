---
name: painter-layer-masks
description: Painter式非破坏性材质图层、烘焙网格图、Smart Mask、UV 局部选择和准确可撤销的绘制工作流。
---
# Painter式图层
先用一个带倒角、UV不重叠的测试箱锁定真实选区。Paint Layer 手绘，Fill Layer 参数/贴图，Folder 分类。Mask 决定覆盖范围、Generator 依赖 Mesh Maps，Smart Mask 是效果堆叠配方而不是一张黑白缩略图，Smart Material 是可复用图层结构。Anchor Point 让后层引用已生成底层遮罩，依赖无环。
- 烘焙辅助图按需求：AO、Curvature、世界法线、Position、Thickness、ID、Normal。没有真实 Mesh Map 就不给依赖它的效果声称同等准确。高低模三角化/切线基底/UV padding 固定。
- 模型视口刷选/框选→可见表面 UV 命中→mesh、texture set、UV revision 绑定；局部遮罩跟随模型、保存重载、可撤销。空选区不回退 global，明确清除才 global。镜像/重叠 UV 限制和 seam 要提示。
- 每层独立选择/程序 mask、channel values/opacities/blends、seed；未授权通道和区域不修改。用于金属、木、陶瓷：材质成因区分覆盖层、露底、接触磨耗、尘积和流痕。
- 真实 GPT 只产受 schema 约束的层草案，不能扩大 mask 或执行任意代码。先离线规则模式的正面倒角 roughness-only 测试，再接 API。具体配方与验收见 [绘制与合成](references/layer-workflow.md)。
