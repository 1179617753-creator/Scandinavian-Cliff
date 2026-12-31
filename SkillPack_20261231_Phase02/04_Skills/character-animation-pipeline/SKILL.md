---
name: character-animation-pipeline
description: 3A普通角色高低模与变形拓扑、Blender骨骼蒙皮、UE5.9重定向、AnimBP、IK、Cloth、LOD、演出与验收。
---
# 角色与动画生产
先锁角色尺度、骨架兼容、相机和动作需求。高模形体/解剖/服装审核后才低模、UV、烘焙；变形拓扑需实际姿势验。骨架控制与Deform分开，FBX一致root、rest pose、单位与names。蒙皮归一并实测极端姿势；同骨架不要随意改共享Skeleton。
- 先 Idle/Walk/Run/Stop/Jump/Land小链，IK retarget验证T/A pose、骨链、脚接触、步幅，状态机及Blend Space和同步组。
- in-place与Root Motion分开，动画不授权玩法状态或穿越碰撞；局部IK修脚滑而不掩盖骨架问题。
- 角色性能包含skin、骨骼、动画、cloth、透明头发、材质slot等，不仅面数。分LOD与目标设备实测。
- 演出保存可编辑Control Rig和Bake副本，face morph拓扑锁定，Sequencer真实与离线Movie Render区别。阅读[角色完整验证](references/character-workflow.md)，原生工具待本机实测。
