---
name: ue-environment-tech-art
description: UE5.9环境技术美术模块化度量、trim sheet、decal、PCG生态和Landscape、Nanite/Lumen/VT性能边界。
---
# 环境技术美术
先锁实际Pawn、相机、主次路径、历史建筑功能和模块尺寸表。规则网格/命名/pivot，接缝与碰撞验收后精模。
- Tileable大面、Trim长装饰、Hero独立烘焙、Decal局部变化；按物理尺度/纹素密度、atlas padding/真实mip验收。不要用贴花遮挡错误几何。
- PCG分地形→排除路径→生物群落/组→细变化，固定seed和图依赖、锁定手摆，局部再生成。生态与建筑共享组数据但约束不同。
- Landscape高度16-bit与正确section/component，Edit Layers可逆，Weight/Height/Alpha按用途、保底防黑洞。
- RVT/SVT/Nanite/Lumen分离，目标平台与实际项目配置验证；旧渲染不强制升级。资产台账、Shader Stats、帧耗/streaming等真实指标。阅读[技术美术流程](references/environment.md)。
