# 完整生产路线与证据
GDC Volition vertical slice用于验证从预制作转量产的准备度，Insomniac Spider-Man分享涉及切片、规模和流送难点；不因漂亮静帧宣布完成。阶段输出为可观察文档、真实游戏目标/里程碑。
- 概念 GDD/ADD/TDD短版、玩家体验/美术/技术支柱、排除项、优先路径、目标设备与预算；prototype验证控制、主要机制、流送/网络/保存/渲染spikes。设计和技术美术/QA同时协作。
- Prepro选原型，建立模块化/命名/碰撞、材质/纹理、骨架动画、目录、仓库、自动导入/测试。Vertical slice真实互动流程+完整hero资产和模块+UI/VFX/audio+存档/恢复+目标机，若只环境作品明确environment slice不是全游戏。
- 量产拆依赖票据。每个区域/系统独立测试，连贯主线，用户确认图或参数不取代真实走测。优先可复用模块、数据驱动模板；小样估计工时及返工风险，不统一复制整工程。
- Alpha建议功能主流程覆盖，未完成项标记；Beta建议内容完整收敛严重bug、平台、性能、无障碍、本地化、存读档/输入；具体团队先定义门槛。RC/Gold固定版本、已知问题签核、资产许可、干净安装/升级、回滚；Gold不保证无bug。运营关注崩溃、资源耗费、反馈、兼容，不把无关功能混合hotfix，存档迁移需兼容/恢复。
- Issue ID/目的/owner/依赖/平台/预算/路径/许可/验收条件/复现步骤/证据/revision；P0阻断主线/数据丢失/崩溃（项目定义），P1功能破坏；影响严重程度不等于优先级。Change Request写原因、既有标准、选项、返工与风险回滚，不能用画质掩盖交互失败。一正式工程多关卡按用户标准版本，旧文件保留。
建议训练切片：功能明确的室内可交互展陈，三真实相机、路线/人模、hero高低UV、模块、交互/反馈、保存、真实包体验收。输出GDD/ADD/TDD接口表、资源索引、QA、真实产能，无证据项标blocked/not-run。
## 来源（公开摘要和部分讲稿）
- https://www.gdcvault.com/play/1022329/Inside-Unity-5-Engine-Architecture
- https://www.gdcvault.com/play/1026496
- https://www.gdcvault.com/play/1021974/Far-Cry-4-Gameplay-Team
- https://media.gdcvault.com/gdc2016/Presentations/Bjarnadottir_Helga_Put.pdf#page=68
- https://media.gdcvault.com/gdc2026/Slides/Marty_Fleur_ProductionWorkshopPart2.pdf#page=21
- https://media.gdcvault.com/gdc2013/slides/823475%20Beier_Stephan_How_to_sell.pdf#page=28
- https://www.gdcvault.com/play/1012299/How-to-Manage-an-Exploratory
- https://www.gdcvault.com/play/1013227/Spore-Preproduction-Through
- https://dev.epicgames.com/documentation/unreal-engine/resources-for-scaling-your-unreal-engine-team
- https://dev.epicgames.com/documentation/unreal-engine/recommended-asset-naming-conventions-in-unreal-engine-projects?lang=zh-CN
- https://partner.steamgames.com/doc/store/review_process?language=english
- https://learn.microsoft.com/en-us/gaming/gdk/docs/store/policies/console/console-certification-requirements-and-tests?view=gdk-2610
