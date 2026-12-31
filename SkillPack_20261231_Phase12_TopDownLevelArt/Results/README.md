# 雾渡关 · 测量记录

[离线验收台](Lab.html)　·　[点选与行动](Picking.html)　·　[报告 PDF](report/Mistford.pdf)　·　[可编辑场景](Mistford.blend)　·　[按表重放](../README.md)　·　[自动校验结果](verification.json)

## 先看分母，再比较结果

- 长度默认米，角度默认度，屏幕坐标原点在左上。CSV 为带字段名的 UTF-8 文本。空值通常表示未测、不适用或没有命中。零表示确实观测到零。脚本没有加载商业游戏、UE 项目或玩家事件。
- 所有实验使用同一个原创城关。各组有意改变相机、角色位置、遮挡规则或 HUD，部分机位重合。不可把表格行数相加当作独立场景、实渲帧或玩家数量。
- [33 张主对照图对应的诊断](data/review_cases.json) 共 126 项视觉目标判定。R 和 V 各自判断，G 保留样本特征及未知的行为结果，输入通道保留 Unknown。W 体块不参加通行和色光判读。其余三组图不并入该 JSON。
- 52 张 PNG 均为 Blender 实际渲染。主对照 33 张采用 views 目录，预读 7 张采用 guidance，旋转地标 10 张采用 compass，小孔 2 张采用 aperture。更多条件只计算投影、几何或合成事件。图文网页使用图片原件，PDF 输出时对渲染图另做压缩。八张图解是原创 SVG。
- [模型](Mistford.blend) 是标准 B 版快照。Blender 重开后用默认相机重新渲染，RGB 三通道和 [B 版正向图](views/B_O0.png) 逐点一致。该结论限定本次 Blender、渲染器和硬件。另有 [B/E 对照](data/pixel_comparison.csv)，两图各 1,166,400 个像素，RGB 也逐点一致。前者测工程重开，后者证明颜色不能反映隐形碰撞差异。PNG 文件元数据可以不同。

## 文件字典

### 主镜头、跟随与战斗

| 表 | 行数 | 查什么 |
|---|---:|---|
| [camera_checks](data/camera_checks.csv) | 216 | 投影种类、焦点及前后尺度、轴向位移与沿射线位移 |
| [screen_samples](data/screen_samples.csv) · [follow_samples](data/follow_samples.csv) | 15,552 / 22,464 | 主镜头逐点、跟随逐点。用 variant、pose、station、target、i、j 定位 |
| [visibility](data/visibility.csv) | 4,224 | 每组九点，按像素出框、实体、背向、界面、自身被剖切或清晰计数 |
| [stress_views](data/stress_views.csv) | 2,880 | B、S、T 各 960 组，人物九点全部受挡的组数分别为 76、10、0。T 仍有六个点缺失 |
| [ring_rays](data/ring_rays.csv) · [ring_boundary](data/ring_boundary.csv) | 5,760 / 180 | 每组 32 点。静态环和合成技能阶段分别计算 |
| [combat_track](data/combat_track.csv) · [combat_summary](data/combat_summary.csv) | 360 / 12 | 同步、延后、错误优先级。Q 延后三个采样时刻的有效期平均面积交并比为 0.36159 |

主镜头与跟随共 38,016 个点，解析投影与 Blender 主投影的最大轴差为 0.0002695 px。角色、脚点与危险边界并非同一目标。九点和圆周的分母都不能当作画面面积百分比。详见[相机协议](../topdown-camera-audit/references/CameraProtocol.md)。

### 接近、四向地标与旋转

| 表 | 行数 | 查什么 |
|---|---:|---|
| [approach_samples](data/approach_samples.csv) · [approach_views](data/approach_views.csv) · [approach_summary](data/approach_summary.csv) | 11,520 / 1,280 / 160 | 南路八站。固定、前移、拉宽和组合方案首次看清何物 |
| [framing_search](data/framing_search.csv) · [framing_choices](data/framing_choices.csv) | 6,765 / 3 | 三档留白，每档 2,255 个宽度与前移候选。先筛画幅和 HUD，未发射实体射线 |
| [framing_views](data/framing_views.csv) · [framing_summary](data/framing_summary.csv) · [framing_center](data/framing_center.csv) | 3,720 / 120 / 2,232 | Blender 几何复测共 33,480 点。center 仅保留正向中线的逐点子集 |
| [compass_views](data/compass_views.csv) · [compass_summary](data/compass_summary.csv) | 13,776 / 70 | 1,968 种相机条件乘七种布局。比较最佳提示、去人物、原本清晰却被新增件遮住的点 |
| [compass_shots](data/compass_shots.csv) · [compass_failures](data/compass_failures.csv) | 716 / 61 | 十张真实地标图的注释坐标，西贴面未全见的具体机位及原因 |
| [yaw_sweep](data/yaw_sweep.csv) · [yaw_summary](data/yaw_summary.csv) | 19,440 / 54 | 每度测量原牌和西贴面，合计 349,920 点 |
| [yaw_intervals](data/yaw_intervals.csv) · [yaw_sampling](data/yaw_sampling.csv) | 100 / 5,832 | 不完整区间、间隔和抽样起点对漏报的影响。起点变更复用逐度结果 |

[预读](../topdown-camera-audit/references/Approach.md)、[地标](../topdown-camera-audit/references/FourWays.md)和[逐度](../topdown-camera-audit/references/Rotation.md)采用不同的遮挡条件。第一组忽略移动角色对其他目标的遮挡，后两组使用实际平移网格。四向与逐度共有 144 个机位，原牌、西贴面和最佳提示三项均对齐。

### 人物轮廓与实渲对照

| 表 | 行数 | 查什么 |
|---|---:|---|
| [silhouette](data/silhouette.csv) | 31 | 主视图扣除 2 幅 W，按人物本体与脚圈分别检查 127,223 个像素中心 |
| [aperture_curve](data/aperture_curve.csv) | 242 | K 正向及偏航 45°，每 1 cm 加大人物剖切半径。47 cm 与 94 cm 有配套实渲 |
| [aperture_pixels](data/aperture_pixels.csv) | 12 | 两个机位分别取六类区域核对 RGB 变动。区域并非全部互斥 |
| [silhouette_contrast](data/silhouette_contrast.csv) | 99 | 31 幅主视图及 2 幅小孔图，沿本体轮廓配对相隔 1、3、7 像素的内外颜色 |

[压缩行段](data/silhouette_masks.json) 记录逐像素中心的部位和遮挡状态。[人物轮廓](Lab.html#silhouette) 可以改变圆孔半径。实渲对照包括 [正向小孔](aperture/K_O0_047.png) 与 [45° 小孔](aperture/K_O45_047.png)。具体分母和图像证据见 [轮廓协议](../topdown-camera-audit/references/Silhouette.md)。

### 颜色与地面细节

| 表 | 行数 | 查什么 |
|---|---:|---|
| [art_windows](data/art_windows.csv) · [art_proxy](data/art_proxy.csv) | 189 / 27 | 每个版本在三种半径下各取七个局部窗，汇总门牌暖色份额 |
| [art_edges](data/art_edges.csv) | 27 | 入口、广场、脚下三块区域的水平和垂直相邻像素亮度绝对差 |
| [pixel_comparison](data/pixel_comparison.csv) | 9 | 各版本 O0 图像相对 B 的 RGB 差异 |

半径 37 px 时，标准 B 暖色份额 84.65%，加六组灯具的 G 为 27.08%。另外两个半径得到相同方向。G 也改变了支架、局部轮廓和照明。加入地面碎纹的 F，入口平均边缘差由 0.00784 升至 0.01992，广场由 0.00995 升至 0.02397，脚下由 0.01661 升至 0.02455。不能把任何一列解释为玩家读错率或对画面美观的评分。

### 路线、楼层和变体

| 表 | 行数 | 查什么 |
|---|---:|---|
| [traversal](data/traversal.csv) · [width_slices](data/width_slices.csv) | 144 / 4,512 | 从南入口出发的连通性与三条路径横截面。width 不证明可绕过每个弯 |
| [resolution](data/resolution.csv) · [stair_cases](data/stair_cases.csv) | 12 / 4 | 网格敏感性，逐级高度和理想连续坡的不同结论 |
| [floor_paths](data/floor_paths.csv) · [floor_combinations](data/floor_combinations.csv) | 180 / 288 | 五个具名状态和完整八种开关组合，分别测试所有有方向的起终点 |
| [map_projection](data/map_projection.csv) · [fade_timeline](data/fade_timeline.csv) | 40 / 12 | 世界到地图的旋转和逆变换，两个独立视图的显隐迟滞 |
| [contract_tests](data/contract_tests.csv) · [transaction_trace](data/transaction_trace.csv) | 88 / 8 | 预期接受与预期拒绝都算正确测试。撤销、重做、空提交、失败回滚与分支 |
| [candidate_mask](data/candidate_mask.csv) · [seed_sweep](data/seed_sweep.csv) | 22 / 384 | 插槽过滤、三套生态各 128 个种子，分开统计 96 组占位与 382 组资产分配 |

[全部资产键](data/pcg_assets.json)、[固定种子例子](data/pcg_examples.json) 与 [规则说明](../topdown-layout-contracts/references/ContractNotes.md) 共同解释生态放置。楼层相通与否由显式有向边决定。夹具不会因为 XY 重合自动添加边。

### 点选与行动

[1,872 个样本](data/pointer_cases.csv) 是 18 个布局与相机组合 × 4 个体型 × 13 个定位点 × 2 种棚顶点选策略。每行另列普通和避险路线。步数乘 0.1 为米，起点是路口人物附近的 (0, −0.6)。其中 26 行变长，165 行原来可走但没有安全路线。输入命中、目标能否站立、是否有路和能否执行分开记录。

打开 [点选页](Picking.html) 测试任意屏幕点。此页使用 12 张压缩邻接图，按当前体型实时重算路径。浏览器逐项计算结果与 Python 对照，另在 6 种窗口宽度下测布局。只有预先做过九点取样的定位键有 V 数据，普通点击不会借用。详见[点选协议](../topdown-layout-contracts/references/PickProtocol.md)。

## 复核边界

[验证脚本](../verify.py) 汇总 38 张几何与逻辑表、8 张颜色与合成时序表，验证四份数据 JSON 相关结论、原图、局部反例、来源映射和 PDF。详细复跑方式见 [根目录](../README.md)。校验码反映发布文件的字节，外部来源可能变化。

**发布前的独立重放。** 使用两份空目录，分别从模型和配置运行 geometry 与 data。对照发布包的 data 和 figures 目录，前者 49 项（38 CSV、3 JSON、8 SVG）逐文件字节一致，后者 58 项（46 CSV、4 JSON、8 SVG）逐文件字节一致。两组文件有重叠，不能相加。data 使用随包无损渲染重新测量颜色。没有将全部 52 张图片再次重渲的结果称为逐位相同。

浏览器分别测试主验收台与点选页。覆盖 33 张主图、56 种查看方式、七幅预读图、十幅地标图、54 组旋转曲线、31 份轮廓与 242 组孔径、288 条楼层判定、384 份生态方案、1,872 组点选输入。各页另测六档视口宽度。报告从本地文件打开时无外部资源请求。56 页 PDF 含 110 个资料链接，按地址和次数与图文网页逐项核对，并保留 156 条标题书签。链接核对是报告内部的一致性检查，外站内容和可用性会随时间变化。

没有 UE 实机、实际项目或受试者记录。地窖、楼台为分层图，战斗时序为离线合成序列。网站观测、官方说明和本包建议各有证据等级。所有工作区日志、私人资料、外部概念图、游戏截图和工具安装目录都不在发布目录内。
