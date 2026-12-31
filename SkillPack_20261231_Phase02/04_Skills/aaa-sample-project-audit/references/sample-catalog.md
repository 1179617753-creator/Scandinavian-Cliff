# 可公开学习的工程和已发行游戏技术案例
日期2026-12-31；以下为官方页面及原讲者公布摘要相关内容。本批未下载 UE 示例、未编译商业游戏公开代码。示例能学习不等于允许将资产原件放公共仓库。

## Epic UE5.9 官方项目
|项目|可学习的具体入口与特点|验证/迁移任务|
|--|--|--|
|City Sample PCG|新版本利用 UE 内 PCG 组织城市，不同于早期 Houdini 数据流程；Primitives/Examples、18 个依赖阶段、手放地标、道路及分区、Assembly 与 Shape Grammar、Edits 内置对照|隔离一小街区；暂停自动生成、先看简化布局；给 3 种建筑年代/风格加 metadata，选择目标区、调参数并回读道路/楼高/排除区，确认其他区不改。文档说明此 PCG demo 缺原版交通行人，流送默认关闭，不能当可玩城市。|
|City Sample 原始项目|源于 Matrix Awakens 技术样片的设计资产与技术；Houdini城市数据、Mass人群交通、Nanite、动态照明和音频|先读 docs，不装全工程；测试静态场景与小群 actor，分别研究包、实例和运行预算。不是完整商业游戏源。|
|Electric Dreams|混合手工与 PCG 环境、Substrate、Lumen、Nanite、Soundscape；完整区域4×4公里且流送关闭；官方推荐64GB RAM/10GB VRAM，最低32GB/8GB且要求DX12|优先小 example level/graph，先用占位树与少量地形验证植物簇、岩块和排除区；不要在8GB级设备强行加载全集。研究手工主景与程序填充如何衔接。|
|Lyra|Core与 Gameplay Feature plugin、可选 Experience、通用动画/UI，官方提供学习资源而非固定模板|只研究模块生命周期、输入和非战斗交互：一个体验配置/启停插件；测切换无重复 event、包内资产可解析。|
|Game Animation Sample|Motion Matching+胶囊驱动移动，动画为重点、玩法简化，支持不同帧率观察与动画蓝图IK选项|用相同骨架对比 Idle/Walk/Run 的步幅、脚滑、坡地；切换IK和实际帧率测试，保留基线。|
|Content Examples|按技术主题的可交互示例，含渲染到纹理、材质、Landscape、Blueprint、FBX、UMG等|只挑一个最小功能地图，建立A/B资源、对照输出pixel值或actor状态，学习API后将一条规则迁移到自己的隔离图。|

## 已发行AAA游戏原作者资料（不是公开完整工程）
- Guerrilla《Horizon Forbidden West》工具规模：工作室公开分享大量资产的索引/流送与内存元数据。可迁移：本地 Asset Registry metadata、分页检索、异步加载，先缓存小索引而不是加载全部纹理。
- 同游戏内容包装：分析依赖图、减少读操作，注意磁盘重复与加载性能取舍。可迁移：PrimaryAsset引用、Cook/streaming报告与 cold start A/B。
- 同游戏环境谜题：设计师讲从概念、blockout、跨部门、试玩到迭代；做一个室内展陈谜题/无战斗路径，测首次发现、完成率、玩家指引。
- Ubisoft《Far Cry 5》程序环境：作者公开摘要说明按 biome、地表、河网、崖壁工具管理大空间，保局部微调。练习先交验真实地形与路径，再规则生成边界植物簇。
- 《Assassin's Creed Origins》世界设计自动验证：日常自动测试并用可视化报告发现世界数据问题。可迁移成资产命名/重复ID/路径碰撞/流送和导航的定期QA，不把截图当通过。
- 《Assassin's Creed Odyssey》材质生产：GDC公开摘要从概念到预生产和量产的 Substance 材质/技术流程。建立材料身份、唯一遮罩、tile与共享母材质，小样验收后复用。
- 《Assassin's Creed Valhalla》世界美术方向：作者公开摘要论述从生物群落设想到资源及程序化工具，保持自然多样与自由导航。以可玩路线负空间和层级动态测试。
- 《The Callisto Protocol》环境量产：公开摘要聚焦模块化、材质、扫描和 marketplace 组合，说明小团队要先建立可复用高质资产，而非每件重做。
- 《Sunset Overdrive》流程自动化：公开摘要说明程序化生成后艺术家聚焦特色建筑；原理是生成壳与可手调的差异，不是自动实现全美术。
- 《Horizon Zero Dawn》GPU procedural placement 公开摘要：艺术规则驱动丰富场景元素，学习规则与渲染分离；不能将专有引擎实现硬套 UE。
- Guerrilla面部生产分享：公开简介显示面部品质规模化和PS5精度；启发统一骨架/材质基线与变体质量检查。
- Guerrilla Jolt physics 公开简介：从商业物理切换开放源项目取得具体资源/模拟收益，效果仅限作者项目，不能拿作 UE 一般性能承诺。
## 少数合法发行源码库（历史、部分源码；只学习非武器普通技术）
EA C&C Remastered Collection 公开 GPL v3及附加条款的两个模块与地图编辑器；原项目需要拥有游戏运行完整二进制，索引 README，不能宣称完整商业引擎。官方公开 INI.CPP 相关段落显示场景由配置读取，可结合数据表/稳定ID关注序列、格式版本，避免把时代较老的架构复制进 UE。另一个 id Software DOOM 3 BFG 源码发布附GPL及条款，README说明有省略功能及需游戏数据，仅学习 renderer/framework 的生命周期和模块边界；不转发代码或商业资产。公开仓库原项目许可不自动授权其他资产。
## 案例来源
- https://dev.epicgames.com/documentation/unreal-engine/city-sample-pcg-for-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/city-sample-pcg-and-mcp-server-interaction-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/city-sample-project-unreal-engine-demonstration?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/electric-dreams-environment-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/lyra-sample-game-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/game-animation-sample-project-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/content-examples-sample-project-for-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/samples-and-tutorials-for-unreal-engine?application_version=5.9
- https://www.guerrilla-games.com/read/scaling-tools-for-millions-of-assets-for-horizon-forbidden-west
- https://www.guerrilla-games.com/read/space-efficient-content-packaging-for-horizon-forbidden-west
- https://www.guerrilla-games.com/read/relic-ruins-creating-environmental-puzzles-for-horizon-forbidden-west
- https://www.guerrilla-games.com/read/knocking-on-death-s-door
- https://www.gdcvault.com/play/1025557/Procedural-World-Generation-of-Far
- https://www.gdcvault.com/play/1025452/Test-Automation-in-Game-Development
- https://www.gdcvault.com/play/1026145/Texturing-the-World-of-Assassin
- https://www.gdcvault.com/play/1027284/Art-Direction-Summit-The-Natural
- https://gdcvault.com/play/1028977/Building-a-Next-Gen-World
- https://gdcvault.com/play/1022216/Procedural-and-Automation-Techniques-for
- https://www.gdcvault.com/play/1024700/contactUs
- https://www.guerrilla-games.com/read/creating-the-many-faces-of-horizon-forbidden-west
- https://www.guerrilla-games.com/read/architecting-jolt-physics-for-horizon-forbidden-west
- https://github.com/electronicarts/CnC_Remastered_Collection
- https://github.com/electronicarts/CnC_Remastered_Collection/blob/master/TIBERIANDAWN/INI.CPP
- https://github.com/id-Software/DOOM-3-BFG
- https://github.com/id-Software/DOOM-3-BFG/blob/master/README.txt
## 本机下次案例审核
优先 Content Examples 的小地图及City Sample PCG的 Primitives/Edits 对照；记录实际安装版本、下载大小，先向用户确认>5GB下载。读入后建立资产目录、层级、引用、graph输入输出、参数表、基线图片/统计；不在原例中直接修改。新建隔离副本，以相同相机复现一个局部 feature，记录差分和回退。
