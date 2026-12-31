---
name: houdini-procedural-building-pipeline
description: 使用Houdini HDA、SideFX Labs、PDG与Unreal创建可复用建筑及地貌资产；规划可控模块接口、参数、预览cook与bake、版本兼容及生产验收。
---
# Houdini程序化游戏环境工具
研究来源为SideFX官方技术文档、公开插件/示例仓库与Embark、Ubisoft、Insomniac的制作经验；未下载或运行Houdini。先用小样解决重复生产问题，保留美术手工控制，勿为单件纯视觉效果重建整套工具链。

## 工作顺序
1. 核查授权、版本与插件：SideFX当前官方入口及仓库README只列UE5.8/5.7预编译版本，不能推断UE5.9已兼容。Houdini Engine UE/Unity免费商业运行许可不等于免费Houdini创作或任意Hython批处理。Apprentice的非商业数字资产不能直接用Engine。查安装版/许可，先隔离项目。
2. 从实际尺度、功能、主次路线、玩家碰撞和风格模块表出发；将建筑规则与视觉资产分开。使用输入blockout、spline或地形；输出模块实例、必要结构mesh、碰撞和socket；源模块保留可编辑。
3. 在HDA内按输入→检查→布局→模块/实例→材质/UV/LOD和碰撞→输出组织，公开必要参数和范围、seed、明确输出节点。用两个简单结构验证重复、特例、端头与不合法尺寸。
4. HDA具有版本化名称和schema，不直接覆盖旧定义。通过Session Sync或示例调试定位具体节点；不要让任意参数变化触发整个关卡重cook。生成预览是临时输出；审批后Bake到单独目录，验证引用、transform、碰撞、标记的手工资产不被影响及包体可用。
5. PDG只用于依赖清晰的大批次、变体或分区调度；记录输入版本/seed/输出hash/失败，失败不晋升至生产。AI只编辑白名单参数/合法资产引用，读回输出和视觉布局后审批。

读取[建筑规则与实际案例](references/building-hda.md)与[最小夹具](scripts/module_fixture.js)。夹具是合成数据测试，不能替代原生HDA或UE5.9实测。