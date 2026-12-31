---
name: ue-ai-network-validation
description: UE5.9普通NPC的感知导航、BT/StateTree、EQS/Smart Objects、服务器权威复制与多人回归性能检查。
---
# NPC与联网规则
不为静态装饰NPC过度搭架或为非联机项目强加专服。感知→导航/查询→决策→执行组件，服务端授权和客户端表现分开。
- AI Perception事件和遗忘、导航agent与真实Capsule；BT的任务完成/Abort和StateTree的层级状态/资源释放；EQS按过滤→评分，空结果安全退出。
- Smart Object座位/展陈点查找、Claim、移动Use、Release；竞态、目标消失、失败恢复测试。
- Authority/ownership/replicated property/RPC/late join区分；服务端再次校验，重复/stale拒绝，关键规则不依赖视觉同步或本地SaveGame。
- 数据、Functional、PIE、多进程包体、目标网络与性能分别验。[NPC/联机测试](references/npc-network.md)。
