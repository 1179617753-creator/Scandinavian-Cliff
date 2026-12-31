# Houdini / UE 程序化环境落地笔记（2026-12-31）
## 一、证据与许可
SideFX Labs提供可查阅的工具和HDAs，SideFXLabsExamples单独存示例和项目；需要相应Houdini/Labs才能执行，不为学习一次性全下载。UE引擎插件官方仓库列预编译5.8及5.7，源代码或更新版可能另有支持，必须检查具体release、Houdini build、UE版本、PCG版本并在小工程编译。免费UE/Unity Engine license只许可对应插件使用符合条件的HDA，不等于免费FX/Core作者、任意HAPI plugin或通用batch；Indie另有格式及收入限制，Apprentice非商业资产不能在Engine里直接使用。不可混用不同许可格式或向外分发他人工程。若没有可匹配5.9版本，以UE原生PCG/Shape Grammar或普通网格、点数据作为替代，保持现有渲染配置。
## 二、真实项目给出的非武器建筑生产经验
- Embark技术美术Adrian Björkerud公开介绍Building Creator在《THE FINALS》和《ARC Raiders》使用。它基于blockout与创作规则安排不同风格建筑，视觉特征由艺术家输入网格控制，不由全自动随机生成。门窗模块分别提供显示网格、用于建筑开口的几何与可挂接组件的位置。需要特殊形态/构图时由艺术家手摆，自动规则不强行覆盖。ARC Raiders的特征与陈设更多保留引擎内实例，底层建筑生成与上层美术布置分开；制作人报告的迭代效率只适用于其团队，不可作为本机速度承诺。课程与图像未下载。
- Ubisoft《Far Cry 5》Houdini HIVE作者介绍用程序化工具分工处理biome、地形、水域、岩块并持续支持小范围手工修改。学习“环境规则+细部编辑”而不是复制其图或实现。
- Insomniac在SideFX GDC 2019分享Houdini用于Marvel’s Spider-Man多种城市内容生产，证据为会议公开简介；学习高复用资产与场景布局层分离。
## 三、建议的可编辑构造
先从真实平面和玩家实际胶囊定尺寸；模块表 assetId/meshRef/style/widthCm/heightCm/depthCm/pivot/connector type/socket/local transform/collision class/UV slot；结构相邻时拼接，艺术装饰由trim、模块与小独有遮罩区分。具名标识、重复实例不打散到高模逐件复制。组件例Visual Mesh+Opening Cutter（由合法建筑模块定义开口，并校验真实门窗框与墙厚）+Socket + 选配可编辑陈设；形体诉求优先真实几何不拿贴花遮错误。建筑墙宽合法整数模块，长度不够时专用filler或明确失败，不暗拉伸。固定主视点及实际步行保持通行。自然地形则采用输入坡度/高度/道路排除、分簇和seed，保留锁定地标，不能把建筑刚性组合规则用于自然物件。
HDA SOP层：Input读取与校验→Normalize明确单位/朝向→Layout接点、中心线/开口→Choose assets（基于style和tags）→实例点、局部transform→必要结构mesh→碰撞UV材质/LOD/socket→命名Output。Houdini Y-up RH米对应UE Z-up LH厘米，插件自动做相应转换时不要重复；用非对称负坐标和非零Y/Z做轮廓和pivot读回，标签参数处理按版本文档。点上的asset reference、stableId、variant、orient/scale、rootLocalTransform；实机中unreal_instance/组名/LOD/collision等具体Owner和字段以插件文档为准。用已有UE材质引用，实例缺失asset可能产生占位盒，需把缺失ref列为失败。曲线/世界输入采用Geometry或World与Curve Input预设，Spline采样精度按实际转弯间距与模块尺寸；某些spline输入带rot/scale属性可能使Sweep意外旋转，先检查数据。
## 四、版本与回写
HDA使用namespace::name::version独立定义，资产文件在批准的项目路径，正式源与测试输出分开，记录Houdini版本/插件版本、工程revision与默认参数seed。参数界面给作用域/单位/min/max/default，无未知文件路径/执行任意回调。AI可读取已选资产、graph接口和实际参数；结构级修改复制节点网络并用差分审批。插件Public API有异步cook及delegate，应等待实例化/输出处理成功，验证结果和错误后才报告；不把API发出请求当几何完成。自动cook时上游变都会影响下游，停一轮自动更新、批量参数后点选局部cook，查看真实数据。Temp输出可能被下次cook覆盖，手工陈设不要挂在临时actor上；Bake独立assets/actors到新的目录，验证真实输出及依赖，批准后才替换；不要默认 Bake And Replace All。打包验证不依赖HDA运行期重算。
PDG/TOP将分区/变体/任务用DAG调度，不把所有世界串联重跑；局部修改只有后继依赖失效。记录每任务input hash、HDA definition、seed、输出和状态。输出work item等后台Cook/Import完成后进行校验；game thread导入可能成为瓶颈，分批profile；失败不晋升。Wedge变体比较同机位contact sheet，人工选型。
## 五、最小合成与实机测试
8m墙=4m+2m+2m模块，接点0,400,600,800(cm)，每段保独立id。若改为820cm且无20cm合法filler，必须返回不足，不捏造合规。加入20cm模块后才能通过；检查重名或非法尺度，锁定手摆窗不改。实机隔离角落：两个不同模块、内外角、一个门开口/窗socket，固定相机正侧角；检查比例/轴/开口/真实走测/碰撞、变体seed、再cook不影响锁定对象。然后Bake到隔离目录、关闭HDA/移除临时输出检查资产仍在、打开打包小图；记录删除/替换审批、错误、LOD/材质/引用。合成脚本验证单位分段、非法尺寸与依赖，未实际运行Houdini。
## 公开来源
- https://www.sidefx.com/docs/houdini/unreal/intro.html
- https://github.com/sideeffects/HoudiniEngineForUnreal
- https://github.com/sideeffects/HoudiniEngineForUnreal/releases
- https://www.sidefx.com/faq/question/houdini-engine-plugin-free-for-unity-and-unreal/
- https://www.sidefx.com/faq/apprentice/
- https://www.sidefx.com/faq/houdini-engine-faq/
- https://www.sidefx.com/docs/houdini/assets/create.html
- https://www.sidefx.com/docs/houdini/assets/versioning_systems.html
- https://www.sidefx.com/docs/houdini/unreal/examplesintro.html
- https://github.com/sideeffects/SideFXLabsExamples
- https://github.com/sideeffects/SideFXLabs
- https://www.sidefx.com/docs/houdini/labs/
- https://www.sidefx.com/community/making-the-procedural-buildings-of-the-finals-using-houdini/
- https://www.sidefx.com/learn/talks/procedural-world-generation-far-cry-5/
- https://www.sidefx.com/community/gdc-2019-presentations/
- https://www.sidefx.com/docs/houdini/unreal/coordinates.html
- https://www.sidefx.com/docs/houdini/unreal/curves.html
- https://www.sidefx.com/docs/houdini/unreal/inputs.html
- https://www.sidefx.com/docs/houdini/unreal/outputs.html
- https://www.sidefx.com/docs/houdini/unreal/parameters.html
- https://www.sidefx.com/docs/houdini/unreal/attributes.html
- https://www.sidefx.com/docs/houdini/unreal/instancing.html
- https://www.sidefx.com/docs/houdini/unreal/meshes/sockets.html
- https://www.sidefx.com/docs/houdini/unreal/meshes/collisions.html
- https://www.sidefx.com/docs/houdini/unreal/meshes/lod.html
- https://www.sidefx.com/docs/houdini/unreal/publicapi.html
- https://www.sidefx.com/docs/houdini/unreal/debugging.html
- https://www.sidefx.com/docs/houdini/unreal/packaging.html
- https://www.sidefx.com/docs/houdini/unreal/pdg.html
- https://www.sidefx.com/docs/houdini/unreal/pcg/overview.html
