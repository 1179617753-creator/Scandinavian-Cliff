---
name: aaa-production-gates
description: AAA游戏开发立项、原型、垂直切片、量产与发行里程碑；跨团队交付依赖、风险、证据和质量门禁。
---
# 3A生产阶段
阶段名无统一行业硬定义。设entry/exit条件、负责人、依赖、证据与批准。风险/失败退回改scope或资源，而非改名称掩盖。
1. 概念/立项：目标用户、平台、玩法支柱、核心循环、预算、风险、参考依据。原型单测高风险机制/技术；丢弃无效方案，不把临时代码直接生产化。
2. Preproduction：锁规模、玩家尺度、动线、相机、资产分类/命名/材质、骨架、版本库、测试流程。First playable与beauty corner不等于vertical slice；真实代表段落覆盖美术/交互/声音/UI、保存、目标平台及核心风险。
3. Production：功能与区域独立、设计→灰盒→资产→装配→灯光→UI/FX/audio→玩法与性能QA；用小样实测人效，优先模块与现有合格资产，真实重复任务成熟后自动化。
4. Alpha按功能覆盖约定，Beta内容质量收敛，RC/Gold版本冻结签核，运行设备/许可证/商店规则验证；发布按批准artifact，有回滚和运营反馈。
5. 变更管理：ticket有验收条件、物理单位、版本、owner、依赖和复现证据；严重程度与优先级分开，限制高风险变更，明确返工与回滚。参考[门禁案例](references/production.md)，CI见 ue-build-qa-release。
