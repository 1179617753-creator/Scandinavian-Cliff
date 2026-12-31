# 玩法所有权和数据系统
GameMode仅服务端，规则/出生/胜负；GameState复制共享过程；PlayerState身份/分数跨Pawn重生；PlayerController拥有者输入/视角；Pawn/Character物理碰撞和可见表现；AIController决策；Subsystem根据GameInstance/World/LocalPlayer生命周期。组件接口可组合，Level Blueprint只管特定地图。Ready条件与幂等Init，不依赖无序BeginPlay；解绑delegate、timer、异步/ability task，状态UI订阅而非决定结算。
Enhanced Input IA_Move/IA_Look/IA_Interact，IMC_Gameplay/IMC_Menu等priority随模式，modifiers deadzone/reverse，trigger pressed/hold/chord；Started/Triggered/Completed/Canceled按语义绑定，按住进入菜单再退出清输入。键鼠手柄同意图，重绑与UI同步。
InteractionComponent通过trace/overlap gather，Interaction channel和collision，IInteractable接口返回可用性/原因/目标。客户端只请求意图和稳定ID，服务端再验证range、visibility、权限、state/revision、请求重复和资源；结果驱动声音/UI/门状态，不让播放动画等于完成。测试门/展板、有墙遮挡、边界、重复/长按/取消、卸载以及多人抢占。
简单交互不需要GAS；能力/资源/冷却/叠加复杂时评估。明确 ASC所有者（例如PlayerState持有、Pawn avatar重设），InitAbilityActorInfo后授权授予；Attributes存基值和当前值，GameplayEffect瞬时/限时/持续，CanActivate→Commit→AbilityTasks→End/Cancel，各退出清理；Tags分hierarchical state/event，Cue是表现。预测拒绝、重连、重生和资源约束测试；Lyra参考不照搬全项目。合成冲刺测试初始40/消耗20/冷却2s：冷却中不扣、重复不扣，结束规则明确，拒绝后恢复预测。
数据定义与运行实例分开：PrimaryAssetId/业务ID稳定（不是显示名），UDataAsset配置，UPrimaryDataAsset SoftReference及bundle，DataTable/CurveTable列表和平衡曲线；输入schema/单位/范围/默认值校验，AssetManager按需异步、handle生命周期，软引用包内可用另测。GameFeature核心接口和可选插件依赖单向，启停幂等，避免小玩法过度架构。
SaveGame schemaVersion、stable world/entity ID、必要任务门状态/资源/位置；不dump UWorld/Actor指针或视觉FX。按schema逐级迁移，未知新版本/错ID拒绝且保原档；异步成功回调再报告，备份或平台允许的临时写入方式。不以客户端档作为联网共享真值。测试损坏、满盘、并发保存、卸载、读档后再次恢复、重生。
真实夹具：出生→行走/重绑→门/展板交互→任务→保存返回→重载，负控遮挡/无效ID/过期/重复/资源不足/卸载，分纯数据、实际Functional Test、目标包实机。独立研究线程纯JS 8项通过，不等于引擎。
## 官方来源
- https://dev.epicgames.com/documentation/en-us/unreal-engine/gameplay-framework-quick-reference-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/game-objects-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/programming-subsystems-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/components-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/input-overview-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/interface-quick-start-guide-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/traces-in-unreal-engine---overview?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/collision-response-reference-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/understanding-the-unreal-engine-gameplay-ability-system
- https://dev.epicgames.com/documentation/en-us/unreal-engine/using-gameplay-abilities-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/gameplay-ability-system-component-and-gameplay-attributes-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/gameplay-effects-for-the-gameplay-ability-system-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/using-gameplay-tags-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/lyra-sample-game-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/abilities-in-lyra-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/en-us/unreal-engine/game-features-and-modular-gameplay-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/data-assets-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/asset-management-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/asynchronous-asset-loading-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/data-driven-gameplay-elements-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/saving-and-loading-your-game-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/data-validation-in-unreal-engine?application_version=5.9
