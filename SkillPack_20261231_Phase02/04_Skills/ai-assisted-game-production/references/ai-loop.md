# ScenePilot: 从真实工程约束到AI可编辑场景
## 官方案例证据
Epic 5.9 文档展示 City Sample PCG 使用 MCP 调整城市：参数级（楼高、路宽、风格、植被）和结构级（分区分支、形状语法）、原图参数与输入位置有依据。项目的子图按依赖顺序运行，以可检查的 variation 内嵌 prompt metadata。这里是对官方页面的分析，不是本机实测。把同类方案迁移到小体量环境：例如控制一组木质建筑历史风格、尺度、屋檐模块、主路通行，而非让LLM从零堆大量单件。
## 可重复操作
1. 指定需求：任务 ID、项目/地图/对象、视觉目标、规模、高度/尺寸和相机、不得修改区域、资源许可、性能约束。用户选中资产/id 比盲查全工程更有效。先读取局部所需的快照，不传私有全目录。
2. 确认实际工具 schema、版本、world，MCP loopback、批准范围、只读分析初始图；PCGToolset和Editor Toolset启用后先读原生 Skill。优先选现成 graph，其次复制改，再新建。具体节点 pins、参数与 data types 查实际 schema。
3. 建立 baseline：原图、seed、图依赖、节点参数、同机位截图、point count、静态网格/材质、通路/边界排除。把原图放只读或保留副本；生成暂停时先做 graph layout/debug 简化，完整重算风险成本需预估。
4. 输出计划：引用实际 node/asset ID，列出前置、精确修改、预计影响域、回滚和测法；只读方案不意味着授权执行。按拓扑依赖分小步，严禁直接写未知脚本。数据补丁先 schema、语义、权限判断，通过用户确认和相同revision才应用；执行前再次检测。
5. 生成后验证：PCG Data View按官方说明读上一次真正执行结果；首个请求启用检查后需重跑，循环节点目前限制。读取特定属性/小范围点，禁止无意义 dump 大数据。检查 seed一致、数量、分布、距离、坡度、排除区域、网格引用等，实际相机和玩法另验。检查失败时回滚，再只修问题分支；不全图重复增节点。
6. 原画回环：布局/机位真值来自真实UE；概念可 paint-over，但透视/门窗结构更改先修改白盒，在三机位比对。材质从结构Height和通道派生，生成的图片只当参考或授权原始素材；模型只在真实高模审核后拓扑低模、UV、烘焙。表面Mask位置和通道分离、可重放。
7. AI结果不是作者看过的能力证明：文档声称/合成mock/真实工具/引擎PIE/打包运行分级。缺工具时明确状态，不用 Blender 图或AI概念冒充UE。定量clip与独立美术判断均保留。
## Evals：用任务式回归，不堆指令
每条Skill至少一个正例和两个负例，来自真实典型失败。例：修改局部PCG区域里的建筑材质风格，输入明确选择及原图版本；目标点位置不变、其他region不变、graph输出设定更新；失效对象/stale revision/空选择必须无写。再次运行相同seed输出一致。图修改想法不等于运行通过；对图改动保留文件差分和原生版本。记录指标：请求→成功、语义正确、空白保护、回写还原、视觉主次和可玩性；时间、工具调用次数、失败重试、GPU/CPU开销另记，非只比较token。
## 实际可移植知识
若语义检索可用，官方5.8+实验性需要embedding provider与索引，未知成本/隐私，先用本地 metadata 标签、缩略图/尺寸和规则；不要索取用户密钥到浏览器。原生MCP工具在5.9有编辑器与runtime工具，默认仅开启测试所需编辑器工具，不将服务暴露网络，不应用到生产/Shipping运行。
## 公开来源
- https://dev.epicgames.com/documentation/unreal-engine/working-with-pcg-and-llms-using-unreal-mcp-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/city-sample-pcg-for-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/city-sample-pcg-and-mcp-server-interaction-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor
- https://developers.openai.com/blog/eval-skills
- https://developers.openai.com/api/docs/guides/structured-outputs
- https://developers.openai.com/plugins/build/skills

合成回归（纯Python，不安装引擎）：`python scripts/check_pipeline_fixtures.py`，验证关卡可达、地形/trim/模块数据、轮廓IoU和候选构建门禁。只能作为前置测试，不能证明物理碰撞、实际渲染、打包或发行。
