# 从测量表到编辑器诊断

[判读策略](../assets/review-policy.json) 是雾渡关的回归夹具，目的在于把三道问题分开。它避免把设计师要看的一处深度、局部颜色、断路和漏掉危险揉成单一等级。所有视图有稳定简短的 ID，来源为 [场景参数](../../topdown-camera-audit/assets/mistford.json) 中的 render_sets。

## 由谁取数

- reachability 查询 traversal.csv，按 variant、role、route 三列定位。role 固定为 scout。北门使用 main，西祠特写使用 west，茶铺特写使用 east。结果是从南入口到这条任务终点是否通。它不证明相机所在点可以站立。
- visibility 针对静态概览中的角色、太阳牌、夹口和危险面，或四个跟随特写中的人物与太阳牌。用 variant、pose、station、target 回查 visibility.csv。若预先纳入危险边缘实验，另按 variant、pose、tick=−1 查 ring_boundary.csv。单个对象保留 clear、samples 与互斥失效原因。为使漏点都能被发现，本回归例将全清晰设为目标。Fail 要求复核，不能外推为生产环境的否决条件。
- guidance 保存当前 O0 成图的固定暖色窗口份额。缺测机位不挪用其他构图的数据。验收台 G 卡可以另列同版本 O0 参照，卡面明确标 O0。缺少玩家行为依据，真实引导效果始终保留 Unknown。W 体块不参加本次判断，记为 NotApplicable。
- input 没有 UE 真实光标、权限和可执行状态，固定输出 Unknown。补充的[点选页](../../Results/Picking.html)在 18 幅图上用代理分别核对屏幕 UI、点选对象及行动位置。代理没有真实权限和游戏输入状态，因此另存 [pointer_cases.csv](../../Results/data/pointer_cases.csv)，不替换本包主诊断的 Unknown。
- 任意一项缺少数据，都不能根据另一项结论填补。Unknown 表示应测而证据不足，NotApplicable 表示策略明确排除。定制项目要先改意图列表，再更新自动断言。

## 四个可重放样本

| 视图 | 预期独立结果 | 生产中接下来的动作 |
|---|---|---|
| C_O0 | R 通，角色 V 为 0/9 | 从首个命中物查棚面，避免扩大行走区来解决镜头问题 |
| E_O0 | R 断，门牌 V 为 9/9，有暖色读数 | 定位横向测试墙。如果是有意的剧情门，补门禁状态和解释 |
| K_O0 | 人物 V 为 9/9，预警外圈 V 为 0/32 | 复查危险边缘，避免只给角色开孔 |
| R_Walk12 | 人物 V 为 9/9，牌 V 为 3/9，另 6 个 masked | 检查被误切的标识，更改分组或另设方向锚点 |

脚本 [review.py](../scripts/review.py) 从现有数据生成 [review_cases.json](../../Results/data/review_cases.json)。严格 [JSON Schema](../assets/review.schema.json) 约束字段形状和状态枚举。脚本额外断言上述逻辑、无总分、无全局自动修复开关。生成物只是编辑器外的示范。缺目录、来源重复、无效 JSON 等输入错误会停止生成，和一项正常但缺测的 Unknown 分开处理。

## 从 ID 跳到证据

在浏览器中选“单图”加视图 ID，按目标名称筛选探针。状态不符时先核对相机、单位与视口。查 CSV 时，普通跟随和静态概览会共享 O0 之类的镜头名，必须同时带 station。跟随特写会移动角色，不要将静态原点的射线与特写混用。逐点核验见 [相机协议](../../topdown-camera-audit/references/CameraProtocol.md)。

真实编辑器仍需扩展快照，加 WorldId、关卡或数据层、CameraSource、玩家、帧号、任务阶段、源修订、当前资产哈希、授权的剖切组、变更差异和诊断豁免原因。保留旧 ID 的迁移表和可撤销提交边界，见 [UnrealEditor.md](UnrealEditor.md)。
