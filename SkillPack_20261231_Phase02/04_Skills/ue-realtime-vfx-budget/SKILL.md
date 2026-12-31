---
name: ue-realtime-vfx-budget
description: UE5.9 Niagara普通游戏环境与交互特效，视觉语言、系统图模块、材质与渲染、Effect Type、CPU/GPU预算和目标机回归。
---
# 实时 VFX 生产与性能
基于效果用途、色相/方向/节奏、主体与辅助、生命周期和可见距离定义brief；玩家必要提示不靠单颜色或声音。
- System/Emitter/Particle各作用域，Spawn与Update分开；不变计算上移，User参数边界，事件一次/持续正确结束，模板和材质复用。
- Sprite/Ribbon/Mesh/Flipbook按镜头和成本选，透明overdraw、mip边缘、深度相交、曝光和真实视角检验。
- CPU/GPU按实际能力/数据接口/规模测，GPU仍有CPU系统开销；Effect Type significance、culling、budget、pool/DataChannels按真实压测。
- Debugger/Insights/ProfileGPU/ShaderComplexity，同目标设备/RHI/固定路线比较；无真实编译不宣称通过。补充现有ue-weather-niagara，阅读[特效生产验收](references/vfx.md)。
