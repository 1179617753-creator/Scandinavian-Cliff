---
name: scene-web-editor
description: 本地优先的三维地编网页工具，开发场景代理、资产组合、三维交互、存储、离线运行、性能与回归测试。
---
# Web 三维场景编辑器
先复用现有 checkout。独立静态文件/mock、真实 UE 快照、真实 UE 回写、GPT 真调用分别标注并各自验收。默认不需要云服务器或额外付费服务；依赖锁版本与许可证、可离线运行。
- 数据层为真值：scene/material 文档与 command stack 独立于 Three.js 对象。所有几何、资产、实例、变换和父子组皆有稳定 ID；网格与实例分开复用。GLB 或盒代理只供展示，UE 实机是光照、材质、碰撞真值。
- 明确 UE cm Z-up 与网页米 Y-up 的变换约定，检查轴、符号、pivot、旋转和 winding；不能重复应用 GLB 本身已完成的转换。
- 操作时 gizmo、画笔和轨道视角分模式，pointer capture 和取消状态正确；对象选择基于可见最近命中和稳定实例 ID。笔触一次撤销，不按帧回写。
- 圈选随机生成须确定性 seed、资产白名单、真实高度/坡度、排除/锁定区、最小距离；组合不破坏子 mesh 可编辑性。建筑、岩石、生态独立规则。
- 持久化、用户导出及恢复、版本冲突/失联、精简代理、资源释放、性能采样先于大量功能。
- 材质局部 UV 持久化、层合成与导出见 painter-layer-masks 和 substance-bridge-pbr；GPT 和确认回写见 scene-ai-patch 与 ue-editor-bridge。阅读 [网页实施与验收](references/web-pipeline.md) 中相关段落。
