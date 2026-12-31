# 可玩设计与无障碍
一页产品：一句体验、受众/平台、相机/输入、什么不做；3–5支柱含可测决策，玩家输入→状态变化→反馈→奖励/进度→新决策。资源流来源、消耗、上下限、失败返还，探索资源可为线索/通行权限而非强加数值。GDD稳定ID+revision+验收owner/依赖证据。
原型从一个假设两方案、测试独立图、录真实试玩、保留/淘汰。无战斗示例：起点、两路高低、一个印章/展板互动、带条件门、观景点、检查点与出口。垂直切片需真实从输入→交互→反馈→保存/失败恢复→退出，经过资产、声音、UI、包体与目标机，不能仅美术截图。成功切片用于估工时及大规模生产风险。
读实际 Capsule半径/高/缩放、蹲伏、摄像机/FOV、行走速度/加速度摩擦、MaxStepHeight、WalkableFloorAngle、跳跃及交互距离/视线；UE cm/cm/s。门洞起始双半径+余量，转角、并排、动作、视角与门扇另测。实际Pawn走/转/跑、台阶/斜坡/回溯，扫capsule和记录卡边/不可恢复落差；NavMesh配置真实agent，绿色不等玩家可走。相机遮挡/摇臂/窄屏/镜头突变，触控手柄实际验证。
有向节点图功能、出口与选择，状态(location,flag,inventory)转移前置/反馈/失败恢复/存档；穷举没有无意捷径、软锁、二次奖励。机制介绍→练习→组合→休息，难度分信息/时机/输入/行动；记录完成中位数与实际样本、回头求助比例，不能从小样推总体。路径逻辑与几何走通分验。
EnhancedInput语义动作+上下文，模式切换避免角色与菜单同时触发，重绑保存和按键提示同步。CommonUI或简洁UMG，手柄单独可启动→设置→退出；focus trap、Accept/Back、暂停恢复焦点、拔插设备测试。HUD目标状态反馈（成功/失败原因/进度），可回顾教程。颜色附形状/文字/音频，音频有字幕/视觉替代，文本大小/对比/背景、字幕独立、长中文/其他语言、最亮最暗屏幕、宽窄屏；放大后不遮关键UI，减少震屏、运动模糊和复杂长按。Xbox指南为可用性参考，不冒充平台认证。
Issue格式ID/build/map/scenario/initial/input/expected/actual/repro/severity/media/owner/retest；日志匿名 testSessionId/buildId/mapId/monotonic timestamp/eventType/actionId/outcome/elapsed，未经许可不采录音录像或原始聊天。先观察不指导，问“刚才提示是什么意思，下一步想做什么”，分阻塞/困惑/偏好。P0无法完成/丢档，P1目标、输入和路障，P2感受效率。玩法、视觉、性能证据独立。
合成状态图：start→hall, hall↔gallery（回hall获得seal）, hall↔alcove, hall→doorway(seal=true)→exit；JS BFS 9个可达状态、6项全通过：出口可达且无seal不可到达，可选区前后都可回hall、保存hall true可到出口、门无seal拒绝、每状态有合法出口。实际Pawn几何、存档、输入热插拔仍待UE TestMap/packaged验证。
## 来源（作者公开摘要非完整视频）
- https://gdcvault.com/play/1035510/The-Four-One-Page-Design
- https://www.gdcvault.com/play/1022329/Inside-Unity-5-Engine-Architecture
- https://www.gdcvault.com/play/1025105/Automated-QA-for-Procedural-Assets
- https://www.gdcvault.com/play/1025528/Spatial-Audio-in-Games-A
- https://www.gdcvault.com/play/1020363/Where-are-the-Sharks-User
- https://www.gdcvault.com/play/1020031/Using-User-Research-to-Improve
- https://dev.epicgames.com/documentation/unreal-engine/designer-03-open-doors-with-keys-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/designer-10-complete-the-level-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/walkable-slope-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/characters-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/navigation-mesh-settings-in-the-unreal-engine-project-settings?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/functional-testing-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/saving-and-loading-your-game-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/enhanced-input-in-parrot-for-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/design-guidelines-for-using-commonui-in-unreal-engine
- https://docs.xbox.com/build/game-principles/accessibility/xag-deep-dives/xag-107-input
- https://docs.xbox.com/build/game-principles/accessibility/xag-deep-dives/xag-112-ui-navigation
- https://docs.xbox.com/build/game-principles/accessibility/xag-deep-dives/xag-101-text-display
- https://docs.xbox.com/build/game-principles/accessibility/xag-deep-dives/xag-102-contrast
- https://docs.xbox.com/build/game-principles/accessibility/xag-deep-dives/xag-109-objective-clarity
- https://docs.xbox.com/build/game-principles/accessibility/xag-deep-dives/xag-106-screen-narration
- https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/103
- https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/108
- https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/116
- https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/117
