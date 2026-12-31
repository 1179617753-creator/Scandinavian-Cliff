# 只读快照、预检、事务
AssetRegistry 异步索引：等索引完成或 partial；FARFilter 路径/类型/FAssetData tags/SoftObjectPath，不全量 LoadObject。EditorActorSubsystem 枚举当前选中、已加载普通 StaticMeshActor；不用 Actor Label 作唯一 ID。Project/map/session + 稳定实例 identity，Level Instance 中同 asset/GUID 不代表同实例，首版拒绝。snapshot 含 schema、worldId、snapshotId、revision、exportScope、partial、actors[id, meshRef, levelPath, t_cm, q_xyzw, s, boundsLocal, hasAttachment]。缓存 GLB/LOD 代理：meshRef→文件、局部 bounds、材质 slot、接点；按 hash 复用，不复制所有实例。world AABB 不是 local bounds，pivot 与 center 不同。UE cm Z-up，网页映射示例 (X,Z,Y)/100m；矩阵 Rweb=B Rue B^-1，不交换四元数分量、不重复 GLB exporter 转换。
patch 只允许 set_translation，对象 id、expected {t_cm,q_xyzw,s}、target_t_cm、map/session/snapshot/requestId。数值有限、范围、唯一、权限、选区、对象存在可编辑、期望当前 transform；平移容差建议 0.01cm、scale=1e-6、rotation abs quaternion dot 处理 q/-q；阈值项目化。一个非法项整批不写；空有效 patch no-op。拒绝 PIE/attachment/错 map/未加载/PCG/foliage/ISM/Level Instance/Landscape。审批绑定 digest/revision，一次令牌后重复检查；前端批准字段不可信。
C++ FScopedTransaction + Modify() 登记相关对象、再 UEditorActorSubsystem::SetActorTransform；Python Unreal ScopedEditorTransaction / 对应 subsystem API 需检查安装版本。不要 raw attribute 绕开 Editor 通知；返回 bool/异常，逐项读回。事务 Cancel 不可假设自动恢复任意副作用：保留 before state、故障显式回滚且读回。验证 Undo/Redo 和 dirty packages，不自动 save。
## 最小隔离图
A 原(200,-40,15) cm，移动(+100,+30,+25) 得 (300,-10,40) / web(3,.4,-.1)m；B 非零旋转/非均匀 scale，验证平移外不动；C untouched control。读回、单一步撤销后全部恢复、Redo 同值。错 map/stale/重复 ID/NaN/超界/attachment/未加载无写；重新加载时 snapshot 失效。先纯 schema/math，后真实 UE Automation editor 与 PIE 路线。记录引擎版本、Map Check、事务、前后 transform。禁止把静态 mock 声称 UE roundtrip 成功。
## 官方来源
- https://dev.epicgames.com/documentation/unreal-engine/asset-registry-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/EditorScripting/LevelUtility/SetActorTransform
- https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Editor/UnrealEd/FScopedTransaction
- https://dev.epicgames.com/documentation/en-us/unreal-engine/coordinate-system-and-spaces-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/scripting-gltf-exports-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/how-the-gltf-exporter-handles-unreal-engine-content
- https://dev.epicgames.com/documentation/en-us/unreal-engine/automation-test-framework-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/run-automation-tests-in-unreal-engine
