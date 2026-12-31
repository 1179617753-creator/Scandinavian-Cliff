# 雾渡关 · 俯视关卡美术与 Unreal Editor 巡检设计

第 12 批独立研究，版本 1，2026-12-31。适合做 2.5D 竹林出口、古城岔路、动作 RPG 与可旋转战术 RPG 的场景评审。本包包括原创模型、生成代码、实际渲染、离线交互、回归数据和三个中文技能。没有接入 UE、商业游戏工程或实际竹林关卡。没有玩家实测。

## 先用五分钟

1. 先看 [56 页图文报告](Results/report/Mistford.pdf)。前 10 页说明十字路口、正反例与几何，11–18 页比较相机，19–26 页检查四向地标与旋转漏报，27–38 页处理遮挡、战斗、人物轮廓和视觉噪声，39–44 页看楼层、点选、路线与布局，45–51 页回查游戏证据，52–56 页看插件和实机验收。报告使用全尺寸渲染的压缩副本，颜色测量取原始无损 PNG。
2. 将完整研究包解压，打开 [离线验收台](Results/Lab.html)。不需要服务器。浏览器应允许本地 JavaScript。页面不请求外部资源。不要只复制 HTML，也不要在 ZIP 预览窗口中打开。
3. 拖动 A/B 分隔线，依次选 B/C 的悬棚、B/E 的隐形墙、K/Q 的危险边。分组编号和单图名称都在下拉框内。看完探针可关掉图层，检查实际画面。在 [人物轮廓](Results/Lab.html#silhouette) 选择 47 和 94 厘米，比较实际开孔与几何预测。
4. 到 [选路前](Results/Lab.html#approach) 比较前移与拉宽，切换三档留白。到 [四向地标](Results/Lab.html#compass) 比较屋脊、铺地和路肩，切换“危险边界”查看透视镜头的单点损失。在 [逐度扫描](Results/Lab.html#sweepturn) 把间隔从 45° 改成 1°。到 [楼层图](Results/Lab.html#floor) 试着从前场上楼，再反向从楼台落回地面。到 [生态预览](Results/Lab.html#ecology) 换种子、应用、撤销和重做。只有网页内存改变，刷新即可重置。
5. 到 [点选与行动](Results/Picking.html) 直接点击实渲图。默认 K 版能看清人物，指针却会点中悬棚。切换棚顶规则，比较最终目标。再选 B 正交 0°、板车和两墩间，切换避险，看路线的变化。
6. 用 Blender 4.3.2 查看 [可编辑场景](Results/Mistford.blend)。默认是 B 版。16 台同画幅镜头与隐藏的路线辅助线见 [模型说明](topdown-camera-audit/references/EditableModel.md)。

## 三个技能

| 技能入口 | 用在什么时候 | 关键材料 |
|---|---|---|
| [topdown-art-direction](topdown-art-direction/SKILL.md) | 立项、案例考据、主次线索、负空间、造景交接 | [证据手册](topdown-art-direction/references/EvidenceAtlas.md) · [画面观察](topdown-art-direction/references/VisualObservations.md) · [十字路口走查](topdown-art-direction/references/JunctionReview.md) |
| [topdown-camera-audit](topdown-camera-audit/SKILL.md) | 正交与透视、屏幕可见性、镜头参数筛选、危险边缘 | [相机协议](topdown-camera-audit/references/CameraProtocol.md) · [接近实验](topdown-camera-audit/references/Approach.md) · [雾渡关参数](topdown-camera-audit/assets/mistford.json) |
| [topdown-layout-contracts](topdown-layout-contracts/SKILL.md) | 从入口到目标、楼层与交互、模块、PCG、设计师覆盖、撤销 | [布局实验](topdown-layout-contracts/references/ContractNotes.md) · [逐镜头诊断](topdown-layout-contracts/references/ReviewPackets.md) · [UE 接入方案](topdown-layout-contracts/references/UnrealEditor.md) |

三个目录通过相对路径共享夹具和数据。建议保留完整目录结构。任何脚本都不需要真实项目、账户、云端密钥或第三方游戏资产。技能可直接作为方法手册阅读，本包不执行全局安装。

## 从问题跳到证据

| 现场现象 | 先打开 | 查错顺序 |
|---|---|---|
| 走到竹林出口才发现应该转弯 | [预读实验](topdown-camera-audit/references/Approach.md) | 第一次见到地标的站位，最后能改道的站位，HUD 占位，拉远后人物尺寸 |
| 地面看起来能走，角色停下 | [路线横截面](Results/figures/sections.svg) | 实际体型、局部净宽、单步高度、有向路径、状态门 |
| 转过门楼后一瞬间找不到路 | [逐度扫描](Results/Lab.html#sweepturn) | 入向、偏航取样起点、连续缺口、备用纹章、背面与第二层遮挡 |
| 角色可见却读不出危险 | [轮廓](Results/Lab.html#silhouette) 和 [危险边缘](Results/data/ring_boundary.csv) | 本体、脚圈、真实预警边界和命中时序分开检查 |
| 点击箱子没有动作 | [点选页](Results/Picking.html) | 界面捕获、首命中、能否穿过已切开的前景、服务点、能力与权限 |
| 换一批竹子后路线或地标出错 | [生态预览](Results/Lab.html#ecology) | 锚点锁定、插槽、最终包围、路网、受影响镜头、撤销与重做 |

## 用三道检验读结论

| 控制 | R 可达性 | V 相机可见性 | G 艺术引导 |
|---|---|---|---|
| A → B，侦察员从南向北 | 两墩间 0.76 → 3.34 m，北路断转通，瓶颈移到门柱 2.78 m | 正向棚下角色 0/9 → 9/9 | 局部暖亮量的分布改变，单因素另看 F/G |
| C，只加棚 | 北路仍通 | 角色与危险面均为 0/9 | 门牌可见不能抵消角色受挡 |
| E，只加不可见碰撞 | 北路断开 | 门牌 9/9，与 B 采用同一视觉布局 | B、E 的 1,166,400 个 RGB 像素逐点比较，0 个不同 |
| K → Q，单孔改双孔 | 通行未改 | 正向人物都为 9/9，危险周界 0/32 → 32/32，反向 Q 仍只有 23/32 | 静态可见不证明玩家能及时回避 |
| 茶铺、楼台、地窖同 XY | 8 种开门、楼梯、钥匙状态，288 个有向起终点判定 | 图标可重合，必须带 FloorId 和 AnchorId | 发现、已处理、当前可用分开存 |

**镜头参数有适用域。** 31 个距离位置、3 个横向偏移下，25.2 m 视宽与向北前移 1.1 m 的候选在正交 0°、45° 各保住 3,348/3,348 个目标点。透视下还会被底栏挡住 162 个点。正交 90°、180° 时无法靠原正面门牌定向。结论仅对指定相机、HUD、角色与路段有效。

**地标也能变成遮挡物。** [四向复查](topdown-camera-audit/references/FourWays.md) 比较原牌、铺地、屋脊和路肩。标准正交的 200 个机位中，单靠原牌只有 75 个能看全。西墩贴面与原牌组合达到 200 个。换到俯角 38°、偏航和站位也另取半档的透视复查组，只有 155/192 个能看全。失败位置里 24 处贴面被门楼挡住，13 处被竹叶挡住。不凭总体均值宣告通过。

**稀疏采样会漏报。** 路口中心、正交俯角 48° 的门牌加西墩贴面，偏航从 0° 起每 45° 检查一次得到 8/8 全见。每度检查得到 349/360 全见。余下 11 个方向仍有 7–8 个点可见。请看 [角度色带](Results/figures/yawband.svg) 和 [逐度试验](topdown-camera-audit/references/Rotation.md)。

**九点不能代替完整轮廓。** [轮廓和脚圈](topdown-camera-audit/references/Silhouette.md) 比较两组大小孔。正向 47 cm 孔已能看到九点，人物本体和脚圈却只有 1,362/2,170 与 5/310 个像素中心可见。扩大到 94 cm 后本体完整，脚圈还有 92 个中心受挡。反向也成立，茶铺檐下九点全挡时，仍有少量本体露出。

**图上点选与实际执行。** [点选协议](topdown-layout-contracts/references/PickProtocol.md) 用射线与代理盒、既有可见性记录和有向邻接表复核 18 幅图的 1,872 个条件。B 版板车接近两墩之间，普通路线 3.3 m，考虑预警圆后变为 3.5 m。代理只表示局部规则，实际 UE 的选中和执行保持未知。

**以后怎样验证引导。** [试玩方案](topdown-art-direction/references/Playtest.md) 配有只含表头的 [空白表](topdown-art-direction/assets/playtest_trials.csv) 和 [离线汇总脚本](topdown-art-direction/scripts/trial_summary.py)。它保留未选择、超时、放弃、技术故障和真实完成的不同分母。发布包没有任何参与者记录。

**原始尺度只属于本例。** 米制角色体型、道路宽度、台阶能力、视窗留白、九点要求、摄像机和槽位预算是可修改的研究参数。美术代理未经过玩家结果标定。UI、材质、弹道、角色感知与游戏内点击需要实机另测。

## 来源与分发范围

[Sources.csv](topdown-art-direction/references/Sources.csv) 按资料编号提供 78 条记录、77 个不同主链接。含 D 开发方资料 56 条（其中 16 条 Epic 文档），I 访谈或演讲字幕 5 条，P 署名作品集 9 条，V 公开画面观察 8 条。V 在证据表里表示观察来源，在 R/V/G 诊断中表示相机可见性。H 表示本包建议，M 表示原创实验。官方更新、提案与补丁按原始阶段引用。讲义、摘要、字幕与访谈分别说明核读范围。

资料覆盖《暗黑破坏神》初代提案至四代、《博德之门》早期与 BG3、《火炬之光》一至三代、《神界：原罪》一代增强版与二代。另比较 Hades、Path of Exile、Pillars of Eternity 及跨类型的白盒和模块实践。未将预览图、原始概念画、商用模型、第三方讲义或音视频装入研究包。外部作品和商标归各自权利方。本包无官方授权或合作关系。


## 如何验证

下列命令从解压后的研究包根目录运行。Windows 可用对应的 Python 启动器替换 python3。Blender 命令行可执行文件需在 PATH 中，或用 --blender 指定绝对路径。建议保留一份无改动的发布包对照。

```bash
python3 -B verify.py --hash-only
python3 -B verify.py --geometry
python3 -B verify.py
```

- 前两条只需 Python 标准库。哈希校验检查文件字节与文件集合，换行被 Git 自动转换也会出现差异。几何校验重聚合发布数据，检查各类反例，未重新计算射线。
- 第三条使用 [Python 依赖表](requirements.txt) 中的 NumPy、Pillow、jsonschema 与 PyMuPDF。它检查 CSV、图片、契约、报告、引用映射、[验收记录](Results/verification.json) 和校验清单。该命令不联网复查网页。
- 复算用独立的空输出目录。geometry 在 Blender 里重建几何、投射射线，重算布局契约与矢量图。data 再从附带的无损图测量并生成可编辑工程、诊断包、两份交互页和图文网页。all 重渲 52 张原图，按 CPU 性能可能需要较久。--compare 比较新生成的表格、JSON 数据和 SVG 字节。它不会比较 PDF、PNG 的时间戳或二进制工程。

```bash
python3 -B reproduce.py --mode geometry --out ../mistford-geometry --compare
python3 -B verify.py --geometry --results ../mistford-geometry
python3 -B reproduce.py --mode data --out ../mistford-data --compare
python3 -B reproduce.py --mode all --out ../mistford-new --threads 4 --compare
```

需要重新打印 PDF 和运行浏览器交互检查时，可在 data 或 all 后加 --pdf。有 Playwright 自带 Chromium 时可省略 --browser。有单独浏览器时请改为自己的绝对路径。

```bash
python3 -B reproduce.py --mode data --out ../mistford-print --pdf --browser /path/to/chromium --compare
```

**环境记录**　发布版本使用 Blender 4.3.2，Cycles CPU，每图 48 样本，Standard 显示变换。外部 Python 3.12.16，NumPy 2.3.5、Pillow 13.0.0、jsonschema 4.26.0、PyMuPDF 1.26.6。排版与离线测试环境为 Playwright 1.62.0、Chromium 158.0.8127.0 和已安装的简体中文字体。依赖和浏览器不随包分发。若字体、渲染器、操作系统或数值库有差异，先看页面溢出报告、原图差异与最坏探针，再解释哈希差异。

[结果字典与复核记录](Results/README.md) 说明每组数据的分母、单位、适用范围和复测入口。修改夹具尺寸或规则后，原发布断言可能按预期失败。保留旧预期，再评估是否接受新基线。
