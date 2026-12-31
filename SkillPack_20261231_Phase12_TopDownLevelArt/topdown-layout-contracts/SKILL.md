---
name: topdown-layout-contracts
description: 将俯视关卡变成可验证的路线图、分层锚点、模块插口、地图标记、生态槽位和编辑器事务。用于规划 Unreal Editor 场景工具、检查 PCG 可复现性和设计师覆盖，以及验证点选、可达、楼层、Undo 或任务状态。附独立 Python 契约实验。
---

# 布局、分层与编辑器契约

## 工作流

1. 固定世界基、单位、楼层、角色轮廓、主支路线和阶段。为地图、物件、插口和手工槽分配稳定标识。坐标重合不自动产生图边。
2. 校验有向图和任务状态。分别测试锁门、解锁、重访、传送、单向掉落和多人异层。把图可达、物理可走、镜头可见、实际可点和视觉引导列为独立结果。
3. 检查净宽、净空、转弯包络、单步高与坡角。横截面是定位工具，不能替代按角色配置查询完整路径。验证孤立落点和动态占位。
4. 对采样视图先投影再反投影，排查 UI 捕获、切孔、点选与实际执行。为同一对象单独配置可操作的位置、能力和楼层。比较普通与避险路径。
5. 用插口本地变换、宽度、方向、手性、兼容类型和高程约束拼模块。检查相邻边和闭环。保留缺口与非法镜像反例。
6. 给程序化内容划分固定锚点、候选池、配额、生态变体、禁区和设计师覆盖。先过滤不安全槽，再用稳定随机序选项。保存被拒绝的候选与原因。
7. 先展示差异，提交前重查修订号和冲突。覆盖、禁用和手摆锁定要可回放。测试无变化提交、过期预览、半途失败、撤销和重做。正式引擎中的事务需另做实机验证。
8. 输出每个失败的规则、场景状态、角色、锚点、证据和最小改动。明确本次未加载或未测试的范围。

## 复跑

保留相邻 topdown-camera-audit 目录，两个技能共用同一份几何参数。在本技能目录运行。导航只需 Python 3.10 以上，完整契约校验另需 jsonschema 4。

```bash
python3 -B scripts/navigation.py --out ./scratch-layout
python3 -B scripts/proof.py --out ./scratch-layout
```

[结构定义](assets/contract.schema.json) 用于类型校验。[契约实例](assets/contract.json) 与 [检查实现](scripts/contracts.py) 定义楼层、路由、生态与事务。[测试套件](scripts/proof.py) 主动注入失败。每次换项目先重写度量和能力参数，再设硬门槛。

## 深入说明

- [点选协议](references/PickProtocol.md) 和 [实渲点选页](../Results/Picking.html) 检查点选代理、交互落点、危险区与不同体型的路线。
- [逐视图诊断](references/ReviewPackets.md) 将可达、可见、引导和输入保存在独立字段，并保留 Unknown 与 NotApplicable。
- [几何、图和编辑器实验](references/ContractNotes.md) 解释数据与结果，界定哪些模拟可迁移。
- [Unreal 接入设计](references/UnrealEditor.md) 给出视口、数据类型、PCG、资产验证、撤销和实机验收计划。
- [相机巡检](../topdown-camera-audit/SKILL.md) 与 [艺术方向](../topdown-art-direction/SKILL.md) 分别处理可见性与引导。
