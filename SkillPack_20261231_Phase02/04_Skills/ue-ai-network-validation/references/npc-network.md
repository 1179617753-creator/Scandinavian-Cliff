# NPC、网络与性能
AI Perception配置类型、视听、关系、有效期、阻挡及忘记，事件驱动不Tick全世界。NavMesh从碰撞生成，实际Agent radius/height/step/slope与Capsule一致，门/台阶/动态阻挡和NavLink、未加载区测试；MoveTo成功/部分路径/失败/取消/目标消失的所有出口有恢复。BT Blackboard/Decorator ObserverAborts、Task生命周期及低频Service，模板不存共享实例状态。StateTree适合Idle→FindSeat→Move→Use→Leave→Recover，层级任务和退出释放，不让两决策系统争控制。EQS候选→便宜过滤→评分，限制频率/数量、结果失效/全不可达安全等待。SmartObjects definition共享、world instance状态独立，claim token、超时、unload、abort释放，两个NPC不能抢同座。
独立短廊两座、遮挡墙、台阶、三客人，测试同抢、座位隐藏、门关、NavMesh中断后回Idle，无永久claim或每帧重试。1/10/30/100实例分档测GameThread、导航重建、候选查询/内存等待分布。只有瓶颈实测再用Mass。
联机服务器处理规则/交易/资源/生成，客户端输入与预测/表现；Actor authority不一定等价进程server，检查role/net mode/ownership。Server RPC从拥有的Controller/Pawn等入口，重新校验目标可编辑/存在/距离/遮挡/资源/权限/重复请求。持久状态用replicated property、瞬时表演RPC，reliable非事务/即时，跨Actor不假设总序，OnRep相关字段使用struct/revision/ready；late join、relevancy恢复以现态重建。Dormancy正确flush，兴趣域、owner-only privacy、频率预算；不全局AlwaysRelevant或每帧multicast。Iris 5.9文档Experimental/opt-in，传统复制可玩后再评估。CharacterMovement优先本身预测，不频繁手写transform纠正。AI服务端，客户端仅必要状态。两客户端A墙后拒绝、B合法、同时抢同资源、失响应重试、C late join、离开兴趣区再回来、重生切图断线。PIE只是初步；独立多进程包体、真实网络或 emulation 延迟/丢包，核实RTT及参数意义。
性能60fps16.67ms/30fps33.33ms总预算，目标设备/RHI/画质/路径固定、冷启动与预热，frame p50/p95/p99、GT/RT/GPU、内存高点、加载尖峰、AI/网络bytes/s和RPC频率；CPU/GPU重叠不简单相加。stat unit再Insights Timing/Memory/AssetLoad/Networking，减少空Tick和同步Load、全量查找，异步回调回game thread并核对对象有效。测试数据→引擎功能→地图Functional→CLI DataValidation→Gauntlet目标构建，多层报告标not-run/blocked。每项独立初始条件、等待IsReady、超时、清理，不在生产真实场景自动改。
## 来源
- https://dev.epicgames.com/documentation/en-us/unreal-engine/ai-perception-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/navigation-system-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/behavior-tree-in-unreal-engine---overview
- https://dev.epicgames.com/documentation/en-us/unreal-engine/overview-of-state-tree-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/environment-query-system-overview-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/smart-objects-in-unreal-engine-overview?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/smart-objects-in-unreal-engine-quick-start?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/networking-overview-for-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/actor-role-and-remote-role-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/ja-jp/unreal-engine/actor-owner-and-owning-connection-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/remote-procedure-calls-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/replicated-object-execution-order-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/actor-relevancy-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/actor-priority-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/introduction-to-iris-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/migrate-to-iris-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/using-network-emulation-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/testing-and-debugging-networked-games-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/common-memory-and-cpu-performance-considerations-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/unreal-insights-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/timing-insights-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/automation-test-framework-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/functional-testing-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/data-validation-in-unreal-engine?application_version=5.9
