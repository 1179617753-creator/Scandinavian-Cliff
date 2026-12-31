# 俯视关卡的证据手册

把问题落到“谁从哪里看、看什么、要做什么、能否做到”。下文每段的字母指明证据边界。链接旁的编号与 [逐条核读表](Sources.csv) 一致，表内有段落定位和限制。

- **D** 指开发团队或厂商直接发布的材料。编辑器文档只说明公开工具能力，演讲摘要只能支持摘要明说的内容。补丁能证明团队报告并修过某个现象，无法还原内部实现。
- **I** 指开发者受访或公开演讲字幕。**P** 指作者作品集。它们适合界定个人职责、决策理由和具体案例。
- **V** 指公开画面的静帧观察。**H** 是本包的设计推论。**M** 是原创夹具运行所得。D、I、P、V 的编号都可回到来源。数值假设与夹具测量另列。

## 1　暗黑破坏神系列 | 相机能够保证什么

### 从初代提案看两种稳定性

**D**　1994 年 Condor 提案的 Overview 将城镇补给与下地牢交替安排，随机房间、走廊、陷阱和楼梯之间可以完整插入事先做好的场所。Gameplay 把镇上主路、广场、建筑和点选相邻目标连在一起。进入废弃神殿后，地牢信息还受光照、视线及魔法条件限制。提案本身采用回合制。这里只引用构思，不能据此重建发售版的投影或时间机制。[D1][D1]

**H**　城镇让人反复定位，随机探索要求人重复判断当前结构。稳定补给点和可辨的回程边，允许在中间插入不同构造的场所。手做区域的内部连接也要随拼接外部边重新验证。若相机能独立移动，信息揭露不能只由相机位置决定。

### 旧画面的约束如何进入三维

**D**　Kevin Todisco 的 GDC 2022 讲义解释了《暗黑破坏神 II》重制时一个特殊目标。原作预渲染画面与新版三维画面要在屏幕上对应。团队从地砖比例分析投影，把原有单位沿相机射线落到三维地面，并为美术提供沿视向调整位置的工具。固定正交条件下，物体沿该方向位移，屏幕落点可以保持不动，实际楼梯却可能变得非常陡。讲义提及约 30° 的推导只属于此处的兼容目标。[D2G][D2G]

**D**　团队以整块预设作为转换单元，在工具里固定正交参照，把柱、墙和火把等模型组合到对应位置。高差接缝需比较相邻边界标高。一个环路能在逻辑上不断下降，团队在屏幕外重摆预设以适配旧作。黑暗也承担信息边界，团队用基于灯光和深度的衰减遮罩压制本会泄漏到暗区的间接明暗信息。[D2G][D2G]

**H**　加入“锁定参考像素”工具时同时显示位移前后的世界高度、落脚面、阴影锚点、坡角、台阶净空、相邻出口和闭环高程残差。对原作兼容之外的旋转、透视和多人项目，先拒绝矛盾环路并定位冲突边。把重摆风险交给关卡设计师。移动后要从第二相机重做判读。

**D → H**　重制版技术测试后的反馈让团队调整地图叠层配色，并提供物品名显示方式选择。对插件而言，应把地表、全屏地图叠层、掉落高亮和任务符号作为独立开关。用同一底图测试开关组合。若线条与铺地裂缝混淆，先检查线宽、明度边缘和虚实，再讨论色相。[D2][D2]

### 三代到四代 | 背景、轮廓和事件分级

**D**　GDC 2012 的《暗黑破坏神 III》公开摘要明确关联绘画风格、固定相机和玩法目标。它没有提供一套可移植的透视矩阵。Greyhollow Island 的开发文章讲述风暴海岸的现实灵感，敌人构成服从孤立感。冒险模式把信息拆进日志和偶遇事件，玩家可以快速完成悬赏，也能慢慢拼合来历。这个案例在主题清晰时只需少量草图。[D3][D3] [D3I][D3I]

**D**　《暗黑破坏神 IV》环境日志把细节增减放到实际游戏相机里判断。Forgotten Places 借已知视向布置前景和远处异形剪影。另一个地区把近景植物的视差用来拉开深度。Wretched Caves 的主题层能复用场地，Flooded Depths 的过渡段连接不同套件。雨天室外与有火光的酒馆形成环境反差。[D4][D4]

**D**　战斗特效日志给出优先级理由。玩家必须先辨别即将造成严重伤害的攻击，稀有掉落可以稍后处理。强烈特效按作用分配，伤害范围可以跨帧变化，以便与动作和画面对应。[D4V][D4V]

**H**　把同一空间分成三份状态表。探索时先读高位出口和可疑支路。战斗时先读危险边界、可站位置和攻击来源。战后才提高战利品的对比度。固定机位的暗角可以保护中心舞台，旋转机位下要让暗角和遮挡按视图重算。用最亮色强推所有目标会失去事件之间的等级差。

## 2　博德之门系列 | 从底图加工到多视图协调

### 两代技术语境

**I / D**　Infinity Engine 回访区分了预渲染底图分块载入和让角色绕到墙后所需的分层处理。BioWare 的二代复盘给出一条八步流程，始于关卡地图与描述，经过等角概念、建模、摆放贴图、装饰灯光，制作裁剪、亮度、高度和搜索地图，最后放置生物、物件与触发器并写脚本。作者反思早期缺少专门走查，跨部门命名和变更容易错位。[B1][B1] [B9][B9]

**D → H**　二代指南允许常回城镇响应外部事件，也允许先让人看见以后才会开放的地点。这要求地图标记至少区分“可知”“已见”“当前可用”“已处理”。把大门暂时关闭登记为任务状态，把可见但不可达的无意掉落登记为错误。留痕时记录关卡对象的稳定标识和版本。[B9][B9]

### BG3 | 从潜行站位到两台相机看到的楼层

**D**　2020 年开发说明把潜行前布阵、高差和推击关联，并陈述视锥中的光暗会影响隐藏。2023 年 PS5 团队文章介绍直接控制、光标和拉远后的战术视角。前者是开发期机制陈述，后者限定平台，均不提供跨平台通用相机参数。[B2][B2] [B3][B3]

**D → H**　发售前第 19 期城市日志回顾，早期小区域靠传送相连，后来团队扩大连续探索的范围。高处钟楼可作为远望目标，飞行、钻行、形态变化会改变进入同一建筑的可能性。这里关注设计方向，不推断发售版流送细节。插件可为同一目的记录正门、侧门、屋顶与地窖等不同入口，为每条边写角色能力、剧情状态和回程要求。在能提前从上层进入的场景里，查一遍剧情是否错误地依赖经过正门。[B13][B13]

**P / I**　Rick van den Berg 的下城区作品集列出早期建筑布局、装饰和内外环境灯光。Gert-Jan van de Put 说明了把一段白盒处理为合理建筑的任务。Stimona Milanova 把钱庄内部装饰、特定室内装饰及照明、桥梁照明分别署名。Elise Rochefort 的访谈进一步说明，设计师先整合地形、障碍、基础光、碰撞和相机，测试节奏与移动。获批后艺术家与设计方复核叙事和战斗需求。[B6][B6] [B7][B7] [B10][B10] [B8][B8]

**P　顺着同一作者的三个项目找边界。** Tim Wilmsen 在钢铁王座的说明中分别记录空间设计、装饰、概念支持和灯光支持，并将所用模块链接到玻璃结构套件。套件页说明它从单一场景扩展到铸造厂、下城区建筑与高塔，另列饰条和可平铺材质。该页的操作示例又指向下城区室内模块，图区分新增、挪动与更换变体。作者的三份说明能连成一条可追溯的生产记录。材料复用不保证占地、通行和镜头等价。[B15][B15] [B16][B16] [B14][B14]

**D　渲染演讲的公开边界。** GPC 2024 的 Wannes Vanderstappen 在演讲提要中把更大更密的环境、远景、不同灯光下的过场和分屏列为并行目标，并列出延迟渲染下的淡出和看穿效果。这里只核到大会日程与视频说明。不能据此说团队使用了本包的圆形窗口、逐对象射线或任何确定的遮罩阈值。[B17][B17]

**H　把作者操作转为三类变更。** 在游戏镜头下搬动一面墙、在原位换一面墙和改整段铺面的色彩，需要不同的回归集合。换墙看插口、材质剖切、子件 Bounds 与代理碰撞。移墙还须重算房间连接、门侧可达和上下层可见。改色先对比相同曝光下的探针附近，再复查排灯、交互提示与任务状态。若材质会改变遮罩、深度或顶点位置，就把它升级为几何与可见性风险。不要凭操作名称决定能否跳过物理或视觉检查。

| 已记录情境 | 工具里应复测的动作 H | 失败应保存什么 |
|---|---|---|
| 关门周围旋转曾使当前房间看似无法进入，酒馆曾有寻路与选取问题。[B4][B4] | 门开、半开、闭锁各转一圈，从门两侧点地板和门把 | 当前房间、射线首命中、被隐藏组、实际交互和路径终点 |
| 楼层淡出后残留草。[B4][B4] | 墙顶、灯、挂件、贴花、实例、反射与阴影分层开关 | 父组、挂点、归属楼层及未继承对象 |
| 不同楼层合屏时地面曾消失，分屏读档也曾触发环境淡出问题。[B5][B5] | 同 XY 异层、靠近、分开、读档、切战术镜头 | 每个玩家的视口矩形、活动楼层、裁切列表和帧号 |
| 重要任务标记可能迟到、频繁刷新，隐藏宝藏改用范围提示。[B12][B12] | 玩家二迟加入，已发现或已领取时重连 | 玩家可知状态、图标粒度、修订号、去重键 |
| 色觉设置覆盖阵营轮廓、脚圈、地图图标和头像边框。[B11][B11] | 同一关系切换颜色模式，再转灰度并关掉文字 | 形状和线型是否仍可辨，多个界面是否同步 |

**H**　将空间曝光、相机可见性、角色感知、投射物和交互选择分开建模。屋顶隐藏只改变指定视图。若屋顶变透明后仍拦截点击，记录一个明确的选取问题。若透明窗后敌人本来可见但无法射击，显示原因，避免自动删除弹道碰撞。

## 3　神界系列 | 走、看、打、点和环境作用

**D**　一代增强版开发者给出水面、油桶、冰和蒸汽参与战斗的例子。二代开发者进一步举出降雨救火、传送、电击和飞行。由此可以确认环境提供组合动作，无法推断所有元素的判定次序。[S0][S0] [S7][S7]

### 公开编辑器暴露的分层

| 公开依据 | 可以转写的检查 H | 常见误判 |
|---|---|---|
| AI Grid 从上方求可站立面，比较邻格坡度，再从种子判断可达。动态物体注册占用。[S1][S1] | 保存几何立足、从起点可达、当前被动态物挡住三列。标出孤岛，追问是否有传送或跳跃入口 | 给孤岛补种子就认定玩家可以步行抵达 |
| 编辑器分别提供角色移动、弹道、视野、地表和云层相关操作。[S2][S2] | 桥面移动、水上火、空中烟分层显示。每次重建核对人工修订是否仍命中同一层 | 把所有覆盖都写成一个禁行位 |
| HasLineOfSight 只处理网格视线。CharacterCanSee 会考虑潜行，部分对象组合还会建立临时事件关系。[S8][S8] [S9][S9] | 编辑器批量预演使用无副作用的只读快照。运行时感知另测 | 用玩家相机看见敌人替代 NPC 看见玩家 |
| Region 同时限制镜头并处理外围，Camera Lock 只限制移动范围，Cull 可在镜头进入后隐藏外围。TeleportTrigger 能指定落地镜头角度。[S3][S3] [S11][S11] | 记录角色过门、相机过界、玩家切换楼层和入口锁定的不同时间 | 角色脚点一越门，所有视图一起换层 |

**D　尺寸限制**　AI Grid 条目里的原始面积写法为 0.5 m²。该写法本身不足以证明网格边长为 0.5 m。本包的 0.10 m 基准格、0.05 和 0.20 m 敏感性试验均为独立选择。[S1][S1]

**P → H**　Maximilien Dehove 展示的地牢套件约有 160 个可接部件，提到三种高度和两套顶边。Sae Vain 的海滩与宅邸作品分别交代自然场景和室内陈设。可迁移的结构是“边界承担拼合，轮廓和表面承担地方特征”。将高度族、顶边、进出方向、部件占地、手性和危险面写成插口字段。不要拿单套资产数量估算整个系列的美术预算。[S4][S4] [S5][S5] [S6][S6]

**D → H**　批量实例工具支持地形限定、旋转和缩放扰动、重对齐、浮空与相近实例清理。对竹林而言，先保护主路和角色投影，再按坡向、入水边、路肩和房檐设种植区。选择性清理要先展示受影响实例和所属者，给创作者保留锁定对象和撤销机会。[S10][S10]

## 4　火炬之光系列 | 节奏与随机性分配

**D**　初代美术文章解释了柔和背景和清楚的角色装备轮廓如何配合，明快画风仍有阴森段落。二代问答说明起伏地形时常受到“玩家能否辨认通路”的约束。新作的区域变化更看重前后渐变，物品与主题可以由设计师预放候选再按约束选取。[T1][T1] [T2][T2]

**D**　《火炬之光 II》团队区分了两种问题。Passes 承担紧凑的区域衔接，Overworld 鼓励进入后自由探索。Temple Steppes 的河流方向可变，一些关键地标始终存在，而位置和外形有变化。另一篇问答从生产角度区分可拼接块与较独立的区域，前者受接边和规模约束，作者倾向先找记忆点。[T8][T8] [T9][T9]

**H　两个维度并存**　把空间职责（过路、决策、战斗、停留）和生产方式（独立房间、接缝块、手工锚点、局部散布）做成两列。过路区仍可有多个版本。手摆房间也能变化敌人、事件、开门顺序和可拾取物。要降低看路成本，可稳定出口地标的轮廓与类别，改变它的风蚀、附属物和进入方向。

**D**　Runic 的户外制作教程以一个三边需精确拼合的模板为例。北、东、南边不能随意侵占，西边较自由，仍可用地势暗示空间延伸。教程要求实际视角走查碰撞，特别提醒孤岛可能刷出敌人和掉落。另一份提示强调装饰阶段频繁运行并检查高物遮战斗。规则集把块尺寸、相机角度或距离、必需出口等分别表达。正交阴影选项本身不足以判定相机类型。[T3][T3] [T4][T4] [T5][T5]

**H　迁移到十字路口**　封闭边可用旧路、断桥、远门提供想象空间，但近处要给出明确止步理由。若四边都连接，四边都要保护。做完一次美术替换后，依次检查插口、可达、低碰撞障碍、镜头和拾取。三代的产品页还显示堡垒可以装修并承担升级功能。可据此增补“玩家重新布置后仍能到达服务台”的测试，产品页没有公开放置算法。[T6][T6]

## 5　三个可比项目 | 哪一层值得随机

### Hades

**I / D**　Eduardo Gorinstein 说明，试图随机室内障碍和陷阱时，制作模块化房间的成本曾超过多做房间并变化战斗与敌人。Jen Zee 谈到前期叙事与情绪转变对画法的影响，早期色彩脚本用于检查整段体验，有些生态构想最终未采用。官方更新给跨区域过渡房间添加独立预览图标。[H1][H1] [H3][H3] [H2][H2]

**H**　用相同测试时数比较两份计划。甲固定房型，变化敌人初态、刷次和奖励。乙变化障碍，在每个种子重测冲刺空间、掩体、投射线与出生点。记录通过的独立战术选择、修复分钟和重复感。若后者只是障碍换皮又频繁切断走位，先扩大手工房间库。

### Path of Exile

**I**　Rhys Abraham 的开发者演讲公开英文字幕中，河岸块先匹配连接轮廓再按边界组织。户外可由带权网格找路并拟成样条，地牢图的逻辑连接还需落到具体房间和拼块。演讲还讨论了失败重试、孤立物品，以及续作展示中世界地图连接方向与场地出口的关系。这里核读的是公开文字索引，附[原演讲入口](https://www.youtube.com/watch?v=EXnoHTqO7TE)，没有把演示范围扩展为续作发行版的完整承诺。[X1][X1]

**H**　先让任务图写清方向和锚点，再选择河线、桥、坡道及连接块。图通过后仍要验证物理可行性，最后验证所有小地图旋转模式。记录失败种子与首次失败阶段。重试达到本项目上限时回退到通过验证的预制版本。失败记录不能被后来成功的种子覆盖。

**D → H**　Heist 的材质作者 Stan Brown 将既有建筑的图案族带进另一片场所，按当地工艺、人流、污渍来源和保养推理地表。隧道污泥下面和边道用相同的石材逻辑。对雾渡关，可让茶铺搬运带留下短擦痕，关卡中央保留经踩磨的低反差路面，台阶侧边适度发苔。先确认活动来源，再画分布。[X2][X2]

**D → H**　3.12.3 更新预览把高等级行动的最长路线缩短，计划保留奖励房数量、减少主目标沿途的职业门，把部分价值转向奖励房。评审岔路时同时记录步程、强制交互次数、可选绕行成本和收益。把支路做得更亮只能改变其外观，无法解决多次等待造成的节奏问题。[X3][X3]

### Pillars of Eternity

**D**　早期官方美术日志明确描述固定、无透视的环境画面与实时三维角色和效果。二代以 VTC 总部展示开发过程。区域设计师先用 Unity 做白盒，必要时补概念图。这个场景直接进入 Maya，先地板、墙和基础光，再大件和小件。同时在 Unity 里查队伍可走面和碰撞，后续布光源锚点、特效及水面。案例的 3 × 3 指游戏视口覆盖，不能据此推断流式区块或统一格数。[P1][P1] [P2][P2]

**H**　大地图评审与游戏视窗评审要成对出现。按真实视窗截取“刚见地标”“做出选择”“走过门后回望”“队友掉队”四个片段。前两帧确认方向，后两帧检查路径连续、二次定位和遮挡恢复。概念图可早于白盒，也可在白盒批准后补。用待解决的不确定性决定顺序。

## 6　可以迁移的因果边界

| 已知条件 | 可优先尝试 H | 何时停下并换方法 |
|---|---|---|
| 视向锁定、玩家平移 | 沿视线修正前景，压低中心碎边 | 改动让接缝高差或反向视图恶化 |
| 旋转和缩放允许同一门被反向看见 | 为门洞、屋脊和立柱分别放探针，切换远近识别线索 | 正面徽记在反面不可读，需侧面轮廓或备用锚点 |
| 地形可改变战术 | 地面形状、云层、危险范围和投射通道独立观察 | 视觉和惩罚时刻错位，暂停装饰并回到事件轨 |
| 预算有限，空间要反复游玩 | 稳定地标身份，从装饰和遭遇开始组合 | 种子大多只改变摆件，在玩家路径上看不出行为差异 |
| 模块跨套件拼装 | 统一占地、插口本地坐标、手性与高度，另设过渡块 | 需靠非一致缩放掩盖缝隙或闭环高程冲突 |

跨类型参考只提供工作方法。David Shaver 的 GDC 讲义支持在带基础光色的粗模中测试地标与引导。Burgess 和 Purkeypile 的模块讲义说明占地、局部对齐与转轴接边。适配俯视游戏时要在实际视口和单位系统重新验证。[G1][G1] [G2][G2]

[D1]: https://www.graybeardgames.com/download/diablo_pitch.pdf#page=2
[D2G]: https://media.gdcvault.com/GDC%2B2022/Speaker%2BSlides/Resurrecting%2Ba%2BClassic_Todisco_Kevin.pdf
[D2]: https://news.blizzard.com/en-gb/article/23695734/technical-alpha-learnings
[D3]: https://gdcvault.com/play/1015306/The-Art-of-Diablo
[D3I]: https://news.blizzard.com/en-us/article/19987607/patch-2-4-0-preview-greyhollow-island
[D4]: https://news.blizzard.com/en-us/article/23788294/diablo-iv-quarterly-updatemarch-2022
[D4V]: https://news.blizzard.com/en-us/article/23746639/diablo-iv-quarterly-updatedecember-2021
[B1]: https://www.pcgamer.com/how-the-innovation-of-the-infinity-engine-brought-baldurs-gate-to-life/
[B9]: https://www.gamedeveloper.com/design/-i-baldur-s-gate-ii-i-the-anatomy-of-a-sequel
[B2]: https://baldursgate3.game/news/a-little-about-combat-stealth_3
[B3]: https://blog.playstation.com/2023/09/05/how-baldurs-gate-3-adapts-its-expansive-rpg-gameplay-for-your-dualsense-controller/
[B13]: https://store.steampowered.com/news/posts/?appids=1086940&enddate=1691766223&feed=steam_community_announcements
[B6]: https://rickvandenberg.artstation.com/projects/8bzYZE
[B7]: https://gjvandeput.artstation.com/projects/5vOkAW
[B10]: https://milva.artstation.com/projects/EvJRl2
[B8]: https://www.pointnthink.fr/en/elise-rochefort-senior-level-artist-larian-studios-2/
[B4]: https://baldursgate3.game/news/patch-3-mac-support-magic-mirror-more_93
[B5]: https://baldursgate3.game/news/the-final-patch-new-subclasses-photo-mode-and-cross-play_138
[B12]: https://baldursgate3.game/news/patch-7-now-live_121/
[B11]: https://baldursgate3.game/news/patch-4-now-live_96
[S0]: https://blog.playstation.com/2015/10/16/divinity-original-sin-enhanced-edition-coming-to-ps4-october-27th/
[S7]: https://blog.playstation.com/2018/04/05/divinity-original-sin-2-is-coming-to-ps4/
[S1]: https://docs.larian.com/AI_grid
[S2]: https://docs.larian.com/AI_grid_panel
[S8]: https://docs.larian.com/Osiris/API/HasLineOfSight
[S9]: https://docs.larian.com/Osiris/API/CharacterCanSee
[S3]: https://docs.larian.com/Triggers
[S11]: https://docs.larian.com/My_first%3A_Teleporter
[S4]: https://bobmartien.artstation.com/projects/3nVPB
[S5]: https://saevain.artstation.com/projects/vJdPQx
[S6]: https://saevain.artstation.com/projects/lRdZee
[S10]: https://docs.larian.com/Instance_painter_panel
[T1]: https://www.gamedeveloper.com/business/from-the-ashes-of-i-mythos-i-the-art-of-i-torchlight-i-
[T2]: https://www.runicgames.com/blog/2011/05/20/level-design-q-a/
[T8]: https://www.runicgames.com/blog/2011/05/20/making-the-world-of-torchlight-ii/
[T9]: https://www.runicgames.com/blog/2014/05/22/qa-with-jesse-tucker/
[T3]: https://docs.runicgames.com/wiki/Outdoor_Level_Chunk_Tutorial.html
[T4]: https://docs.runicgames.com/wiki/Level_Design_Tips_and_Tricks.html
[T5]: https://docs.runicgames.com/wiki/Level_Rule_Sets_Editor.html
[T6]: https://store.steampowered.com/app/1030210/Torchlight_III/
[H1]: https://www.digipen.edu/showcase/news/eduardo-gorinstein-delivers-challenge-and-fun-hades
[H3]: https://mcvuk.com/business-news/behind-the-art-of-hades-we-value-artistic-integrity-and-excellence-in-artistic-craft-at-supergiant-however-were-first-and-foremost-a-game-design-lead-team/
[H2]: https://www.supergiantgames.com/blog/hades-the-blood-price-update-patch-notes/
[X1]: https://filmot.com/sidebyside/EXnoHTqO7TE/en/en/English/English/Procedural%2BWorld%2BGeneration%2Bin%2BPath%2Bof%2BExile
[X2]: https://store.steampowered.com/news/posts/?appids=238960&enddate=1602715588&feed=steam_community_announcements
[X3]: https://store.steampowered.com/news/posts/?appids=238960&enddate=1602715588&feed=steam_community_announcements
[P1]: https://eternity.obsidian.net/eternity/news/update-34-first-art-update
[P2]: https://eternity.obsidian.net/eternity/news/pillars-of-eternity-ii-deadfire-update-30---from-blockout-to-completion-the-environments-of-pillars-ii
[G1]: https://media.gdcvault.com/gdc2018/presentations/DShaver_Invisible_Intuition_GDC2018.pdf
[G2]: https://media.gdcvault.com/gdc2016/Presentations/Burgess_Joel_Modular%20Level%20Design.pdf
[B14]: https://timwilmsen.artstation.com/projects/Zaz5oR
[B15]: https://timwilmsen.artstation.com/projects/eJEkvD
[B16]: https://timwilmsen.artstation.com/projects/wJLRd9
[B17]: https://www.youtube.com/watch?v=zuDjcoabX7U
