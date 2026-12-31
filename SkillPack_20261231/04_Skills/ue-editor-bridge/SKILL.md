---
name: ue-editor-bridge
description: UE5.9 编辑器插件、原生 Unreal MCP、网页代理与关卡资产安全读写、事务、撤销与实机验收。
---
# UE5.9 Editor Bridge
证据级别：Epic 官方公开文档，离线未编译、未实机；先在独立测试地图做普通静态 Actor 读写。
1. 先文件往返 snapshot/GLB→网页→patch→预检→明确审批→Editor transaction→回读与 Undo。不允许网页任意代码/控制台执行。
2. 优先查看安装的 Epic Unreal MCP（Experimental），实际版本、插件、tool schemas、实例身份先核实；减少重造通用桥，但另建窄权限白名单。见 [原生 MCP](references/mcp-native.md)。
3. 用 Asset Registry 索引素材，EditorActorSubsystem 枚举已加载/选中对象，snapshot 标记 partial；实例身份和 UE cm Z-up 精确记录，GLB 仅低模代理。细节与安全回写见 [场景契约](references/scene-patch.md)。
4. 第一版仅 translation，普通未附着 Static Mesh Actor，拒绝 Landscape、Foliage、PCG 生成物、ISM、Level Instance、World Partition 未加载对象及 PIE。整体验证 revision/地图/对象/值/批准；UE 操作在 game thread，事务+回读，失败恢复；不自动保存。
5. 组合层、地形、PCG、MI 另有 adapter：见 [进阶应用](references/pcg-material.md)。先测试一对组合及一块材质，不直接动生产地图。
