# Niagara设计和预算
从参考拆轮廓/方向/主次/色相明度、出现维持消退、观察距离和交互意义；亮暗背景、快速转头、遮挡、远近、色觉对照，玩家反馈比装饰优先。台账effectId/trigger/duration/concurrent/spawn/lifetime/bounds/sim target/material/tier/许可/版本依赖。System全局、Emitter管理周期/速率、ParticleSpawn初始化、Update生存与演出；常量/低频查询上移，User 参数单位与范围/缺省、Stop/reset明确。一次效果自然完成释放、持续情况随Actor取消/卸载；共享语义事件Position/Normal/Intensity/Surface/id，视觉FX、贴花与音频各自上限，不作为权威玩法判定。AudioSynesthesia NRT分析合法声源非实时音频。
Sprite面向相机、Ribbon连续轨迹ID和UV/端点防拉丝、Mesh近景体积和LOD/slot/shadow，材质2K或较低、灰度mask linear、颜色按需sRGB。Alpha/透明/加法在黑白背景，DepthFade只处理相交而不掩盖坏geometry。Trim sprite空边/尺寸、交叠和高频过绘、近远Renderer简化。Niagara Fluids可烘Flipbook或体积方案，锁相机与比例、预热、帧数时间、SubUV行列、mip padding远近；billboard非体积；SVT/Heterogeneous Volume、DX/SM/Lumen适配实测，不提升全局渲染来做demo。
稳态N≈spawn rate×均值lifetime（无额外死亡/动态率），100/s×2s=200，20实例~4000，仅算术。CPU小效果或CPU查询，GPU大并行粒子，System/Emitter仍CPU；DI与UObject每组件开销、GPU回读延迟、碰撞远处降级。Fixed bounds太小可见裁切、太大无效剔除，轨迹最大范围含寿命/速度/空间；Dynamic成本另查。EffectType distance/significance/visibility/cull reaction, budget、per system/instance限制、平台quality；重要提示不能随意全裁。相机移回、暂停恢复、距离tier变化测试。
高频实例池减少创建非全部活跃成本，pool回收参数与卸载复验；DataChannels聚合频繁小效果于共享system/island，payload schema, 区域/过期/数量、边界与结束条件，禁止无限大bounds。只在真实版本支持后启用。
固定地图/相机/FOV/res/screenpercentage/RHI/seed/灯光/hardware/build，关闭/启用差值、1/10/30实例、远近覆盖、预热和峰值。GT/RT/GPU p50/p95/max、活跃system/emitter/particles、组件spawn/cull、VRAM/memory/hitch；Niagara Debugger、Insights、GPUVisual/ProfileGPU、ShaderComplexity QuadOverdraw、适用RHI RenderDoc；debug开销不等release。GPU崩溃先保存log/crashdump/device/driver/RHI/breadcrumbs和资源，最小复现一变量，别改TDR掩盖超时，也不能以关闭效果就确认唯一根因。测试系统结束、池复位、位置和事件不漏重复、无提前裁切、3档质量、性能、mip、声画无障碍、长时间对象与显存稳定。未执行UE实机。
## 来源
- https://dev.epicgames.com/documentation/unreal-engine/key-concepts-in-niagara-effects-for-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/overview-of-niagara-effects-for-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/en-us/unreal-engine/how-to-create-a-smoke-effect-using-sprite-particles-in-niagara-for-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/how-to-create-a-ribbon-effect-in-niagara-for-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/how-to-create-a-gpu-sprite-effect-in-niagara-for-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/niagara-flipbook-baker-quick-start-guide-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/niagara-fluids-in-unreal-engine
- https://dev.epicgames.com/documentation/pt-br/unreal-engine/sparse-volume-textures-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/audio-synesthesia-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/scalability-and-best-practices-for-niagara?lang=en-US
- https://dev.epicgames.com/documentation/en-us/unreal-engine/performance-budgeting-using-effect-types-in-niagara-for-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/niagara-systems-as-a-service
- https://dev.epicgames.com/documentation/en-us/unreal-engine/niagara-data-channels-overview
- https://dev.epicgames.com/documentation/unreal-engine/niagara-debugger-for-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/editor-ui-reference-for-niagara-effects-in-unreal-engine
- https://dev.epicgames.com/documentation/ja-jp/unreal-engine/measuring-performance-in-niagara
- https://dev.epicgames.com/documentation/unreal-engine/unreal-insights-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/optimizing-and-debugging-projects-for-realtime-rendering-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/dealing-with-a-gpu-crash-when-using-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/nvidia-nsight-aftermath-for-gpu-pipeline-debugging-in-unreal-engine?lang=en-US
- https://gdcvault.com/play/1025230/Real-Time-VFX-A-Visual
- https://www.gdcvault.com/play/1025520/The-Art-of-Game-Design
