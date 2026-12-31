# 角色高低模、绑定与动画验证
角色类型/身高/比例/相机/平台预算，正侧后同尺度T/A pose。解剖大面→骨点、肌肉→服装层/褶皱→微纹，不靠噪声修结构。Body/Skin/Eyes/Teeth/Hair/Cloth/Props分组，衣物活动余量；肩腋、肘腕、髋膝踝布置变形环，眼口闭环，pole放低变形区，初步蒙皮后再修拓扑。UV、同最终三角/normal bake，2K默认，hero更大须镜头依据；脸部morph保持顶点顺序。用静止、抬肩、深蹲、肘膝弯曲、扭腰、手举、眨眼测试拉伸/法线与体积，修edge flow、twist/corrective bone或Shape Key。
DCC Deform/control(FK/IK/drivers)/rest pose/轴/roll/rules分离；root地面与pelvis分开，验证变换/非均匀scale、自动蒙皮仅起点，权重归一=1、最大影响数依据项目profile、无无关串权。Rigify控制器不全导UE；保存原始rig，约束后的骨姿势Bake Action、保真root，Action/FBX逐动画明确fps/范围/循环。FBX官方pipeline 2020.2，Blender实际导入签名、单位骨树/BindPose验证。从隔离副本导入，不更新共享Skeleton的ref pose。
SkeletalMesh渲染与skin、Skeleton共享骨树、PhysicsAsset碰撞分开。Retarget通过IK Rig定义chains和pelvis、Retarget Pose、源/目标比例、foot/hand IK；Idle Walk Run先测脚滑和root距离，离线导出独立AnimSequence，实时Retarget仅明确需动态共享且测开销。不同版本retarget操作栈实查。CharacterMovement负责真实移动/碰撞，AnimBP读状态/速度/加速度/方向/inAir，用状态机Transition、BlendSpace速度方向、SyncGroup脚标记，过渡hysteresis防抖，Montage/Slot用于普通交互，取消清状态。Notifies反馈而非唯一玩法真值；低LOD/tick可能不传每个事件。in-place速度匹配，D/t为参考；Root Motion用于明确动作位移，避免CMC双重叠加，网络/RootLock/movement mode验证；MotionWarping有批准目标/窗口，测结束姿势和碰撞。GAS/Gameplay逻辑独立。官方 Game Animation Sample MotionMatching强调高质动作库和query features；官方样例玩法简化，不能等同完整商业系统。
脚IK真实trace、排自身，plant锁定、pelvis微调，失地面/跳跃时衰减；FBIK preferred angle/effector/限位/solver需实测，不能无限延腿。ControlRig forward solve与backward solve，Sequencer Bake to Control Rig 后确认controls可编辑再Bake Animation。脸morph同顶点顺序，各shape 0/1及混合，避免嘴角、眼睑和眼球穿插；MetaHuman Animator需许可/本人同意、版本、设备和云服务核验，不承诺离线。Sequencer固定FPS/Camera Cuts/shot/bindings/动画灯光，MRQ preview核对帧、warmup、时序采样和色彩；离线画质不代表实时性能。
PhysicsAsset简化body和constraint与移动胶囊分离，检查极端pose、模拟与恢复。Cloth render和sim mesh分离、固定区域MaxDistance=0、渐变，跑跳急停/碰撞自交/帧率与LOD跳姿；Panel Cloth额外管理/drawcall。Animation Budget Allocator、compression、LOD骨缩减、morph/groom/slot/cpu skin等记录，近远角色多实例计时并对关键脚脸手关节误差比较。新技术目标RHI实测再启用。
验收：一个普通访客、新建测试图，标准骨架A、自制角色B，同动作在平地/坡/阶梯/门口，记录root位移、脚移动（初始建议plant漂移≤2cm，按角色尺度调整）、循环首尾、权重和LOD。30/60fps同时间位置对比，10次服装运动；UE PIE真实图、wire/骨骼/材质/动画、源blend/FBX/贴图/日志，不覆盖旧资产。
## 官方来源
- https://docs.blender.org/manual/en/5.3/modeling/modifiers/deform/armature.html
- https://docs.blender.org/manual/en/latest/animation/armatures/bones/editing/bone_roll.html
- https://docs.blender.org/manual/en/5.3/animation/armatures/bones/properties/transform.html
- https://docs.blender.org/manual/en/5.3/addons/rigify/introduction.html
- https://docs.blender.org/manual/en/5.3/addons/rigify/basics.html
- https://docs.blender.org/manual/en/5.3/sculpt_paint/weight_paint/tool_settings/options.html
- https://docs.blender.org/manual/en/5.3/animation/shape_keys/workflow.html
- https://docs.blender.org/manual/en/5.3/animation/shape_keys/introduction.html
- https://docs.blender.org/manual/th/5.3/editors/nla/editing/strip.html
- https://dev.epicgames.com/documentation/unreal-engine/fbx-skeletal-mesh-pipeline-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/fbx-import-options-reference-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/fbx-animation-pipeline-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/fbx-morph-target-pipeline-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/skeletons-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/skeleton-editing-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/ik-rig-animation-retargeting-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/retargeting-bipeds-with-ik-rig-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/fix-foot-sliding-with-ik-retargeter-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/runtime-ik-retargeting-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/retargeting-operation-stack-in-unreal-engine-5-8
- https://dev.epicgames.com/documentation/unreal-engine/animation-blueprints-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/state-machines-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/locomotion-based-blending-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/animation-sync-groups-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/root-motion-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/motion-warping-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/animation-notifies-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/game-animation-sample-project-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/control-rig-full-body-ik-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/control-rig-forwards-solve-and-backwards-solve-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/how-to-animate-with-sequencer?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/movie-render-pipeline-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/physics-asset-editor-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/clothing-tool-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/panel-cloth-editor-overview
- https://dev.epicgames.com/documentation/unreal-engine/skeletal-mesh-lods-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/animation-optimization-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/animation-budget-allocator-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/animation-compression-in-unreal-engine
- https://dev.epicgames.com/documentation/metahuman/metahuman-animator-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/metahuman/metahuman-5-9-release-notes-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes
