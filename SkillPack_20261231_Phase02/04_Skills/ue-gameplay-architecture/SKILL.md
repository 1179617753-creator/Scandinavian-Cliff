---
name: ue-gameplay-architecture
description: UE5.9玩法程序GameFramework、增强输入、数据驱动交互、GAS与版本化存档；构建可玩垂直切片与状态验收。
---
# 玩法程序基础
先最小可玩灰盒。C++负责可测试规则、生命周期、稳定接口与高频逻辑；BP/数据资产表达设计变体，按实测选择。
- Framework按状态所有权分GameMode(服务器规则)、GameState(共享)、PlayerState(会话玩家状态)、Controller(输入)、Pawn(表现/移动)，GameInstance跨地图并非磁盘持久化。重生/地图切换明确Initialize/cleanup。
- EnhancedInput Action/Mapping Context与物理键分离；交互组件trace+接口，显示与规则分离，范围、遮挡、当前状态和授权校验，重复ID无重复结算。
- GAS仅复杂多能力、资源、预测时引入；ASC明确owner/avatar，GameplayEffects/Tags/Cues分规则、状态与表现，所有退出路径释放资源。
- UPrimaryDataAsset、表、AssetManager软引用和模块化依赖，稳定ID与Cook包含验证。SaveGame版本/迁移/不覆盖真实档、失败保留原文件。
详见[玩法工作流](references/gameplay.md)，官方资料未本机执行。
